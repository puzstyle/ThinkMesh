"""Inspect the official CLIs' logged-out status in disposable, empty profiles."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from session_workspace import sessions_dir


def probe(provider):
    """Check login status in a disposable session with an empty provider profile."""
    binary = shutil.which(provider)
    if binary is None:
        return "BLOCKED (executable missing)"
    with TemporaryDirectory(prefix="anonymous-", dir=sessions_dir()) as temporary:
        profile = Path(temporary) / "profile"
        profile.mkdir()
        env = {"PATH": os.defpath + os.pathsep + str(Path(binary).parent),
               "HOME": temporary, "TMPDIR": temporary, "LANG": "C.UTF-8"}
        if provider == "codex":
            env["CODEX_HOME"] = str(profile)
            args = ["-c", 'cli_auth_credentials_store="file"', "login", "status"]
        else:
            env["CLAUDE_CONFIG_DIR"] = str(profile)
            env["DISABLE_AUTOUPDATER"] = "1"
            args = ["auth", "status", "--json"]
        try:
            result = subprocess.run([binary, *args], env=env, cwd=temporary, timeout=10,
                                    stdin=subprocess.DEVNULL, capture_output=True)
            if provider == "codex":
                logged_out = b"not logged in" in (result.stderr + result.stdout).lower()
            else:
                status = json.loads(result.stdout)
                logged_out = status.get("loggedIn") is False and status.get("authMethod") == "none"
        except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
            return "INCONCLUSIVE (status unavailable)"
        label = "PASS" if result.returncode == 1 and logged_out else "INCONCLUSIVE"
        return f"{label} (exit={result.returncode}, explicit_logged_out={logged_out})"


if __name__ == "__main__":
    results = {name: probe(name) for name in ("codex", "claude")}
    for name, status in results.items():
        print(name, status)
    raise SystemExit(0 if all(s.startswith("PASS") for s in results.values()) else 1)
