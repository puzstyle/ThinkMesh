"""A synthetic local executable with the two CLI output shapes used in this study."""
import argparse
import json
from pathlib import Path
import sys
from uuid import uuid4

parser = argparse.ArgumentParser()
parser.add_argument("provider", choices=["codex", "claude"])
parser.add_argument("scenario", choices=["valid", "empty", "malformed", "schema",
                                         "auth", "expired", "quota", "rate", "error",
                                         "incomplete", "stale"])
parser.add_argument("--marker", default="NONE")
args = parser.parse_args()
if args.scenario == "empty":
    sys.exit(0)
if args.scenario == "malformed":
    print("{")
    sys.exit(0)
if args.scenario in {"auth", "expired", "quota", "rate"}:
    print({"auth": "not logged in", "expired": "token expired",
           "quota": "usage limit reached", "rate": "rate limit"}[args.scenario], file=sys.stderr)
    sys.exit(1)

session = "reused" if args.scenario == "stale" else str(uuid4())
answer = "2 + 2 = 4"
payload = {
    "answer_markdown": answer,
    "claim": {"claim_type": "CALCULATION", "claim_text": answer, "source_quote": answer},
    "marker": args.marker,
}
if args.scenario == "schema":
    del payload["claim"]["source_quote"]
if args.provider == "claude":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": args.scenario == "error",
                      "session_id": session, "structured_output": payload}))
else:
    Path("last.json").write_text(json.dumps(payload), encoding="utf-8")
    print(json.dumps({"type": "thread.started", "thread_id": session}))
    if args.scenario != "incomplete":
        print(json.dumps({"type": "turn.failed" if args.scenario == "error" else "turn.completed"}))
