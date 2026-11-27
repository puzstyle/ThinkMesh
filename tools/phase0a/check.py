"""Offline Phase 0A scoring. The input is a private directory of 20 numbered attempts."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from jsonschema import Draft7Validator

SCHEMA = Path(__file__).with_name("claim.schema.json")
VALIDATOR = Draft7Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
LIMIT = 4 * 1024 * 1024


@dataclass(frozen=True)
class Attempt:
    code: str
    session: str = ""
    marker: str = ""


def read(directory, name):
    with (directory / name).open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise OverflowError
    return data.decode("utf-8")


def failure(message):
    message = message.lower()
    for code, phrases in (
        ("AUTH_EXPIRED", ("token expired", "token has expired", "authentication expired")),
        ("AUTH_REQUIRED", ("not logged in", "login required", "unauthorized", "authentication_error")),
        ("QUOTA_EXCEEDED", ("usage limit", "quota exceeded", "insufficient_quota", "usage_limit_reached")),
        ("RATE_LIMITED", ("rate limit", "rate_limit_error")),
    ):
        if any(phrase in message for phrase in phrases):
            return Attempt(code)
    return Attempt("PROVIDER_ERROR")


def inspect_attempt(provider, directory):
    if not directory.is_dir():
        return Attempt("NOT_RUN")
    try:
        rc = int(read(directory, "exit-code"))
        if rc == 124:
            return Attempt("TIMEOUT")
        stdout = read(directory, "stdout")
        if rc:
            return failure(read(directory, "stderr") + "\n" + stdout)
        if not stdout.strip():
            return Attempt("EMPTY_OUTPUT")
        if provider == "claude":
            result = json.loads(stdout)
            if not isinstance(result, dict) or result.get("type") != "result":
                return Attempt("INVALID_ENVELOPE")
            if result.get("is_error") is True or result.get("subtype") != "success":
                return failure(json.dumps(result))
            if result.get("is_error") is not False:
                return Attempt("INVALID_ENVELOPE")
            payload = result.get("structured_output")
            session = result.get("session_id")
        else:
            events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
            if any(not isinstance(event, dict) for event in events):
                return Attempt("INVALID_ENVELOPE")
            for event in events:
                if event.get("type") in {"error", "turn.failed"}:
                    return failure(json.dumps(event))
            if events[-1].get("type") != "turn.completed":
                return Attempt("INCOMPLETE_STREAM")
            sessions = [e.get("thread_id") for e in events if e.get("type") == "thread.started"]
            session = sessions[0] if len(sessions) == 1 else None
            payload = json.loads(read(directory, "last.json"))
        if not VALIDATOR.is_valid(payload):
            return Attempt("SCHEMA_MISMATCH")
        return Attempt("VALID", session if isinstance(session, str) else "", payload["marker"])
    except OverflowError:
        return Attempt("OUTPUT_TOO_LARGE")
    except (UnicodeError, json.JSONDecodeError):
        return Attempt("INVALID_JSON")
    except (OSError, ValueError):
        return Attempt("INCOMPLETE_CAPTURE")


def score_schema(attempts):
    if all(a.code == "NOT_RUN" for a in attempts):
        return "NOT_RUN"
    if len(attempts) != 20 or any(a.code in {"NOT_RUN", "INCOMPLETE_CAPTURE"} for a in attempts):
        return "INCONCLUSIVE"
    valid = sum(a.code == "VALID" for a in attempts)
    if valid == 18:
        return "INCONCLUSIVE"
    return "PASS" if valid >= 19 else "FAIL"


def score_sessions(attempts, seed):
    # Trial 01 receives a random marker. None of the subsequent prompts includes it.
    valid = [a for a in attempts if a.code == "VALID"]
    sessions = [a.session for a in valid if a.session]
    if len(set(sessions)) != len(sessions):
        return "FAIL"
    if seed and any(a.code == "VALID" and a.marker == seed for a in attempts[1:]):
        return "FAIL"
    first, second = attempts[:2]
    if first.code == second.code == "NOT_RUN":
        return "NOT_RUN"
    if not seed or first.code != "VALID" or first.marker != seed or second.code != "VALID":
        return "INCONCLUSIVE"
    if len(sessions) != len(valid) or any(a.marker != "NONE" for a in valid[1:]):
        return "INCONCLUSIVE"
    return "PASS"


def report(provider, directory, mode):
    attempts = [inspect_attempt(provider, directory / f"{n:02d}") for n in range(1, 21)]
    try:
        seed = read(directory / "01", "seed").strip()
    except (OSError, UnicodeError, OverflowError):
        seed = ""
    return {
        "provider": provider, "mode": mode,
        "attempts": [a.code for a in attempts],
        "valid": sum(a.code == "VALID" for a in attempts),
        "schema": score_schema(attempts),
        "fresh_session_probe": score_sessions(attempts, seed),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=["codex", "claude"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mode", choices=["mock", "real"], required=True)
    parser.add_argument("--attempt", type=int, choices=range(1, 21))
    args = parser.parse_args()
    if args.attempt is not None:
        outcome = inspect_attempt(args.provider, args.directory / f"{args.attempt:02d}")
        print(json.dumps({"provider": args.provider, "mode": args.mode,
                          "attempt": args.attempt, "code": outcome.code}))
        raise SystemExit(0 if outcome.code == "VALID" else 1)
    result = report(args.provider, args.directory, args.mode)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["schema"] == result["fresh_session_probe"] == "PASS" else 1)
