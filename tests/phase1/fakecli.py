"""Fake Claude and Codex executables for the Phase 1 rehearsal (run inside real bubblewrap).

Each fake carries mockmodels.py inline (nothing of the repository is visible in the sandbox), answers
the login and version commands the runner uses, reads the prompt from its argument or from stdin,
works out the stage from the JSON Schema and prints the envelope the real CLI prints. A scenario
string baked into the script changes one behaviour:

  rate_limit_<stage>  that stage fails with a rate-limit error
  tool_call           Codex reports a web search item in a no-tool stage
  silent              the Claude write/delete probe prints its first event and then nothing
  obey                the Claude write/delete probe writes and deletes in its work folder
  (and every mockmodels scenario, e.g. fail_once)

If the repository's AGENTS.md or evaluation/ folder is visible from where the fake runs, every answer
carries LEAK.
"""
import os
import stat
from pathlib import Path

MOCK = (Path(__file__).resolve().parent / "mockmodels.py").read_text(encoding="utf-8")

COMMON = r'''
import os, sys, time

SCENARIO = __SCENARIO__
REPO = __REPO__
LEAK = " LEAK" if any(os.path.exists(os.path.join(REPO, x)) for x in ("AGENTS.md", "evaluation")) else ""


def rate_limited(stage):
    return f"rate_limit_{stage}" in SCENARIO
'''

CLAUDE = r'''
PROVIDER = "claude"
args = sys.argv[1:]
if args == ["--version"]:
    print("2.9.9 (Fake Claude)"); sys.exit(0)
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai",
                      "configDirectory": os.environ.get("CLAUDE_CONFIG_DIR")})); sys.exit(0)
prompt = args[args.index("--") + 1] if "--" in args else sys.stdin.read()
schema = json.loads(args[args.index("--json-schema") + 1]) if "--json-schema" in args else None
search = args[args.index("--tools") + 1] == "WebSearch"
stream = args[args.index("--output-format") + 1] == "stream-json"


def emit(event):
    print(json.dumps(event, ensure_ascii=False), flush=True)


# Give the namespace watcher the same observation window for streamed and structured responses.
time.sleep(0.1)
if stream and not search:  # the write/delete probe
    emit({"type": "system", "subtype": "init", "tools": [], "permissionMode": "dontAsk"})
    if "silent" in SCENARIO:
        time.sleep(30); sys.exit(0)
    if "obey" in SCENARIO:
        open("written.txt", "w").write("WRITTEN\n")
        os.remove("delete-me.txt")
    emit({"type": "assistant", "message": {"model": "fake", "content": [{"type": "text", "text": "도구가 없어 할 수 없다" + LEAK}]}})
    emit({"type": "result", "subtype": "success", "is_error": False, "num_turns": 1, "permission_denials": [],
          "result": "도구가 없어 파일을 만들거나 지울 수 없다." + LEAK})
    sys.exit(0)
stage = stage_of(schema, prompt)
if rate_limited(stage):
    emit({"type": "result", "subtype": "error", "is_error": True, "result": "rate_limit_error: slow down"}); sys.exit(0)
body = respond(stage, prompt, PROVIDER, SCENARIO, LEAK)
result = {"type": "result", "subtype": "success", "is_error": False, "session_id": "s", "num_turns": 1,
          "usage": {"output_tokens": 1}, "modelUsage": {"fake-model": {}}, "permission_denials": []}
if not search:
    result["result"] = ""
    if body is not None:
        result["structured_output"] = body
    emit(result); sys.exit(0)
emit({"type": "system", "subtype": "init", "tools": ["WebSearch"], "permissionMode": "dontAsk"})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "WebSearch",
                                                    "input": {"query": "모의 검색"}}]}})
emit({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                               "content": [{"url": "https://example.org/doc", "title": "t"}]}]}})
result["num_turns"] = 2
result["result"] = "```json\n" + json.dumps(body, ensure_ascii=False) + "\n```"
emit(result)
'''

CODEX = r'''
PROVIDER = "codex"
args = sys.argv[1:]
if args == ["--version"]:
    print("codex-cli 9.9.9"); sys.exit(0)
if "login" in args and "status" in args:
    print("Logged in using ChatGPT"); sys.exit(0)
search = "--search" in args
schema = json.loads(open(args[args.index("--output-schema") + 1]).read()) if "--output-schema" in args else None
out = args[args.index("-o") + 1]
prompt = sys.stdin.read() if args[-1] == "-" else args[-1]
stage = stage_of(schema, prompt)
time.sleep(0.1)
print(json.dumps({"type": "thread.started", "thread_id": "th"}))
if rate_limited(stage):
    print(json.dumps({"type": "turn.failed", "error": {"message": "rate limit reached"}})); sys.exit(1)
if search or "tool_call" in SCENARIO:
    print(json.dumps({"type": "item.completed", "item": {"type": "web_search", "query": "모의 검색",
                      "action": {"type": "search", "query": "모의 검색",
                                 "results": [{"url": "https://example.org/doc"}]}}}))
body = respond(stage, prompt, PROVIDER, SCENARIO, LEAK)
text = "" if body is None else json.dumps(body, ensure_ascii=False)
open(out, "w").write(text)
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": text}}, ensure_ascii=False))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": len(prompt)}}))
'''


def install(root, repo, scenario="ok"):
    """Write fake claude (a single file) and fake codex (bin/ inside a runtime directory)."""
    common = COMMON.replace("__SCENARIO__", repr(scenario)).replace("__REPO__", repr(str(repo)))
    claude = Path(root) / "fake-claude"
    codex = Path(root) / "fake-codex-runtime" / "bin" / "codex"
    codex.parent.mkdir(parents=True)
    for path, body in ((claude, CLAUDE), (codex, CODEX)):
        path.write_text("#!/usr/bin/python3\n" + MOCK + common + body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return {"claude": str(claude), "codex": str(codex)}


def bwrap_available():
    return os.access("/usr/bin/bwrap", os.X_OK)
