"""Helpers shared by the ProcessRunner tests and the 0B stress script."""
import os
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from session_workspace import sessions_dir

FAKE = str(Path(__file__).with_name("fake_proc.py").resolve())
BASE_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}


def new_tag(prefix="tm0b"):
    return f"{prefix}-{uuid.uuid4().hex}"


def fake_argv(tag, *args):
    return [sys.executable, FAKE, "--tag", tag, *args]


def tagged(tag):
    """Live processes whose command line contains tag (zombies have none)."""
    found = []
    needle = tag.encode()
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/cmdline", "rb") as f:
                if needle in f.read():
                    found.append(int(entry))
        except OSError:
            continue
    return found


def children_from(stdout):
    for line in stdout.splitlines():
        if line.startswith(b"CHILDREN "):
            return [int(x) for x in line.split()[1:]]
    return []


def workdir():
    """Allocate a workspace for a runner test or stress iteration group."""
    return tempfile.mkdtemp(prefix="phase0b-runner-", dir=sessions_dir())
