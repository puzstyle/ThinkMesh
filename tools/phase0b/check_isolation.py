#!/usr/bin/env python3
"""Exercise an allowlisted bubblewrap filesystem with synthetic profiles and offline CLI startup."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile


def observe():
    """Return counts after checking both visible controls and every synthetic excluded path."""
    expected = json.loads(os.environ["FIXTURE_CHECKS"])
    for path, content in expected["allowed"].items():
        if Path(path).read_text() != content:
            raise ValueError("allowed fixture missing or changed")
    for path in expected["hidden"]:
        try:
            with Path(path).open("rb"):
                raise ValueError("excluded fixture was readable")
        except (FileNotFoundError, PermissionError):
            continue
    print(json.dumps(dict(allowed=len(expected["allowed"]), hidden=len(expected["hidden"]))))
    return 0


def measure():
    """Build private controls and run visibility and CLI version checks without a real profile or network."""
    os.umask(0o077)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from session_workspace import private_records_root, sessions_dir

    private = private_records_root() / "phase0b-private"
    private.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="bwrap-fixtures-", dir=sessions_dir()))
    evidence = private / root.name
    evidence.mkdir()
    locations = ["providers/claude", "providers/codex", "runs/a", "runs/b", "db", "tokens"]
    contents = {}
    for location in locations:
        folder = root / location
        folder.mkdir(parents=True)
        value = secrets.token_hex(16)
        (folder / "fixture.txt").write_text(value)
        contents[location] = value
    path = f"{Path.home()}/.nvm/versions/node/v26.12.0/bin:{Path.home()}/.local/bin:" + os.environ["PATH"]
    for cli in ("claude", "codex"):
        profile = "providers/" + cli
        visible = [profile, "runs/a"]
        allowed = {str(root / side / "fixture.txt"): contents[side] for side in visible}
        hidden = [str(root / side / "fixture.txt") for side in locations if side not in visible]
        if not all(Path(p).is_file() for p in hidden):
            raise ValueError("host negative controls missing")
        cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
               "--setenv", "HOME", "/home/test", "--setenv", "PATH", "/runtime/bin:/usr/bin:/bin",
               "--setenv", "DISABLE_AUTOUPDATER", "1",
               "--setenv", "CLAUDE_CONFIG_DIR" if cli == "claude" else "CODEX_HOME", str(root / profile),
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--dir", "/home/test", "--ro-bind", str(Path(__file__).resolve()), "/observe.py"]
        for side in visible:
            cmd += ["--ro-bind", str(root / side), str(root / side)]
        binary = Path(shutil.which(cli, path=path)).resolve()
        if cli == "claude":
            cmd += ["--ro-bind", str(binary), "/runtime/bin/claude"]
        else:
            runtime = Path(shutil.which("node", path=path)).resolve().parents[1]
            cmd += ["--ro-bind", str(runtime), "/runtime"]
        cmd += ["--chdir", str(root / "runs/a")]
        checks = json.dumps(dict(allowed=allowed, hidden=hidden))
        runs = (("visibility", ["--setenv", "FIXTURE_CHECKS", checks, "--", "/usr/bin/python3", "/observe.py", "--inside"]),
                ("startup", ["--", "/runtime/bin/" + cli, "--version"]))
        for label, args in runs:
            proc = subprocess.run(cmd + args, cwd=root, capture_output=True, timeout=30)
            for kind, data in (("stdout", proc.stdout), ("stderr", proc.stderr)):
                (evidence / f"{cli}-{label}.{kind}").write_bytes(data)
            if proc.returncode:
                raise RuntimeError(f"{cli} {label} exited {proc.returncode}. Private evidence: {root.name}")
            print(cli, label, proc.stdout.decode().strip())
    print("workspace", root)
    print("private evidence", evidence)
    return 0


if __name__ == "__main__":
    sys.exit(observe() if sys.argv[1:] == ["--inside"] else measure())
