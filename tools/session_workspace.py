"""Locations for Git-ignored test workspaces and private CLI records."""
from pathlib import Path


def private_records_root():
    """Return the shared private record location without creating directories during checks."""
    return Path.home() / "tmps" / "ThinkMesh"


def sessions_dir():
    """Return the repository sessions directory, creating it on a fresh checkout."""
    directory = Path(__file__).resolve().parents[1] / "sessions"
    directory.mkdir(mode=0o700, exist_ok=True)
    return directory
