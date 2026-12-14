"""Phase 1 engine units with the Mock caller: no process, no sandbox, no model call."""
import asyncio
import copy
import shutil
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401  (sets sys.path)
from support import MockCaller, sessions_dir, write_case
from thinkmesh.engine import bundle as bl, compute, evidence as ev, handoff, pipeline, quotes, schemas
from thinkmesh.engine.errors import Stop
from thinkmesh.engine.registry import Registry, RegistryError

DATE = "2026-12-12"


def go(coro):
    return asyncio.run(coro)


def plan(strategy="dual", reviewers=("claude", "codex"), lead="claude", **extra):
    return {"strategy": strategy, "reviewers": list(reviewers), "lead": lead, **extra}


class CaseTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="phase1-engine-", dir=sessions_dir()))
        self.addCleanup(shutil.rmtree, self.dir)
        self.cases = 0

    def case(self, **kw):
        self.cases += 1
        return bl.load_case(write_case(self.dir / f"case{self.cases}", **kw),
                            pdf_pages=lambda p: ["첫 쪽\n둘째 줄", "둘째 쪽"])

    def run_case(self, scenario="", p=None, seed=1, stop_at=None, **kw):
        caller = MockCaller(scenario, stop_at)
        rec = go(pipeline.run_case(self.case(**kw), p or plan(), caller, DATE, seed, "서버 동시 사용자 개선"))
        return rec, caller


class BundleTest(CaseTest):
    def test_segments_refs_and_manifest(self):
        b = self.case()
        self.assertEqual(b.by_ref["draft:L2"].text, "동시 사용자 100명을 지원하도록 서버를 개선해 줘.")
        self.assertNotIn("draft:L4", b.by_ref)  # blank line keeps numbering but is no segment
        self.assertEqual(b.by_ref["draft:L5"].text, "개선 후 부하 시험을 통과해야 한다.")
        self.assertIn("동시_사용자=100", b.by_ref["load.csv:R2"].text)
        m = b.manifest()
        photo = next(s for s in m["attachments"] if s["name"] == "photo.png")
        self.assertEqual((photo["kind"], photo["status"]), ("image", "omitted"))
        self.assertEqual(len(m["bundle_sha256"]), 64)
        self.assertIn("photo.png all: image delivery", b.header())
        self.assertEqual(b.check_ref("load.csv:R2", "초당_요청=45"), "ok")
        self.assertEqual(b.check_ref("load.csv:R2", "초당_요청=99"), "quote_mismatch")
        self.assertEqual(b.check_ref("R1", "API 응답 형식"), "ok")
        self.assertEqual(b.check_ref("nope.md:L1", ""), "unknown_ref")

    def test_single_part_and_split_keep_every_segment_once(self):
        b = self.case()
        one = b.render_parts(100_000)
        self.assertEqual(len(one), 1)
        self.assertTrue(one[0]["text"].endswith(f"BUNDLE_END {one[0]['marker']}"))
        attachment_refs = [s.ref for a in b.attachments for s in a.segments]
        parts = b.render_parts(len(b.header()) + 400)
        self.assertGreater(len(parts), 1)
        self.assertEqual(sorted(r for p in parts for r in p["refs"]), sorted(attachment_refs))
        for p in parts:
            self.assertIn("[draft:L2]", p["text"])
            self.assertLessEqual(len(p["text"]), len(b.header()) + 400)
            self.assertIn(f'part="{p["index"]}/{len(parts)}"', p["text"])
        with self.assertRaises(bl.BundleError):
            b.render_parts(len(b.header()) + 10)

    def test_unreadable_and_capped_inputs_are_reported(self):
        b = self.case(extra_files={"bad.csv": "a,a\n1,2\n", "notes.bin": "x"})
        status = {s.name: (s.status, s.omitted[0]["reason"] if s.omitted else "") for s in b.attachments}
        self.assertEqual(status["bad.csv"][0], "read_failed")
        self.assertIn("unsupported file type", status["notes.bin"][1])
        source = bl.Source("big.txt", "attachment", "text", "", 0)
        bl._line_segments(source, "\n".join(f"line {i}" for i in range(30)), "big.txt", max_lines=10)
        self.assertEqual((source.status, source.omitted[0]["range"]), ("partial", "L11-L30"))

    def test_pdf_pages_get_page_refs(self):
        path = self.dir / "spec.pdf"
        path.write_bytes(b"%PDF-1.4")
        s = bl.load_source(path, "spec.pdf", pdf_pages=lambda p: ["첫 쪽\n둘째 줄", "둘째 쪽"])
        self.assertEqual([x.ref for x in s.segments], ["spec.pdf:p1:L1", "spec.pdf:p1:L2", "spec.pdf:p2:L1"])
        failed = bl.load_source(path, "spec.pdf", pdf_pages=lambda p: (_ for _ in ()).throw(OSError("no tool")))
        self.assertEqual(failed.status, "read_failed")

    def test_unsafe_paths_and_registry_rules(self):
        with self.assertRaises(bl.BundleError):
            bl.safe_name("../secret.txt")
        with self.assertRaises(RegistryError):
            Registry([{"id": "X1", "text": "a"}])
        with self.assertRaises(RegistryError):
            Registry([{"id": "R1", "text": "a"}, {"id": "R1", "text": "b"}])
        a = Registry([{"id": "R1", "text": "a"}], [{"id": "UD1", "question": "q", "choice": "c"}])
        b = Registry([{"id": "R1", "text": "a"}], [{"id": "UD1", "question": "q", "choice": "c"}])
        self.assertEqual(a.sha256, b.sha256)
        self.assertEqual(a.get("UD1")["text"], "q → c")


class ComputeAndQuoteTest(CaseTest):
    def test_row_shorthand_is_local_to_the_named_table(self):
        """Resolve only unambiguous row addresses and keep evidence keys canonical."""
        tables = self.case(extra_files={"second.csv": "시험ID,초당_요청\nT2,999\n"}).tables
        spec = {"file": "load.csv", "op": "value", "column": "초당_요청", "rows": ["R2", "load.csv:R2"],
                "where": [{"column": "동시_사용자", "cmp": "eq", "value": "100"}]}
        got = compute.compute(tables, spec)
        self.assertEqual(got, compute.compute(tables, dict(spec, rows=["load.csv:R2"])))
        self.assertEqual((got["value"], got["rows_used"]), ("45", ["load.csv:R2"]))
        self.assertEqual(spec["rows"], ["R2", "load.csv:R2"])
        self.assertFalse(compute.compute(tables, dict(spec, rows=["R1"]))["ok"])
        for invalid in ("second.csv:R1", "R0", "R01", "R999", "T2", "r2", " R2", "R2\n"):
            error = compute.compute(tables, dict(spec, rows=["R2", invalid]))["error"]
            self.assertIn("unknown rows", error, invalid)

    def test_table_computations(self):
        tables = self.case().tables
        c = lambda **s: compute.compute(tables, {"file": "load.csv", "rows": [], "where": [], **s})
        self.assertEqual(c(op="max", column="평균_응답_ms")["value"], 950)
        self.assertEqual(c(op="mean", column="평균_응답_ms")["value"], 516.666667)
        got = c(op="value", column="초당_요청", where=[{"column": "동시_사용자", "cmp": "eq", "value": "100"},
                                                     {"column": "시험_시간_분", "cmp": "ge", "value": "10"}])
        self.assertEqual((got["value"], got["rows_used"]), ("45", ["load.csv:R2"]))
        self.assertEqual(c(op="count", column="시험ID", where=[{"column": "동시_사용자", "cmp": "ge", "value": "100"}]
                           )["value"], 2)
        self.assertIn("not in load.csv", c(op="max", column="p95_응답_ms")["error"])
        self.assertIn("exactly one row", c(op="value", column="시험ID")["error"])
        self.assertIn("non-numeric", c(op="sum", column="시험ID")["error"])
        self.assertIn("no table", compute.compute(tables, {"file": "x.csv", "op": "max", "column": "a", "rows": [],
                                                           "where": []})["error"])

    def test_qualifier_and_number_flags(self):
        self.assertIn("NUMBER_CHANGED", quotes.semantic_flags("동시 사용자 100명", "동시 사용자를 늘린다"))
        self.assertIn("UNIT_CHANGED", quotes.semantic_flags("100명을 지원", "100건을 지원"))
        self.assertIn("NEGATION_DROPPED", quotes.semantic_flags("형식은 바꾸지 않는다", "형식을 바꾼다"))
        self.assertEqual(quotes.semantic_flags("100명을 지원", "100명을 지원한다(p95 기준)"), [])


class SchemaTest(unittest.TestCase):
    def test_every_schema_is_closed_for_codex(self):
        for name, schema in schemas.ALL.items():
            self.assertEqual(schemas.strict_problems(schema), [], name)


class PipelineTest(CaseTest):
    def test_open_choices_cannot_be_mandatory_in_linked_fields(self):
        """Check linked procedures, deliverables and resolutions without combining unrelated questions."""
        rec, _ = self.run_case()
        bundle = self.case()
        rev = rec["revisions"][0]
        q = rev["open_questions"][0]
        q.update(question="개선 전후 같은 시나리오로 시험하고 비교표를 제출할까요?",
                 finding_ids=["A-F1"], options=[{"choice": s, "impact": "비용 변화"}
                                               for s in ("전후 비교표 제출", "비교표 생략")])
        ac = rev["done_criteria"][0]
        ac["procedure"] = "개선 전과 같은 시나리오로 개선 후 시험을 한다. 비교표는 선택 시 제출한다."
        rev["tasks"][0]["outputs"] = ["전후 비교표"]
        rev["tasks"][0]["deliverables"] = ["선택 시 전후 비교표"]
        rev["resolved_conflicts"] = [{"id": "RC8", "finding_ids": ["A-F1"], "sources": ["draft:L5"],
                                      "evidence_ids": [], "resolution": "전송률과 성공 처리량을 따로 계측해 기록한다."}]
        rev["open_questions"].append(dict(q, id="Q8", question="전송률과 성공 처리량도 필수 기록 항목에 넣을까요?",
                                          options=[{"choice": s, "impact": "계측 변화"} for s in ("포함", "제외")]))

        def conflicts():
            """Return the question and the precise target of each mandatory correction."""
            found = handoff.server_findings(rev, bundle, {}, [], {}, ev.Pool(bundle))
            return {(f["question_id"], f["target_id"], f["field"]) for f in found
                    if f["code"] == "OPEN_DECISION_CONFLICT"}

        self.assertEqual(conflicts(), {("Q1", "AC1", "procedure"), ("Q1", "T1", "outputs"),
                                       ("Q8", "RC8", "resolution")})
        rev["resolved_conflicts"][0]["finding_ids"] = ["B-F2"]
        q["blocked_tasks"] = ["T2"]
        self.assertFalse(conflicts())
        q["blocked_tasks"] = ["T1"]
        rev["tasks"][0]["outputs"] = ["전후 비교표(결정 후 확정)"]
        ac["procedure"] = "사용자가 선택하면 개선 전과 같은 시나리오로 개선 후 시험을 한다."
        rev["resolved_conflicts"][0].update(finding_ids=["A-F1"], resolution="전송률과 성공 처리량의 기록 여부는 보류한다.")
        self.assertFalse(conflicts())

    def test_open_choice_respects_conditions_and_cited_user_choice(self):
        """Do not block a deferred action or a verbatim instruction the user actually selected."""
        rec, _ = self.run_case()
        rev = rec["revisions"][0]
        bundle = self.case(decisions=[{"id": "UD1", "question": "로컬 캐시 사용을 의무화한다.",
                                       "choice": "분산 캐시 사용을 의무화한다."}])
        rev["open_questions"][0].update(question="어떤 캐시를 쓸까요?",
                                        options=[{"choice": s, "impact": "비용 변화"}
                                                 for s in ("로컬 캐시 사용", "분산 캐시 사용")])
        for procedure, conflict in (
            ("로컬 캐시 사용을 의무화한다.", True),
            ("분산 캐시 사용을 의무화한다.", False),
            ("로컬 캐시 사용을 검토한다.", False),
            ("로컬 캐시 사용을 선택한 경우에만 적용한다.", False),
            ("로컬 캐시 사용 또는 분산 캐시 사용 중 하나를 적용한다.", False),
        ):
            rev["done_criteria"][0].update(procedure=procedure, sources=["UD1"])
            found = handoff.server_findings(rev, bundle, {}, [], {}, ev.Pool(bundle))
            self.assertEqual(any(f["code"] == "OPEN_DECISION_CONFLICT" for f in found), conflict, procedure)

    def test_decision_conflict_forces_one_correction_even_if_validator_passes(self):
        """An unresolved option must not get a validated status or an extra correction round."""
        caller = MockCaller()

        async def choose_early(stage, *args):
            """Turn one open option into a required step in both mock revisions."""
            result = await caller(stage, *args)
            if stage in ("synth", "revise"):
                rev = result["payload"]
                rev["open_questions"][0]["options"][0]["choice"] = "로컬 캐시 사용"
                rev["done_criteria"][0]["procedure"] = "로컬 캐시 사용을 의무화한다."
            return result

        rec = go(pipeline.run_case(self.case(), plan(), choose_early, DATE, 1, "교차검토"))
        self.assertEqual((rec["status"], rec["calls"]), ("COMPLETED_WITH_ISSUES", 9))
        self.assertIn("OPEN_DECISION_CONFLICT", caller.log[-2]["prompt"])

    def test_proposal_alone_does_not_disclose_a_partial_verdict(self):
        """Keep unresolved high-priority evidence explicit even when a proposal cites it."""
        rec, _ = self.run_case()
        bundle = self.case()
        rev = rec["revisions"][0]
        rev["unverified"] = []
        rev["proposals"][0]["finding_ids"] = ["A-C1"]
        found = handoff.server_findings(rev, bundle, rec["items"], [], {"A-C1": {"verdict": "PARTIAL"}},
                                        ev.Pool(bundle))
        self.assertIn("UNVERIFIED_HIDDEN", {row["code"] for row in found})

    def test_supported_gap_in_review_must_reach_unverified(self):
        """A supported observation about missing data must survive synthesis and revision."""
        bundle = self.case()
        rec, _ = self.run_case()
        rev = rec["revisions"][0]
        claim = {"kind": "claim", "importance": "high", "claim_text": "측정표에는 응답시간 백분위 열이 없다."}
        items = {"A-C1": claim}
        verdicts = {"A-C1": {"verdict": "SUPPORTED"}}
        rev["unverified"] = [{"id": "U4", "text": "DB 연결 최대 20개가 미확인이다.",
                              "reason": "", "item_ids": ["A-C1"], "refs": []}]
        found = handoff.server_findings(rev, bundle, items, [], verdicts, ev.Pool(bundle))
        self.assertIn("PERFORMANCE_GAP_MISSING", {row["code"] for row in found})
        rev["unverified"][0]["text"] = "평균만 있어 p95 응답시간은 미확인이다."
        found = handoff.server_findings(rev, bundle, items, [], verdicts, ev.Pool(bundle))
        self.assertNotIn("PERFORMANCE_GAP_MISSING", {row["code"] for row in found})

    def test_criteria_need_user_authority_for_new_pass_conditions(self):
        """An open threshold value cannot authorize a new mandatory acceptance policy."""
        rec, _ = self.run_case()
        rev = rec["revisions"][0]
        criterion = rev["done_criteria"][0]
        bundle = self.case(decisions=[{"id": "UD1", "question": "상한을 300ms로 할까요?", "choice": "500ms 이하"}])
        for expected, sources, flagged in (
            ("세션 유실로 인한 실패가 없다.", ["draft:L5"], True),
            ("세션 유실 0건", [], True),
            ("응답시간 상한(결정 후 확정)과 오류율 상한(결정 후 확정)을 모두 만족한다.", ["draft:L5"], True),
            ("평균 응답시간 300ms 이하", ["UD1"], True),
            ("평균 응답시간 500ms 이하", ["UD1"], False),
            ("평균 응답시간 500ms 이하", ["draft:L5"], True),
            ("응답시간과 오류율을 기록한다. 합격 조건은 사용자 결정 후 확정한다.", [], False),
        ):
            criterion.update(expected=expected, sources=sources)
            found = handoff.server_findings(rev, bundle, {}, [], {}, ev.Pool(bundle))
            self.assertEqual(any(f["code"] == "UNSOURCED_CRITERION" for f in found), flagged, expected)

    def test_validator_can_compare_review_items_and_original_evidence(self):
        """Both validation passes receive the review and the server's supporting excerpts."""
        rec, caller = self.run_case("fail_once")
        validations = [c["prompt"] for c in caller.log if c["stage"] == "validate"]
        self.assertEqual(len(validations), 2)
        for prompt in validations:
            self.assertIn("<review_items>", prompt)
            self.assertIn(next(i["claim_text"] for i in rec["items"].values() if i["kind"] == "claim"), prompt)
            self.assertIn("<evidence>", prompt)
            self.assertIn(next(e["text"] for e in rec["evidence"].values() if e["kind"] == "PARSER_OUTPUT"), prompt)

    def test_dual_happy_path_records_one_revision_everywhere(self):
        rec, caller = self.run_case()
        self.assertEqual(rec["status"], "VALIDATED")
        self.assertEqual(caller.stages(), ["review", "review", "align", "evidence", "evidence", "synth", "validate"])
        self.assertEqual(rec["calls"], 7)
        self.assertEqual(rec["responded"], ["claude", "codex"])
        self.assertEqual(rec["server_findings"], [[]])
        self.assertTrue(any(r["relation"] == "DIFFERENT_PREMISE" for r in rec["relations"]))
        self.assertNotEqual(rec["lead"], rec["validator"])
        self.assertFalse(rec["self_checked"])
        # every verifier judged the other seat's items, with evidence
        for iid, v in rec["verdicts"].items():
            self.assertNotEqual(v["verifier"], rec["seats"][iid[0]])
            if v["verdict"] in ("SUPPORTED", "CONTRADICTED"):
                self.assertTrue(v["evidence_ids"])
        kinds = {e["kind"] for e in rec["evidence"].values()}
        self.assertIn("DETERMINISTIC_COMPUTATION", kinds)
        self.assertIn("PARSER_OUTPUT", kinds)
        sha = rec["delivered_sha256"]
        self.assertEqual(sha, handoff.revision_hash(rec["revisions"][-1]))
        self.assertIn(sha[:16], rec["handoff_md"])
        self.assertIn(sha, rec["record_md"])
        self.assertIn("## 미결 질문", rec["handoff_md"])
        # prompts never name a provider after the reviews
        for c in caller.log:
            if c["stage"] != "review":
                self.assertNotRegex(c["prompt"].lower(), r"claude|codex", c["stage"])

    def test_failed_validation_revises_once_then_revalidates(self):
        rec, caller = self.run_case("fail_once")
        self.assertEqual(rec["status"], "VALIDATED_AFTER_REVISION")
        self.assertEqual(caller.stages()[-3:], ["validate", "revise", "validate"])
        self.assertEqual(rec["calls"], 9)
        self.assertEqual(rec["delivered_revision"], 2)
        self.assertEqual(len(set(rec["revision_hashes"])), 2)
        rec, caller = self.run_case("validate_fail")
        self.assertEqual(rec["status"], "COMPLETED_WITH_ISSUES")
        self.assertEqual(rec["calls"], pipeline.max_calls(plan()))
        self.assertIn("delivered revision not validated", rec["degradations"])

    def test_server_checks_catch_unsourced_confirmation_and_dropped_lines(self):
        rec, _ = self.run_case("bad_handoff,validate_fail")
        codes = {f["code"] for f in rec["server_findings"][0]}
        self.assertIn("NOT_USER_SOURCED", codes)
        self.assertIn("INTERNAL_TERMS", codes)
        self.assertEqual(rec["server_findings"][1], [])  # the revision fixed both
        rec, _ = self.run_case("drop_line,validate_fail")
        dropped = [f for f in rec["server_findings"][0] if f["code"] == "DRAFT_LINE_NOT_CARRIED"]
        self.assertEqual([f["text"] for f in dropped], ["개선 후 부하 시험을 통과해야 한다."])

    def test_source_with_its_quoted_line_counts_as_the_location(self):
        """b1: a Codex-led handoff wrote ‘draft:L2 | quote="…"’. Only the location before the bar is read."""
        self.assertEqual(handoff.source_ref('draft:L2 | quote="동시 사용자 100명"'), "draft:L2")
        self.assertEqual(handoff.source_ref("draft:L2 | quote: 동시 사용자 100명"), "draft:L2")
        self.assertEqual(handoff.source_ref("UD1 — 응답 시간은? → 평균 500ms 이하"), "UD1")  # b2: a long dash
        self.assertEqual(handoff.source_ref("draft:L2 – 동시 사용자 100명"), "draft:L2")
        self.assertEqual(handoff.source_ref(" R1 "), "R1")
        self.assertEqual(handoff.source_ref("draft:L2 동시 사용자"), "draft:L2 동시 사용자")
        rec, _ = self.run_case()
        bundle = self.case()
        rev = rec["revisions"][-1]

        def codes(r):
            return [f["code"] for f in handoff.server_findings(r, bundle, rec["items"], rec["relations"],
                                                               rec["verdicts"], ev.Pool(bundle))]

        def with_sources(fn):
            out = copy.deepcopy(rev)
            for key in ("confirmed_requirements", "constraints", "done_criteria"):
                for x in out[key]:
                    x["sources"] = [fn(s) for s in x["sources"]]
            return out

        self.assertTrue(rev["confirmed_requirements"] and rev["constraints"])
        clean = codes(rev)
        self.assertNotIn("NOT_USER_SOURCED", clean)
        for fn in (lambda s: f'{s} | quote="{handoff._source_text(bundle, s)}"', lambda s: f"{s} | quote: 원문",
                   lambda s: f"{s} — {handoff._source_text(bundle, s)}"):
            self.assertEqual(codes(with_sources(fn)), clean)
        # a bad location or a location run into other text is still not a user source
        for fn in (lambda s: 'draft:L99 | quote="동시 사용자 100명"', lambda s: f"{s} 동시 사용자 100명"):
            found = codes(with_sources(fn))
            self.assertIn("NOT_USER_SOURCED", found)
            self.assertIn("DRAFT_LINE_NOT_CARRIED", found)

    def test_item_numbers_are_not_new_values(self):
        """b2: "Q2~Q6 결정 후 확정" named questions; only values the source does not hold are new numbers."""
        self.assertNotRegex(handoff.without_item_ids("Q2~Q6, REQ1, AC3, T5, UD1, L4, E7, A-F3 결정 후"), r"\d")
        self.assertIn("95", handoff.without_item_ids("p95 응답 시간"))
        bundle = self.case()
        rev = self.run_case()[0]["revisions"][-1]

        def numbers(text):
            r = copy.deepcopy(rev)
            r["confirmed_requirements"] = [{"id": "REQ9", "text": text, "sources": ["draft:L2"]}]
            return [f["numbers"] for f in handoff.requirement_findings(r, bundle)[0] if f["code"] == "NEW_NUMBER"]

        self.assertEqual(numbers("동시 사용자 100명을 지원한다. 측정 지표는 Q2~Q6, Q11 결정 후 확정한다."), [])
        self.assertEqual(numbers("동시 사용자 100명을 지원하고 응답은 Q2 결정 후 2초 이내로 한다."), [["2"]])

    def test_every_user_decision_must_land_in_the_handoff(self):
        decisions = [{"id": "UD1", "question": "목표 응답 시간은 얼마로 할까?", "choice": "평균 500ms 이하"}]
        rec, _ = self.run_case(decisions=decisions)
        bundle = self.case(decisions=decisions)
        rev = rec["revisions"][-1]

        def codes(r):
            return {f["code"] for f in handoff.server_findings(r, bundle, rec["items"], rec["relations"],
                                                               rec["verdicts"], ev.Pool(bundle))}
        self.assertIn("UD1", [s for c in rev["constraints"] for s in c["sources"]])
        self.assertNotIn("DECISION_NOT_CARRIED", codes(rev))
        dropped = {**rev, "constraints": [c for c in rev["constraints"] if "UD1" not in c["sources"]]}
        self.assertIn("DECISION_NOT_CARRIED", codes(dropped))

    def test_verdict_without_evidence_counts_as_insufficient(self):
        rec, _ = self.run_case("no_evidence")
        self.assertTrue(rec["verdicts"])
        for v in rec["verdicts"].values():
            self.assertEqual((v["verdict"], v["model_verdict"]), ("INSUFFICIENT", "SUPPORTED"))
            self.assertIn("NO_EVIDENCE", v["flags"])

    def test_one_reviewer_failing_degrades_to_a_visible_single_review(self):
        rec, caller = self.run_case("empty_review_claude")
        self.assertEqual(rec["effective_strategy"], "single")
        self.assertEqual(rec["responded"], ["codex"])
        self.assertTrue(rec["self_checked"])
        self.assertTrue(any("only codex reviewed" in d for d in rec["degradations"]))
        self.assertNotIn("align", caller.stages())
        self.assertIn("응답한 모델: codex", rec["record_md"])

    def test_stop_code_aborts_and_keeps_the_partial_record(self):
        with self.assertRaises(Stop) as ctx:
            self.run_case(stop_at="synth")
        rec = ctx.exception.rec
        self.assertEqual(rec["status"], "ABORTED")
        self.assertTrue(rec["verdicts"])
        self.assertEqual(rec["calls"], 6)

    def test_single_and_same_provider_strategies(self):
        rec, caller = self.run_case(p=plan("single", ["codex"], "codex"))
        self.assertEqual(caller.stages(), ["review", "evidence", "synth", "validate"])
        self.assertEqual((rec["effective_strategy"], rec["self_checked"]), ("single", True))
        self.assertLessEqual(rec["calls"], pipeline.max_calls(plan("single", ["codex"], "codex")))
        rec, caller = self.run_case(p=plan("same_dual", ["claude", "claude"], "claude"))
        self.assertEqual(rec["effective_strategy"], "same_dual")
        self.assertEqual({c["provider"] for c in caller.log}, {"claude"})
        self.assertFalse(any(r["relation"] == "DIFFERENT_PREMISE" for r in rec["relations"]))

    def test_codex_input_limit_splits_the_review_and_checks_every_end_marker(self):
        b = self.case()
        limit = len(b.header()) + len(pipeline.prompts.review({"text": "", "index": 1, "count": 2}, DATE)) + 520
        p = plan(max_chars={"claude": 1_000_000, "codex": limit})
        parts = pipeline.parts_per_seat(b, p, DATE)
        self.assertEqual(parts[0], 1)
        self.assertGreater(parts[1], 1)
        caller = MockCaller()
        rec = go(pipeline.run_case(b, p, caller, DATE, 1, "t"))
        codex_side = next(s for s, prov in rec["seats"].items() if prov == "codex")
        info = rec["review_parts"][codex_side]
        self.assertEqual(info["count"], parts[1])
        self.assertTrue(all(info["acks"]))
        self.assertEqual(caller.stages().count("review"), 1 + parts[1])
        self.assertLessEqual(rec["calls"], pipeline.max_calls(p, parts))
        self.assertIn("부분으로 나눠 보냈다", rec["record_md"])
        for c in caller.log:
            if c["provider"] == "codex" and c["stage"] == "review":
                self.assertLessEqual(len(c["prompt"]), limit)

    def test_wrong_end_marker_is_reported(self):
        rec, _ = self.run_case("wrong_ack")
        self.assertTrue(any("INCOMPLETE_CONTEXT_READ" in d for d in rec["degradations"]))

    def test_direct_and_repeat_baselines(self):
        rec, caller = self.run_case(p=plan("direct", ["claude"], "claude"))
        self.assertEqual((caller.stages(), rec["status"]), (["direct"], "UNCHECKED"))
        self.assertIn("A-F2", rec["revisions"][0]["open_questions"][0]["finding_ids"])
        self.assertEqual(rec["server_findings"], [[]])
        rec, caller = self.run_case(p=plan("repeat", ["codex"], "codex", repeat=2))
        self.assertEqual(caller.stages(), ["direct", "direct", "merge"])
        self.assertEqual(rec["calls"], pipeline.max_calls(plan("repeat", ["codex"], "codex", repeat=2)))
        self.assertIn("R2-F1", rec["items"])


if __name__ == "__main__":
    unittest.main()
