#!/usr/bin/env python3
"""P0-SRV-1 (local part): repeat ProcessRunner terminations and count leftovers.

Runs N iterations (default 100) that rotate through timeout, TERM-ignoring
timeout, cancel event, task cancellation, output overflow, a leader that leaves
children behind, and a child that holds stdout open. After each iteration it
checks that the process group is empty and that no process carrying the
iteration's tag is alive. Uses only the fake CLI: no model, no network.

    python3 tools/phase0b/stress_runner.py [--iterations 100]
"""
import argparse
import asyncio
import json
import os
import platform
import shutil
import signal
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from thinkmesh.common.process import RunSpec, RunStatus, run  # noqa: E402
from tests.process.support import (BASE_ENV, children_from, fake_argv, new_tag,  # noqa: E402
                                   tagged, workdir)

FAST = dict(timeout_s=0.6, term_grace_s=0.3, drain_grace_s=0.3)
SCENARIOS = {
    # name: (fake CLI args, spec overrides, expected status, expected children)
    "timeout_term": (["--children", "2", "--sleep", "60"], {}, RunStatus.TIMEOUT, 2),
    "timeout_kill": (["--ignore-term", "--children", "2", "--children-ignore-term", "--sleep", "60"],
                     {}, RunStatus.TIMEOUT, 2),
    "cancel_event": (["--children", "2", "--sleep", "60"], {"timeout_s": 10.0}, RunStatus.CANCELLED, 2),
    "task_cancel": (["--ignore-term", "--children", "2", "--sleep", "60"], {"timeout_s": 10.0},
                    "CancelledError", 2),
    "overflow": (["--flood", "--children", "1"], {"max_output_bytes": 256 * 1024, "timeout_s": 10.0},
                 RunStatus.OUTPUT_TOO_LARGE, 1),
    "leader_exit": (["--children", "2", "--exit", "0"], {}, RunStatus.COMPLETED, 2),
    "hold_stdout": (["--hold-stdout", "--exit", "0"], {}, RunStatus.COMPLETED, 1),
}


async def one(name, tag, cwd):
    args, overrides, expected, kids = SCENARIOS[name]
    spec = RunSpec(argv=fake_argv(tag, *args), env=dict(BASE_ENV), cwd=cwd, **{**FAST, **overrides})
    started = time.monotonic()
    outcome, children, group_empty = None, None, None
    if name == "cancel_event":
        cancel = asyncio.Event()
        asyncio.get_running_loop().call_later(0.4, cancel.set)
        result = await run(spec, cancel=cancel)
    elif name == "task_cancel":
        task = asyncio.create_task(run(spec))
        await asyncio.sleep(0.4)
        children = max(0, len(tagged(tag)) - 1)  # observed before cancelling
        task.cancel()
        try:
            await task
            outcome = "returned"
        except asyncio.CancelledError:
            outcome = "CancelledError"
        result = None
    else:
        result = await run(spec)
    if result is not None:
        outcome = result.status
        children = len(children_from(result.stdout))
        group_empty = result.group_empty
    leftovers = tagged(tag)
    return {
        "scenario": name,
        "ok": outcome == expected and children == kids and not leftovers and group_empty is not False,
        "outcome": getattr(outcome, "value", outcome),
        "children_seen": children,
        "group_empty": group_empty,
        "leftovers": len(leftovers),
        "seconds": round(time.monotonic() - started, 3),
        "_pids": leftovers,
    }


async def main(iterations):
    names = list(SCENARIOS)
    run_id = new_tag("tm0b-stress")
    cwd = workdir()
    rows = []
    try:
        for i in range(iterations):
            tag = f"{run_id}-{i:03d}"
            rows.append(await one(names[i % len(names)], tag, cwd))
            for pid in rows[-1].pop("_pids"):  # clean up so one failure does not cascade
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    final_leftovers = len(tagged(run_id))
    per = {}
    for row in rows:
        s = per.setdefault(row["scenario"], {"runs": 0, "ok": 0, "leftovers": 0, "seconds": []})
        s["runs"] += 1
        s["ok"] += row["ok"]
        s["leftovers"] += row["leftovers"]
        s["seconds"].append(row["seconds"])
    for s in per.values():
        secs = s.pop("seconds")
        s["median_s"] = round(statistics.median(secs), 3)
        s["max_s"] = round(max(secs), 3)
    summary = {
        "check": "P0-SRV-1 local process-group termination (fake CLI, no model calls)",
        "python": platform.python_version(),
        "kernel": platform.release(),
        "iterations": len(rows),
        "passed": sum(r["ok"] for r in rows),
        "leftovers_total": sum(r["leftovers"] for r in rows),
        "leftovers_after_all": final_leftovers,
        "per_scenario": per,
        "failures": [r for r in rows if not r["ok"]],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["passed"] == len(rows) and summary["leftovers_total"] == 0 \
        and final_leftovers == 0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--iterations", type=int, default=100)
    sys.exit(asyncio.run(main(parser.parse_args().iterations)))
