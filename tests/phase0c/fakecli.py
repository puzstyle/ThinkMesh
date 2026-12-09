"""Fake Claude and Codex executables for the Phase 0C rehearsal (run inside real bubblewrap).

Each fake answers the status commands the runner uses and, for a prompt, works out the stage from the
JSON Schema it was given (or the output mode), then prints the envelope the real CLI prints. A scenario
string baked into the script changes one behaviour (validation failure, a rate-limit error, a tool call).
If the repository's AGENTS.md is visible from where the fake runs, every answer carries LEAK.
"""
import os
import stat
from pathlib import Path

COMMON = r'''
import json, os, re, sys, time

SCENARIO = __SCENARIO__
REPO = __REPO__
LEAK = " LEAK" if os.path.exists(os.path.join(REPO, "AGENTS.md")) else ""


def stage_of(schema, search, prompt=""):
    # Judges are told the JSON shape in the prompt (Claude with web search gets no schema option).
    if '"verdict":"SIMILAR"' in prompt:
        return "judge_q1"
    if '{"scores":[' in prompt:
        return "judge_value"
    if schema is None:
        return "evidence" if search else "free"
    keys = set(schema.get("properties", {}))
    for stage, key in (("answer", "answer_markdown"), ("extract", "claims_a"), ("align", "relations"),
                       ("evidence", "verdicts"), ("revise", "changes"), ("synth", "final_markdown"),
                       ("validate", "overall")):
        if key in keys:
            return stage
    return "unknown"


def block(prompt, tag, ident=None):
    attr = f' id="{ident}"' if ident else ""
    m = re.search(rf"<{tag}{attr}>\n(.*?)\n</{tag}>", prompt, re.S)
    return m.group(1) if m else ""


def ids(text):
    return re.findall(r"(?m)^- \[([A-Za-z]+-?\d+)\]", text)


def claim(sentence):
    return {"claim_type": "FACT", "claim_text": sentence, "source_quote": sentence, "importance": "high",
            "assumptions": [], "temporal_scope": None}


def payload(stage, prompt):
    if stage == "free":
        return "모의 자유 답변이다." + LEAK
    if stage == "answer":
        return {"answer_markdown": "모의 답변이다. 첫 주장은 참이다." + LEAK,
                "claims": [claim("첫 주장은 참이다")]}
    if stage == "extract":
        out = {}
        for side, key in (("A", "claims_a"), ("B", "claims_b")):
            sentences = [s.strip().rstrip(".") for s in block(prompt, "answer", side).split(". ") if s.strip()]
            out[key] = [claim(s) for s in sentences]
        if LEAK:
            out["claims_a"].append(claim("LEAK"))
        return out
    if stage == "align":
        a, b = ids(block(prompt, "claims", "A")), ids(block(prompt, "claims", "B"))
        rel = [{"a_ids": [x], "b_ids": [y], "relation": "AGREE", "reason_codes": [], "note": "모의" + LEAK}
               for x, y in zip(a, b)]
        rel += [{"a_ids": [x], "b_ids": [], "relation": "ONLY_ONE", "reason_codes": [], "note": ""} for x in a[len(b):]]
        rel += [{"a_ids": [], "b_ids": [y], "relation": "ONLY_ONE", "reason_codes": [], "note": ""} for y in b[len(a):]]
        return {"relations": rel}
    if stage == "evidence":
        return {"verdicts": [{"claim_id": c, "verdict": "SUPPORTED", "note": "모의" + LEAK,
                              "sources": [{"url": "https://example.org/doc", "title": "t", "excerpt": "e"}]}
                             for c in ids(block(prompt, "claims"))]}
    if stage in ("synth", "revise"):
        out = {"final_markdown": "모의 최종 답변이다. 결론 문장이다." + LEAK,
               "conclusion_map": [{"text": "결론 문장이다", "kind": "conclusion", "supported_by": ids(prompt)[:1],
                                   "conditions": []}], "unresolved": []}
        if stage == "revise":
            out["changes"] = ["모의 수정"]
        return out
    if stage == "judge_q1":
        side = {"missing_required": [], "critical_errors": []}
        return {"answer_1": side, "answer_2": side, "verdict": "SIMILAR", "reason": "모의" + LEAK, "checked": []}
    if stage == "judge_value":
        # Scores follow the position (2, 1, 0), so judges reading in opposite orders disagree on the ends.
        n = prompt.count('<answer id="')
        return {"scores": [{"answer": str(i), "score": str(max(0, 3 - i)), "missing_required": [],
                            "critical_errors": [], "reason": "모의" + LEAK} for i in range(1, n + 1)], "checked": []}
    if stage == "validate":
        bad = SCENARIO == "validate_fail"
        return {"overall": "fail" if bad else "pass", "new_fact_claims": [],
                "checks": [{"item": n, "status": "fail" if bad and n == 1 else "pass", "severity": "high",
                            "reason": "모의" + LEAK, "quote": ""} for n in range(1, 12)]}
    return {}


def rate_limited(stage):
    return SCENARIO == f"rate_limit_{stage}"
'''

CLAUDE = r'''#!/usr/bin/python3
__COMMON__

args = sys.argv[1:]
if args == ["--version"]:
    print("2.9.9 (Fake Claude)"); sys.exit(0)
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai",
                      "configDirectory": os.environ.get("CLAUDE_CONFIG_DIR")})); sys.exit(0)
prompt = args[args.index("--") + 1]
schema = json.loads(args[args.index("--json-schema") + 1]) if "--json-schema" in args else None
search = args[args.index("--tools") + 1] == "WebSearch"
stage = stage_of(schema, search, prompt)
time.sleep(0.3)
if rate_limited(stage):
    print(json.dumps({"type": "result", "subtype": "error", "is_error": True,
                      "result": "rate_limit_error: slow down"})); sys.exit(0)
body = payload(stage, prompt)
if not search:
    result = {"type": "result", "subtype": "success", "is_error": False, "session_id": "s", "num_turns": 1,
              "usage": {"output_tokens": 1}, "modelUsage": {"fake-model": {}}, "permission_denials": []}
    if schema is None:
        result["result"] = body
    else:
        result["result"] = ""
        result["structured_output"] = body
    print(json.dumps(result, ensure_ascii=False)); sys.exit(0)
tool = "Bash" if SCENARIO == "tool_call" else "WebSearch"
events = [
    {"type": "system", "subtype": "init", "tools": ["WebSearch"], "permissionMode": "dontAsk"},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": tool,
                                                   "input": {"query": "모의 검색"}}]}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                              "content": [{"url": "https://example.org/doc", "title": "t"}]}]}},
    {"type": "result", "subtype": "success", "is_error": False, "session_id": "s", "num_turns": 2,
     "usage": {}, "result": "```json\n" + json.dumps(body, ensure_ascii=False) + "\n```"}]
for e in events:
    print(json.dumps(e, ensure_ascii=False))
'''

CODEX = r'''#!/usr/bin/python3
__COMMON__

args = sys.argv[1:]
if args == ["--version"]:
    print("codex-cli 9.9.9"); sys.exit(0)
if "login" in args and "status" in args:
    print("Logged in using ChatGPT"); sys.exit(0)
search = "--search" in args
schema = json.loads(open(args[args.index("--output-schema") + 1]).read()) if "--output-schema" in args else None
out = args[args.index("-o") + 1]
prompt = args[-1]
stage = stage_of(schema, search, prompt)
time.sleep(0.3)
print(json.dumps({"type": "thread.started", "thread_id": "th"}))
if rate_limited(stage):
    print(json.dumps({"type": "turn.failed", "error": {"message": "rate limit reached"}})); sys.exit(1)
if search or SCENARIO == "tool_call":
    print(json.dumps({"type": "item.completed", "item": {"type": "web_search", "query": "모의 검색",
                      "action": {"type": "search", "query": "모의 검색",
                                 "results": [{"url": "https://example.org/doc"}]}}}))
body = payload(stage, prompt)
text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
open(out, "w").write(text)
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": text}}, ensure_ascii=False))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1}}))
'''


def install(root, repo, scenario="ok"):
    """Write fake claude (a single file) and fake codex (bin/ inside a runtime directory)."""
    common = COMMON.replace("__SCENARIO__", repr(scenario)).replace("__REPO__", repr(str(repo)))
    claude = Path(root) / "fake-claude"
    codex = Path(root) / "fake-codex-runtime" / "bin" / "codex"
    codex.parent.mkdir(parents=True)
    claude.write_text(CLAUDE.replace("__COMMON__", common))
    codex.write_text(CODEX.replace("__COMMON__", common))
    for path in (claude, codex):
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return {"claude": str(claude), "codex": str(codex)}


def bwrap_available():
    return os.access("/usr/bin/bwrap", os.X_OK)
