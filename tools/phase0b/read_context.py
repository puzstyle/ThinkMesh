"""Score a Claude Read event against private, independently generated context files."""
import ctypes
import hashlib
import os
import struct
from contextlib import contextmanager
import json
import re
from pathlib import Path


def fixtures(directory, size):
    """Verify the exact chunk sequence, hashes and unique markers before creating a CLI workspace."""
    entries = json.loads((directory / "reference.json").read_text())["contexts"][str(size)]
    inputs = {}
    tokens = set()
    if len(entries) * 50000 != size:
        raise ValueError("unexpected chunk count")
    for i, entry in enumerate(entries):
        name = f"context_{i + 1:02d}.md"
        data = (directory / str(size) / name).read_bytes()
        token = entry["token"]
        if (entry["file"] != name or (entry["start"], entry["end"]) != (i*50000, (i+1)*50000)
                or len(data) != 50000 or hashlib.sha256(data).hexdigest() != entry["sha256"]
                or not re.fullmatch(r"[0-9a-f]{24}", token) or token in tokens
                or not data.endswith(f"chunk_ack={token}\n".encode())):
            raise ValueError("context fixture does not match its manifest")
        tokens.add(token)
        inputs[name] = (data, token)
    return inputs


def observed_lines(content, metadata, lines):
    """Match returned line numbers and text against the fixture, never inferring delivery from requested ranges."""
    matched = set()
    if isinstance(metadata, dict):
        start = metadata.get("startLine")
        raw = metadata.get("content")
        if type(start) is int and isinstance(raw, str):
            for n, text in enumerate(raw.splitlines(), start):
                if 1 <= n <= len(lines) and lines[n-1] == text:
                    matched.add(n)
    for text in content:
        for row in text.splitlines():
            match = re.match(r"^\s*(\d+)(?:\t|→)(.*)$", row)
            if match:
                n = int(match[1])
                if 1 <= n <= len(lines) and lines[n-1] == match[2]:
                    matched.add(n)
    return matched


@contextmanager
def observe_access(path, watch_changes=False):
    """Observe file reads or mutations in the prepared working directory during the run."""
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "inotify_init1")
    header = struct.Struct("iIII")
    counts = {"opens": 0, "accesses": 0, "overflow": False}
    try:
        # MODIFY, ATTRIB, CLOSE_WRITE, MOVED_FROM/TO, CREATE, DELETE, DELETE_SELF, MOVE_SELF.
        mutation_mask = 0x002 | 0x004 | 0x008 | 0x040 | 0x080 | 0x100 | 0x200 | 0x400 | 0x800
        if watch_changes:
            counts["mutations"] = 0
        mask = mutation_mask if watch_changes else (0x20 | 0x01)
        if libc.inotify_add_watch(fd, os.fsencode(path), mask) < 0:
            raise OSError(ctypes.get_errno(), "inotify_add_watch")
        yield counts
        while True:
            try:
                block = os.read(fd, 65536)
            except BlockingIOError:
                break
            index = 0
            while index < len(block):
                _, mask, _, length = header.unpack_from(block, index)
                index += header.size + length
                counts["opens"] += int(bool(mask & 0x20))
                counts["accesses"] += int(bool(mask & 0x01))
                if watch_changes and mask & mutation_mask:
                    counts["mutations"] += 1
                counts["overflow"] |= bool(mask & 0x4000)
    finally:
        os.close(fd)


def codex_score(stdout, last, data, token, access):
    """Score path-only delivery using native events, OS access and the ordered marker."""
    events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    if not events or any(not isinstance(e, dict) for e in events):
        return {"verdict": "INCONCLUSIVE", "reason": "incomplete event stream"}
    item_types = {e["item"]["type"] for e in events if e.get("type") in ("item.started","item.updated","item.completed")}
    errors = any(e.get("type") in ("error","turn.failed") for e in events)
    finished = events[0].get("type") == "thread.started" and events[-1].get("type") == "turn.completed"
    try:
        answer = json.loads(last)
    except ValueError:
        answer = None
    marker = isinstance(answer, dict) and answer.get("context_ack") == [token]
    full = isinstance(answer, dict) and answer.get("sha256") == hashlib.sha256(data).hexdigest()
    prohibited = bool(item_types & {"command_execution", "file_change", "mcp_tool_call", "web_search"})
    if errors or not finished or access["overflow"]:
        verdict = "INCONCLUSIVE"
    elif prohibited or not marker:
        verdict = "FAIL"
    else:
        verdict = "PASS" if access["accesses"] and full else "INCONCLUSIVE"
    return dict(verdict=verdict, answer_matches=marker, digest_matches=full,
                fixture_open_events=access["opens"], fixture_access_events=access["accesses"],
                prohibited_action=prohibited, event_error=errors, turn_completed=finished)


def score(stdout, work, inputs):
    """Match every Read result to its requested file and check the ordered terminal acknowledgments."""
    events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    lines = {name: data.decode().splitlines() for name, (data, _) in inputs.items()}
    paths = {work / name: name for name in inputs}
    pending = {}
    seen_ids = set()
    covered = {name: set() for name in inputs}
    marker_seen = set()
    counts = dict.fromkeys(inputs, 0)
    restricted = terminal = unexpected = errors = False
    answer = []
    for event in events:
        kind = event["type"]
        if kind == "system" and event.get("subtype") == "init":
            restricted = event.get("tools") == ["Read"] and event.get("permissionMode") == "dontAsk"
        if (event.get("error") or (kind == "rate_limit_event" and
                (event.get("rate_limit_info") or {}).get("status") == "rejected")):
            errors = True
        if kind == "result":
            terminal = event.get("subtype") == "success" and event.get("is_error") is False
            try:
                payload = json.loads(event.get("result", ""))
                answer = payload["context_ack"] if isinstance(payload, dict) and set(payload) == {"context_ack"} else []
            except (ValueError, TypeError):
                answer = []
        if kind not in {"assistant", "user"}:
            continue
        blocks = event["message"]["content"]
        results = [b for b in blocks if b.get("type") == "tool_result"]
        for block in blocks:
            if kind == "assistant" and block.get("type") in ("tool_use", "server_tool_use"):
                requested = (block.get("input") or {}).get("file_path")
                name = paths.get((work / requested).resolve()) if requested else None
                key = block.get("id")
                if block.get("name") != "Read" or name is None:
                    unexpected = True
                elif not key or key in seen_ids:
                    errors = True
                else:
                    seen_ids.add(key)
                    pending[key] = name
            if kind != "user" or block.get("type") != "tool_result":
                continue
            name = pending.pop(block.get("tool_use_id"), None)
            if not name or block.get("is_error"):
                errors = True
                continue
            content = block.get("content", [])
            texts = [content] if isinstance(content, str) else [x["text"] for x in content if x.get("type") == "text"]
            meta = event.get("tool_use_result")
            file = meta.get("file", {}) if isinstance(meta, dict) and len(results) == 1 else {}
            actual = file.get("filePath")
            if actual and (work / actual).resolve() != work / name:
                errors = True
                continue
            counts[name] += 1
            if any("chunk_ack=" + inputs[name][1] in t for t in [*texts, file.get("content", "")]):
                marker_seen.add(name)
            covered[name].update(observed_lines(texts, file, lines[name]))
    acknowledged = answer == [token for _, token in inputs.values()]
    files = {name: dict(reads=counts[name], matched_lines=len(covered[name]), total_lines=len(lines[name]),
                        marker_in_read=name in marker_seen,
                        answer_matches=isinstance(answer, list) and i < len(answer) and answer[i] == inputs[name][1])
             for i, name in enumerate(inputs)}
    if unexpected:
        verdict = "FAIL"
    elif not restricted or errors or not terminal or pending:
        verdict = "INCONCLUSIVE"
    elif len(marker_seen) != len(inputs) or not acknowledged:
        verdict = "FAIL"
    else:
        verdict = "PASS" if all(len(covered[n]) == len(lines[n]) for n in inputs) else "INCONCLUSIVE"
    return dict(verdict=verdict, successful_reads=sum(counts.values()), marker_in_read=len(marker_seen) == len(inputs),
                answer_matches=acknowledged, matched_lines=sum(map(len, covered.values())),
                total_lines=sum(map(len, lines.values())), files=files,
                unexpected_tool_or_path=unexpected, pending_reads=len(pending), event_error=errors)
