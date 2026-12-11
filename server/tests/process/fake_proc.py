#!/usr/bin/env python3
"""Fake provider CLI for ProcessRunner tests.

Every process it starts carries the --tag value in its command line, so a test
can look for leftovers in /proc. No model, no network, no files written.
"""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time


def spawn(tag, *extra, stdout=subprocess.DEVNULL, new_session=False):
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--tag", tag, *extra],
        stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.DEVNULL,
        start_new_session=new_session)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tag", required=True)
    p.add_argument("--print-tag", action="store_true")
    p.add_argument("--ignore-term", action="store_true")
    p.add_argument("--children", type=int, default=0, help="background children in this group")
    p.add_argument("--children-ignore-term", action="store_true")
    p.add_argument("--hold-stdout", action="store_true", help="a child keeps our stdout open")
    p.add_argument("--escape", action="store_true", help="a child leaves the group via setsid")
    p.add_argument("--echo-stdin", action="store_true")
    p.add_argument("--print-env", action="append", default=[])
    p.add_argument("--lines", type=int, default=0)
    p.add_argument("--stdout-bytes", type=int, default=0)
    p.add_argument("--stderr-bytes", type=int, default=0)
    p.add_argument("--flood", action="store_true")
    p.add_argument("--ticks", type=int, default=0, help="print a line every --tick-s seconds, this many times")
    p.add_argument("--tick-s", type=float, default=0.2)
    p.add_argument("--sleep", type=float, default=0.0)
    p.add_argument("--exit", type=int, default=0)
    a = p.parse_args()

    if a.ignore_term:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    out = sys.stdout.buffer
    child = ["--sleep", "60"] + (["--ignore-term"] if a.children_ignore_term else [])
    kids = [spawn(a.tag, *child) for _ in range(a.children)]
    if a.hold_stdout:
        kids.append(spawn(a.tag, "--sleep", "60", stdout=None))  # inherits our stdout
    if a.escape:
        kids.append(spawn(a.tag, "--sleep", "60", new_session=True))
    if kids:
        out.write(("CHILDREN " + " ".join(str(k.pid) for k in kids) + "\n").encode())
        out.flush()
    if a.print_tag:
        out.write(b"TAG " + a.tag.encode() + b"\n")
    for name in a.print_env:
        out.write(f"ENV {name}={os.environ.get(name, '<unset>')}\n".encode())
    if a.echo_stdin:
        data = sys.stdin.buffer.read()
        out.write(f"STDIN {len(data)} {hashlib.sha256(data).hexdigest()}\n".encode())
    for i in range(a.lines):
        out.write(json.dumps({"type": "event", "n": i}).encode() + b"\n")
    if a.stdout_bytes:
        out.write(b"o" * a.stdout_bytes)
    if a.stderr_bytes:
        sys.stderr.buffer.write(b"e" * a.stderr_bytes)
        sys.stderr.flush()
    out.flush()
    if a.flood:
        block = b"x" * 65536
        while True:
            out.write(block)
            out.flush()
    for i in range(a.ticks):
        time.sleep(a.tick_s)
        out.write(json.dumps({"type": "tick", "n": i}).encode() + b"\n")
        out.flush()
    if a.sleep:
        time.sleep(a.sleep)
    sys.exit(a.exit)


if __name__ == "__main__":
    main()
