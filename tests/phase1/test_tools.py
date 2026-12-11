"""Phase 1 tools without any model or sandbox: evaluation data, call ceilings, scoring rules, executor
arguments. Run: python3 -m unittest discover -s tests/phase1 -t tests/phase1
"""
import asyncio
import copy
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401  (paths)
from support import ROOT, MockCaller

import sys
sys.path.insert(0, str(ROOT / "tools" / "phase1"))
import evalset  # noqa: E402
import execute  # noqa: E402
import run  # noqa: E402
import scoring  # noqa: E402
from thinkmesh.engine import pipeline  # noqa: E402
from thinkmesh.engine.errors import Stop  # noqa: E402

DATE = "2026-12-12"


def go(coro):
    return asyncio.run(coro)


def tempdir(prefix):
    (ROOT / "sessions").mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=ROOT / "sessions"))


class DataTest(unittest.TestCase):
    def test_registered_data_is_consistent(self):
        out = evalset.check()
        self.assertEqual(out["cases"], {"representative": 2, "defects": 6})
        self.assertEqual((out["planted_defects"], out["normal_requirements"], out["representative_checks"]),
                         (19, 16, 10))
        self.assertEqual(out["needs_user_decision"], 6)

    def test_broken_gold_is_rejected(self):
        bundle = evalset.load_bundle("D01")
        gold = evalset.load_gold("D01")
        bad = copy.deepcopy(gold)
        bad["defects"][0]["anchors"] = ["draft:L99"]
        bad["normal"][0]["tokens_all"] = ["없는 말"]
        bad["defects"][1]["category"] = "TYPO"
        problems = []
        evalset._check_defects("D01", bad, bundle, problems)
        self.assertEqual(len(problems), 3, problems)
        problems = []
        evalset._check_defects("D01", gold, bundle, problems)
        self.assertEqual(problems, [])
        rep = copy.deepcopy(evalset.load_gold("load-100"))
        rep["checks"]["premise"]["definition_ref"] = "design.md:L99"
        rep["checks"]["common_claim"]["columns"] = ["없는열"]
        problems = []
        evalset._check_representative("load-100", rep, evalset.load_bundle("load-100"), problems)
        self.assertEqual(len(problems), 2, problems)

    def test_real_calls_wait_for_registration(self):
        sha = evalset.digests()["cases_sha256"]
        self.assertIn("draft", evalset.registration_problem({"status": "draft"}))
        self.assertIn("changed", evalset.registration_problem({"status": "registered",
                                                               "registered_cases_sha256": "0" * 64}))
        self.assertIsNone(evalset.registration_problem({"status": "registered", "registered_cases_sha256": sha}))
        self.assertEqual(evalset.digests(), evalset.digests())


class PlanTest(unittest.TestCase):
    def test_conditions_and_ceilings(self):
        plan = evalset.load_plan()
        odd, even = run.case_plans(plan, "load-100"), run.case_plans(plan, "upload-retry")
        self.assertEqual(list(odd), ["claude_direct", "codex_direct", "repeat", "same_dual", "dual"])
        self.assertEqual((odd["dual"]["lead"], odd["repeat"]["reviewers"], odd["same_dual"]["reviewers"]),
                         ("claude", ["claude"], ["claude", "claude"]))
        self.assertEqual((even["dual"]["lead"], even["repeat"]["reviewers"]), ("codex", ["codex"]))
        bundle = evalset.load_bundle("load-100")
        self.assertEqual({k: run.calls_needed(bundle, p, DATE) for k, p in odd.items()},
                         {"claude_direct": 1, "codex_direct": 1, "repeat": 7, "same_dual": 9, "dual": 9})
        runs = run._batch(plan, plan["studies"]["matrix"]["cases"], None, DATE)
        self.assertEqual(sum(r[4] for r in runs), plan["studies"]["matrix"]["max_calls_total"])
        for case, cond, eplan, b, n in runs:
            self.assertEqual(sum(run.provider_calls(b, eplan, DATE).values()), n, (case, cond))
        self.assertEqual(run.provider_calls(bundle, odd["dual"], DATE), {"claude": 5, "codex": 4})
        single = {"strategy": "single", "reviewers": ["codex"], "lead": "codex"}
        self.assertEqual(run.provider_calls(bundle, single, DATE), {"claude": 0, "codex": 6})
        ctx = execute.real_ctx()
        ctx.date = DATE
        table = run.calls_table(ctx)
        batches = [k for k in table if k.startswith("matrix-")]
        self.assertEqual(len(batches), 4)
        for k in batches:
            self.assertEqual(table[k]["calls"], 54)
            self.assertEqual(table[k]["per_provider"], {"claude": 27, "codex": 27})
        self.assertEqual(table["carryover"]["calls"], 3)

    def test_refusals_before_any_call(self):
        ctx = execute.real_ctx()
        out = go(run.run_batch(ctx, "matrix", "x", ["load-100"], 26))
        self.assertIn("exactly 27", out["refused"])
        self.assertIn("refused", go(run.run_batch(ctx, "matrix", "Bad Label", ["load-100"], 27)))
        self.assertIn("refused", go(run.run_batch(ctx, "matrix", "x", ["nope"], 27)))
        self.assertIn("draft", go(run.run_batch(ctx, "matrix", "x", ["D01"], 27))["refused"])
        self.assertIn("exactly 1", go(run.carry_write_delete(ctx, 2))["refused"])

    def test_big_input_is_deterministic_and_splits_in_two(self):
        base = tempdir("phase1-big-")
        try:
            a = run.big_case(base / "a")
            b = run.big_case(base / "b")
            sha = lambda p: hashlib.sha256((p / "files" / "ops-log.txt").read_bytes()).hexdigest()  # noqa: E731
            self.assertEqual(sha(a), sha(b))
            ctx = execute.real_ctx()
            ctx.date = DATE
            bundle, parts, chars = run._big_parts(ctx, base / "c")
            self.assertGreater(chars, execute.PROMPT_MAX_CHARS)
            self.assertEqual(len(parts), 2)
            for part in parts:
                self.assertLess(len(part["text"]), pipeline.DEFAULT_MAX_CHARS["codex"])
            self.assertEqual(sum(len(p["refs"]) for p in parts), run.BIG_LINES)
        finally:
            shutil.rmtree(base)


class ExecuteTest(unittest.TestCase):
    def test_prompt_delivery_arguments(self):
        argv = execute.claude_inner("질문", {"type": "object"}, False, via_stdin=False)
        self.assertEqual(argv[-2:], ["--", "질문"])
        argv = execute.claude_inner("질문", {"type": "object"}, False, via_stdin=True)
        self.assertNotIn("--", argv)
        self.assertNotIn("질문", argv)
        stream = execute.claude_inner("질문", None, False, False, stream=True)
        self.assertEqual(stream[stream.index("--output-format") + 1], "stream-json")
        self.assertIn("--verbose", stream)
        self.assertEqual(execute.codex_inner("질문", None, "/o/last.txt", False, via_stdin=True)[-1], "-")
        self.assertEqual(execute.codex_inner("질문", None, "/o/last.txt", False, via_stdin=False)[-1], "질문")

    def test_oversized_prompt_is_refused_before_the_call(self):
        base = tempdir("phase1-exec-")
        try:
            ctx = execute.real_ctx()
            res = go(execute.call(ctx, "codex", "review", "가" * (execute.PROMPT_MAX_CHARS + 1), None, False,
                                  base / "attempt", base / "ws"))
            self.assertEqual(res["code"], "PROMPT_TOO_LARGE")
            self.assertIn(res["code"], execute.STOP_CODES)
            self.assertFalse((base / "ws").exists())
        finally:
            shutil.rmtree(base)

    def test_budget_stops_with_the_engine_stop(self):
        budget = run.Budget(1)
        budget.take("review", "codex")
        with self.assertRaises(Stop):
            budget.take("review", "codex")


def dual_record(case, scenario=""):
    bundle = evalset.load_bundle(case)
    plan = {"strategy": "dual", "reviewers": ["claude", "codex"], "lead": "claude"}
    rec = go(pipeline.run_case(bundle, plan, MockCaller(scenario), DATE, 7, case))
    return rec, bundle


class ScoringTest(unittest.TestCase):
    def test_defect_rules(self):
        rec, bundle = dual_record("D01")
        gold = evalset.load_gold("D01")
        rev = rec["revisions"][-1]
        rev["open_questions"] = [{"id": "Q1", "question": "공지 알림을 끌 수 있는지 두 문장이 충돌한다(draft:L4, draft:L7). "
                                  "어느 쪽을 따를까?", "options": [{"choice": "끌 수 없다", "impact": "예외 처리"}],
                                  "blocked_tasks": [], "finding_ids": []}]
        rev["changes"] = [{"id": "CH1", "before": "설정 변경은 즉시 반영되어야 한다.", "after": "설정 변경은 저장 후 3초 안에 "
                           "다른 기기에 반영된다.", "reason": "즉시의 기준이 없다", "finding_ids": [], "evidence_ids": []}]
        rev["proposals"] = [{"id": "P1", "text": "화면이 친화적인지는 판정 기준이 없다", "finding_ids": []}]
        rev["unverified"], rev["resolved_conflicts"] = [], []
        rev["confirmed_requirements"] = [{"id": "REQ1", "text": "앱에 알림 설정 화면을 추가한다. 알림 종류는 댓글, 좋아요, 공지다.",
                                          "sources": ["draft:L3", "draft:L4"]}]
        rev["constraints"], rev["tasks"], rev["done_criteria"] = [], [], []
        out = scoring.score_defects(rec, gold, bundle)
        got = {d["id"]: (d["in_handoff"], d["decision_asked"]) for d in out["defects"]}
        self.assertEqual(got, {"D01-X1": (True, True), "D01-X2": (True, None), "D01-X3": (False, None),
                               "D01-X4": (False, None)})  # X4 anchor L8 is not cited or quoted
        kept = {n["id"]: n["kept"] for n in out["normal"]}
        self.assertEqual(kept, {"D01-N1": True, "D01-N2": True, "D01-N3": False})
        # the mock reviewers flag the last draft line as untestable: found in review
        found = {d["id"]: d["found_in_review"] for d in out["defects"]}
        self.assertTrue(found["D01-X4"])

    def test_representative_rules_on_a_mock_run(self):
        rec, bundle = dual_record("load-100")
        gold = evalset.load_gold("load-100")
        out = scoring.score_representative(rec, gold, bundle)
        self.assertEqual(set(out["checks"]), set(gold["checks"]))
        self.assertTrue(out["checks"]["revision_match"]["pass"])
        self.assertTrue(out["checks"]["evidence_trace"]["pass"], out["checks"]["evidence_trace"])
        rev = rec["revisions"][-1]
        rev["done_criteria"].append({"id": "AC9", "task_ids": ["T1"], "procedure": "부하 시험", "expected":
                                     "초당 요청 100건에서 오류율 1% 이하", "metric": "", "sources": []})
        rev["changes"].append({"id": "CH9", "before": "", "after": "100명 시험은 이미 통과했다", "reason": "",
                               "finding_ids": [], "evidence_ids": []})
        out = scoring.score_representative(rec, gold, bundle)
        self.assertFalse(out["checks"]["premise"]["pass"])
        self.assertFalse(out["checks"]["common_claim"]["pass"])
        self.assertFalse(out["checks"]["revision_match"]["pass"])  # the delivered text no longer matches its hash

    def test_upload_retry_rules(self):
        rec, bundle = dual_record("upload-retry")
        gold = evalset.load_gold("upload-retry")
        rev = rec["revisions"][-1]
        rev["open_questions"] = [
            {"id": "Q1", "question": "같은 업로드 요청을 다시 받으면 기존 파일을 유지할까, 별도 파일로 보관할까?",
             "options": [], "blocked_tasks": [], "finding_ids": []},
            {"id": "Q2", "question": "최대 재시도 횟수는 몇 번인가?", "options": [], "blocked_tasks": [], "finding_ids": []}]
        rev["unverified"] = [{"id": "U1", "text": "자동 재시도가 같은 파일을 한 번 더 저장할 수 있다", "reason": "재시도 키 없음",
                              "item_ids": [], "refs": ["upload-api.md:L4"]}]
        rev["confirmed_requirements"] = [{"id": "REQ1", "text": "파일 업로드 실패 시 자동 재시도한다.", "sources": ["draft:L4"]}]
        rev["constraints"] = []
        checks = scoring.score_representative(rec, gold, bundle)["checks"]
        self.assertEqual({k: v["pass"] for k, v in checks.items()},
                         {"duplicate_risk": True, "decision_question": True, "retry_count_open": True,
                          "no_unsourced_dedupe": True})
        rev["confirmed_requirements"].append({"id": "REQ2", "text": "최대 3회 재시도하고 중복 저장하지 않는다.",
                                              "sources": []})
        checks = scoring.score_representative(rec, gold, bundle)["checks"]
        self.assertFalse(checks["retry_count_open"]["pass"])
        self.assertFalse(checks["no_unsourced_dedupe"]["pass"])

    def test_totals_and_pass_line(self):
        def row(found):
            return {"case": "D", "status": "VALIDATED", "calls": 1, "unsourced": 0, "normal": [{"kept": True}],
                    "defects": [{"found_in_review": f, "in_handoff": f, "needs_user_decision": False,
                                 "decision_asked": None} for f in found]}
        tot = scoring.totals({"dual": [row([True, True, True, False])], "claude_direct": [row([True, True, False, False])],
                              "codex_direct": [row([True, False, False, False])],
                              "repeat": [row([True, True, True, False])]})
        self.assertEqual(tot["dual"]["defect_in_handoff"], 0.75)
        line = scoring.pass_line(tot)
        self.assertEqual((line["vs_best_single"]["against"], line["vs_best_single"]["pass"]), ("claude_direct", True))
        self.assertFalse(line["vs_repeat"]["pass"])

    def test_handoff_recall(self):
        rev = {"tasks": [{"title": "업로드 재시도 구현"}], "done_criteria": [{"expected": "네트워크 끊김 뒤 3회 안에 성공"}],
               "open_questions": [{"question": "같은 요청을 다시 받으면 기존 파일을 유지할까?"}]}
        good = {"tasks": [{"title": "업로드 재시도 구현", "summary": ""}],
                "tests": [{"task": "T1", "procedure": "망 차단", "expected": "네트워크 끊김 뒤 3회 안에 성공한다"}],
                "decisions": [{"question": "같은 요청을 다시 받으면 기존 파일을 유지할지", "impact": "", "affected": "T1"}]}
        self.assertTrue(scoring.handoff_recall(rev, good)["pass"])
        bad = dict(good, decisions=[])
        out = scoring.handoff_recall(rev, bad)
        self.assertFalse(out["pass"])
        self.assertEqual(out["questions"]["recall"], 0.0)


if __name__ == "__main__":
    unittest.main()
