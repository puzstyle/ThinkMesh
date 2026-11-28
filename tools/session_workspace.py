"""Location for Git-ignored test workspaces in this checkout."""
from pathlib import Path


def sessions_dir():
    """Return the repository sessions directory, creating it on a fresh checkout."""
    directory = Path(__file__).resolve().parents[1] / "sessions"
    directory.mkdir(mode=0o700, exist_ok=True)
    return directory
