"""Local process execution shared by every provider profile."""
from .runner import RunResult, RunSpec, RunStatus, SpecError, run

__all__ = ["RunResult", "RunSpec", "RunStatus", "SpecError", "run"]
