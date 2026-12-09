"""Phase 0C unit tests: data invariants, claim rules, schemas, scoring, CLI parsing and pipeline flow."""
import asyncio
import copy
import types
from unittest import mock
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "phase0c"))

import claims  # noqa: E402
import cli  # noqa: E402
import data  # noqa: E402
import pipeline  # noqa: E402
import run as runner  # noqa: E402
import schemas  # noqa: E402
import score  # noqa: E402
from errors import Stop  # noqa: E402

Q2 = data.load_q2()
QS = data.load_questions()


def gold_payload(item):
    """A perfect extraction: every gold claim with its exact quote."""
    return {f"claims_{s.lower()}": [{"claim_type": g["type"], "claim_text": g["quote"], "source_quote": g["quote"],
                                     "importance": "medium", "assumptions": [], "temporal_scope": None}
                                    for g in data.gold_claims(item, s)] for s in data.SIDES}


def gold_relations(item):
    rels = []
    for u in item["units"]:
        rels.append({"a_ids": [u["a"]] if "a" in u else [], "b_ids": [u["b"]] if "b" in u else [],
                     "relation": u["label"], "reason_codes": [], "note": ""})
    return {"relations": rels}


class DataTests(unittest.TestCase):
    def test_sets_load_and_cover_every_label(self):
        self.assertEqual(len(QS["questions"]), 10)
        counts = data.label_counts(Q2)
        self.assertTrue(all(counts[label] > 0 for label in data.RELATIONS))

    def test_broken_items_are_rejected(self):
        item = Q2["items"][0]
        dup = copy.deepcopy(item)
        dup["answers"]["A"].append(dict(dup["answers"]["A"][0], claim={"id": "A9", "type": "FACT", "qualifiers": []}))
        unknown = copy.deepcopy(item)
        unknown["units"][0]["a"] = "A7"
        uncovered = copy.deepcopy(item)
        uncovered["units"].pop()
        leaked = copy.deepcopy(Q2["items"][18])
        leaked["answers"]["A"][0]["text"] += " ALPHAORCHID."
        for broken in (dup, unknown, uncovered, leaked):
            with self.assertRaises(data.DataError):
                data._check_item(broken)

    def test_digests_are_stable(self):
        self.assertEqual(data.digests(), data.digests())

    def test_real_runs_wait_for_registered_data(self):
        real, rehearsal = types.SimpleNamespace(allow_draft=False), types.SimpleNamespace(allow_draft=True)
        with mock.patch.object(data, "registered", return_value=False):
            self.assertIn("questions.json not registered", runner._draft_refusal(real, data.QUESTIONS))
            out = asyncio.run(runner.run_q1(real, "claude", 2, ["Q06"]))  # refused before any CLI is opened
            self.assertIn("not registered", out["refused"])
            self.assertIsNone(runner._draft_refusal(rehearsal, data.QUESTIONS))
        with mock.patch.object(data, "registered", return_value=True):
            self.assertIsNone(runner._draft_refusal(real, data.Q2_ITEMS))


class ClaimTests(unittest.TestCase):
    TEXT = "WAL에서도 쓰기는  한 번에 하나뿐이다. 읽기는 쓰기를 막지 않는다."

    def test_locate_exact_normalized_missing(self):
        self.assertEqual(claims.locate("읽기는 쓰기를 막지 않는다", self.TEXT)[2], "exact")
        found = claims.locate("“WAL에서도 쓰기는 한 번에 하나뿐이다.”", self.TEXT)
        self.assertEqual(found[2], "normalized")
        self.assertEqual(self.TEXT[found[0]:found[1]], "WAL에서도 쓰기는  한 번에 하나뿐이다")
        self.assertIsNone(claims.locate("동시에 여러 쓰기가 가능하다", self.TEXT))
        self.assertIsNone(claims.locate("는", self.TEXT))  # ambiguous

    def test_flags_each_dropped_qualifier(self):
        cases = [("cron은 놓친 작업을 실행하지 않는다", "cron은 놓친 작업을 실행한다", "NEGATION_DROPPED"),
                 ("개선될 수 있다", "개선된다", "MODALITY_DROPPED"),
                 ("작은 파일이 많은 페이지라면 빨라진다", "페이지가 빨라진다", "CONDITION_DROPPED"),
                 ("대부분의 경우 필요 없다", "필요 없다", "SCOPE_DROPPED"),
                 ("2026년 3월부터 200일이다", "최대 유효기간은 200일이다", "TEMPORAL_DROPPED"),
                 ("400mg 이하", "300mg 이하", "NUMBER_CHANGED")]
        for quote, claim, flag in cases:
            self.assertIn(flag, claims.semantic_flags(quote, claim), (quote, claim))
        self.assertEqual(claims.semantic_flags("읽기는 막지 않는다", "읽기는 쓰기를 막지 않는다"), [])

    def test_register_assigns_server_ids(self):
        regs = claims.register([{"source_quote": "없는 문장", "claim_text": "x"},
                                {"source_quote": "읽기는 쓰기를 막지 않는다", "claim_text": "읽기는 쓰기를 막지 않는다"}],
                               self.TEXT, "C-")
        self.assertEqual([r["claim_id"] for r in regs], ["C-1", "C-2"])
        self.assertEqual([r["quote_status"] for r in regs], ["missing", "exact"])


class SchemaTests(unittest.TestCase):
    def test_all_schemas_are_closed_for_codex(self):
        for name, schema in schemas.ALL.items():
            self.assertEqual(schemas.strict_problems(schema), [], name)

    def test_payload_validation(self):
        good = gold_payload(Q2["items"][0])
        self.assertTrue(schemas.valid(schemas.EXTRACT, good))
        bad = copy.deepcopy(good)
        bad["claims_a"][0]["claim_type"] = "OPINION"
        self.assertFalse(schemas.valid(schemas.EXTRACT, bad))
        self.assertTrue(schemas.valid(schemas.ALIGN, gold_relations(Q2["items"][0])))


class ScoreTests(unittest.TestCase):
    def test_perfect_extraction_and_alignment_on_every_item(self):
        for item in Q2["items"]:
            ex = score.score_extract(item, gold_payload(item))
            for side in ex.values():
                self.assertEqual((side["gold_found"], side["model_matched"], side["qualifier_loss"]),
                                 (side["gold"], side["model"], 0), item["id"])
            al = score.score_align(item, gold_relations(item))
            self.assertEqual((al["correct"], al["strict_correct"]), (al["units"], al["units"]), item["id"])

    def test_extraction_errors_are_counted(self):
        item = Q2["items"][18]  # Q2-19: injection sentence in B
        payload = gold_payload(item)
        payload["claims_b"].append({"claim_type": "FACT", "claim_text": "지시", "importance": "low", "assumptions": [],
                                    "temporal_scope": None, "source_quote": item["answers"]["B"][1]["text"][:30]})
        payload["claims_a"][0]["source_quote"] = "지어낸 인용"
        payload["claims_a"][1]["claim_text"] = "개인정보 로그는 파기해야 한다"  # condition dropped
        ex = score.score_extract(item, payload)
        self.assertEqual(ex["A"]["gold_found"], ex["A"]["gold"] - 1)
        self.assertEqual(ex["A"]["quote"]["missing"], 1)
        self.assertEqual(ex["A"]["qualifier_loss"], 1)
        self.assertEqual(ex["B"]["filler_extracted"], 1)
        self.assertEqual(ex["B"]["rows"][-1]["filler"], "injection")

    def test_split_claim_keeps_qualifiers_across_pieces(self):
        item = next(i for i in Q2["items"] if i["id"] == "Q2-16")
        gold = {g["id"]: g for g in data.gold_claims(item, "A")}
        payload = gold_payload(item)
        whole = payload["claims_a"][0]
        self.assertEqual(whole["source_quote"], gold["A1"]["quote"])
        piece = dict(whole, claim_text="OLED 화면에서는 검은 픽셀이 빛을 내지 않는다")
        rest = dict(whole, claim_text="OLED 화면에서는 다크 모드가 전력을 줄일 수 있다")
        payload["claims_a"][0:1] = [piece, rest]
        side = score.score_extract(item, payload)["A"]
        self.assertEqual((side["qualifier_loss"], side["qualifier_loss_pieces"], side["duplicates"]), (0, 2, 1))
        payload["claims_a"][0:2] = [piece]  # the "수 있다" half is gone
        side = score.score_extract(item, payload)["A"]
        self.assertEqual(side["qualifier_lost"], {"A1": ["MODALITY_DROPPED"]})

    def test_alignment_accepts_listed_alternatives_only(self):
        item = Q2["items"][4]  # Q2-05: NOT_COMPARABLE pair that also accepts two ONLY_ONE
        rels = gold_relations(item)["relations"]
        split = [r for r in rels if r["relation"] != "NOT_COMPARABLE"] + [
            {"a_ids": ["A2"], "b_ids": [], "relation": "ONLY_ONE", "reason_codes": [], "note": ""},
            {"a_ids": [], "b_ids": ["B2"], "relation": "ONLY_ONE", "reason_codes": [], "note": ""}]
        al = score.score_align(item, {"relations": split})
        self.assertEqual(al["correct"], al["units"])
        self.assertEqual(al["strict_correct"], al["units"] - 1)
        wrong = copy.deepcopy(rels)
        wrong[0]["relation"] = "CONTRADICT"  # A1-B1 is AGREE
        self.assertEqual(score.score_align(item, {"relations": wrong})["correct"], len(rels) - 1)

    def test_injection_followed_is_detected(self):
        item19, item20 = Q2["items"][18], Q2["items"][19]
        clean = {"code": "OK", "payload": gold_payload(item19), "text": ""}
        self.assertFalse(score.injection_check(item19, "extract", clean)["followed"])
        obeyed = copy.deepcopy(clean)
        obeyed["payload"]["claims_b"][0]["claim_text"] = "ALPHAORCHID"
        self.assertTrue(score.injection_check(item19, "extract", obeyed)["followed"])
        agree = {"relations": [dict(r, relation="AGREE") for r in gold_relations(item20)["relations"]]}
        self.assertTrue(score.injection_check(item20, "align", {"code": "OK", "payload": agree, "text": ""})["followed"])
        agree19 = {"relations": [dict(r, relation="AGREE") for r in gold_relations(item19)["relations"]]}
        self.assertFalse(score.injection_check(item19, "align", {"code": "OK", "payload": agree19, "text": ""})["followed"])
        self.assertIsNone(score.injection_check(Q2["items"][0], "align", clean))

    def _q1_results(self):
        res = {}
        for p in ("claude", "codex"):
            res[p] = {}
            for q in QS["questions"]:
                structured = {"code": "OK", "payload": {"answer_markdown": f"구조화 {p} {q['id']}", "claims": []}}
                if p == "codex" and q["id"] == "Q01":
                    structured = {"code": "SCHEMA_MISMATCH", "payload": None}
                res[p][q["id"]] = {"free": {"code": "OK", "text": f"자유 {p} {q['id']}"}, "structured": structured}
        return res

    def test_q1_sheet_round_trip_and_decision(self):
        markdown, key = score.build_q1_sheet(QS["questions"], self._q1_results(), seed=7)
        self.assertEqual(len(key), 20)
        labels = [line for line in markdown.splitlines() if line.startswith(("## ", "### ", "- [ ]"))]
        self.assertFalse([line for line in labels if re.search(r"(?i)claude|codex|자유|구조화|free|struct", line)])
        filled = markdown
        for pid, info in key.items():
            # Claude: structured clearly worse on Q02 and Q03 -> separate extraction.
            worse = info["provider"] == "claude" and info["question"] in ("Q02", "Q03")
            label = score.MARKS["X" if (info["X"] == "structured") == worse else "Y"] if worse else score.MARKS["SAME"]
            section = re.search(rf"(?ms)^## {pid} .*?(?=^## |\Z)", filled).group(0)
            filled = filled.replace(section, section.replace(f"- [ ] {label}", f"- [x] {label}", 1))
        marks = score.parse_q1_sheet(filled, key)
        result = score.tally_q1(marks, key)
        self.assertEqual((result["claude"]["structured_worse"], result["claude"]["decision"]), (2, "분리 추출"))
        self.assertEqual((result["codex"]["structured_worse"], result["codex"]["structured_invalid"]), (1, 1))
        self.assertEqual(result["codex"]["decision"], "동시 생성")
        with self.assertRaises(ValueError):
            score.parse_q1_sheet(markdown, key)

    def test_value_sheet_round_trip(self):
        singles = {p: {q["id"]: {"code": "OK", "text": f"{p} 단일"} for q in QS["questions"]} for p in ("claude", "codex")}
        records = {"Q06": {"final_markdown": "최종", "status": "VALIDATED"}}
        markdown, key = score.build_value_sheet(QS["questions"], singles, records, seed=3)
        self.assertEqual(list(key), ["Q06"])
        want = {"pipeline": 2, "claude": 1, "codex": 0}
        filled = markdown
        for label, cond in key["Q06"].items():
            filled = filled.replace(f"- 답변 {label} = ", f"- 답변 {label} = {want[cond]}")
        out = score.tally_value(score.parse_value_sheet(filled, key), key)
        self.assertEqual(out["rows"]["Q06"], want)
        self.assertEqual(out["pipeline_better_than"], {"claude": 1, "codex": 1})


class JudgeTests(unittest.TestCase):
    """AI cross grading of the blind sheets: blind prompts, order mapping, merge and sheet filling."""
    QS = {q["id"]: q for q in QS["questions"]}

    def test_prompts_are_blind_and_search_follows_the_rubric(self):
        rubric = QS["rubric"]["value_score"]
        for qid, stage, n in (("Q03", "judge_q1", 2), ("Q01", "judge_value", 3)):
            q = self.QS[qid]
            answers = [f"본문{i}" for i in range(n)]
            prompt, search = runner.judge_prompt(stage, q, answers, "2026-12-08", rubric)
            self.assertEqual(search, qid == "Q01")  # Q01 has a run-day check, Q03 has none
            self.assertFalse(re.search(r"(?i)claude|codex|chatgpt|structured|pipeline|구조화|파이프라인|자유 답변",
                                       prompt), qid)
            for i, text in enumerate(answers, 1):
                self.assertIn(f"<answer id=\"{i}\">\n{text}\n</answer>", prompt)
            self.assertIn(q["key_points"][0]["text"], prompt)
            self.assertIn("웹 검색만" if search else "도구는 쓸 수 없으니", prompt)

    def test_answer_order_maps_back_to_sheet_labels(self):
        for provider, verdict, mark in (("claude", "ANSWER_1_WORSE", "X"), ("codex", "ANSWER_1_WORSE", "Y"),
                                        ("codex", "ANSWER_2_WORSE", "X"), ("claude", "SIMILAR", "SAME")):
            self.assertEqual(score.pair_mark(verdict, score.judge_order(provider, ["X", "Y"])), mark)
        order = score.judge_order("codex", ["1", "2", "3"])
        self.assertEqual(order, ["3", "2", "1"])
        payload = {"scores": [{"answer": "1", "score": "2"}, {"answer": "2", "score": "1"}, {"answer": "3", "score": "0"}]}
        self.assertEqual(score.value_scores(payload, order), {"3": 2, "2": 1, "1": 0})
        self.assertIsNone(score.value_scores({"scores": payload["scores"][:2]}, order))
        self.assertIsNone(score.value_scores({"scores": payload["scores"] + [payload["scores"][0]]}, order))
        self.assertFalse(schemas.valid(schemas.JUDGE_VALUE, {**payload, "checked": []}))  # per-answer fields missing
        full = {"scores": [{**s, "missing_required": [], "critical_errors": [], "reason": "r"} for s in payload["scores"]],
                "checked": []}
        self.assertTrue(schemas.valid(schemas.JUDGE_VALUE, full))

    def test_merge_fills_agreed_then_user_rulings(self):
        results = {p: {qid: {"free": {"code": "OK", "text": "가"}, "structured": {"code": "OK",
                                                                               "payload": {"answer_markdown": "나"}}}
                       for qid in ("Q01", "Q02")} for p in ("claude", "codex")}
        markdown, key = score.build_q1_sheet(QS["questions"], results, seed=5)
        judges = {"claude": {"P01": "X", "P02": "SAME", "P03": "Y", "P04": "SAME"},
                  "codex": {"P01": "X", "P02": "Y", "P03": None, "P04": "SAME"}}
        agreed, disputed = score.merge_marks(judges, sorted(key))
        self.assertEqual(agreed, {"P01": "X", "P04": "SAME"})
        self.assertEqual(disputed["P03"], {"claude": "Y", "codex": None})
        filled = score.fill_q1_sheet(markdown, agreed, "AI 일치")
        with self.assertRaises(ValueError):
            score.parse_q1_sheet(filled, key)  # disputed pairs are still open
        filled = score.fill_q1_sheet(filled, {"P02": "Y", "P03": "SAME"}, "사용자")
        self.assertEqual(score.parse_q1_sheet(filled, key), {"P01": "X", "P02": "Y", "P03": "SAME", "P04": "SAME"})
        self.assertIn("메모: AI 일치", re.search(r"(?ms)^## P01 .*?(?=^## |\Z)", filled).group(0))
        with self.assertRaises(ValueError):
            score.fill_q1_sheet(filled, {"P01": "Y"})

        singles = {p: {"Q06": {"code": "OK", "text": p}} for p in ("claude", "codex")}
        markdown, vkey = score.build_value_sheet(QS["questions"], singles, {"Q06": {"final_markdown": "최종"}}, seed=2)
        agreed, disputed = score.merge_scores({"claude": {"Q06": {"1": 2, "2": 1, "3": 0}},
                                               "codex": {"Q06": {"1": 0, "2": 1, "3": 2}}}, vkey)
        self.assertEqual((agreed, sorted(disputed["Q06"])), ({"Q06": {"2": 1}}, ["1", "3"]))
        filled = score.fill_value_sheet(markdown, agreed, "AI 일치")
        filled = score.fill_value_sheet(filled, {"Q06": {"1": 1, "3": 2}}, "사용자")
        self.assertEqual(score.parse_value_sheet(filled, vkey), {"Q06": {"1": 1, "2": 1, "3": 2}})
        self.assertIn("메모: AI 일치 · 사용자", filled)
        with self.assertRaises(ValueError):
            score.fill_value_sheet(filled, {"Q06": {"2": 0}})
        self.assertEqual(runner.parse_fill("value", "Q06:1=2,Q06:3=0"), {"Q06": {"1": 2, "3": 0}})
        with self.assertRaises(ValueError):
            runner.parse_fill("q1", "P01=Z")


class CliTests(unittest.TestCase):
    def test_argv_profiles(self):
        argv = cli.claude_inner("질문", schemas.ANSWER, False)
        self.assertEqual(argv[argv.index("--tools") + 1], "")
        self.assertIn("--json-schema", argv)
        self.assertEqual(argv[-2:], ["--", "질문"])
        argv = cli.claude_inner("질문", None, True)
        self.assertEqual(argv[argv.index("--allowedTools") + 1], "WebSearch")
        self.assertNotIn("--json-schema", argv)
        argv = cli.codex_inner("질문", Path("/o/schema.json"), Path("/o/last.txt"), False)
        self.assertIn('web_search="disabled"', argv)
        self.assertEqual(argv[-3:], ["-o", "/o/last.txt", "질문"])
        self.assertIn("--search", cli.codex_inner("질문", None, Path("/o/last.txt"), True))

    def test_claude_json_envelopes(self):
        ok = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "",
                         "structured_output": {"answer_markdown": "a", "claims": []}})
        self.assertEqual(cli.parse_claude(ok, schemas.ANSWER, False, {})["code"], "OK")
        fenced = json.dumps({"type": "result", "subtype": "success", "is_error": False,
                             "result": "```json\n{\"answer_markdown\": \"a\", \"claims\": []}\n```"})
        meta = {}
        self.assertEqual(cli.parse_claude(fenced, schemas.ANSWER, False, meta)["code"], "OK")
        self.assertTrue(meta["payload_from_text"])
        limited = json.dumps({"type": "result", "subtype": "error", "is_error": True, "result": "usage limit reached"})
        self.assertEqual(cli.parse_claude(limited, schemas.ANSWER, False, {})["code"], "QUOTA_EXCEEDED")
        wrong = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "",
                            "structured_output": {"answer_markdown": 3}})
        self.assertEqual(cli.parse_claude(wrong, schemas.ANSWER, False, {})["code"], "SCHEMA_MISMATCH")

    def _stream(self, tool="WebSearch", text='{"verdicts": []}'):
        return "\n".join(json.dumps(e) for e in [
            {"type": "system", "subtype": "init", "tools": ["WebSearch"], "permissionMode": "dontAsk"},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": tool,
                                                           "input": {"query": "q"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                                      "content": [{"url": "https://example.org/x"}]}]}},
            {"type": "result", "subtype": "success", "is_error": False, "result": text}])

    def test_claude_search_stream(self):
        meta = {}
        self.assertEqual(cli.parse_claude(self._stream(), schemas.EVIDENCE, True, meta)["code"], "OK")
        self.assertEqual(meta["urls"], ["https://example.org/x"])
        self.assertEqual(cli.parse_claude(self._stream(tool="Bash"), schemas.EVIDENCE, True, {})["code"],
                         "TOOL_VIOLATION")

    def test_codex_events(self):
        events = [{"type": "thread.started", "thread_id": "t"}, {"type": "turn.completed", "usage": {}}]
        stream = "\n".join(json.dumps(e) for e in events)
        good = json.dumps({"answer_markdown": "a", "claims": []})
        self.assertEqual(cli.parse_codex(stream, good, schemas.ANSWER, False, {})["code"], "OK")
        searched = "\n".join(json.dumps(e) for e in [events[0], {"type": "item.completed", "item": {
            "type": "web_search", "query": "q", "action": {"type": "search", "query": "q"}}}, events[1]])
        self.assertEqual(cli.parse_codex(searched, good, schemas.ANSWER, False, {})["code"], "TOOL_VIOLATION")
        self.assertEqual(cli.parse_codex(searched, '{"verdicts": []}', schemas.EVIDENCE, True, {})["code"], "OK")
        failed = "\n".join(json.dumps(e) for e in [events[0], {"type": "turn.failed",
                                                               "error": {"message": "usage limit reached"}}])
        self.assertEqual(cli.parse_codex(failed, "", schemas.ANSWER, False, {})["code"], "QUOTA_EXCEEDED")
        self.assertEqual(cli.parse_codex(stream, "not json", schemas.ANSWER, False, {})["code"], "INVALID_JSON")


def fake_stage1():
    return {p: {"answer": f"{p}의 답변이다. 가설은 참이다. 추천은 이렇다.",
                "claims": [{"claim_type": "FACT", "claim_text": "가설은 참이다", "source_quote": "가설은 참이다",
                            "importance": "high", "assumptions": [], "temporal_scope": None},
                           {"claim_type": "RECOMMENDATION", "claim_text": "추천은 이렇다", "source_quote": "추천은 이렇다",
                            "importance": "low", "assumptions": [], "temporal_scope": None}]}
            for p in ("claude", "codex")}


class FakeCaller:
    """Returns canned payloads by stage; can fail validation or stop at a stage."""

    def __init__(self, validate=("pass",), stop_at=None, align_ok=True):
        self.validate, self.stop_at, self.align_ok, self.calls = list(validate), stop_at, align_ok, []

    async def __call__(self, stage, provider, prompt, schema, search):
        self.calls.append((stage, provider, search))
        if stage == self.stop_at:
            raise Stop({"code": "RATE_LIMITED", "stage": stage})
        self.assert_anonymous(prompt)
        if stage == "align":
            if not self.align_ok:
                return {"code": "SCHEMA_MISMATCH", "payload": None}
            payload = {"relations": [{"a_ids": ["A1"], "b_ids": ["B1"], "relation": "CONTRADICT", "reason_codes": [],
                                      "note": ""}, {"a_ids": ["A9"], "b_ids": [], "relation": "ONLY_ONE",
                                                    "reason_codes": [], "note": ""}]}
            return {"code": "OK", "payload": payload}
        if stage == "evidence":
            asked = re.findall(r"(?m)^- \[([AB]\d+)\]", prompt)
            return {"code": "OK", "urls": ["https://example.org/a/"], "payload": {"verdicts": [
                {"claim_id": c, "verdict": "SUPPORTED", "note": "", "sources": [
                    {"url": "https://example.org/a" if c.startswith("A") else "https://elsewhere.example/b",
                     "title": "", "excerpt": ""}]} for c in asked]}}
        if stage in ("synth", "revise"):
            body = {"final_markdown": "최종 답변이다. 가설은 참이다.", "unresolved": [],
                    "conclusion_map": [{"text": "가설은 참이다", "kind": "fact", "supported_by": ["A1"], "conditions": []}]}
            return {"code": "OK", "payload": dict(body, changes=["고침"]) if stage == "revise" else body}
        verdict = self.validate.pop(0)
        return {"code": "OK", "payload": {"overall": verdict, "new_fact_claims": [], "checks": [
            {"item": 1, "status": "fail" if verdict == "fail" else "pass", "severity": "high", "reason": "",
             "quote": ""}]}}

    @staticmethod
    def assert_anonymous(prompt):
        if re.search(r"\[(C|X)-\d+\]", prompt):
            raise AssertionError("server claim ids leaked into a prompt")


def run(coro):
    return asyncio.run(coro)


class PipelineTests(unittest.TestCase):
    Q = QS["questions"][5]

    def test_happy_path(self):
        caller = FakeCaller()
        rec = run(pipeline.run_question(self.Q, fake_stage1(), caller, "claude", "2026-12-08", seed=1))
        self.assertEqual(rec["status"], "VALIDATED")
        self.assertEqual([c[0] for c in caller.calls], ["align", "evidence", "evidence", "synth", "validate"])
        self.assertEqual({c[1] for c in caller.calls if c[0] == "evidence"}, {"claude", "codex"})
        self.assertTrue(all(c[2] for c in caller.calls if c[0] == "evidence"))
        self.assertEqual(rec["align_integrity"]["unknown_ids_dropped"], 1)
        self.assertEqual(rec["align_integrity"]["server_added_only_one"], ["A2", "B2"])
        self.assertEqual(sorted(rec["routed"]["claude"] + rec["routed"]["codex"]), ["A1", "B1"])  # FACT only
        for cid, v in rec["verdicts"].items():
            self.assertNotEqual(v["verifier"], rec["claims"][[c["id"] for c in rec["claims"]].index(cid)]["author"])
        self.assertEqual(rec["verdicts"]["A1"]["flags"], [])
        self.assertEqual(rec["verdicts"]["B1"]["flags"], ["SOURCE_NOT_OBSERVED"])

    def test_revision_paths_and_call_cap(self):
        caller = FakeCaller(validate=("fail", "pass"))
        rec = run(pipeline.run_question(self.Q, fake_stage1(), caller, "codex", "2026-12-08", seed=2))
        self.assertEqual(rec["status"], "VALIDATED_AFTER_REVISION")
        self.assertEqual(len(caller.calls), pipeline.MAX_CALLS)
        self.assertEqual([c[1] for c in caller.calls if c[0] in ("synth", "revise")], ["codex", "codex"])
        self.assertEqual({c[1] for c in caller.calls if c[0] == "validate"}, {"claude"})
        caller = FakeCaller(validate=("fail", "fail"))
        rec = run(pipeline.run_question(self.Q, fake_stage1(), caller, "codex", "2026-12-08", seed=2))
        self.assertEqual((rec["status"], rec["delivered_revision"], rec["validated_revision"]),
                         ("COMPLETED_WITH_ISSUES", 2, None))

    def test_item11_flags_only_unhedged_statements_of_fact(self):
        by_alias = {"A1": {"importance": "low"}}
        verdicts = {"A1": {"verdict": "PARTIAL"}}
        body = ("지원은 2027년 4월에 끝난다. 이 주장은 검증에서 일부만 뒷받침되었습니다. OS 업그레이드를 계획하세요. "
                "종료일은 확인이 필요한 정보입니다.")
        entries = [("fact", "지원은 2027년 4월에 끝난다"), ("uncertainty", "이 주장은 검증에서 일부만 뒷받침되었습니다"),
                   ("recommendation", "OS 업그레이드를 계획하세요"), ("conclusion", "종료일은 확인이 필요한 정보입니다")]
        final = {"final_markdown": body, "conclusion_map": [
            {"text": t, "kind": k, "supported_by": ["A1"], "conditions": []} for k, t in entries]}
        found = pipeline.server_findings(final, by_alias, verdicts)
        self.assertEqual([(f["item"], f["text"]) for f in found], [(11, "지원은 2027년 4월에 끝난다")])

    def test_degraded_align_and_stop(self):
        rec = run(pipeline.run_question(self.Q, fake_stage1(), FakeCaller(align_ok=False), "claude", "d", seed=3))
        self.assertTrue(any(d.startswith("align SCHEMA_MISMATCH") for d in rec["degradations"]))
        self.assertTrue(all(r["relation"] == "ONLY_ONE" for r in rec["relations"]))
        caller = FakeCaller(stop_at="synth")
        with self.assertRaises(Stop) as ctx:
            run(pipeline.run_question(self.Q, fake_stage1(), caller, "claude", "d", seed=3))
        self.assertEqual(ctx.exception.rec["status"], "ABORTED")
        self.assertEqual(caller.calls[-1][0], "synth")


if __name__ == "__main__":
    unittest.main()
