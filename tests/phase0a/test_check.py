import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

FIXTURE = Path(__file__).with_name("fake_cli.py").resolve()
TOOLS = FIXTURE.parents[2] / "tools/phase0a"
sys.path.insert(0, str(TOOLS.parent))
from session_workspace import sessions_dir
sys.path.insert(0, str(TOOLS))
from check import Attempt, LIMIT, inspect_attempt, report, score_schema, score_sessions


class Phase0A(unittest.TestCase):
    def setUp(self):
        """Create a private temporary workspace for this test case."""
        temp = TemporaryDirectory(prefix="phase0a-unit-", dir=sessions_dir())
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def capture(self, provider, scenario, slot=1, marker="NONE"):
        directory = self.root / provider / f"{slot:02d}"
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "stdout").open("wb") as out, (directory / "stderr").open("wb") as err:
            cli = subprocess.run([sys.executable, "-I", str(FIXTURE), provider, scenario,
                                  "--marker", marker], cwd=directory, stdin=subprocess.DEVNULL,
                                 stdout=out, stderr=err, timeout=5, check=False)
        (directory / "exit-code").write_text(str(cli.returncode))
        return directory

    def test_twenty_fresh_attempts_per_provider(self):
        for provider in ("codex", "claude"):
            for n in range(1, 21):
                directory = self.capture(provider, "valid", n, "local-seed" if n == 1 else "NONE")
                if n == 1:
                    (directory / "seed").write_text("local-seed")
            cli = subprocess.run([sys.executable, str(TOOLS / "check.py"), provider,
                                  str(directory.parent), "--mode", "mock"],
                                 cwd=self.root, capture_output=True, check=True, timeout=5)
            summary = json.loads(cli.stdout)
            self.assertEqual((summary["mode"], summary["valid"], summary["schema"],
                              summary["fresh_session_probe"]), ("mock", 20, "PASS", "PASS"))

    def test_exit_zero_errors(self):
        for provider in ("codex", "claude"):
            for scenario, expected in (("empty", "EMPTY_OUTPUT"), ("malformed", "INVALID_JSON"),
                                       ("schema", "SCHEMA_MISMATCH"), ("error", "PROVIDER_ERROR")):
                with self.subTest(provider=provider, scenario=scenario):
                    directory = self.capture(provider, scenario)
                    self.assertEqual(inspect_attempt(provider, directory).code, expected)

    def test_auth_quota_and_rate_errors(self):
        for provider in ("codex", "claude"):
            for scenario, expected in (("auth", "AUTH_REQUIRED"), ("expired", "AUTH_EXPIRED"),
                                       ("quota", "QUOTA_EXCEEDED"), ("rate", "RATE_LIMITED")):
                with self.subTest(provider=provider, scenario=scenario):
                    directory = self.capture(provider, scenario)
                    self.assertEqual(inspect_attempt(provider, directory).code, expected)

    def test_partial_codex_stream(self):
        directory = self.capture("codex", "incomplete")
        self.assertEqual(inspect_attempt("codex", directory).code, "INCOMPLETE_STREAM")

    def test_wrong_claude_envelope(self):
        directory = self.capture("claude", "valid")
        (directory / "stdout").write_text('{"answer_markdown":"hello"}')
        self.assertEqual(inspect_attempt("claude", directory).code, "INVALID_ENVELOPE")

    def test_partial_and_missing_evidence(self):
        self.assertEqual(report("claude", self.root, "mock")["schema"], "NOT_RUN")
        directory = self.capture("claude", "valid")
        self.assertEqual(report("claude", directory.parent, "mock")["schema"], "INCONCLUSIVE")
        (directory / "exit-code").unlink()
        self.assertEqual(inspect_attempt("claude", directory).code, "INCOMPLETE_CAPTURE")

    def test_reader_limits_and_timeout_status(self):
        directory = self.capture("codex", "valid")
        (directory / "stdout").write_bytes(b"x" * (LIMIT + 1))
        self.assertEqual(inspect_attempt("codex", directory).code, "OUTPUT_TOO_LARGE")
        (directory / "exit-code").write_text("124")
        self.assertEqual(inspect_attempt("codex", directory).code, "TIMEOUT")

    def test_pre_registered_schema_thresholds(self):
        for count, expected in [(20, "PASS"), (19, "PASS"), (18, "INCONCLUSIVE"), (17, "FAIL")]:
            attempts = [Attempt("VALID")] * count + [Attempt("SCHEMA_MISMATCH")] * (20 - count)
            self.assertEqual(score_schema(attempts), expected)

    def test_reused_session_and_leaked_marker(self):
        for provider in ("codex", "claude"):
            first = self.capture(provider, "stale", 1, "seed")
            (first / "seed").write_text("seed")
            self.capture(provider, "stale", 2)
            self.assertEqual(report(provider, first.parent, "mock")["fresh_session_probe"], "FAIL")
            self.capture(provider, "valid", 2, "seed")
            self.assertEqual(report(provider, first.parent, "mock")["fresh_session_probe"], "FAIL")

    def test_unobserved_session_is_inconclusive(self):
        for second in (Attempt("VALID", "", "NONE"), Attempt("VALID", "b", "guessed"),
                       Attempt("NOT_RUN")):
            self.assertEqual(score_sessions([Attempt("VALID", "a", "seed"), second], "seed"),
                             "INCONCLUSIVE")

    def test_unapproved_target_command_exits_before_login(self):
        cli = subprocess.run(["bash", str(TOOLS / "capture-one.sh"), "codex", "schema", "1"],
                             cwd=self.root, env={"PATH": "/usr/bin:/bin"}, capture_output=True, timeout=5)
        self.assertEqual(cli.returncode, 2)
        self.assertIn(b"approval", cli.stderr)

    def test_puzzle_uses_dedicated_profiles_for_both_clis(self):
        """Keep pilot records under ThinkMesh and profile state in the dedicated login directory."""
        bins = self.root / "bin"
        bins.mkdir()
        identity = bins / "id"
        identity.write_text("#!/bin/sh\necho puzzle\n")
        identity.chmod(0o700)
        for provider, key in (("codex", "CODEX_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
            with self.subTest(provider=provider):
                profile = self.root / ".local/share/thinkmesh/providers" / provider
                profile.mkdir(parents=True)
                stub = bins / provider
                stub.write_text(
                    "#!/bin/sh\n"
                    f'printf "%s\\n" "$USER" "${key}" "$@" > "$HOME/observed"\n'
                    "echo '{}'\nexit 1\n"
                )
                stub.chmod(0o700)
                env = {"PATH": f"{bins}:{os.environ['PATH']}", "HOME": str(self.root),
                       "USER": "inherited-login-name", "THINKMESH_APPROVED_CALLS": "1"}
                cli = subprocess.run(["bash", str(TOOLS / "capture-one.sh"), provider, "schema", "1"],
                                     cwd=self.root, env=env, capture_output=True, timeout=5)
                self.assertEqual(cli.returncode, 3)
                command = (self.root / "observed").read_text().splitlines()
                self.assertEqual(command[:2], ["puzzle", str(profile)])
                self.assertIn("status", command[2:])
                series = self.root / "tmps/ThinkMesh/phase0a-private" / provider / "schema"
                self.assertTrue(series.is_dir())
                self.assertFalse((series / "01").exists())
                self.assertFalse((self.root / "phase0a-private").exists())
