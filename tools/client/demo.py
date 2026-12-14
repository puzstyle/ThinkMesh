"""Run the development-only workspace with the Phase 1 engine and fake reviewers."""
import argparse
import asyncio
from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/phase1"))
from support import MockCaller, sessions_dir  # noqa: E402
from thinkmesh.api.result import run_result  # noqa: E402
from thinkmesh.api.service import create_app  # noqa: E402
from thinkmesh.api.spreadsheet import project  # noqa: E402
from thinkmesh.api.store import Store, digest as store_digest  # noqa: E402
from thinkmesh.engine import bundle, pipeline  # noqa: E402


async def review(rid, data):
    """Use real server orchestration with deterministic local test responses only."""
    with tempfile.TemporaryDirectory(dir=sessions_dir(), prefix="mock-review-") as directory:
        case = Path(directory)
        draft = case / "draft.md"
        draft.write_text(data["draft"], encoding="utf-8")
        files = []
        sheet = project(data["workbook"]) if data.get("workbook") else None
        if sheet:
            lines = [json.dumps([addr, value], ensure_ascii=False) for addr, value in sheet["cells"].items()]
            (case / "cells.txt").write_text("\n".join(lines), encoding="utf-8")
            files.append("cells.txt")
        if data["attachment"]:
            (case / "input.txt").write_text(data["attachment"], encoding="utf-8")
            files.append("input.txt")
        latest = {row["question"]: row for row in data["decisions"]}
        decisions = [{"id": f"UD{row['version']}", "question": q, "choice": row["choice"]}
                     for q, row in latest.items()]
        (case / "case.json").write_text(json.dumps({"id": rid, "draft": draft.name, "files": files,
                                                    "decisions": decisions}), encoding="utf-8")
        plan = {"strategy": data["strategy"], "lead": "claude",
                "reviewers": ["claude", "codex"] if data["strategy"] == "dual" else ["claude"]}
        caller = MockCaller("validate_fail" if not decisions else "")

        async def delayed(*args):
            """Simulate a visible execution window without any model credentials."""
            await asyncio.sleep(.16)
            return await caller(*args)

        record = await pipeline.run_case(bundle.load_case(case), plan, delayed, date.today().isoformat(),
                                         1, "ThinkMesh · 모의 검토")
        return run_result(rid, record), {
            "markdown": record["record_md"],
            "revisions": record["revisions"],
            "hashes": record["revision_hashes"],
            "cells": sheet["cells"] if sheet else {},
            "sources": [{"name": path, "scope": "whole_file",
                         "sha256": store_digest(data["draft" if path == draft.name else "attachment"])}
                        for path in [draft.name, *files] if path != "cells.txt"] +
                       ([{"name": "input.xlsx", "scope": "static_cells", "sha256": sheet["sha256"]}]
                        if sheet else []),
        }


def main():
    """Start a single loopback TLS demo or issue a new console pairing code."""
    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--pair-only", action="store_true")
    parser.add_argument("--port", type=int, default=18788)
    args = parser.parse_args()
    os.umask(0o077)
    work = Path(args.workspace).resolve()
    if work.parent != sessions_dir().resolve() or not work.is_dir():
        parser.error("Use a dedicated directory directly below sessions/")
    store = Store(work / "demo.sqlite")
    if args.pair_only:
        if not sys.stdout.isatty():
            parser.error("Use an interactive console for pairing")
        print(store.issue_code())
        return
    uvicorn.run(create_app(store, review), host="127.0.0.1", port=args.port,
                ssl_keyfile=str(work / "server.key"), ssl_certfile=str(work / "server.crt"),
                access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
