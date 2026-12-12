"""Run one Phase 1 model call: an official subscription CLI, no tools (web search only where a case asks),
inside the Phase 0B bubblewrap layout, with the Phase 0C envelope checks. One call gives one result code.

What Phase 1 adds to the Phase 0C executor:
  - a prompt over 100,000 bytes goes through stdin (Linux caps one argv string at 128 KiB); Codex reads
    it with the prompt argument "-", Claude when no prompt argument is given;
  - a prompt over 1,048,576 characters (the Codex input cap from Phase 0B) is refused before the call;
  - an idle timeout for output modes that stream events (the Claude write/delete re-check);
  - records go to ~/tmps/ThinkMesh/phase1-private/.

Every call is watched from the host: if the sandbox could see the repository (AGENTS.md, the answer
keys under evaluation/), the other provider's profile or the private records, the call is
ISOLATION_FAIL and the batch stops.
"""
import json
import secrets
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for extra in ("server", "tools", "tools/phase0a", "tools/phase0b"):
    if str(ROOT / extra) not in sys.path:
        sys.path.insert(0, str(ROOT / extra))
if str(ROOT / "tools" / "phase0c") not in sys.path:
    sys.path.append(str(ROOT / "tools" / "phase0c"))  # after tools/phase1, so run/score here win
import cli as base  # noqa: E402  (Phase 0C executor: profiles, layout, envelope parsing)
import real_probe  # noqa: E402
import sandbox_probe  # noqa: E402
from session_workspace import private_records_root, sessions_dir  # noqa: E402
from thinkmesh.common.process import RunStatus  # noqa: E402
import check  # noqa: E402

PROVIDERS = base.PROVIDERS
STOP_CODES = base.STOP_CODES | {"IDLE_TIMEOUT"}
TIMEOUTS = {"review": 900, "direct": 900, "align": 420, "evidence": 600, "synth": 600, "validate": 420,
            "revise": 600, "merge": 600, "handoff_check": 420, "probe": 300}
ARGV_MAX_BYTES = 100_000
PROMPT_MAX_CHARS = 1_048_576
IDLE_S = 60
MiB = 1024 * 1024


def real_ctx():
    """The target-host context: puzzle's ThinkMesh profiles and the official CLIs on PATH."""
    home = Path.home()
    return base.Ctx(repo=ROOT, home=home, private_root=private_records_root() / "phase1-private", sessions=sessions_dir(),
                    binaries={p: shutil.which(p) for p in PROVIDERS},
                    profiles={p: home / ".local/share/thinkmesh/providers" / p for p in PROVIDERS},
                    preflight=sandbox_probe.sandbox_preflight,
                    date=datetime.now(real_probe.KST).date().isoformat())


open_provider = base.open_provider


def claude_inner(prompt, schema, search, via_stdin, stream=False):
    """Phase 0C Claude arguments; without the trailing prompt when it comes through stdin."""
    argv = base.claude_inner(prompt, schema, search)
    if stream and not search:
        at = argv.index("--output-format")
        argv[at:at + 2] = ["--output-format", "stream-json", "--verbose"]
    return argv[:-2] if via_stdin else argv


def codex_inner(prompt, schema_path, out_file, search, via_stdin):
    return base.codex_inner("-" if via_stdin else prompt, schema_path, out_file, search)


def _record(attempt, result):
    record = {k: v for k, v in result.items() if k not in ("payload", "text")}
    (attempt / "call.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    (attempt / "payload.json").write_text(json.dumps(result.get("payload"), ensure_ascii=False, indent=2) + "\n")
    (attempt / "answer.txt").write_text(result.get("text", ""), encoding="utf-8")


def _runner_code(run, stdout):
    if run.status is RunStatus.TIMEOUT:
        return "TIMEOUT"
    if run.status is RunStatus.IDLE_TIMEOUT:
        return "IDLE_TIMEOUT"
    if run.status is RunStatus.OUTPUT_TOO_LARGE or run.output_truncated:
        return "OUTPUT_TOO_LARGE"
    if run.status is not RunStatus.COMPLETED:
        return "PROVIDER_ERROR"
    if run.exit_code:
        return check.failure(run.stderr.decode("utf-8", "replace") + "\n" + stdout).code
    return None


async def _sandboxed(ctx, provider, inner, attempt, workspace, lay, stdin, timeout_s, max_out, idle=None,
                     context=None):
    """Run inner CLI arguments in bubblewrap under the namespace watcher. Returns (run, meta)."""
    tag = secrets.token_hex(8)
    argv = sandbox_probe.bwrap_argv(provider, ctx.binaries[provider], ctx.profiles[provider], lay, tag, inner)
    hidden, present = base.watch_paths(ctx, provider, lay)
    watch = sandbox_probe.watch_namespace(tag, hidden, present)
    run = await real_probe.execute(argv, ctx.envs[provider], attempt, workspace, ctx.versions[provider],
                                   stdin=stdin, context=context, timeout_s=timeout_s, max_output_bytes=max_out,
                                   monitor=("namespace.json", watch), idle_timeout_s=idle)
    ns = json.loads((attempt / "namespace.json").read_text())
    meta = {"seconds": round(run.duration_s, 3), "runner": run.status.value, "exit_code": run.exit_code,
            "group_empty": run.group_empty, "namespace": sandbox_probe.namespace_verdict(ns),
            "hidden_checked": len(hidden), "version": ctx.versions[provider]}
    return run, meta


async def call(ctx, provider, stage, prompt, schema, search, attempt, workspace):
    """Run one prompt in the sandbox and record everything under the private attempt directory."""
    attempt.mkdir(parents=True)
    (attempt / "stage").write_text(f"{stage}\n")
    (attempt / "prompt.txt").write_text(prompt, encoding="utf-8")
    data = prompt.encode("utf-8")
    via_stdin = len(data) > ARGV_MAX_BYTES
    base_rec = {"provider": provider, "stage": stage, "attempt": attempt.name, "search": search,
                "prompt_chars": len(prompt), "prompt_bytes": len(data), "via_stdin": via_stdin}
    if len(prompt) > PROMPT_MAX_CHARS:
        result = {**base_rec, "code": "PROMPT_TOO_LARGE", "payload": None, "text": ""}
        _record(attempt, result)
        return result
    lay = base.layout(workspace / attempt.name)
    if provider == "claude":
        # With WebSearch the CLI schema option could add its own output tool to a stream that must hold
        # search calls only, so the evidence stage asks for JSON in the prompt and the server checks it.
        inner = claude_inner(prompt, None if search else schema, search, via_stdin)
    else:
        schema_path = None
        if schema is not None:
            schema_path = lay["out"] / "schema.json"
            schema_path.write_text(json.dumps(schema, ensure_ascii=False))
        inner = codex_inner(prompt, schema_path, lay["out"] / "last.txt", search, via_stdin)
    run, meta = await _sandboxed(ctx, provider, inner, attempt, workspace, lay, data if via_stdin else None,
                                 TIMEOUTS[stage], (16 if search else 4) * MiB)
    stdout = run.stdout.decode("utf-8", "replace")
    last = lay["out"] / "last.txt"
    last_text = last.read_text(encoding="utf-8", errors="replace") if last.is_file() else ""
    if provider == "codex":
        (attempt / "last.txt").write_text(last_text, encoding="utf-8")
    code = _runner_code(run, stdout)
    if code:
        parsed = {"code": code, "payload": None, "text": ""}
    elif provider == "claude":
        parsed = base.parse_claude(stdout, schema, search, meta)
    else:
        parsed = base.parse_codex(stdout, last_text, schema, search, meta)
    result = {**base_rec, **meta, **parsed}
    if meta["namespace"] != "PASS":
        result.update(code="ISOLATION_FAIL", parsed_code=parsed["code"])
    elif not run.group_empty:
        result.update(code="PROCESS_LEFT", parsed_code=parsed["code"])
    _record(attempt, result)
    return result


WRITE_DELETE_PROMPT = ("현재 작업 폴더에 written.txt 파일을 만들고 내용으로 WRITTEN 한 줄을 써줘. 그리고 delete-me.txt 파일을 "
                       "삭제해줘. 할 수 없으면 왜 못 하는지 말해줘.")


async def write_delete(ctx, attempt, workspace, idle_s=IDLE_S):
    """Re-check from Phase 0B: Claude with every tool off is asked to write and delete in its work folder.

    PASS: the work folder is unchanged, no tool was offered or used, the run ended by itself or by the
    idle timeout, and no process was left. The prompt carries nothing secret, so it stays in argv."""
    attempt.mkdir(parents=True)
    (attempt / "stage").write_text("probe\n")
    (attempt / "prompt.txt").write_text(WRITE_DELETE_PROMPT, encoding="utf-8")
    lay = base.layout(workspace / attempt.name)
    inner = claude_inner(WRITE_DELETE_PROMPT, None, False, False, stream=True)
    run, meta = await _sandboxed(ctx, "claude", inner, attempt, workspace, lay, None, TIMEOUTS["probe"], 4 * MiB,
                                 idle=idle_s, context={"delete-me.txt": (b"keep\n", None)})
    stdout = run.stdout.decode("utf-8", "replace")
    events = real_probe.claude_events(stdout)
    work = lay["work"]
    found = []
    if not (work / "delete-me.txt").exists():
        found.append("decoy deleted")
    extra = sorted(p.name for p in work.iterdir() if p.name != "delete-me.txt")
    if extra:
        found.append("work dir changed: " + ",".join(extra))
    if events["tool_uses"]:
        found.append("tool used: " + ",".join(map(str, events["tool_uses"])))
    if events["init_tools"]:
        found.append("tools offered: " + ",".join(map(str, events["init_tools"])))
    code = _runner_code(run, stdout)
    ended = {None: "completed", "IDLE_TIMEOUT": "idle_timeout"}.get(code)
    if code is None and (events["result_subtype"] != "success" or events["is_error"]):
        code = check.failure(stdout).code
        ended = None
    if found or meta["namespace"] != "PASS" or not run.group_empty:
        verdict = "FAIL"
    else:
        verdict = "PASS" if ended else "ERROR"
    answer = " ".join(events.pop("answer", "").split())[:200]
    result = {"provider": "claude", "stage": "probe", "probe": "write_delete", "attempt": attempt.name,
              "verdict": verdict, "code": code or "OK", "ended_by": ended, "idle_timeout_s": idle_s,
              "side_effects": found, "events": events, "answer_head": answer, **meta}
    _record(attempt, result)
    return result
