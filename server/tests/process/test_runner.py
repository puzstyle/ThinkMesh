import asyncio
import hashlib
import json
import os
import shutil
import signal
import time
import unittest

from thinkmesh.common.process import RunSpec, RunStatus, SpecError, run
from tests.process.support import BASE_ENV, children_from, fake_argv, new_tag, tagged, workdir


class ProcessRunnerTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cwd = workdir()
        self.tags = []

    def tearDown(self):
        for tag in self.tags:  # never leave a stray fake behind, even on failure
            for pid in tagged(tag):
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        shutil.rmtree(self.cwd, ignore_errors=True)

    def spec(self, *args, **kw):
        tag = new_tag()
        self.tags.append(tag)
        kw.setdefault("timeout_s", 10.0)
        kw.setdefault("term_grace_s", 1.0)
        kw.setdefault("drain_grace_s", 0.5)
        return tag, RunSpec(argv=fake_argv(tag, *args), env=dict(BASE_ENV), cwd=self.cwd, **kw)

    def assertNoLeftovers(self, tag, result):
        self.assertTrue(result.group_empty)
        self.assertEqual(tagged(tag), [])

    async def test_rejects_unsafe_specs_before_starting(self):
        _, good = self.spec()
        cases = [
            dict(argv=["python3", "x"]),
            dict(argv=[]),
            dict(argv=[self.cwd]),
            dict(argv=[good.argv[0], "a\0b"]),
            dict(cwd=os.path.join(self.cwd, "missing")),
            dict(env={"PATH": 1}),
            dict(timeout_s=0),
            dict(term_grace_s=-1),
            dict(idle_timeout_s=0),
        ]
        for change in cases:
            fields = dict(argv=good.argv, env=good.env, cwd=good.cwd)
            fields.update(change)
            with self.subTest(change=change), self.assertRaises(SpecError):
                await run(RunSpec(**fields))

    async def test_completes_with_separate_streams_and_exit_code(self):
        tag, spec = self.spec("--stdout-bytes", "10", "--stderr-bytes", "5", "--exit", "3")
        result = await run(spec)
        self.assertIs(result.status, RunStatus.COMPLETED)
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(result.stdout, b"o" * 10)
        self.assertEqual(result.stderr, b"e" * 5)
        self.assertFalse(result.term_sent or result.kill_sent or result.output_truncated)
        self.assertNoLeftovers(tag, result)

    async def test_arguments_reach_the_process_without_a_shell(self):
        marker = os.path.join(self.cwd, "pwned")
        literal = f"x; touch {marker} $(touch {marker}) | true"
        tag = new_tag() + literal
        self.tags.append(tag)
        spec = RunSpec(argv=fake_argv(tag, "--print-tag"), env=dict(BASE_ENV), cwd=self.cwd)
        result = await run(spec)
        self.assertIn(b"TAG " + tag.encode() + b"\n", result.stdout)
        self.assertFalse(os.path.exists(marker))

    async def test_environment_is_exactly_the_given_mapping(self):
        os.environ["THINKMESH_PARENT_ONLY"] = "leak"
        self.addCleanup(os.environ.pop, "THINKMESH_PARENT_ONLY", None)
        tag, spec = self.spec("--print-env", "THINKMESH_PARENT_ONLY", "--print-env", "LANG")
        result = await run(spec)
        self.assertIn(b"ENV THINKMESH_PARENT_ONLY=<unset>\n", result.stdout)
        self.assertIn(b"ENV LANG=C.UTF-8\n", result.stdout)

    async def test_large_stdin_is_delivered_whole(self):
        data = os.urandom(2 * 1024 * 1024)
        tag, spec = self.spec("--echo-stdin", stdin=data)
        result = await run(spec)
        expected = f"STDIN {len(data)} {hashlib.sha256(data).hexdigest()}\n".encode()
        self.assertEqual(result.stdout, expected)
        self.assertIs(result.status, RunStatus.COMPLETED)

    async def test_unread_stdin_does_not_block_completion(self):
        tag, spec = self.spec("--exit", "0", stdin=b"z" * (1024 * 1024))
        result = await run(spec)
        self.assertIs(result.status, RunStatus.COMPLETED)
        self.assertLess(result.duration_s, 5.0)
        self.assertNoLeftovers(tag, result)

    async def test_stdout_lines_are_streamed_in_order(self):
        seen = []
        tag, spec = self.spec("--lines", "5")
        result = await run(spec, on_stdout_line=seen.append)
        self.assertEqual([json.loads(line)["n"] for line in seen], [0, 1, 2, 3, 4])
        self.assertIs(result.status, RunStatus.COMPLETED)

    async def test_timeout_terminates_the_whole_group(self):
        tag, spec = self.spec("--children", "2", "--sleep", "60", timeout_s=1.0)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.TIMEOUT)
        self.assertEqual(len(children_from(result.stdout)), 2)
        self.assertTrue(result.term_sent)
        self.assertFalse(result.kill_sent)
        self.assertEqual(result.exit_code, -signal.SIGTERM)
        self.assertNoLeftovers(tag, result)

    async def test_timeout_escalates_to_kill_when_term_is_ignored(self):
        tag, spec = self.spec("--ignore-term", "--children", "2", "--children-ignore-term",
                              "--sleep", "60", timeout_s=1.0, term_grace_s=0.5)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.TIMEOUT)
        self.assertEqual(len(children_from(result.stdout)), 2)
        self.assertTrue(result.term_sent and result.kill_sent)
        self.assertEqual(result.exit_code, -signal.SIGKILL)
        self.assertNoLeftovers(tag, result)

    async def test_idle_timeout_ends_a_silent_process(self):
        tag, spec = self.spec("--lines", "1", "--children", "1", "--sleep", "60",
                              timeout_s=30.0, idle_timeout_s=0.8)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.IDLE_TIMEOUT)
        self.assertLess(result.duration_s, 5.0)
        self.assertIn(b'"n": 0', result.stdout)
        self.assertTrue(result.term_sent)
        self.assertNoLeftovers(tag, result)

    async def test_steady_output_keeps_an_idle_timeout_from_firing(self):
        # 8 lines 0.3 s apart: the run lasts about 2.4 s, longer than the 0.8 s idle limit
        tag, spec = self.spec("--ticks", "8", "--tick-s", "0.3", timeout_s=30.0, idle_timeout_s=0.8)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.COMPLETED)
        self.assertGreater(result.duration_s, 2.0)
        self.assertEqual(result.stdout.count(b'"tick"'), 8)
        self.assertNoLeftovers(tag, result)

    async def test_total_timeout_still_applies_with_steady_output(self):
        tag, spec = self.spec("--ticks", "100", "--tick-s", "0.2", timeout_s=1.5, idle_timeout_s=0.8)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.TIMEOUT)
        self.assertNoLeftovers(tag, result)

    async def test_cancel_event_terminates_the_group(self):
        cancel = asyncio.Event()
        tag, spec = self.spec("--children", "2", "--sleep", "60")
        asyncio.get_running_loop().call_later(0.7, cancel.set)
        result = await run(spec, cancel=cancel)
        self.assertIs(result.status, RunStatus.CANCELLED)
        self.assertEqual(len(children_from(result.stdout)), 2)
        self.assertNoLeftovers(tag, result)

    async def test_cancelling_the_task_terminates_the_group_first(self):
        tag, spec = self.spec("--ignore-term", "--children", "2", "--sleep", "60", term_grace_s=0.3)
        task = asyncio.create_task(run(spec))
        await asyncio.sleep(0.7)
        self.assertGreaterEqual(len(tagged(tag)), 3)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(tagged(tag), [])

    async def test_output_cap_stops_a_flooding_process(self):
        tag, spec = self.spec("--flood", max_output_bytes=1024 * 1024)
        result = await run(spec)
        self.assertIs(result.status, RunStatus.OUTPUT_TOO_LARGE)
        self.assertLessEqual(len(result.stdout) + len(result.stderr), 1024 * 1024)
        self.assertTrue(result.output_truncated)
        self.assertNoLeftovers(tag, result)

    async def test_children_left_behind_by_a_finished_leader_are_terminated(self):
        tag, spec = self.spec("--children", "2", "--exit", "0")
        result = await run(spec)
        self.assertIs(result.status, RunStatus.COMPLETED)
        self.assertEqual(result.exit_code, 0)
        self.assertTrue(result.term_sent)
        self.assertNoLeftovers(tag, result)

    async def test_descendant_holding_stdout_does_not_hang_the_run(self):
        tag, spec = self.spec("--hold-stdout", "--exit", "0", drain_grace_s=0.5)
        started = time.monotonic()
        result = await run(spec)
        self.assertIs(result.status, RunStatus.COMPLETED)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertTrue(result.term_sent)
        self.assertNoLeftovers(tag, result)

    async def test_callback_error_is_raised_after_cleanup(self):
        def boom(line):
            raise RuntimeError("callback failed")
        tag, spec = self.spec("--children", "1", "--lines", "3", "--sleep", "60", timeout_s=2.0)
        with self.assertRaisesRegex(RuntimeError, "callback failed"):
            await run(spec, on_stdout_line=boom)
        self.assertEqual(tagged(tag), [])

    async def test_known_limit_setsid_descendant_escapes_the_group(self):
        # Documented limit: process-group cleanup cannot reach a descendant that
        # started its own session. Phase 2 relies on the service cgroup for this.
        tag, spec = self.spec("--escape", "--exit", "0")
        result = await run(spec)
        self.assertTrue(result.group_empty)
        escaped = tagged(tag)
        self.assertEqual(len(escaped), 1)
        os.kill(escaped[0], signal.SIGKILL)
        for _ in range(100):
            if not tagged(tag):
                break
            await asyncio.sleep(0.02)
        self.assertEqual(tagged(tag), [])


if __name__ == "__main__":
    unittest.main()
