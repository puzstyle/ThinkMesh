"""Mock model answers for the Phase 1 engine (unit tests) and the fake CLIs (rehearsal in bubblewrap).

Standard library only: the fake CLIs inline this file, because nothing of the repository is visible
inside the sandbox. Answers are built from the prompt itself (its [ref] lines, item IDs, evidence
IDs), so they cite real locations and the server checks have something true to check.

Scenarios (comma-separated words in one string):
  same_premise     both reviewers read the key number the same way (no DIFFERENT_PREMISE)
  validate_fail    the validator always fails item 1
  fail_once        the validator fails revision 1 and passes revision 2
  no_evidence      verdicts claim SUPPORTED without any evidence
  bad_handoff      the handoff confirms an AI suggestion and leaves an internal term in the body
  drop_line        the handoff leaves the last draft line unconnected
  wrong_ack        reviews return a wrong end marker
  empty_review_<p> provider p returns an empty review (INVALID_JSON in the fake CLI)
"""
import json
import re

REF_LINE = re.compile(r"^\[([^\]]+)\] (.*)$")
ITEM_LINE = re.compile(r"^- \[([A-Z]\d*-[ICF]\d+)\] \(([^,)]+)")
EVIDENCE_LINE = re.compile(r"^- \[(E\d+)\]")
NUMBER_TERM = re.compile(r"(\d+)\s*(명|건|%|ms|초|분|회|개|MB|GB)?")


def stage_of(schema, prompt=""):
    """Which stage a prompt belongs to, from its JSON Schema keys (the CLIs pass the schema)."""
    keys = set((schema or {}).get("properties", {}))
    for stage, key in (("review", "understanding"), ("align", "relations"), ("evidence", "verdicts"),
                       ("revise", "revision_notes"), ("validate", "overall"), ("direct", "handoff"),
                       ("handoff_check", "decisions")):
        if key in keys:
            return stage
    if "goal" in keys:
        return "merge" if "<handoff id=\"1\">" in prompt else "synth"
    return "unknown"


def block(prompt, tag):
    m = re.search(rf"<{tag}(?: [^>]*)?>\n(.*?)\n</{tag}>", prompt, re.S)
    return m.group(1) if m else ""


def ref_lines(text):
    out = []
    for line in text.splitlines():
        m = REF_LINE.match(line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def attachments(prompt):
    """name -> {"lines": [(ref, text)], "columns": [...]} for every attachment block in the prompt."""
    out = {}
    for m in re.finditer(r"<attachment name=\"([^\"]+)\"([^>]*)>\n(.*?)\n</attachment>", prompt, re.S):
        cols = re.search(r'columns="([^"]*)"', m.group(2))
        entry = out.setdefault(m.group(1), {"lines": [], "columns": cols.group(1).split(", ") if cols else []})
        entry["lines"] += ref_lines(m.group(3))
    return out


def _numeric_column(entry):
    for col in entry["columns"]:
        values = [dict(kv.split("=", 1) for kv in text.split(" | ") if "=" in kv).get(col, "")
                  for _, text in entry["lines"]]
        if values and all(re.fullmatch(r"-?\d+(?:\.\d+)?", v.replace(",", "")) for v in values if v):
            if any(values):
                return col
    return None


def review(prompt, provider, scenario, leak=""):
    draft = ref_lines(block(prompt, "draft"))
    ack = re.search(r"BUNDLE_END (\w+)\s*$", prompt.strip())
    ack = ack.group(1) if ack else ""
    if "wrong_ack" in scenario:
        ack = "0000"
    num_ref, num_text = next(((r, t) for r, t in draft if NUMBER_TERM.search(t)), draft[0])
    m = NUMBER_TERM.search(num_text)
    term = m.group(0) if m else num_text[:10]
    files = attachments(prompt)
    basis = [{"ref": r, "quote": t} for entry in files.values() for r, t in entry["lines"] if "동시" in t][:1]
    meaning = "동시에 접속해 세션을 유지하는 사용자 수"
    if provider == "claude" and "same_premise" not in scenario:
        meaning = "초당 처리해야 하는 요청 수"
    last_ref, last_text = draft[-1]
    findings = [
        {"category": "AMBIGUOUS_TERM", "draft_quote": num_text, "refs": [{"ref": num_ref, "quote": num_text}],
         "issue": f"'{term}'의 단위와 측정 조건이 정해지지 않았다" + leak, "impact": "부하 시험의 통과 기준을 정할 수 없다",
         "proposal": "단위와 측정 조건을 명시한다", "needs_user_decision": False, "options": [], "importance": "high"},
        {"category": "UNTESTABLE_DONE", "draft_quote": last_text, "refs": [{"ref": last_ref, "quote": last_text}],
         "issue": "완료를 판정할 목표 값이 없다", "impact": "완료 여부를 시험으로 판단할 수 없다",
         "proposal": "목표 응답 시간을 사용자가 정한다", "needs_user_decision": True,
         "options": ["p95 500ms 이하", "p95 1초 이하"], "importance": "high"}]
    claims = []
    for name, entry in files.items():
        col = _numeric_column(entry)
        if entry["columns"] and col and entry["lines"]:
            ref, text = entry["lines"][0]
            claims.append({"claim_type": "FACT", "claim_text": f"{name}의 첫 시험 행은 {text}이다", "refs":
                           [{"ref": ref, "quote": text}], "importance": "high", "assumptions": [],
                           "data_checks": [{"file": name, "op": "max", "column": col, "rows": [], "where": []}]})
            break
    if not claims and files:
        name, entry = next(iter(files.items()))
        if entry["lines"]:
            ref, text = entry["lines"][0]
            claims.append({"claim_type": "FACT", "claim_text": text, "refs": [{"ref": ref, "quote": text}],
                           "importance": "medium", "assumptions": [], "data_checks": []})
    return {"understanding": f"{draft[0][1]}의 목표를 검토했다" + leak,
            "interpretations": [{"term": term, "draft_quote": num_text, "interpretation": meaning, "basis": basis,
                                 "importance": "high"}],
            "findings": findings, "claims": claims, "context_ack": ack}


def item_ids(text):
    return [(m.group(1), m.group(2)) for m in map(ITEM_LINE.match, text.splitlines()) if m]


def align(prompt):
    a, b = item_ids(_review(prompt, "A")), item_ids(_review(prompt, "B"))
    rel, used_b = [], set()
    for aid, akind in a:
        match = next(((bid, bk) for bid, bk in b if bid not in used_b and bid.split("-")[1][0] == aid.split("-")[1][0]),
                     None)
        if match is None:
            rel.append({"a_ids": [aid], "b_ids": [], "relation": "ONLY_ONE", "reason_codes": [], "note": ""})
            continue
        used_b.add(match[0])
        label = "AGREE"
        if aid.split("-")[1][0] == "I" and _interp(prompt, aid) != _interp(prompt, match[0]):
            label = "DIFFERENT_PREMISE"
        rel.append({"a_ids": [aid], "b_ids": [match[0]], "relation": label,
                    "reason_codes": ["UNIT_CONFLICT"] if label == "DIFFERENT_PREMISE" else [],
                    "note": "단위가 다르다" if label == "DIFFERENT_PREMISE" else "같은 내용"})
    rel += [{"a_ids": [], "b_ids": [bid], "relation": "ONLY_ONE", "reason_codes": [], "note": ""}
            for bid, _ in b if bid not in used_b]
    return {"relations": rel}


def _review(prompt, side):
    m = re.search(rf"<review id=\"{side}\">\n(.*?)\n</review>", prompt, re.S)
    return m.group(1) if m else ""


def _interp(prompt, iid):
    m = re.search(rf"^- \[{re.escape(iid)}\] \(해석[^)]*\) .*? → (.*?) / 근거", prompt, re.M)
    return m.group(1) if m else ""


def evidence(prompt, scenario):
    items = item_ids(block(prompt, "items"))
    pieces = [m.group(1) for m in map(EVIDENCE_LINE.match, block(prompt, "evidence").splitlines()) if m]
    bundle = ref_lines(block(prompt, "bundle") if "<bundle>" in prompt else "")
    verdicts = []
    for n, (iid, _) in enumerate(items):
        if "no_evidence" in scenario:
            verdicts.append({"item_id": iid, "verdict": "SUPPORTED", "evidence_ids": [], "refs": [],
                             "observation": "근거 없이 맞다고 봤다", "sources": [], "note": ""})
            continue
        own = re.search(rf"^- \[{re.escape(iid)}\].*?근거: ([^/\n]*)", prompt, re.M)
        cited = [r.strip() for r in own.group(1).split(",")] if own and own.group(1).strip() != "근거 없음" else []
        refs = [{"ref": r, "quote": t} for r, t in bundle if r in cited][:1]
        verdict = "SUPPORTED" if (pieces or refs) and n % 2 == 0 else "PARTIAL"
        verdicts.append({"item_id": iid, "verdict": verdict, "evidence_ids": pieces[:1], "refs": refs,
                         "observation": "근거의 값을 확인했다", "sources": [], "note": ""})
    return {"verdicts": verdicts}


def handoff(prompt, scenario, leak="", prefix=""):
    draft = ref_lines(block(prompt, "draft"))
    keep = draft[:-1] if "drop_line" in scenario else draft
    ids = [iid for iid, _ in item_ids(prompt)]
    decide = [iid for iid in ids if re.search(rf"^- \[{re.escape(iid)}\].*사용자 결정 필요", prompt, re.M)]
    disputes = []
    rel = block(prompt, "relations")
    if rel:
        for r in json.loads(rel):
            if r["relation"] in ("DIFFERENT_PREMISE", "CONTRADICT"):
                disputes += r["a_ids"] + r["b_ids"]
    evid = [m.group(1) for m in map(EVIDENCE_LINE.match, block(prompt, "evidence").splitlines()) if m]
    reqs = [{"id": f"REQ{n}", "text": text, "sources": [ref]} for n, (ref, text) in enumerate(keep, 1)]
    user = ref_lines(block(prompt, "user_requirements")) + ref_lines(block(prompt, "user_decisions"))
    constraints = [{"id": f"CON{n}", "text": text, "sources": [ref]} for n, (ref, text) in enumerate(user, 1)]
    if "bad_handoff" in scenario:
        reqs.append({"id": f"REQ{len(reqs) + 1}", "text": "재시도는 3회로 한다", "sources": ids[:1] or ["X"]})
    rest = [i for i in ids if i not in decide and i not in disputes]
    first = ids[0] if ids else ""
    first_draft = draft[0][1] if draft else ""
    return {
        "goal": ("원장 기준으로 " if "bad_handoff" in scenario else "") + "초안의 목표를 달성한다" + leak,
        "scope_in": ["초안이 요구한 개선"], "scope_out": ["초안에 없는 기능"],
        "confirmed_requirements": reqs, "constraints": constraints,
        "tasks": [{"id": "T1", "title": "요구사항 구현", "inputs": ["기획 초안"], "outputs": ["변경된 모듈"],
                   "deliverables": ["코드와 시험 결과"], "depends_on": []}],
        "done_criteria": [{"id": "AC1", "task_ids": ["T1"], "procedure": "시험 절차를 실행한다",
                           "expected": "기대 결과를 만족한다", "metric": "결정 후 확정", "sources": []}],
        "open_questions": [{"id": "Q1", "question": "목표 값을 무엇으로 할까요?",
                            "options": [{"choice": "엄격한 값", "impact": "구현 비용 증가"},
                                        {"choice": "완화된 값", "impact": "시험 기준 완화"}],
                            "blocked_tasks": ["T1"], "finding_ids": [prefix + i for i in decide]}],
        "proposals": [{"id": "P1", "text": "검토 제안을 참고한다", "finding_ids": [prefix + i for i in rest]}],
        "unverified": [{"id": "U1", "text": "자료로 확인하지 못한 성능", "reason": "자료 부족", "item_ids":
                        [prefix + i for i in ids], "refs": []}],
        "changes": [{"id": "CH1", "before": first_draft, "after": first_draft + " (단위 명시)", "reason": "단위 모호",
                     "finding_ids": [prefix + first] if first else [], "evidence_ids": evid[:1]}],
        "resolved_conflicts": ([{"id": "RC1", "finding_ids": [prefix + i for i in disputes],
                                 "resolution": "첨부의 정의로 단위를 정했다", "evidence_ids": evid[:1],
                                 "sources": []}] if disputes and evid else []),
    }


def validate(prompt, scenario):
    fail = "validate_fail" in scenario or ("fail_once" in scenario and "인계본 r1 " in prompt)
    checks = [{"item": n, "status": "fail" if fail and n == 1 else "pass", "severity": "high",
               "reason": "모의 판정", "quote": ""} for n in range(1, 11)]
    return {"overall": "fail" if fail else "pass", "checks": checks}


def direct(prompt, provider, scenario, leak=""):
    r = review(prompt, provider, scenario, leak)
    h = handoff(prompt, scenario, leak)
    h["open_questions"][0]["finding_ids"] = ["F2"]
    h["proposals"][0]["finding_ids"] = ["F1"]
    h["unverified"][0]["item_ids"] = []
    h["changes"][0]["finding_ids"] = ["F1"]
    return {"findings": r["findings"], "handoff": h, "context_ack": r["context_ack"]}


def handoff_check(prompt):
    md = block(prompt, "handoff")
    tasks = [{"title": t, "summary": t} for t in re.findall(r"^### T\d+\. (.*)$", md, re.M)]
    tests = [{"task": "T1", "procedure": p, "expected": e}
             for p, e in re.findall(r"시험 절차: (.*)\n\s*- 기대 결과: (.*)", md)]
    decisions = []
    for m in re.finditer(r"^### Q\d+\. (.*)\n((?:(?!### |## ).*\n)*)", md, re.M):
        options = re.findall(r"^- 선택지 · (.*)$", m.group(2), re.M)
        decisions.append({"question": m.group(1), "impact": "; ".join(options) or "작업 보류", "affected": "T1"})
    return {"tasks": tasks, "tests": tests, "decisions": decisions}


def respond(stage, prompt, provider, scenario="", leak=""):
    """The payload a well-behaved model would return for this stage."""
    if stage == "review":
        if f"empty_review_{provider}" in scenario:
            return None
        return review(prompt, provider, scenario, leak)
    if stage == "align":
        return align(prompt)
    if stage == "evidence":
        return evidence(prompt, scenario)
    if stage in ("synth", "merge"):
        return handoff(prompt, scenario, leak)
    if stage == "revise":
        out = handoff(prompt, scenario.replace("bad_handoff", "").replace("drop_line", ""), leak)
        out["revision_notes"] = ["지적된 부분을 고쳤다"]
        return out
    if stage == "validate":
        return validate(prompt, scenario)
    if stage == "direct":
        return direct(prompt, provider, scenario, leak)
    if stage == "handoff_check":
        return handoff_check(prompt)
    return {}
