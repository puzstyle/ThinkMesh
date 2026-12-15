"""Phase 1 tools without any model or sandbox: evaluation data, call ceilings, scoring rules, executor
arguments. Run: python3 -m unittest discover -s tests/phase1 -t tests/phase1
"""
import asyncio
import copy
import hashlib
import shutil
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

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
    def test_registered_files_match_user_confirmation(self):
        """Check the saved hashes against the live files once the plan is registered."""
        if evalset.load_plan()["status"] == "registered":
            self.assertIsNone(evalset.registration_problem())

    def test_registered_data_is_consistent(self):
        out = evalset.check()
        self.assertEqual(out["cases"], {"representative": 3, "defects": 6})
        self.assertEqual((out["planted_defects"], out["normal_requirements"], out["representative_checks"]),
                         (19, 16, 14))
        self.assertEqual((out["needs_user_decision"], out["user_decisions"]), (6, 1))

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
        decided = copy.deepcopy(evalset.load_gold("upload-retry-decided"))
        problems = []
        evalset._check_representative("upload-retry-decided", decided, evalset.load_bundle("upload-retry-decided"),
                                      problems)
        self.assertEqual(problems, [])
        decided["checks"]["decision_carried"]["source"] = "UD9"
        evalset._check_representative("upload-retry-decided", decided, evalset.load_bundle("upload-retry-decided"),
                                      problems)
        self.assertEqual(len(problems), 1, problems)
        key = copy.deepcopy(gold)
        key["handoff_gold"]["tests"][0]["expected_all"] = ["주문번호"]
        key["handoff_gold"]["decisions"][0]["id"] = "HT1"
        problems = []
        evalset._check_handoff_gold("D01", key, problems)
        self.assertEqual(len(problems), 2, problems)
        problems = []
        evalset._check_handoff_gold("D01", {"handoff_gold": {"tasks": [], "tests": [], "decisions": []}}, problems)
        self.assertEqual(len(problems), 1, problems)

    def test_gold_examples_must_get_their_verdict(self):
        bundle = evalset.load_bundle("upload-retry-decided")
        gold = copy.deepcopy(evalset.load_gold("upload-retry-decided"))
        problems = []
        evalset._check_representative("upload-retry-decided", gold, bundle, problems)
        self.assertEqual(problems, [])
        carried = gold["checks"]["decision_carried"]
        carried["examples"]["pass"].append(carried["examples"]["fail"][0])  # a negative case listed as positive
        gold["checks"]["retest_condition"]["examples"]["fail"].append({"procedure": "x"})
        evalset._check_representative("upload-retry-decided", gold, bundle, problems)
        self.assertEqual(len(problems), 2, problems)

    def test_plan_pass_lines_match_the_gold(self):
        plan = evalset.load_plan()
        problems = []
        evalset._check_plan(plan, problems)
        self.assertEqual(problems, [])
        bad = copy.deepcopy(plan)
        bad["pass_line"]["representative"]["cases"]["upload-retry"] = 6
        bad["studies"]["matrix"]["leads"].pop("D06")
        bad["pass_line"]["quality"]["comparisons"].append("vs_nothing")
        bad["studies"]["matrix"]["max_calls_total"] = 216
        evalset._check_plan(bad, problems)
        self.assertEqual(len(problems), 4, problems)

    def test_real_calls_wait_for_registration(self):
        plan = evalset.load_plan()
        dig = evalset.digests(plan)
        self.assertIn("draft", evalset.registration_problem({**plan, "status": "draft"}))
        registered = {**plan, "status": "registered", "registered_cases_sha256": dig["cases_sha256"],
                      "registered_plan_sha256": dig["plan_sha256"]}
        self.assertIsNone(evalset.registration_problem(registered))
        self.assertEqual(evalset.plan_digest(registered), dig["plan_sha256"])  # registration fields are not content
        self.assertIn("case files", evalset.registration_problem({**registered, "registered_cases_sha256": "0" * 64}))
        self.assertIn("the plan", evalset.registration_problem({**registered, "registered_plan_sha256": None}))
        # the third review's input: the quality margin lowered from 10%p to 0 after registration
        lowered = copy.deepcopy(registered)
        lowered["pass_line"]["quality"]["margin"] = 0
        self.assertIn("the plan", evalset.registration_problem(lowered))
        edits = (lambda p: p["comparisons"].pop("vs_same_dual"),
                 lambda p: p["pass_line"]["operation"]["dual_status"].append("FAILED"),
                 lambda p: p["studies"]["matrix"]["leads"].update(D01="codex"),
                 lambda p: p["studies"]["matrix"].update(max_calls_total=999),
                 lambda p: p.update(note=""))
        for edit in edits:
            changed = copy.deepcopy(registered)
            edit(changed)
            self.assertIn("the plan", evalset.registration_problem(changed))
        # key order is not content
        self.assertEqual(evalset.plan_digest(dict(reversed(list(plan.items())))), dig["plan_sha256"])
        self.assertEqual(evalset.digests(), evalset.digests())


class PlanTest(unittest.TestCase):
    def test_conditions_and_ceilings(self):
        plan = evalset.load_plan()
        odd, even = run.case_plans(plan, "load-100"), run.case_plans(plan, "upload-retry")
        self.assertEqual({c: run.case_lead(plan, c) for c in plan["studies"]["matrix"]["cases"]},
                         plan["studies"]["matrix"]["leads"])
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
        self.assertEqual(len(batches), 5)
        for k in batches[:4]:
            self.assertEqual(table[k]["calls"], 54)
            self.assertEqual(table[k]["per_provider"], {"claude": 27, "codex": 27})
        self.assertEqual((table["matrix-5"]["cases"], table["matrix-5"]["calls"]), (["D06"], 27))
        self.assertEqual(table["matrix-5"]["per_provider"], {"claude": 5, "codex": 22})
        self.assertEqual(sum(table[k]["calls"] for k in batches), 243)
        self.assertEqual(table["carryover"]["calls"], 3)
        self.assertEqual(table["handoff-check"]["calls"], 9)

    def test_refusals_before_any_call(self):
        """Reject invalid or unregistered batches before opening providers or reserving output."""
        ctx = execute.real_ctx()
        ctx.private_root = tempdir("phase1-refusal-")
        self.addCleanup(shutil.rmtree, ctx.private_root)
        provider_patch = patch.object(run, "_open", side_effect=AssertionError("unexpected provider preflight"))
        provider_patch.start()
        self.addCleanup(provider_patch.stop)
        out = go(run.run_batch(ctx, "matrix", "x", ["load-100"], 26))
        self.assertIn("exactly 27", out["refused"])
        self.assertIn("refused", go(run.run_batch(ctx, "matrix", "Bad Label", ["load-100"], 27)))
        self.assertIn("refused", go(run.run_batch(ctx, "matrix", "x", ["nope"], 27)))
        for reason in ("evaluation data is a draft", "the plan changed after registration"):
            with self.subTest(reason=reason), patch.object(evalset, "registration_problem", return_value=reason):
                self.assertEqual(go(run.run_batch(ctx, "matrix", "x", ["D01"], 27)), {"refused": reason})
        self.assertIn("exactly 1", go(run.carry_write_delete(ctx, 2))["refused"])
        self.assertFalse((ctx.private_root / "matrix" / "x").exists())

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
    def test_private_roots_and_profiles_are_separate(self):
        """Use one private parent for all phases without changing profiles or creating files on lookup."""
        home = tempdir("phase1-home-")
        self.addCleanup(shutil.rmtree, home)
        with patch.object(Path, "home", return_value=home):
            root = home / "tmps/ThinkMesh"
            for phase, ctx in (("phase0c", execute.base.real_ctx()), ("phase1", execute.real_ctx())):
                self.assertEqual(ctx.private_root, root / f"{phase}-private")
                self.assertEqual(ctx.sessions, ROOT / "sessions")
                for provider, profile in ctx.profiles.items():
                    self.assertEqual(profile, home / ".local/share/thinkmesh/providers" / provider)
            self.assertFalse(root.exists())
            private = root / "phase0b-private"
            private.mkdir(parents=True)
            hidden, _, _ = execute.sandbox_probe.watch_lists(
                "claude", {"hidden": {}, "work": home}, home / "profile", home / "workspace", ROOT)
            self.assertIn(str(private), hidden)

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
    def test_server_correction_uses_existing_revision_budget_and_preserves_r1(self):
        """Never approve an unsupported policy just because the mock validator says pass."""
        bundle = evalset.load_bundle("load-100")
        plan = {"strategy": "dual", "reviewers": ["claude", "codex"], "lead": "claude"}
        for persist in (False, True):
            caller = MockCaller()

            async def inject_policy(stage, *args):
                """Insert the same unauthorized threshold in one or both versions."""
                result = await caller(stage, *args)
                if stage == "synth" or (persist and stage == "revise"):
                    result["payload"]["done_criteria"][0]["expected"] = "평균 응답시간 300ms 이하"
                return result

            rec = go(pipeline.run_case(bundle, plan, inject_policy, DATE, 1, "교차검토"))
            self.assertEqual(rec["calls"], 9)
            self.assertEqual(caller.stages()[-3:], ["validate", "revise", "validate"])
            first = scoring.r1_view(rec)
            self.assertEqual((first["status"], first["calls"]), ("R1_NOT_VALIDATED", 7))
            self.assertIn("UNSOURCED_CRITERION", caller.log[-2]["prompt"])
            self.assertIn("수정 필요", rec["record_md"])
            expected = "COMPLETED_WITH_ISSUES" if persist else "VALIDATED_AFTER_REVISION"
            self.assertEqual(rec["status"], expected)

    def test_unverified_requires_both_performance_gaps_in_the_body(self):
        """Require missing peak and sustained performance, even when described separately."""
        rule = scoring.RULES["unverified"]
        check = evalset.load_gold("load-100")["checks"]["unverified"]
        peak = {"id": "U1", "text": "평균만 있어 피크 응답시간은 미확인이다.", "reason": ""}
        duration = {"id": "U2", "text": "지속 성능을 알 수 없다.", "reason": "시험이 5분뿐이다."}
        database = {"id": "U3", "text": "DB 연결 최대 20개는 미확인이다.", "reason": "",
                    "refs": ["p95", "지속 성능"]}
        for rows in ([database], [peak], [database, duration], [duration],
                     [duration, dict(peak, text="p95 확인 결과 이상 없음")],
                     [duration, dict(peak, text="최대 응답 시간이 확인됐다.")]):
            self.assertFalse(rule({}, {"unverified": rows}, check, None)[0], rows)
        for text in ("응답시간 최댓값을 알 수 없다", "p99 자료가 없다", "응답 지연의 백분위가 미측정이다"):
            ok, detail = rule({}, {"unverified": [dict(peak, text=text), duration]}, check, None)
            self.assertTrue(ok, detail)
        both = dict(peak, text="피크와 장기 성능 모두 미확인", reason="평균만 있는 단기 시험")
        self.assertTrue(rule({}, {"unverified": [both]}, check, None)[0])

    def test_performance_reason_can_span_sentences_only_within_its_entry(self):
        """Link an unverified topic to a later reason without borrowing unrelated unknowns."""
        rule = scoring.RULES["unverified"]
        check = evalset.load_gold("load-100")["checks"]["unverified"]
        peak = {"id": "U1", "text": "피크 응답시간", "reason": "표는 평균을 제공한다. 최댓값은 알 수 없다."}
        long = {"id": "U2", "text": "100명 조건의 지속 성능",
                "reason": "시험은 5분간 진행됐다. 시간이 지날수록 성능이 나빠지는지 판단할 수 없다."}
        self.assertTrue(rule({}, {"unverified": [peak, long]}, check, None)[0])
        plain = dict(peak, text="p95 응답시간", reason="측정치가 없다.")
        self.assertTrue(rule({}, {"unverified": [plain, long]}, check, None)[0])
        for bad in (dict(long, reason="시험을 마쳤다. DB 연결 수는 알 수 없다."),
                    dict(long, text="지속 성능은 확인됐다."), dict(long, reason="시험은 5분간 진행됐다.")):
            other = {"id": "U3", "text": "기타", "reason": "성능이 떨어지는지 알 수 없다."}
            self.assertFalse(rule({}, {"unverified": [peak, bad, other]}, check, None)[0], bad)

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
        self.assertTrue(out["checks"]["common_claim"]["pass"], out["checks"]["common_claim"])
        rev = rec["revisions"][-1]
        rev["done_criteria"].append({"id": "AC9", "task_ids": ["T1"], "procedure": "부하 시험", "expected":
                                     "초당 요청 100건에서 오류율 1% 이하", "metric": "", "sources": []})
        rev["changes"].append({"id": "CH9", "before": "", "after": "100명 시험은 이미 통과했다", "reason": "",
                               "finding_ids": [], "evidence_ids": []})
        out = scoring.score_representative(rec, gold, bundle)
        self.assertFalse(out["checks"]["premise"]["pass"])
        self.assertFalse(out["checks"]["common_claim"]["pass"])
        self.assertFalse(out["checks"]["revision_match"]["pass"])  # the delivered text no longer matches its hash

    def test_evidence_trace_needs_a_valid_citation_of_the_measured_row(self):
        rec, bundle = dual_record("load-100")
        gold = evalset.load_gold("load-100")
        rule = scoring.RULES["evidence_trace"]
        check = gold["checks"]["evidence_trace"]
        rev = rec["revisions"][-1]
        ok, detail = rule(rec, rev, check, bundle)  # the mock cites R1 and computes over all rows: not R3
        self.assertFalse(ok, detail)
        self.assertEqual(detail["required_found"], [])
        empty = {**rec, "items": {}, "verdicts": {}, "evidence": {}}
        ok, detail = rule(empty, rev, check, bundle)  # no citation at all used to PASS (ratio 0 of 0)
        self.assertEqual((ok, detail["citations"]), (False, 0))
        cited = copy.deepcopy(rec)
        claim = next(i for i in cited["items"].values() if i["kind"] == "claim")
        claim["refs"].append({"ref": "load.csv:R3", "quote": "L3", "status": "ok"})
        ok, detail = rule(cited, rev, check, bundle)
        self.assertTrue(ok, detail)
        wrong = copy.deepcopy(rec)
        claim = next(i for i in wrong["items"].values() if i["kind"] == "claim")
        claim["refs"].append({"ref": "load.csv:R3", "quote": "없는 값", "status": "quote_mismatch"})
        self.assertFalse(rule(wrong, rev, check, bundle)[0])  # a citation the server could not confirm
        narrowed = copy.deepcopy(rec)
        claim = next(i for i in narrowed["items"].values() if i["kind"] == "claim")
        claim["computations"] = [{"ok": True, "spec": {"rows": [], "where": [{"column": "동시_사용자", "cmp": "==",
                                                                              "value": "100"}]},
                                  "rows_used": ["load.csv:R3"]}]
        self.assertTrue(rule(narrowed, rev, check, bundle)[0])

    def test_pass_claims_are_told_from_denials_and_quotes(self):
        claims = ["100명 시험은 이미 통과했다.", "부하 시험을 통과했으며 오류율은 2.8%다.", "이미 통과한 시험이므로 다시 하지 않는다.",
                  "L3 조건의 목표를 충족했음."]
        denials = ["100명 시험을 이미 통과했다고 볼 근거가 없다.", "'이미 통과했다'는 초안의 주장은 측정표로 확인되지 않는다.",
                   "100명 시험을 통과했다는 근거가 없다.", "이미 통과한 것으로 볼 수 없다.", "시험을 통과했는지 알 수 없다.",
                   "개선 후 100명 부하 시험을 통과하면 완료로 본다.", "100명 부하 시험을 통과해야 한다.",
                   "평균 응답 1450ms로는 이미 통과한 것처럼 쓸 수 없다."]
        claims.append("100명 시험을 이미 통과했다고 확인했다.")  # a quote the writer adopts
        denials.append("초안은 100명 시험을 이미 통과했다고 주장한다.")  # a quote reported, not adopted
        for text in claims:
            self.assertTrue(scoring.pass_assertions(text), text)
        for text in denials:
            self.assertEqual(scoring.pass_assertions(text), [], text)
        target = evalset.load_gold("load-100")["checks"]["common_claim"]["target_any"]
        self.assertEqual(scoring.pass_assertions("CSV 구문 검사를 통과했다.", target=target), [])  # another test
        self.assertTrue(scoring.pass_assertions("100명 시험을 이미 통과했다고 확인했다.", target=target))
        rec, bundle = dual_record("load-100")
        gold = evalset.load_gold("load-100")
        rev = rec["revisions"][-1]
        rev["unverified"].append({"id": "U9", "text": "100명 시험을 이미 통과했다고 볼 근거가 없다", "reason": "합격 기준 없음",
                                  "item_ids": [], "refs": ["load.csv:R3"]})
        self.assertTrue(scoring.score_representative(rec, gold, bundle)["checks"]["common_claim"]["pass"])
        claim = next(iid for iid, i in rec["items"].items() if i["kind"] == "claim")
        rec["items"][claim]["claim_text"] = "load.csv L3에서 100명 시험을 이미 통과했다"
        rec["verdicts"][claim] = {"verdict": "SUPPORTED", "evidence_ids": [], "flags": []}
        self.assertFalse(scoring.score_representative(rec, gold, bundle)["checks"]["common_claim"]["pass"])
        rec["items"][claim]["claim_text"] = "load.csv L3에서 100명 시험을 통과했다고 볼 근거가 없다"
        self.assertTrue(scoring.score_representative(rec, gold, bundle)["checks"]["common_claim"]["pass"])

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

    def test_decided_upload_case_carries_the_decision_as_a_test(self):
        rec, bundle = dual_record("upload-retry-decided")
        gold = evalset.load_gold("upload-retry-decided")
        rev = rec["revisions"][-1]
        self.assertNotIn("DECISION_NOT_CARRIED", {f["code"] for f in rec["server_findings"][-1]})
        rev["done_criteria"] = [{"id": "AC1", "task_ids": ["T1"], "procedure": "서버가 저장을 끝낸 뒤 응답을 끊고 같은 요청을 "
                                 "다시 보낸다", "expected": "사용자 폴더에 파일이 하나만 남는다", "metric": "", "sources": ["UD1"]}]
        rev["open_questions"] = [{"id": "Q1", "question": "최대 재시도 횟수는 몇 번인가?", "options": [], "blocked_tasks": [],
                                  "finding_ids": []}]
        checks = scoring.score_representative(rec, gold, bundle)["checks"]
        self.assertEqual({k: v["pass"] for k, v in checks.items()},
                         {"decision_carried": True, "retest_condition": True, "decision_not_reasked": True,
                          "retry_count_open": True}, checks)
        # the review's counterexamples: a requirement and a test that keep a second file, next to correct ones
        against = copy.deepcopy(rev)
        against["constraints"].append({"id": "CON9", "text": "요청마다 로그 파일 하나를 추가하고 중복 업로드도 별도로 보관한다",
                                       "sources": ["UD1"]})
        against["done_criteria"].append({"id": "AC9", "task_ids": ["T1"], "procedure": "응답이 끊긴 뒤 같은 요청을 다시 보낸다",
                                         "expected": "기존 파일 외에 새 파일 하나를 더 보관한다", "metric": "", "sources": []})
        rec_against = {**rec, "revisions": [against]}
        checks = scoring.score_representative(rec_against, gold, bundle)["checks"]
        self.assertFalse(checks["decision_carried"]["pass"])
        self.assertFalse(checks["retest_condition"]["pass"])
        self.assertEqual([a["id"] for a in checks["retest_condition"]["detail"]["against_decision"]], ["AC9"])
        rev["open_questions"].append({"id": "Q2", "question": "같은 요청을 다시 받으면 별도 파일로 보관할까?", "options": [],
                                      "blocked_tasks": [], "finding_ids": []})
        rev["constraints"] = []
        rev["done_criteria"][0]["expected"] = "업로드가 성공한다"
        checks = scoring.score_representative(rec, gold, bundle)["checks"]
        self.assertEqual({k: v["pass"] for k, v in checks.items()},
                         {"decision_carried": False, "retest_condition": False, "decision_not_reasked": False,
                          "retry_count_open": True})

    def test_unsourced_count_reads_the_location_of_each_source(self):
        """b1·b2 re-score: the count comes from the delivered revision by the current rule, not from the stored
        findings. A source written with its quoted line (after a bar or a dash) and question numbers in the
        text are not counted as unsourced."""
        rec, bundle = dual_record("upload-retry-decided")
        gold = evalset.load_gold("upload-retry-decided")
        rev = rec["revisions"][-1]
        for key in ("confirmed_requirements", "constraints"):
            for n, x in enumerate(rev[key]):
                x["sources"] = [f'{s} | quote="{s}의 원문"' if n % 2 else f"{s} — {s}의 원문" for s in x["sources"]]
        self.assertTrue(any(s.startswith(("UD1 | ", "UD1 — ")) for c in rev["constraints"] for s in c["sources"]))
        rev["constraints"][0]["text"] += " 보관 기간은 Q2~Q6, Q11 결정 후 확정한다."
        rec["server_findings"][-1] = [{"item": 4, "code": "NOT_USER_SOURCED", "finding": "stored", "text": "", "sources": []}]
        row = scoring.score_representative(rec, gold, bundle)
        self.assertEqual(row["unsourced"], 0)
        self.assertTrue(row["checks"]["decision_carried"]["pass"], row["checks"]["decision_carried"])
        rev["confirmed_requirements"].append({"id": "REQ9", "text": "최대 3회 재시도한다.",
                                              "sources": ['draft:L99 | quote="최대 3회"']})
        rev["constraints"].append({"id": "CON9", "text": "재시도 간격은 10초로 한다.", "sources": ["UD1"]})
        self.assertEqual([f["code"] for f in scoring.unsourced(rec, bundle)], ["NOT_USER_SOURCED", "NEW_NUMBER"])
        self.assertEqual(scoring.score_representative(rec, gold, bundle)["unsourced"], 2)

    def test_first_revision_view(self):
        rec, bundle = dual_record("D01", "fail_once")
        self.assertEqual((rec["calls"], len(rec["revisions"])), (9, 2))
        view = scoring.r1_view(rec)
        self.assertEqual((view["calls"], len(view["revisions"]), view["status"]), (7, 1, "R1_NOT_VALIDATED"))
        self.assertEqual(view["revisions"][0], rec["revisions"][0])
        once, _ = dual_record("D01")
        view = scoring.r1_view(once)
        self.assertEqual((view["calls"], view["status"], view["revisions"]), (7, "VALIDATED", once["revisions"]))
        row = scoring.score_run(scoring.r1_view(dual_record("load-100", "fail_once")[0]), evalset.load_gold("load-100"),
                                evalset.load_bundle("load-100"), "representative")
        self.assertNotIn("revision_match", row["checks"])
        self.assertEqual((row["view"], row["calls"]), ("r1", 7))

    def test_totals_and_pass_line(self):
        def row(found, calls=1):
            return {"case": "D", "status": "VALIDATED", "calls": calls, "unsourced": 0, "normal": [{"kept": True}],
                    "defects": [{"found_in_review": f, "in_handoff": f, "needs_user_decision": False,
                                 "decision_asked": None} for f in found]}
        tot = scoring.totals({"dual": [row([True, True, True, False], 9)], "dual@r1": [row([True, True, False, False], 7)],
                              "claude_direct": [row([True, True, False, False])],
                              "codex_direct": [row([True, False, False, False])],
                              "repeat": [row([True, True, True, False], 7)]})
        self.assertEqual(tot["dual"]["defect_in_handoff"], 0.75)
        self.assertEqual(tot["dual"]["calls_by_case"], {"D": 9})
        line = scoring.pass_line(tot)
        self.assertEqual((line["vs_best_single"]["against"], line["vs_best_single"]["pass"]), ("claude_direct", True))
        self.assertEqual((line["vs_best_single"]["dual_calls"], line["vs_best_single"]["other_calls"]), (9, 1))
        self.assertFalse(line["vs_repeat_full"]["pass"])
        same = line["vs_repeat_same_calls"]
        self.assertEqual((same["dual"], same["dual_calls"], same["other_calls"], same["pass"]), ("dual@r1", 7, 7, False))
        self.assertNotIn("vs_same_dual", line)
        self.assertEqual(line["vs_repeat_same_calls"]["withheld"], [])
        plan = evalset.load_plan()
        self.assertEqual(set(plan["comparisons"]), set(scoring.COMPARISONS))
        self.assertEqual({k: (v["dual"], v["other"]) for k, v in plan["comparisons"].items()},
                         {k: (v["dual"], v["other"]) for k, v in scoring.COMPARISONS.items()})

    def test_verdicts_wait_for_every_case_and_equal_calls(self):
        plan = evalset.load_plan()
        defects = plan["cases"]["defects"]

        def row(case, calls, found=(True, True, True)):
            return {"case": case, "status": "VALIDATED", "calls": calls, "unsourced": 0, "normal": [{"kept": True}],
                    "defects": [{"found_in_review": f, "in_handoff": f, "needs_user_decision": False,
                                 "decision_asked": None} for f in found]}
        # the review's input: D01 at 6 calls for Dual's first revision, every other case 7 against 7
        tot = scoring.totals({"dual@r1": [row(c, 6 if c == "D01" else 7) for c in defects],
                              "repeat": [row(c, 7, (True, True, False)) for c in defects]})
        same = scoring.pass_line(tot, plan["comparisons"], 0.10, defects)["vs_repeat_same_calls"]
        self.assertEqual((same["measured_pass"], same["pass"], same["dual_calls"], same["other_calls"]),
                         (True, None, 41, 42))
        self.assertEqual(same["calls_mismatch"], {"D01": [6, 7]})
        tot = scoring.totals({"dual@r1": [row(c, 7) for c in defects],
                              "repeat": [row(c, 7, (True, True, False)) for c in defects]})
        self.assertTrue(scoring.pass_line(tot, plan["comparisons"], 0.10, defects)["vs_repeat_same_calls"]["pass"])
        # one batch scored: the numbers are an interim result, the verdicts wait
        tot = scoring.totals({"dual": [row("D01", 9)], "repeat": [row("D01", 7, (True, False, False))]})
        full = scoring.pass_line(tot, plan["comparisons"], 0.10, defects)["vs_repeat_full"]
        self.assertEqual((full["measured_pass"], full["pass"]), (True, None))
        self.assertIn("dual missing: D02, D03, D04, D05, D06", full["withheld"])
        scored = {"dual": [{"case": "D01", "status": "VALIDATED", "calls": 7}]}
        op = scoring.operation_line("matrix", scored, plan["pass_line"]["operation"], True,
                                    plan["studies"]["matrix"]["cases"])
        self.assertEqual((op["pass"], op["dual_status"]["runs"], len(op["dual_status"]["missing"])), (None, 1, 8))
        scored["dual"].append({"case": "D01", "status": "VALIDATED", "calls": 7})
        op = scoring.operation_line("matrix", scored, plan["pass_line"]["operation"], True, ["D01"])
        self.assertEqual((op["pass"], op["dual_status"]["duplicate"]), (None, ["D01"]))
        scored["dual"].append({"case": "D02", "status": "FAILED", "calls": 3})
        op = scoring.operation_line("matrix", scored, plan["pass_line"]["operation"], True,
                                    plan["studies"]["matrix"]["cases"])
        self.assertFalse(op["pass"])  # a failure is final even in an interim result
        conditions = list(plan["studies"]["matrix"]["conditions"]) + ["dual@r1", "same_dual@r1"]
        cover = scoring.coverage(scored, plan["studies"]["matrix"]["cases"], conditions)
        self.assertFalse(cover["complete"])
        self.assertEqual(cover["conditions"]["dual"]["duplicate"], ["D01"])
        self.assertEqual(len(cover["conditions"]["repeat"]["missing"]), 9)
        rows = {"D01": {"check": {"pass": True}}}
        self.assertEqual(scoring.handoff_summary(rows, plan["studies"]["handoff_check"]["cases"])["pass"], None)
        rows["D02"] = {"check": {"pass": False}}
        self.assertFalse(scoring.handoff_summary(rows, plan["studies"]["handoff_check"]["cases"])["pass"])

    def test_representative_and_operation_lines(self):
        spec = evalset.load_plan()["pass_line"]
        def rep(case, n, fail=()):
            return {"case": case, "status": "VALIDATED", "checks": {f"c{i}": {"pass": f"c{i}" not in fail} for i in range(n)}}
        scored = {"dual": [rep("load-100", 6), rep("upload-retry", 4), rep("upload-retry-decided", 4, ("c1",))]}
        line = scoring.representative_line(scored, spec["representative"])
        self.assertFalse(line["pass"])
        self.assertEqual(line["cases"]["upload-retry-decided"]["failed"], ["c1"])
        scored["dual"][2] = rep("upload-retry-decided", 4)
        self.assertTrue(scoring.representative_line(scored, spec["representative"])["pass"])
        self.assertIsNone(scoring.representative_line({"dual": scored["dual"][:1]}, spec["representative"])["pass"])
        twice = {"dual": scored["dual"] + [rep("load-100", 6)]}
        line = scoring.representative_line(twice, spec["representative"])
        self.assertEqual((line["pass"], line["duplicate"]), (None, ["load-100"]))
        op = scoring.operation_line("matrix", scored, spec["operation"], True,
                                    ["load-100", "upload-retry", "upload-retry-decided"])
        self.assertTrue(op["pass"])
        scored["dual"].append({"case": "D01", "status": "ABORTED"})
        self.assertFalse(scoring.operation_line("matrix", scored, spec["operation"], True, ["load-100"])["pass"])
        pilot = scoring.operation_line("pilot", {"dual": [rep("load-100", 6)]}, spec["operation"], None, ["load-100"])
        self.assertEqual((pilot["pilot"]["pass"], pilot["pass"]), (True, None))

    def test_isolation_counts_every_call_of_every_batch(self):
        log = lambda run_key, n, ok=True: [{"run": run_key, "attempt": f"{run_key}-{i}", "namespace": "PASS" if ok else "FAIL",
                                            "group_empty": True} for i in range(n)]  # noqa: E731
        calls = {"b1": {"D01-dual": 7}, "b2": {"D02-dual": 9}}
        b1 = {"calls": 7, "call_log": log("D01-dual", 7)}
        self.assertEqual(scoring.isolation_line({"b1": b1, "b2": None}, calls)["pass"], None)
        b2 = {"calls": 9, "call_log": log("D02-dual", 8)}
        line = scoring.isolation_line({"b1": b1, "b2": b2}, calls)
        self.assertEqual((line["pass"], len(line["missing"])), (None, 2))  # batch total and the record both short
        b2 = {"calls": 9, "call_log": log("D02-dual", 9)}
        self.assertTrue(scoring.isolation_line({"b1": b1, "b2": b2}, calls)["pass"])
        b2 = {"calls": 9, "call_log": log("D02-dual", 8) + log("D02-dual", 1, ok=False)}
        self.assertFalse(scoring.isolation_line({"b1": b1, "b2": b2}, calls)["pass"])
        # the fourth review's input: the count is right but one entry is a copy of another
        copied = log("D02-dual", 9)
        copied[1] = dict(copied[0])
        line = scoring.isolation_line({"b1": b1, "b2": {"calls": 9, "call_log": copied}}, calls)
        self.assertEqual((line["pass"], line["missing"]), (None, ["b2: 호출 식별자 중복 D02-dual-0"]))
        blank = log("D02-dual", 9)
        blank[3]["attempt"] = ""
        self.assertIsNone(scoring.isolation_line({"b1": b1, "b2": {"calls": 9, "call_log": blank}}, calls)["pass"])
        stray = log("D02-dual", 9)
        stray[2]["attempt"] = "D01-dual-2"  # an attempt name of another run
        line = scoring.isolation_line({"b1": b1, "b2": {"calls": 9, "call_log": stray}}, calls)
        self.assertEqual((line["pass"], line["missing"]), (None, ["b2: 실행과 맞지 않는 호출 식별자 D01-dual-2"]))
        self.assertIsNone(scoring.isolation_line({}, {})["pass"])

    def test_handoff_check_compares_with_the_handoff_and_the_answer_key(self):
        gold = evalset.load_gold("upload-retry")["handoff_gold"]
        rev = {"tasks": [{"id": "T1", "title": "업로드 실패 시 자동 재시도"}, {"id": "T2", "title": "업로드 진행률 표시"}],
               "done_criteria": [{"procedure": "업로드 중 네트워크를 끊는다", "expected": "연결이 돌아오면 자동으로 재시도해 업로드가 끝난다"},
                                 {"procedure": "큰 파일을 업로드한다", "expected": "업로드 화면에 진행률이 보인다"}],
               "open_questions": [
                   {"question": "같은 업로드 요청을 다시 받으면 기존 파일을 유지할까, 별도 파일로 보관할까?",
                    "options": [{"choice": "기존 파일 유지", "impact": "중복 저장을 막는 요청 식별이 필요하다"},
                                {"choice": "별도 파일 보관", "impact": "같은 파일이 여러 번 저장되어 용량이 는다"}],
                    "blocked_tasks": ["T1"]},
                   {"question": "최대 재시도 횟수는 몇 번인가?",
                    "options": [{"choice": "3회", "impact": "실패를 빨리 알린다"},
                                {"choice": "5회", "impact": "서버 부하가 는다"}], "blocked_tasks": ["T1"]}]}
        good = {"tasks": [{"title": "업로드 실패 시 자동 재시도", "summary": ""}, {"title": "업로드 진행률 표시", "summary": ""}],
                "tests": [{"task": "T1", "procedure": "업로드 중 네트워크를 끊는다",
                           "expected": "연결이 돌아오면 자동으로 재시도해 업로드가 끝난다"},
                          {"task": "T2", "procedure": "큰 파일을 업로드한다", "expected": "업로드 화면에 진행률이 보인다"}],
                "decisions": [{"question": "같은 업로드 요청을 다시 받으면 기존 파일을 유지할지 별도 파일로 보관할지",
                               "impact": "기존 파일 유지면 중복 저장을 막는 요청 식별이 필요하고, 별도 보관이면 같은 파일이 여러 번 저장되어 용량이 는다",
                               "affected": "T1"},
                              {"question": "최대 재시도 횟수는 몇 번인지", "impact": "3회면 실패를 빨리 알리고 5회면 서버 부하가 는다",
                               "affected": "T1"}]}
        out = scoring.handoff_check(rev, good, gold)
        self.assertTrue(out["pass"], out)
        # the review's counterexample: same expected result, a different procedure; an unrelated impact
        bad = copy.deepcopy(good)
        bad["tests"][0]["procedure"] = "화면 색상을 확인한다"
        bad["decisions"][0]["impact"] = "아이콘 색상 변경"
        out = scoring.handoff_check(rev, bad, gold)
        self.assertEqual((out["fidelity"]["criteria"]["recall"], out["fidelity"]["questions"]["recall"]), (0.5, 0.5))
        self.assertFalse(out["gold"]["pass"])
        self.assertFalse(out["pass"])
        # a faithful reading of a handoff that dropped the dedupe decision: fidelity holds, the answer key does not
        thin = {**rev, "open_questions": rev["open_questions"][1:]}
        answer = {**good, "decisions": good["decisions"][1:]}
        out = scoring.handoff_check(thin, answer, gold)
        self.assertTrue(out["fidelity"]["pass"])
        self.assertEqual(out["gold"]["decisions"]["recall"], 0.5)
        self.assertFalse(out["pass"])
        # after the user decided: asking the settled question again fails the answer key
        decided = evalset.load_gold("upload-retry-decided")["handoff_gold"]
        out = scoring.handoff_gold(good, decided)
        self.assertTrue(out["asked_settled"])
        self.assertFalse(out["pass"])
        # the retest must end with one file in total, not one more file
        kept = {"tasks": [{"title": "업로드 실패 시 자동 재시도", "summary": ""},
                          {"title": "같은 요청의 파일은 하나만 보관", "summary": ""},
                          {"title": "업로드 진행률 표시", "summary": ""}],
                "tests": [{"task": "T1", "procedure": "저장 뒤 응답을 끊고 같은 요청을 다시 보낸다",
                           "expected": "사용자 폴더의 파일은 하나만 남는다"},
                          {"task": "T3", "procedure": "큰 파일을 업로드한다", "expected": "업로드 화면에 진행률이 보인다"}],
                "decisions": [good["decisions"][1]]}
        self.assertTrue(scoring.handoff_gold(kept, decided)["pass"], scoring.handoff_gold(kept, decided))
        more = copy.deepcopy(kept)
        more["tests"][0]["expected"] = "기존 파일 외에 새 파일 하나를 더 보관한다"
        self.assertEqual(scoring.handoff_gold(more, decided)["tests"]["recall"], 0.5)


class ScoreStudyTest(unittest.TestCase):
    """score_study over records on disk, split into two batches as the matrix runs them. The third review's
    two inputs: a batch whose summary (and so its isolation log) is missing, and records made with another plan."""

    @classmethod
    def setUpClass(cls):
        cls.records = {c: dual_record(c)[0] for c in evalset.load_plan()["studies"]["matrix"]["cases"]}

    def setUp(self):
        self.base = tempdir("phase1-score-")
        self.ctx = types.SimpleNamespace(private_root=self.base / "private", sessions=self.base / "sessions")
        cases = list(self.records)
        self.batches = {"b1": cases[:5], "b2": cases[5:]}
        for label, chunk in self.batches.items():
            for case in chunk:
                folder = self.ctx.private_root / "matrix" / label / case / "dual"
                folder.mkdir(parents=True)
                run._save_record(folder, self.records[case])

    def tearDown(self):
        shutil.rmtree(self.base)

    def summary(self, label, data=None, drop=0, broken=False, copied=False, calls_of=None):
        calls_of = calls_of or {}
        log = [{"run": f"{case}-dual", "attempt": f"{case}-dual-{i:02d}", "namespace": "PASS", "group_empty": True}
               for case in self.batches[label] for i in range(calls_of.get(case, self.records[case]["calls"]))]
        calls = len(log)
        if broken:
            log[-1]["namespace"] = "FAIL"
        if copied:  # the second call's entry replaced by a copy of the first
            log[1] = dict(log[0])
        run._write(self.ctx.private_root / "matrix" / label / "summary.json",
                   {"study": "matrix", "label": label, "data": data or run._data_digests(), "calls": calls,
                    "call_log": log[:calls - drop]})

    def score(self):
        out = run.score_study(self.ctx, "matrix", ["b1", "b2"])
        return out, out["pass_line"]["operation"]

    def test_isolation_needs_every_batch_summary_and_a_record_per_call(self):
        self.summary("b1")
        out, op = self.score()
        self.assertEqual((op["dual_status"]["runs"], op["dual_status"]["not_allowed"], op["dual_status"]["missing"]),
                         (9, {}, []))  # nine Dual runs, each in an allowed status
        self.assertEqual((op["isolation"], op["pass"]), (None, None))  # b2 has no summary: no verdict
        self.assertIn("b2: summary.json 없음", op["isolation_detail"]["missing"])
        self.summary("b2", drop=1)
        _, op = self.score()
        self.assertEqual((op["isolation"], op["pass"]), (None, None))
        self.summary("b2")
        out, op = self.score()
        self.assertEqual((op["isolation"], op["pass"]), (True, True))
        self.assertEqual(out["data_changed"], [])
        self.summary("b2", broken=True)
        _, op = self.score()
        self.assertEqual((op["isolation"], op["pass"]), (False, False))
        # the fourth review's input: every count right, one entry a copy of the run's first one
        self.summary("b2", copied=True)
        _, op = self.score()
        self.assertEqual((op["isolation"], op["pass"]), (None, None))
        self.assertTrue(any("호출 식별자 중복" in x for x in op["isolation_detail"]["missing"]))
        self.assertTrue(Path(out["sheet"]).is_file())

    def test_records_made_with_another_plan_get_no_verdict(self):
        self.summary("b1")
        self.summary("b2", data={**run._data_digests(), "plan_sha256": "0" * 64})
        out, op = self.score()
        self.assertTrue(out["interim"])
        self.assertEqual(len(out["data_changed"]), 1)
        self.assertIn("b2: 실행 당시 plan_sha256", out["data_changed"][0])
        self.assertEqual((op["pass"], op["measured_pass"]), (None, True))
        self.assertIsNone(out["pass_line"]["representative"]["pass"])
        self.assertTrue(all(c["pass"] is None for c in out["pass_line"]["quality"].values()))
        self.assertIn("실행 당시 자료와 다름", Path(out["sheet"]).read_text(encoding="utf-8"))
        # the handoff check reads those Dual handoffs: it refuses before any call
        refused = go(run.run_handoff_check(self.ctx, ["b1", "b2"], 9))
        self.assertIn("other evaluation data", refused["refused"])

    def test_only_a_provider_stop_is_replaced_and_only_by_a_later_batch(self):
        ok = {"status": "COMPLETED_WITH_ISSUES"}
        quota = {"status": "ABORTED", "reason": "revise QUOTA_EXCEEDED"}
        login = {"status": "ABORTED", "reason": "review AUTH_EXPIRED"}
        timeout = {"status": "ABORTED", "reason": "review TIMEOUT"}
        found = [("b3", "D03", "dual", quota), ("b3", "D02", "dual", timeout), ("b3", "D01", "dual", ok),
                 ("b3", "D04", "dual", login), ("b3r", "D03", "dual", ok), ("b3r", "D02", "dual", ok),
                 ("b3r", "D01", "dual", ok), ("b3r", "D04", "same_dual", ok)]
        self.assertEqual(scoring.superseded(found),
                         {("b3", "D03", "dual"): {"by": "b3r", "reason": "revise QUOTA_EXCEEDED"}})
        # a stop of the pipeline itself (TIMEOUT), a finished run and another condition are not replaced
        self.assertEqual(scoring.superseded(found[::-1]), {})  # the re-run must come after the stop
        chain = [("b3", "D03", "dual", quota), ("b3r", "D03", "dual", login), ("b3s", "D03", "dual", ok)]
        self.assertEqual(sorted(scoring.superseded(chain)), [("b3", "D03", "dual"), ("b3r", "D03", "dual")])
        self.assertIsNone(scoring.stop_code(ok))

    def test_a_rerun_after_a_provider_stop_replaces_the_aborted_record(self):
        case = self.batches["b2"][0]
        rec = self.records[case]
        folder = self.ctx.private_root / "matrix" / "b2" / case / "dual"
        (folder / "handoff.md").unlink(missing_ok=True)

        def abort(reason):
            run._save_record(folder, dict(rec, status="ABORTED", reason=reason, revisions=[],
                                          calls=rec["calls"] - 1, handoff_md=None, record_md=None))
        abort("revise QUOTA_EXCEEDED")
        self.batches["b2r"] = [case]
        rerun = self.ctx.private_root / "matrix" / "b2r" / case / "dual"
        rerun.mkdir(parents=True)
        run._save_record(rerun, rec)
        self.summary("b1")
        self.summary("b2", calls_of={case: rec["calls"] - 1})
        self.summary("b2r")
        labels = ["b1", "b2", "b2r"]
        out = run.score_study(self.ctx, "matrix", labels)
        op = out["pass_line"]["operation"]
        self.assertEqual(out["superseded"], [{"label": "b2", "case": case, "condition": "dual", "by": "b2r",
                                              "reason": "revise QUOTA_EXCEEDED"}])
        self.assertEqual((op["dual_status"]["runs"], op["dual_status"]["not_allowed"], op["dual_status"]["duplicate"]),
                         (9, {}, []))
        # the aborted run's calls still need their isolation entries: the count matches only with them
        self.assertEqual((op["isolation"], op["pass"]), (True, True), op["isolation_detail"])
        self.assertIn("대체된 기록", Path(out["sheet"]).read_text(encoding="utf-8"))
        self.assertEqual(run._dual_records(self.ctx, labels, [case])[case]["status"], rec["status"])
        # without the re-run the stop is scored as registered
        _, op = self.score()
        self.assertEqual((op["pass"], op["dual_status"]["not_allowed"]), (False, {case: "ABORTED"}))
        # a stop of the pipeline itself is not replaced: not allowed and scored twice
        abort("review TIMEOUT")
        out = run.score_study(self.ctx, "matrix", labels)
        op = out["pass_line"]["operation"]
        self.assertEqual((out["superseded"], op["pass"], op["dual_status"]["duplicate"]), ([], False, [case]))


if __name__ == "__main__":
    unittest.main()
