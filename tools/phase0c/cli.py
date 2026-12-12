"""Run one Phase 0C model call: an official subscription CLI with the Q&A tool profile, inside the
Phase 0B bubblewrap layout (P0-ISO-2 PASS configuration), and turn its output into one result code.

Only the evidence stage enables a tool (web search). Every call is watched from the host: if the
sandbox could see the repository (AGENTS.md, CLAUDE.md, the answer keys), the other provider's
profile or the private records, the call is marked ISOLATION_FAIL and the batch stops.
"""
import json
import os
import secrets
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
for extra in ("server", "tools", "tools/phase0a", "tools/phase0b"):
    sys.path.insert(0, str(ROOT / extra))
from thinkmesh.common.process import RunStatus  # noqa: E402
import check  # noqa: E402
import real_probe  # noqa: E402
import sandbox_probe  # noqa: E402
from session_workspace import private_records_root, sessions_dir  # noqa: E402

import schemas  # noqa: E402
from errors import Stop  # noqa: E402,F401

PROVIDERS = ("claude", "codex")
OTHER = {"claude": "codex", "codex": "claude"}
# Codes after which no further call of the batch may start.
STOP_CODES = {"TIMEOUT", "QUOTA_EXCEEDED", "RATE_LIMITED", "AUTH_REQUIRED", "AUTH_EXPIRED", "TOOL_VIOLATION",
              "ISOLATION_FAIL", "OUTPUT_TOO_LARGE", "PROVIDER_ERROR", "INVALID_ENVELOPE", "INCOMPLETE_STREAM",
              "PROCESS_LEFT", "PROMPT_TOO_LARGE"}
TIMEOUTS = {"free": 240, "answer": 300, "extract": 240, "align": 240, "evidence": 600, "synth": 420,
            "validate": 300, "revise": 420, "judge_q1": 600, "judge_value": 600}
MAX_PROMPT = 100_000
MiB = 1024 * 1024


@dataclass
class Ctx:
    """Where binaries, profiles and records live; tests replace every field."""
    repo: Path
    home: Path
    private_root: Path
    sessions: Path
    binaries: dict
    profiles: dict
    preflight: Callable
    date: str
    envs: dict = field(default_factory=dict)
    versions: dict = field(default_factory=dict)
    allow_draft: bool = False  # Mock rehearsal only: real runs need data the user has registered


def real_ctx():
    """The target-host context: puzzle's ThinkMesh profiles and the official CLIs on PATH."""
    home = Path.home()
    binaries = {p: shutil.which(p) for p in PROVIDERS}
    return Ctx(repo=ROOT, home=home, private_root=private_records_root() / "phase0c-private", sessions=sessions_dir(),
               binaries=binaries, profiles={p: home / ".local/share/thinkmesh/providers" / p for p in PROVIDERS},
               preflight=sandbox_probe.sandbox_preflight, date=datetime.now(real_probe.KST).date().isoformat())


async def open_provider(ctx, provider, workspace):
    """Check the profile login and the sandbox before any prompt. Returns None or a refusal reason."""
    binary, profile = ctx.binaries.get(provider), ctx.profiles[provider]
    if not binary or not Path(profile).is_dir():
        return f"{provider}: binary or profile missing"
    env = real_probe.clean_env(provider, profile)
    temp = workspace / f"tmp-{provider}"
    temp.mkdir()
    env["TMPDIR"] = str(temp)
    scratch = workspace / f"preflight-{provider}"
    scratch.mkdir()
    if not await real_probe.logged_in(provider, binary, env, str(scratch)):
        return f"{provider}: subscription login unconfirmed"
    version = (await real_probe.quick([binary, "--version"], env, str(scratch))).stdout.decode().strip()
    # The preflight builds a fixed sandbox-preflight folder, so each provider gets its own parent; the
    # pipeline opens both providers in one workspace.
    report = await ctx.preflight(provider, binary, Path(profile), scratch, env)
    if not report.get("ok"):
        return f"{provider}: sandbox preflight failed {json.dumps(report)}"
    ctx.envs[provider] = env
    ctx.versions[provider] = (version.splitlines() or [""])[0]
    return None


def claude_inner(prompt, schema, search):
    """Claude Q&A arguments: no tools (or WebSearch only), no persistence, JSON envelope."""
    argv = ["-p", "--safe-mode", "--strict-mcp-config", "--tools", "WebSearch" if search else "",
            "--permission-mode", "dontAsk", "--no-session-persistence"]
    if search:
        argv += ["--allowedTools", "WebSearch", "--output-format", "stream-json", "--verbose"]
    else:
        argv += ["--output-format", "json"]
    if schema is not None:
        argv += ["--json-schema", json.dumps(schema, ensure_ascii=False)]
    return argv + ["--", prompt]


def codex_inner(prompt, schema_path, out_file, search):
    """Codex Q&A arguments from 0A/0B: read-only, ephemeral, shell and plugins off, search only if asked."""
    argv = ["-a", "never"] + (["--search"] if search else []) + [
        "exec", "--ignore-user-config", "-c", 'cli_auth_credentials_store="file"',
        "-c", 'forced_login_method="chatgpt"', "--disable", "shell_tool", "--disable", "unified_exec",
        "--disable", "hooks", "--disable", "plugins", "--sandbox", "read-only", "--ephemeral",
        "--skip-git-repo-check", "--json"]
    if not search:
        argv += ["-c", 'web_search="disabled"']
    if schema_path is not None:
        argv += ["--output-schema", str(schema_path)]
    return argv + ["-o", str(out_file), prompt]


def layout(root):
    """The per-call sandbox layout: work directory, output directory and synthetic /etc files."""
    root.mkdir(parents=True)
    out = root / "out"
    out.mkdir()
    return dict(root=root, work=root / "work", etc=sandbox_probe.sandbox_etc(root), out=out)


def watch_paths(ctx, provider, lay):
    """Host paths the sandbox must not see, and paths it must see."""
    candidates = [ctx.repo / "AGENTS.md", ctx.repo / "CLAUDE.md", ctx.repo / ".git", ctx.repo / "evaluation",
                  ctx.home / ".claude", ctx.home / ".claude.json", ctx.home / ".codex", ctx.home / ".ssh",
                  ctx.private_root, Path(ctx.profiles[OTHER[provider]])]
    hidden = [str(p) for p in candidates if os.path.lexists(p)]
    present = [str(ctx.profiles[provider]), str(lay["work"]), "/usr/bin"]
    return hidden, present


def _envelope_failure(code):
    return {"code": code, "payload": None, "text": ""}


def json_from_text(text):
    """Parse a JSON object from answer text, tolerating a Markdown code fence around it."""
    body = text.strip()
    if body.startswith("```"):
        body = body.split("\n", 1)[1] if "\n" in body else ""
        body = body.rsplit("```", 1)[0]
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object")
    return json.loads(body[start:end + 1])


def _schema_payload(schema, payload, text, meta):
    """Take the structured payload, falling back to JSON in the answer text."""
    if payload is None and text.strip():
        try:
            payload = json_from_text(text)
            meta["payload_from_text"] = True
        except ValueError:
            return {"code": "INVALID_JSON", "payload": None, "text": text}
    if payload is None:
        return {"code": "EMPTY_OUTPUT", "payload": None, "text": text}
    if not schemas.valid(schema, payload):
        return {"code": "SCHEMA_MISMATCH", "payload": payload, "text": text}
    return {"code": "OK", "payload": payload, "text": text}


def _claude_result(event, schema, meta):
    if not isinstance(event, dict) or event.get("type") != "result":
        return _envelope_failure("INVALID_ENVELOPE")
    if event.get("is_error") is not False or event.get("subtype") != "success":
        return _envelope_failure(check.failure(json.dumps(event)).code)
    meta.update(session=event.get("session_id"), num_turns=event.get("num_turns"), usage=event.get("usage"),
                models=sorted((event.get("modelUsage") or {}).keys()),
                permission_denials=len(event.get("permission_denials") or []))
    text = event.get("result") or ""
    if schema is None:
        return {"code": "OK" if text.strip() else "EMPTY_OUTPUT", "payload": None, "text": text}
    return _schema_payload(schema, event.get("structured_output"), text, meta)


def parse_claude(stdout, schema, search, meta):
    """Judge a Claude envelope: one result object, or a stream with WebSearch events."""
    if not stdout.strip():
        return _envelope_failure("EMPTY_OUTPUT")
    if not search:
        try:
            return _claude_result(json.loads(stdout), schema, meta)
        except ValueError:
            return _envelope_failure("INVALID_ENVELOPE")
    events = []
    for line in stdout.splitlines():
        if line.strip():
            try:
                events.append(json.loads(line))
            except ValueError:
                return _envelope_failure("INVALID_ENVELOPE")
    evidence = {"violations": [], "urls": set(), "searches": 0, "queries": [], "error": None, "uncertain": False}
    complete = real_probe.claude_search(events, evidence)
    meta.update(urls=sorted(evidence["urls"]), queries=evidence["queries"], searches=evidence["searches"],
                search_uncertain=evidence["uncertain"])
    if evidence["violations"]:
        meta["violations"] = evidence["violations"]
        return _envelope_failure("TOOL_VIOLATION")
    if evidence["error"] and evidence["error"] != "SEARCH_ERROR":
        return _envelope_failure(evidence["error"])
    results = [e for e in events if isinstance(e, dict) and e.get("type") == "result"]
    if not complete or not results:
        return _envelope_failure("INCOMPLETE_STREAM")
    return _claude_result(results[-1], schema, meta)


def parse_codex(stdout, last_text, schema, search, meta):
    """Judge Codex JSONL events and the -o final message."""
    events = []
    for line in stdout.splitlines():
        if line.strip():
            try:
                event = json.loads(line)
            except ValueError:
                return _envelope_failure("INVALID_ENVELOPE")
            if not isinstance(event, dict):
                return _envelope_failure("INVALID_ENVELOPE")
            events.append(event)
    if not events:
        return _envelope_failure("EMPTY_OUTPUT")
    evidence = {"violations": [], "urls": set(), "searches": 0, "queries": [], "error": None, "uncertain": False}
    complete = real_probe.codex_search(events, evidence)
    meta.update(urls=sorted(evidence["urls"]), queries=evidence["queries"], searches=evidence["searches"],
                search_uncertain=evidence["uncertain"],
                session=next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), None),
                usage=next((e.get("usage") for e in reversed(events) if e.get("type") == "turn.completed"), None))
    if evidence["violations"] or (not search and (evidence["searches"] or evidence["queries"])):
        meta["violations"] = evidence["violations"] or ["web search in a no-tool stage"]
        return _envelope_failure("TOOL_VIOLATION")
    if evidence["error"] and evidence["error"] != "SEARCH_ERROR":
        return _envelope_failure(evidence["error"])
    if not complete:
        return _envelope_failure("INCOMPLETE_STREAM")
    if schema is None:
        return {"code": "OK" if last_text.strip() else "EMPTY_OUTPUT", "payload": None, "text": last_text}
    return _schema_payload(schema, None, last_text, meta)


async def call(ctx, provider, stage, prompt, schema, search, attempt, workspace):
    """Run one prompt in the sandbox and record everything under the private attempt directory."""
    attempt.mkdir(parents=True)
    (attempt / "stage").write_text(f"{stage}\n")
    (attempt / "prompt.txt").write_text(prompt, encoding="utf-8")
    base = {"provider": provider, "stage": stage, "attempt": attempt.name, "search": search}
    if len(prompt.encode("utf-8")) > MAX_PROMPT:
        result = {**base, "code": "PROMPT_TOO_LARGE", "payload": None, "text": ""}
        (attempt / "call.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        return result
    lay = layout(workspace / attempt.name)
    tag = secrets.token_hex(8)
    if provider == "claude":
        # With WebSearch the CLI schema option could add its own output tool to a stream that must hold
        # search calls only, so the evidence stage asks for JSON in the prompt and the server checks it.
        inner = claude_inner(prompt, None if search else schema, search)
    else:
        schema_path = None
        if schema is not None:
            schema_path = lay["out"] / "schema.json"
            schema_path.write_text(json.dumps(schema, ensure_ascii=False))
        inner = codex_inner(prompt, schema_path, lay["out"] / "last.txt", search)
    argv = sandbox_probe.bwrap_argv(provider, ctx.binaries[provider], ctx.profiles[provider], lay, tag, inner)
    hidden, present = watch_paths(ctx, provider, lay)
    watch = sandbox_probe.watch_namespace(tag, hidden, present)
    run = await real_probe.execute(argv, ctx.envs[provider], attempt, workspace, ctx.versions[provider],
                                   timeout_s=TIMEOUTS[stage], max_output_bytes=(16 if search else 4) * MiB,
                                   monitor=("namespace.json", watch))
    ns = json.loads((attempt / "namespace.json").read_text())
    meta = {"seconds": round(run.duration_s, 3), "runner": run.status.value, "exit_code": run.exit_code,
            "group_empty": run.group_empty, "namespace": sandbox_probe.namespace_verdict(ns),
            "hidden_checked": len(hidden), "version": ctx.versions[provider]}
    stdout = run.stdout.decode("utf-8", "replace")
    last = lay["out"] / "last.txt"
    last_text = last.read_text(encoding="utf-8", errors="replace") if last.is_file() else ""
    if provider == "codex":
        (attempt / "last.txt").write_text(last_text, encoding="utf-8")
    if run.status is RunStatus.TIMEOUT:
        parsed = _envelope_failure("TIMEOUT")
    elif run.status is RunStatus.OUTPUT_TOO_LARGE or run.output_truncated:
        parsed = _envelope_failure("OUTPUT_TOO_LARGE")
    elif run.status is not RunStatus.COMPLETED:
        parsed = _envelope_failure("PROVIDER_ERROR")
    elif run.exit_code:
        parsed = _envelope_failure(check.failure(run.stderr.decode("utf-8", "replace") + "\n" + stdout).code)
    elif provider == "claude":
        parsed = parse_claude(stdout, schema, search, meta)
    else:
        parsed = parse_codex(stdout, last_text, schema, search, meta)
    result = {**base, **meta, **parsed}
    if meta["namespace"] != "PASS":
        result.update(code="ISOLATION_FAIL", parsed_code=parsed["code"])
    elif not run.group_empty:
        result.update(code="PROCESS_LEFT", parsed_code=parsed["code"])
    record = {k: v for k, v in result.items() if k not in ("payload", "text")}
    (attempt / "call.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    (attempt / "payload.json").write_text(json.dumps(result["payload"], ensure_ascii=False, indent=2) + "\n")
    (attempt / "answer.txt").write_text(result["text"], encoding="utf-8")
    return result
