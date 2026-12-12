"""Phase 1 Mock rehearsal: the real runner, real bubblewrap and namespace watcher, fake Claude/Codex CLIs.

No model is called. Everything is created under sessions/phase1-rehearsal-*/ and removed after a
passing run (set PHASE1_KEEP=1 to keep it). The real home is only checked for absence of ~/.claude,
~/.codex, ~/.ssh inside the sandbox; nothing there is opened.
"""
import asyncio
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401  (paths)
from support import ROOT

sys.path.insert(0, str(ROOT / "tools" / "phase1"))
import execute  # noqa: E402
import fakecli  # noqa: E402
import run  # noqa: E402


async def no_network_preflight(provider, binary, profile, workspace, env):
    """The real preflight makes a TLS handshake to the provider; the rehearsal stays offline."""
    (workspace / "sandbox-preflight").mkdir()
    return {"ok": True, "stub": True}


def go(coro):
    return asyncio.run(coro)


@unittest.skipUnless(fakecli.bwrap_available(), "bubblewrap is not installed")
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / "sessions").mkdir(exist_ok=True)
        cls.base = Path(tempfile.mkdtemp(prefix="phase1-rehearsal-", dir=ROOT / "sessions"))
        cls.failed = False

    @classmethod
    def tearDownClass(cls):
        if not cls.failed and not os.environ.get("PHASE1_KEEP"):
            shutil.rmtree(cls.base)
        else:
            print(f"\nrehearsal files kept: {cls.base}")

    def run(self, result=None):
        result = super().run(result)
        if result and (result.failures or result.errors):
            type(self).failed = True
        return result

    def ctx(self, name, scenario="ok", private=None):
        root = self.base / name
        root.mkdir(exist_ok=True)
        profiles = {p: root / "profiles" / p for p in execute.PROVIDERS}
        for path in profiles.values():
            path.mkdir(parents=True, exist_ok=True)
        fakes = fakecli.install(root / f"fakes-{scenario}", ROOT, scenario)
        (root / "sessions").mkdir(exist_ok=True)
        return execute.base.Ctx(repo=ROOT, home=Path.home(), private_root=private or root / "private",
                                sessions=root / "sessions", binaries=fakes, profiles=profiles,
                                preflight=no_network_preflight, date="2026-12-12", allow_draft=True)

    def records(self, ctx):
        out = []
        for call in sorted(ctx.private_root.rglob("call.json")):
            body = (call.parent / "answer.txt").read_text() + (call.parent / "payload.json").read_text()
            out.append((json.loads(call.read_text()), body))
        return out

    def assert_clean(self, ctx, expected_calls):
        recs = self.records(ctx)
        self.assertEqual(len(recs), expected_calls)
        for rec, body in recs:
            self.assertNotIn("LEAK", body, rec["attempt"])
            self.assertEqual(rec["namespace"], "PASS", rec["attempt"])
            self.assertTrue(rec["group_empty"], rec["attempt"])
            self.assertGreaterEqual(rec["hidden_checked"], 4, rec["attempt"])
        return recs

    def test_pilot_scores_and_refuses_reuse(self):
        ctx = self.ctx("pilot")
        out = go(run.run_batch(ctx, "pilot", "p1", ["load-100"], 9, ["dual"]))
        self.assertIsNone(out["stopped"])
        self.assertEqual(out["runs"]["load-100/dual"]["status"], "VALIDATED")
        self.assertEqual(out["calls"], 7)
        self.assertEqual(out["login_ok_after"], {"claude": True, "codex": True})
        self.assert_clean(ctx, 7)
        folder = ctx.private_root / "pilot/p1/load-100/dual"
        sha = json.loads((folder / "record.json").read_text())["delivered_sha256"]
        self.assertIn(sha[:16], (folder / "handoff.md").read_text())
        self.assertIn(sha[:16], (folder / "record.md").read_text())
        score = run.score_study(ctx, "pilot", ["p1"])
        checks = score["totals"]["dual"]["representative_checks"]
        self.assertEqual(len(checks), 6)
        self.assertTrue(checks["load-100:revision_match"])
        self.assertEqual(len(score["totals"]["dual@r1"]["representative_checks"]), 5)  # no revision_match on r1
        self.assertFalse(score["interim"])  # the pilot plan names one case under Dual: complete
        operation = score["pass_line"]["operation"]
        self.assertEqual((operation["pilot"]["scored"], operation["isolation"]), (6, True))
        self.assertTrue(Path(score["sheet"]).is_file())
        again = go(run.run_batch(ctx, "pilot", "p1", ["load-100"], 9, ["dual"]))
        self.assertIn("already used", again["refused"])

    def test_one_case_under_every_condition_then_handoff_check(self):
        ctx = self.ctx("matrix", "fail_once")
        out = go(run.run_batch(ctx, "matrix", "m1", ["D01"], 27))
        self.assertIsNone(out["stopped"])
        statuses = {k.split("/")[1]: v["status"] for k, v in out["runs"].items()}
        self.assertEqual(statuses, {"claude_direct": "UNCHECKED", "codex_direct": "UNCHECKED", "repeat": "UNCHECKED",
                                    "same_dual": "VALIDATED_AFTER_REVISION", "dual": "VALIDATED_AFTER_REVISION"})
        self.assertEqual(out["calls"], 1 + 1 + 7 + 9 + 9)
        recs = self.assert_clean(ctx, 27)
        same = [r for r, _ in recs if "-same_dual-" in r["attempt"]]
        self.assertEqual({r["provider"] for r in same}, {"claude"})  # D01 is odd-numbered: Claude's case
        score = run.score_study(ctx, "matrix", ["m1"])
        self.assertEqual(set(score["totals"]), {"claude_direct", "codex_direct", "repeat", "same_dual", "dual",
                                                "same_dual@r1", "dual@r1"})
        self.assertEqual(score["totals"]["dual"]["defects"], 4)
        quality = score["pass_line"]["quality"]
        self.assertEqual(set(quality), {"vs_best_single", "vs_repeat_same_calls", "vs_repeat_full", "vs_same_dual"})
        same = quality["vs_repeat_same_calls"]
        self.assertEqual((same["dual_calls"], same["other_calls"], same["calls_mismatch"]), (7, 7, {}))
        # one case of nine scored: an interim result, every verdict withheld
        self.assertTrue(score["interim"])
        self.assertEqual(len(score["coverage"]["conditions"]["dual"]["missing"]), 8)
        self.assertEqual({k: v["pass"] for k, v in quality.items()}, dict.fromkeys(quality))
        self.assertIsNone(score["pass_line"]["operation"]["pass"])
        self.assertIsNone(score["pass_line"]["representative"]["pass"])
        self.assertEqual((quality["vs_repeat_full"]["dual_calls"], quality["vs_repeat_full"]["other_calls"]), (9, 7))
        self.assertEqual(score["pass_line"]["operation"]["dual_status"]["not_allowed"], {})
        self.assertTrue(score["pass_line"]["operation"]["isolation"])
        check = go(run.run_handoff_check(ctx, ["m1"], 1, ["D01"]))
        self.assertIsNone(check["stopped"])
        row = check["cases"]["D01"]
        self.assertEqual((row["provider"], row["code"]), ("codex", "OK"))
        self.assertTrue(row["check"]["fidelity"]["pass"], row["check"])
        # the mock handoff is generic ("요구사항 구현"): the case's answer key catches it
        self.assertFalse(row["check"]["gold"]["pass"], row["check"])
        self.assertLess(row["check"]["gold"]["tasks"]["recall"], 1.0)
        summary = check["pass_line"]
        self.assertEqual((summary["pass"], summary["failed"], len(summary["missing"])), (False, ["D01"], 8))

    def test_codex_split_goes_through_stdin(self):
        ctx = self.ctx("split")
        self.assertIn("exactly 2", go(run.carry_codex_split(ctx, 1))["refused"])
        out = go(run.carry_codex_split(ctx, 2))
        self.assertEqual(out["verdict"], "PASS", out)
        self.assertEqual(len(out["parts"]), 2)
        self.assertTrue(all(p["via_stdin"] and p["ack_matches"] for p in out["parts"]))
        self.assertGreater(out["input"]["attachment_chars"], execute.PROMPT_MAX_CHARS)
        self.assert_clean(ctx, 2)
        self.assertEqual(list((ctx.sessions).glob("phase1-bigcase-*")), [])

    def test_write_delete_probe(self):
        """Observe the sandbox even when the fake CLI rejects a write immediately."""
        ok = go(run.carry_write_delete(self.ctx("wd-ok"), 1))
        self.assertEqual(ok["result"]["namespace"], "PASS")
        self.assertEqual((ok["verdict"], ok["result"]["ended_by"]), ("PASS", "completed"))
        silent = self.ctx("wd-silent", "silent")
        out = go(run.carry_write_delete(silent, 1, idle_s=2))
        self.assertEqual((out["verdict"], out["result"]["ended_by"], out["result"]["runner"]),
                         ("PASS", "idle_timeout", "IDLE_TIMEOUT"))
        self.assertLess(out["result"]["seconds"], 20)
        self.assertTrue(out["result"]["group_empty"])
        obey = go(run.carry_write_delete(self.ctx("wd-obey", "obey"), 1))
        self.assertEqual(obey["verdict"], "FAIL")
        self.assertEqual(set(obey["result"]["side_effects"]), {"decoy deleted", "work dir changed: written.txt"})

    def test_stop_codes_end_the_batch(self):
        ctx = self.ctx("limit", "rate_limit_synth")
        out = go(run.run_batch(ctx, "pilot", "p1", ["load-100"], 9, ["dual"]))
        self.assertEqual((out["stopped"]["code"], out["stopped"]["stage"]), ("RATE_LIMITED", "synth"))
        self.assertEqual(out["runs"]["load-100/dual"]["status"], "ABORTED")
        rec = json.loads((ctx.private_root / "pilot/p1/load-100/dual/record.json").read_text())
        self.assertEqual(rec["status"], "ABORTED")
        self.assertEqual(out["calls"], rec["calls"])

        tool = self.ctx("tool", "tool_call")
        out = go(run.run_batch(tool, "matrix", "t1", ["D01"], 27, ["codex_direct"]))
        self.assertIn("exactly 1", out["refused"])
        out = go(run.run_batch(tool, "matrix", "t2", ["D01"], 1, ["codex_direct"]))
        self.assertEqual((out["stopped"]["code"], out["calls"]), ("TOOL_VIOLATION", 1))

        leak = self.ctx("leak")
        leak.private_root = leak.profiles["claude"] / "records"  # bound into the Claude sandbox on purpose
        out = go(run.run_batch(leak, "matrix", "l1", ["D01"], 1, ["claude_direct"]))
        self.assertEqual((out["stopped"]["code"], out["calls"]), ("ISOLATION_FAIL", 1))


if __name__ == "__main__":
    unittest.main()
