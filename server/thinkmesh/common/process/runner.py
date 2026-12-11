"""Phase 0B minimal ProcessRunner for provider CLIs.

One call runs one local process without a shell. stdout and stderr are read
concurrently under a combined byte cap. On every exit path (normal exit,
timeout, idle timeout, cancellation, output overflow, an error in the caller's
callback) the process group the runner created is sent SIGTERM, then SIGKILL
after a grace period, and the leader is reaped.

Phase 1 added the optional idle timeout: when neither stream has produced a
byte for idle_timeout_s, the run ends as IDLE_TIMEOUT. Use it only for output
modes that stream while working; a CLI that prints once at the end looks idle
for its whole run.

Known limit: a descendant that calls setsid() leaves the process group and is
out of reach here, and so is everything if the runner's own process is killed.
Phase 2 relies on the service cgroup (KillMode=control-group) for both.
"""
from __future__ import annotations

import asyncio
import contextlib
import os
import signal
import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, List, Mapping, Optional, Sequence, Tuple

READ_CHUNK = 64 * 1024
POLL_S = 0.02
KILL_WAIT_S = 5.0

LineCallback = Callable[[bytes], None]


class RunStatus(str, Enum):
    COMPLETED = "COMPLETED"  # the process exited by itself; see exit_code
    TIMEOUT = "TIMEOUT"
    IDLE_TIMEOUT = "IDLE_TIMEOUT"  # no output on either stream for idle_timeout_s
    CANCELLED = "CANCELLED"
    OUTPUT_TOO_LARGE = "OUTPUT_TOO_LARGE"


class SpecError(ValueError):
    """Unsafe or incomplete run specification. Nothing was started."""


@dataclass(frozen=True)
class RunSpec:
    argv: Sequence[str]
    env: Mapping[str, str]  # the complete environment; nothing is inherited
    cwd: str
    stdin: Optional[bytes] = None  # None: stdin is /dev/null
    timeout_s: float = 180.0
    max_output_bytes: int = 8 * 1024 * 1024  # stdout and stderr combined
    term_grace_s: float = 5.0
    drain_grace_s: float = 1.0  # wait for pipes to close after the leader exits
    idle_timeout_s: Optional[float] = None  # None: only the total timeout applies

    def validate(self) -> None:
        if not self.argv or not all(isinstance(a, str) for a in self.argv):
            raise SpecError("argv must be a non-empty sequence of strings")
        if any("\0" in a for a in self.argv):
            raise SpecError("argv must not contain NUL")
        exe = self.argv[0]
        if not os.path.isabs(exe):
            raise SpecError("the executable must be an absolute path")
        if not (os.path.isfile(exe) and os.access(exe, os.X_OK)):
            raise SpecError("the executable is not an executable file")
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in self.env.items()):
            raise SpecError("env must map strings to strings")
        if not os.path.isdir(self.cwd):
            raise SpecError("cwd must be an existing directory")
        if self.stdin is not None and not isinstance(self.stdin, (bytes, bytearray)):
            raise SpecError("stdin must be bytes or None")
        if self.timeout_s <= 0 or self.max_output_bytes <= 0:
            raise SpecError("timeout and output cap must be positive")
        if self.term_grace_s < 0 or self.drain_grace_s < 0:
            raise SpecError("grace periods must not be negative")
        if self.idle_timeout_s is not None and self.idle_timeout_s <= 0:
            raise SpecError("idle timeout must be positive or None")


@dataclass(frozen=True)
class RunResult:
    status: RunStatus
    exit_code: Optional[int]  # negative: ended by that signal
    stdout: bytes
    stderr: bytes
    output_truncated: bool
    pid: int
    started_at: float  # wall clock, epoch seconds
    duration_s: float  # monotonic
    term_sent: bool
    kill_sent: bool
    group_empty: bool  # no process was left in the group after cleanup


class _Capture:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.total = 0
        self.stored = 0
        self.data = {"stdout": bytearray(), "stderr": bytearray()}
        self.overflow = asyncio.Event()
        self.last_output = time.monotonic()

    def add(self, name: str, chunk: bytes) -> None:
        self.last_output = time.monotonic()
        self.total += len(chunk)
        room = self.limit - self.stored
        if room > 0:
            piece = chunk[:room]
            self.data[name] += piece
            self.stored += len(piece)
        if self.total > self.limit:
            self.overflow.set()


async def _read(stream: asyncio.StreamReader, name: str, cap: _Capture,
                on_line: Optional[LineCallback], errors: List[BaseException]) -> None:
    pending = b""
    while True:
        chunk = await stream.read(READ_CHUNK)
        if not chunk:
            break
        cap.add(name, chunk)  # keep draining even after a callback error
        if on_line is None or errors or cap.overflow.is_set():
            continue
        pending += chunk
        *lines, pending = pending.split(b"\n")
        for line in lines:
            try:
                on_line(line)
            except Exception as exc:  # re-raised by run() after cleanup
                errors.append(exc)
                break
    if on_line is not None and pending and not errors and not cap.overflow.is_set():
        try:
            on_line(pending)
        except Exception as exc:
            errors.append(exc)


async def _write_stdin(stream: asyncio.StreamWriter, data: bytes) -> None:
    try:
        stream.write(data)
        await stream.drain()
    except (BrokenPipeError, ConnectionResetError):
        pass  # the process stopped reading; its outcome decides the result
    finally:
        with contextlib.suppress(BrokenPipeError, ConnectionResetError):
            stream.close()
            await stream.wait_closed()


def _group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return False  # the id belongs to another user's group now: not ours
    return True


def _signal_group(pgid: int, sig: int) -> bool:
    try:
        os.killpg(pgid, sig)
    except (ProcessLookupError, PermissionError):
        return False
    return True


async def _until_gone(pgid: int, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while _group_alive(pgid) and time.monotonic() < deadline:
        await asyncio.sleep(POLL_S)


async def _terminate_group(pgid: int, grace_s: float) -> Tuple[bool, bool]:
    term = kill = False
    if _group_alive(pgid):
        term = _signal_group(pgid, signal.SIGTERM)
        await _until_gone(pgid, grace_s)
    if _group_alive(pgid):
        kill = _signal_group(pgid, signal.SIGKILL)
        await _until_gone(pgid, KILL_WAIT_S)
    return term, kill


async def _cleanup(proc: asyncio.subprocess.Process, spec: RunSpec, exited: asyncio.Task,
                   readers: List[asyncio.Task], others: List[Optional[asyncio.Task]],
                   errors: List[BaseException]) -> Tuple[bool, bool]:
    term, kill = await _terminate_group(proc.pid, spec.term_grace_s)
    with contextlib.suppress(asyncio.TimeoutError):
        await asyncio.wait_for(asyncio.shield(exited), KILL_WAIT_S)  # reap the leader
    done, pending = await asyncio.wait(readers, timeout=spec.drain_grace_s)
    if pending:  # a descendant outside the group still holds a pipe
        transport = getattr(proc, "_transport", None)
        if transport is not None:
            transport.close()
        for task in pending:
            task.cancel()
    rest = [t for t in others if t is not None]
    for task in rest:
        if not task.done():
            task.cancel()
    for outcome in await asyncio.gather(*readers, *rest, return_exceptions=True):
        if isinstance(outcome, Exception):
            errors.append(outcome)
    return term, kill


async def run(spec: RunSpec, *, on_stdout_line: Optional[LineCallback] = None,
              cancel: Optional[asyncio.Event] = None) -> RunResult:
    """Run one process to completion or termination and return what happened.

    Cancelling the calling task also terminates the process group before the
    CancelledError propagates.
    """
    spec.validate()
    started_at = time.time()
    t0 = time.monotonic()
    proc = await asyncio.create_subprocess_exec(
        *spec.argv,
        stdin=asyncio.subprocess.PIPE if spec.stdin is not None else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=spec.cwd,
        env=dict(spec.env),
        start_new_session=True,  # the child leads a new session and process group
    )
    cap = _Capture(spec.max_output_bytes)
    errors: List[BaseException] = []
    readers = [
        asyncio.create_task(_read(proc.stdout, "stdout", cap, on_stdout_line, errors)),
        asyncio.create_task(_read(proc.stderr, "stderr", cap, None, errors)),
    ]
    writer = (asyncio.create_task(_write_stdin(proc.stdin, bytes(spec.stdin)))
              if spec.stdin is not None else None)
    exited = asyncio.create_task(proc.wait())
    overflow = asyncio.create_task(cap.overflow.wait())
    cancelled = asyncio.create_task(cancel.wait()) if cancel is not None else None
    status = RunStatus.CANCELLED  # if the calling task is cancelled before a decision
    try:
        watched = [t for t in (exited, overflow, cancelled) if t is not None]
        deadline = t0 + spec.timeout_s
        while True:
            now = time.monotonic()
            wake = deadline
            if spec.idle_timeout_s is not None:
                wake = min(wake, cap.last_output + spec.idle_timeout_s)
            done, _ = await asyncio.wait(watched, timeout=max(0.0, wake - now),
                                         return_when=asyncio.FIRST_COMPLETED)
            if done:
                break
            now = time.monotonic()
            if now >= deadline:
                status = RunStatus.TIMEOUT
                break
            if spec.idle_timeout_s is not None and now >= cap.last_output + spec.idle_timeout_s:
                status = RunStatus.IDLE_TIMEOUT
                break
            # output arrived while waiting: the idle deadline moved, wait again
        if overflow in done:
            status = RunStatus.OUTPUT_TOO_LARGE
        elif exited in done:
            status = RunStatus.COMPLETED
        elif cancelled is not None and cancelled in done:
            status = RunStatus.CANCELLED
        if status is RunStatus.COMPLETED:
            await asyncio.wait(readers, timeout=spec.drain_grace_s)
            if cap.overflow.is_set():
                status = RunStatus.OUTPUT_TOO_LARGE
    finally:
        cleanup = asyncio.ensure_future(
            _cleanup(proc, spec, exited, readers, [writer, overflow, cancelled], errors))
        term, kill = await asyncio.shield(cleanup)
    if errors:
        raise errors[0]
    return RunResult(
        status=status,
        exit_code=proc.returncode,
        stdout=bytes(cap.data["stdout"]),
        stderr=bytes(cap.data["stderr"]),
        output_truncated=cap.total > cap.stored,
        pid=proc.pid,
        started_at=started_at,
        duration_s=time.monotonic() - t0,
        term_sent=term,
        kill_sent=kill,
        group_empty=not _group_alive(proc.pid),
    )
