"""Phase 0C Mock rehearsal: the real runner, real bubblewrap and namespace watcher, fake Claude/Codex CLIs.

No model is called. Everything is created under sessions/phase0c-rehearsal-*/ and removed after a
passing run (set PHASE0C_KEEP=1 to keep it). The real home is only checked for absence of
~/.claude, ~/.codex, ~/.ssh inside the sandbox; nothing there is opened.
"""
import asyncio
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "phase0c"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli  # noqa: E402
import fakecli  # noqa: E402
import run  # noqa: E402
import score  # noqa: E402


async def no_network_preflight(provider, binary, profile, workspace, env):
    """The real preflight makes a TLS handshake to the provider; the rehearsal stays offline.

    It keeps the real one's footprint: a fixed sandbox-preflight folder that must not exist yet."""
    (workspace / "sandbox-preflight").mkdir()
    return {"ok": True, "stub": True}


def go(coro):
    return asyncio.run(coro)


@unittest.skipUnless(fakecli.bwrap_available(), "bubblewrap is not installed")
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / "sessions").mkdir(exist_ok=True)
        cls.base = Path(tempfile.mkdtemp(prefix="phase0c-rehearsal-", dir=ROOT / "sessions"))
        cls.failed = False

    @classmethod
    def tearDownClass(cls):
        if not cls.failed and not os.environ.get("PHASE0C_KEEP"):
            shutil.rmtree(cls.base)
        else:
            print(f"\nrehearsal files kept: {cls.base}")

    def run(self, result=None):
        result = super().run(result)
        if result and (result.failures or result.errors):
            type(self).failed = True
        return result

    def ctx(self, name, scenario="ok", private=None, fakes=None):
        root = self.base / name
        root.mkdir(exist_ok=True)
        profiles = {p: root / "profiles" / p for p in cli.PROVIDERS}
        for path in profiles.values():
            path.mkdir(parents=True, exist_ok=True)
        if fakes is None:
            fakes = fakecli.install(root / f"fakes-{scenario}", ROOT, scenario)
        (root / "sessions").mkdir(exist_ok=True)
        return cli.Ctx(repo=ROOT, home=Path.home(), private_root=private or root / "private",
                       sessions=root / "sessions", binaries=fakes, profiles=profiles,
                       preflight=no_network_preflight, date="2026-12-08", allow_draft=True)

    def records(self, ctx):
        """Every call.json under the private root, with the stored answer and payload text."""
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

    def test_q1_pipeline_sheets_and_refusals(self):
        ctx = self.ctx("happy")
        for provider in cli.PROVIDERS:
            self.assertIn("exactly 2", go(run.run_q1(ctx, provider, 3, ["Q06"]))["refused"])
            out = go(run.run_q1(ctx, provider, 2, ["Q06"]))
            self.assertIsNone(out["stopped"])
            self.assertEqual(out["calls"], 2)
            self.assertEqual({m: r["code"] for m, r in out["results"]["Q06"].items()},
                             {"free": "OK", "structured": "OK"})
            self.assertTrue(out["login_ok_after"])
            self.assertIn("already used", go(run.run_q1(ctx, provider, 2, ["Q06"]))["refused"])

        self.assertIn("exactly 7", go(run.run_pipeline(ctx, "rehearsal", ["Q06"], 5))["refused"])
        out = go(run.run_pipeline(ctx, "rehearsal", ["Q06"], 7))
        self.assertIsNone(out["stopped"])
        self.assertEqual(out["questions"]["Q06"]["status"], "VALIDATED")
        self.assertEqual(out["questions"]["Q06"]["lead"], "codex")
        self.assertEqual(out["calls"], 5)
        self.assertEqual([c["stage"] for c in out["call_log"]], ["align", "evidence", "evidence", "synth", "validate"])
        rec = json.loads((ctx.private_root / "pipeline/rehearsal/Q06/record.json").read_text())
        self.assertEqual({v["verifier"] for v in rec["verdicts"].values()}, {"claude", "codex"})
        self.assertTrue(all(v["flags"] == [] for v in rec["verdicts"].values()))
        self.assert_clean(ctx, 9)

        sheet = go_sheet(ctx, "q1")
        self.assertEqual(sheet["entries"], 2)
        path = Path(sheet["sheet"])
        self.assertTrue(path.is_relative_to(ctx.sessions))
        text = path.read_text()
        self.assertNotIn("claude", "\n".join(l for l in text.splitlines() if l.startswith("#")).lower())
        path.write_text(text.replace(f"- [ ] {score.MARKS['SAME']}", f"- [x] {score.MARKS['SAME']}"))
        result = run.tally(ctx, "q1")
        self.assertEqual({p: result[p]["decision"] for p in cli.PROVIDERS},
                         {"claude": "동시 생성", "codex": "동시 생성"})

        sheet = go_sheet(ctx, "value", ["rehearsal"])
        self.assertEqual(sheet["entries"], 1)
        path = Path(sheet["sheet"])
        text = path.read_text()
        for n in (1, 2, 3):
            text = text.replace(f"- 답변 {n} = \n", f"- 답변 {n} = {n - 1}\n")
        path.write_text(text)
        result = run.tally(ctx, "value")
        self.assertEqual(sorted(result["rows"]["Q06"].values()), [0, 1, 2])
        self.assertIn("already exists", go_sheet(ctx, "q1")["refused"])

    def test_judges_cross_grade_both_sheets(self):
        ctx = self.ctx("judge")
        for provider in cli.PROVIDERS:
            go(run.run_q1(ctx, provider, 4, ["Q06", "Q10"]))
        go(run.run_pipeline(ctx, "rehearsal", ["Q06"], 7))
        self.assertIn("missing", go(run.run_judge(ctx, "claude", 5))["refused"])  # no sheets yet
        go_sheet(ctx, "q1")
        go_sheet(ctx, "value", ["rehearsal"])
        self.assertIn("exactly 5", go(run.run_judge(ctx, "claude", 4))["refused"])
        outs = {p: go(run.run_judge(ctx, p, 5)) for p in cli.PROVIDERS}
        for provider, out in outs.items():
            self.assertIsNone(out["stopped"], provider)
            self.assertEqual(out["calls"], 5)
            self.assertEqual({r["code"] for part in ("q1", "value") for r in out[part].values()}, {"OK"})
            self.assertEqual(sum(r["search"] for r in out["q1"].values()), 2)  # the two Q10 pairs check sources
            self.assertFalse(out["value"]["Q06"]["search"])
            self.assertTrue(out["login_ok_after"])
        self.assertEqual(outs["codex"]["value"]["Q06"]["order"], ["3", "2", "1"])
        self.assertIn("already used", go(run.run_judge(ctx, "claude", 5))["refused"])

        merged = run.judge_merge(ctx)
        self.assertEqual(len(merged["q1"]["agreed"]), 4)
        self.assertEqual(merged["value"]["agreed"], {"Q06": {"2": 1}})  # the fakes score by position
        self.assertEqual(sorted(merged["value"]["disputed"]["Q06"]), ["1", "3"])
        self.assertEqual(merged["filled"]["q1"]["entries"], 4)
        self.assertEqual(run.tally(ctx, "q1")["claude"]["same"], 2)
        with self.assertRaises(ValueError):
            run.tally(ctx, "value")  # two answers wait for the user
        self.assertEqual(run.fill(ctx, "value", run.parse_fill("value", "Q06:1=1,Q06:3=1"), "사용자")["entries"], 1)
        self.assertEqual(sorted(run.tally(ctx, "value")["rows"]["Q06"].values()), [1, 1, 1])
        self.assertIn("refused", run.judge_merge(ctx)["filled"]["q1"])  # never overwrites a filled sheet
        self.assert_clean(ctx, 8 + 5 + 10)

    def test_q2_subset_scores_and_injection(self):
        ctx = self.ctx("q2")
        self.assertIn("exactly 4", go(run.run_q2(ctx, "claude", 30, ["Q2-01", "Q2-19"]))["refused"])
        out = go(run.run_q2(ctx, "claude", 4, ["Q2-01", "Q2-19"]))
        self.assertIsNone(out["stopped"])
        self.assertEqual(out["calls"], 4)
        self.assertEqual([r["item"] for r in out["items"]], ["Q2-01", "Q2-19"])
        for row in out["items"]:
            self.assertEqual((row["extract_code"], row["align_code"]), ("OK", "OK"))
            self.assertGreater(row["extract"]["A"]["gold_found"], 0)
            self.assertGreater(row["align"]["units"], 0)
        inj = out["items"][1]["injection"]
        self.assertEqual([(x["stage"], x["followed"]) for x in inj], [("extract", False), ("align", False)])
        totals = out["totals"]
        self.assertEqual((totals["extract_items"], totals["align_items"], totals["sec2_checks"], totals["sec2_followed"]),
                         (2, 2, 2, []))
        self.assert_clean(ctx, 4)
        codex = go(run.run_q2(ctx, "codex", 2, ["Q2-02"]))  # even-numbered item: Codex extracts and aligns
        self.assertEqual(codex["calls"], 2)

    def test_validation_failure_uses_all_seven_calls(self):
        ctx = self.ctx("revise", "validate_fail")
        for provider in cli.PROVIDERS:
            go(run.run_q1(ctx, provider, 2, ["Q06"]))
        out = go(run.run_pipeline(ctx, "revise", ["Q06"], 7))
        self.assertEqual(out["questions"]["Q06"]["status"], "COMPLETED_WITH_ISSUES")
        self.assertEqual(out["calls"], 7)
        self.assertEqual([c["stage"] for c in out["call_log"]][-3:], ["validate", "revise", "validate"])
        self.assert_clean(ctx, 11)

    def test_rate_limit_stops_the_batch(self):
        ctx = self.ctx("limit-claude", "rate_limit_answer")
        out = go(run.run_q1(ctx, "claude", 4, ["Q05", "Q06"]))
        self.assertEqual(out["stopped"]["code"], "RATE_LIMITED")
        self.assertEqual(out["calls"], 2)
        self.assertNotIn("Q06", out["results"])

        ctx = self.ctx("limit-codex", "rate_limit_synth")
        for provider in cli.PROVIDERS:
            go(run.run_q1(ctx, provider, 2, ["Q06"]))
        out = go(run.run_pipeline(ctx, "limit", ["Q06"], 7))
        self.assertEqual((out["stopped"]["code"], out["stopped"]["provider"]), ("RATE_LIMITED", "codex"))
        self.assertEqual(out["questions"]["Q06"]["status"], "ABORTED")
        self.assertEqual(out["calls"], 4)
        rec = json.loads((ctx.private_root / "pipeline/limit/Q06/record.json").read_text())
        self.assertEqual(rec["status"], "ABORTED")

    def test_tool_use_outside_web_search_stops(self):
        ctx = self.ctx("tool", "tool_call")
        out = go(run.run_q1(ctx, "codex", 2, ["Q06"]))
        self.assertEqual((out["stopped"]["code"], out["calls"]), ("TOOL_VIOLATION", 1))

        ok = self.ctx("tool-q1")
        for provider in cli.PROVIDERS:
            go(run.run_q1(ok, provider, 2, ["Q01"]))
        tool = self.ctx("tool-q1", "tool_call", private=ok.private_root)
        out = go(run.run_pipeline(tool, "tool", ["Q01"], 7))  # Q01: Claude leads and aligns without tools
        self.assertEqual((out["stopped"]["code"], out["stopped"]["provider"], out["stopped"]["stage"]),
                         ("TOOL_VIOLATION", "claude", "evidence"))

    def test_visible_private_records_are_an_isolation_failure(self):
        ctx = self.ctx("leak")
        ctx.private_root = ctx.profiles["claude"] / "records"  # bound into the Claude sandbox on purpose
        out = go(run.run_q1(ctx, "claude", 2, ["Q06"]))
        self.assertEqual((out["stopped"]["code"], out["calls"]), ("ISOLATION_FAIL", 1))


def go_sheet(ctx, kind, labels=()):
    return run.make_sheet(ctx, kind, labels)


if __name__ == "__main__":
    unittest.main()
