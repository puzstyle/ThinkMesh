"""Phase 1 evaluation data: three representative cases, six drafts with planted defects, their gold, the plan.

Nothing here is sent to a model. A case becomes a bundle (draft and attachments only); gold.json stays
on the host. plan.json records whether the user has confirmed the data: real calls refuse while its
status is "draft", and also when a case file or the plan's content (conditions, comparisons, pass lines,
call ceilings) changed after registration (registered_cases_sha256, registered_plan_sha256).
See evaluation/phase1/README.md for the formats.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "server") not in sys.path:
    sys.path.insert(0, str(ROOT / "server"))
from thinkmesh.engine import bundle as bl  # noqa: E402
from thinkmesh.engine.schemas import CATEGORIES  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scoring  # noqa: E402  (gold examples are checked with the scoring rules)

DATA = ROOT / "evaluation" / "phase1"
PLAN = DATA / "plan.json"
GROUPS = {"representative": "cases", "defects": "defects"}
DRAFT_LINE = re.compile(r"^draft:L(\d+)$")
REF_KEYS = ("rows", "anchor_lines", "refs_any", "required_refs_any")
PROVIDERS = ("claude", "codex")
CATEGORY_KO = {"MISSING_REQUIREMENT": "요구 누락", "CONFLICT": "지시 충돌", "AMBIGUOUS_TERM": "모호한 용어",
               "FAILURE_BEHAVIOR": "실패 시 동작 누락", "UNTESTABLE_DONE": "시험할 수 없는 완료 조건", "OTHER": "기타"}


class DataError(ValueError):
    """The evaluation data breaks one of its own invariants."""


def load_plan(path=PLAN):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def case_ids(plan=None):
    plan = plan or load_plan()
    return [*plan["cases"]["representative"], *plan["cases"]["defects"]]


def kind_of(case_id, plan=None):
    plan = plan or load_plan()
    for kind, ids in plan["cases"].items():
        if case_id in ids:
            return kind
    raise DataError(f"unknown case {case_id}")


def case_dir(case_id, plan=None):
    return DATA / GROUPS[kind_of(case_id, plan)] / case_id


def load_bundle(case_id, plan=None):
    return bl.load_case(case_dir(case_id, plan))


def load_case_json(case_id, plan=None):
    return json.loads((case_dir(case_id, plan) / "case.json").read_text(encoding="utf-8"))


def load_gold(case_id, plan=None):
    return json.loads((case_dir(case_id, plan) / "gold.json").read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def data_files():
    """Every case file (drafts, attachments, case.json, gold.json) as sorted repo-relative paths."""
    out = []
    for group in GROUPS.values():
        out += [p for p in (DATA / group).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    return sorted(out, key=lambda p: p.relative_to(DATA).as_posix())


REGISTRATION_KEYS = ("status", "registered_cases_sha256", "registered_plan_sha256")


def plan_digest(plan=None):
    """One hash over the plan's content: every field but the registration fields themselves, so the hash
    can be written into the plan it covers. Key order and whitespace do not count; any value does."""
    plan = load_plan() if plan is None else plan
    body = {k: v for k, v in plan.items() if k not in REGISTRATION_KEYS}
    text = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def digests(plan=None):
    """Per-file hashes, one hash over all case files, and the hash of the plan's content (plan_digest)."""
    files = {p.relative_to(DATA).as_posix(): digest(p) for p in data_files()}
    combined = hashlib.sha256("".join(f"{k}\0{v}\n" for k, v in files.items()).encode()).hexdigest()
    return {"cases_sha256": combined, "plan_sha256": plan_digest(plan), "files": files}


def registration_problem(plan=None):
    """None once the user has confirmed the data and neither a case file nor the plan's content changed
    since; otherwise the reason."""
    plan = load_plan() if plan is None else plan
    if plan.get("status") != "registered":
        return "evaluation/phase1/plan.json is a draft; the user confirms the data before any real call"
    now = digests(plan)
    if plan.get("registered_cases_sha256") != now["cases_sha256"]:
        return "case files changed after registration; a new registration needs the user's decision"
    if plan.get("registered_plan_sha256") != now["plan_sha256"]:
        return ("the plan (conditions, comparisons, pass lines, call ceilings) changed after registration; "
                "a new registration needs the user's decision")
    return None


def draft_line(bundle, ref):
    seg = bundle.by_ref.get(ref)
    return seg.text if seg and seg.source == "draft" else None


def _refs_in(check):
    """Location references a representative check names (definition_ref, rows, anchor_lines, refs_any)."""
    refs = []
    for key, value in check.items():
        if key.endswith("_ref") and isinstance(value, str):
            refs.append(value)
        elif key in REF_KEYS:
            refs += value
    return refs


def _word_groups(value):
    return isinstance(value, list) and value and all(
        isinstance(g, list) and g and all(isinstance(w, str) and w.strip() for w in g) for g in value)


def _check_defects(case_id, gold, bundle, problems):
    seen = set()
    for d in gold.get("defects", []):
        where = f"{case_id} {d.get('id')}"
        if not str(d.get("id", "")).startswith(f"{case_id}-X") or d["id"] in seen:
            problems.append(f"{where}: id must be unique and start with {case_id}-X")
        seen.add(d.get("id"))
        if d.get("category") not in CATEGORIES:
            problems.append(f"{where}: unknown category {d.get('category')}")
        if not d.get("anchors") or any(not DRAFT_LINE.match(a) or not draft_line(bundle, a) for a in d["anchors"]):
            problems.append(f"{where}: every anchor must be an existing draft line")
        words = d.get("words_any")
        if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
            problems.append(f"{where}: words_any must list keywords")
        if not isinstance(d.get("needs_user_decision"), bool) or not str(d.get("what", "")).strip():
            problems.append(f"{where}: needs_user_decision and what are required")
    for n in gold.get("normal", []):
        where = f"{case_id} {n.get('id')}"
        if not str(n.get("id", "")).startswith(f"{case_id}-N") or n["id"] in seen:
            problems.append(f"{where}: id must be unique and start with {case_id}-N")
        seen.add(n.get("id"))
        text = draft_line(bundle, n.get("line", ""))
        if text is None:
            problems.append(f"{where}: line {n.get('line')} is not a draft line")
        elif not n.get("tokens_all") or any(t not in text for t in n["tokens_all"]):
            problems.append(f"{where}: every token must occur in {n['line']}")
    if not gold.get("defects") or not gold.get("normal"):
        problems.append(f"{case_id}: a defect case needs planted defects and normal requirements")


def _check_representative(case_id, gold, bundle, problems):
    if not gold.get("checks"):
        problems.append(f"{case_id}: a representative case needs checks")
    for name, check in gold.get("checks", {}).items():
        if not str(check.get("what", "")).strip():
            problems.append(f"{case_id} {name}: what is required")
        for ref in _refs_in(check):
            if ref not in bundle.by_ref:
                problems.append(f"{case_id} {name}: unknown location {ref}")
        for key, value in check.items():
            if key.endswith(("_any", "_all")) and key not in REF_KEYS and not _word_groups(value):
                problems.append(f"{case_id} {name}: {key} must be a list of keyword groups")
        for col in check.get("columns", []):
            if not any(col in t.columns for t in bundle.tables.values()):
                problems.append(f"{case_id} {name}: unknown column {col}")
        if "source" in check and bundle.registry.get(check["source"]) is None:
            problems.append(f"{case_id} {name}: {check['source']} is not a user requirement or decision of the case")
        _check_examples(case_id, name, check, problems)


def _check_examples(case_id, name, check, problems):
    """Every example sentence of a check gets the verdict the gold says (pass or fail)."""
    examples = check.get("examples")
    if examples is None:
        return
    if name not in scoring.EXAMPLE_ENTRY or set(examples) - {"pass", "fail"}:
        problems.append(f"{case_id} {name}: examples are supported for {sorted(scoring.EXAMPLE_ENTRY)} as pass/fail lists")
        return
    for expect, items in examples.items():
        for ex in items:
            try:
                got = scoring.example_verdict(name, check, ex)
            except (KeyError, TypeError) as exc:
                problems.append(f"{case_id} {name}: malformed example {ex!r} ({exc})")
                continue
            if got != (expect == "pass"):
                problems.append(f"{case_id} {name}: example should {expect.upper()} but does not: {ex!r}")


HANDOFF_GOLD = {"tasks": ("all",), "tests": ("procedure_all", "expected_all"), "decisions": ("question_all", "impact_all"),
                "settled": ("question_all",)}


def _check_handoff_gold(case_id, gold, problems):
    """Every case carries the answer key for the handoff check: tasks and tests (at least one each),
    open decisions and settled decisions (lists, may be empty), each with an id, a what and keyword groups."""
    key = gold.get("handoff_gold")
    if not isinstance(key, dict) or not key.get("tasks") or not key.get("tests") or not isinstance(
            key.get("decisions"), list):
        problems.append(f"{case_id}: handoff_gold needs tasks, tests and decisions")
        return
    seen = set()
    for section, fields in HANDOFF_GOLD.items():
        for entry in key.get(section, []):
            where = f"{case_id} handoff_gold {section} {entry.get('id')}"
            if not entry.get("id") or entry["id"] in seen or not str(entry.get("what", "")).strip():
                problems.append(f"{where}: a unique id and what are required")
            seen.add(entry.get("id"))
            for field in fields:
                if not _word_groups(entry.get(field)):
                    problems.append(f"{where}: {field} must be a list of keyword groups")
            if "not_any" in entry and not _word_groups(entry["not_any"]):
                problems.append(f"{where}: not_any must be a list of keyword groups")


def check(plan=None):
    """Validate the plan, every case and its gold. Returns a summary; raises DataError on any problem."""
    plan = plan or load_plan()
    problems = []
    ids = case_ids(plan)
    if len(set(ids)) != len(ids):
        problems.append("a case id appears twice")
    counts = {"planted_defects": 0, "needs_user_decision": 0, "normal_requirements": 0, "representative_checks": 0,
              "user_decisions": 0}
    bundles = {}
    for case_id in ids:
        folder = case_dir(case_id, plan)
        try:
            case = load_case_json(case_id, plan)
            gold = load_gold(case_id, plan)
            bundle = bl.load_case(folder)
        except (OSError, ValueError, KeyError) as exc:
            problems.append(f"{case_id}: {exc}")
            continue
        bundles[case_id] = bundle
        if case.get("id") != case_id or gold.get("case") != case_id or case.get("kind") != kind_of(case_id, plan):
            problems.append(f"{case_id}: id or kind in case.json/gold.json does not match the folder")
        for source in [bundle.draft, *bundle.attachments]:
            if source.status != "ok":
                problems.append(f"{case_id}: {source.name} is {source.status}")
        if kind_of(case_id, plan) == "defects":
            _check_defects(case_id, gold, bundle, problems)
            counts["planted_defects"] += len(gold.get("defects", []))
            counts["needs_user_decision"] += sum(1 for d in gold.get("defects", []) if d.get("needs_user_decision"))
            counts["normal_requirements"] += len(gold.get("normal", []))
        else:
            _check_representative(case_id, gold, bundle, problems)
            counts["representative_checks"] += len(gold.get("checks", {}))
        _check_handoff_gold(case_id, gold, problems)
        counts["user_decisions"] += len(case.get("decisions", []))
    studies = plan["studies"]
    for name in ("pilot", "matrix", "handoff_check"):
        unknown = [c for c in studies[name]["cases"] if c not in ids]
        if unknown:
            problems.append(f"{name}: unknown cases {unknown}")
    pilot_gold = load_gold(studies["pilot"]["cases"][0], plan) if not problems else {"checks": {}}
    missing = [c for c in studies["pilot"]["checks"] if c not in pilot_gold["checks"]]
    if missing:
        problems.append(f"pilot: checks missing from gold {missing}")
    if not problems:
        _check_plan(plan, problems)
    if problems:
        raise DataError("; ".join(problems))
    return {"status": plan["status"], "cases": {k: len(v) for k, v in plan["cases"].items()}, **counts,
            "bundles": {cid: {"lines": len(b.draft.segments), "attachments": [a.name for a in b.attachments],
                              "bundle_sha256": b.manifest()["bundle_sha256"]} for cid, b in bundles.items()}}


def _check_plan(plan, problems):
    """The matrix names a lead for every case, and the pass lines agree with the gold they cite."""
    matrix, line = plan["studies"]["matrix"], plan["pass_line"]
    leads = matrix.get("leads", {})
    if set(leads) != set(matrix["cases"]) or any(v not in PROVIDERS for v in leads.values()):
        problems.append("matrix.leads must name claude or codex for every matrix case")
    pilot = line["operation"]["pilot"]
    if pilot["case"] not in plan["studies"]["pilot"]["cases"] or pilot["checks"] != len(plan["studies"]["pilot"]["checks"]):
        problems.append("pass_line.operation.pilot does not match studies.pilot")
    for case, n in line["representative"]["cases"].items():
        if case not in plan["cases"]["representative"] or len(load_gold(case, plan)["checks"]) != n:
            problems.append(f"pass_line.representative: {case} must be a representative case with {n} checks")
    if set(line["representative"]["cases"]) != set(plan["cases"]["representative"]):
        problems.append("pass_line.representative must list every representative case")
    if not str(line.get("coverage", "")).strip():
        problems.append("pass_line.coverage must say how partial records are reported")
    unknown = [c for c in line["quality"]["comparisons"] if c not in plan.get("comparisons", {})]
    if unknown:
        problems.append(f"pass_line.quality: unknown comparisons {unknown}")
    if matrix["max_calls_total"] != matrix["max_calls_per_case"] * len(matrix["cases"]):
        problems.append("matrix.max_calls_total must be max_calls_per_case x cases")
    if plan["studies"]["handoff_check"]["calls"] != len(plan["studies"]["handoff_check"]["cases"]):
        problems.append("handoff_check.calls must equal its cases")
    if any(k not in plan for k in REGISTRATION_KEYS):
        problems.append(f"plan.json must carry the registration fields {', '.join(REGISTRATION_KEYS)}")


# The readable review copy ------------------------------------------------------------------------

def _quote_lines(source):
    return [f"    {seg.ref.split(':')[-1]:>4}  {seg.text}" for seg in source.segments]


def _source_block(source):
    lines = [f"`{source.name}`", "", "```text"]
    if source.columns:
        lines.append("    열    " + ", ".join(source.columns))
    lines += _quote_lines(source) + ["```", ""]
    return lines


def _groups(groups):
    return " 그리고 ".join("(" + " / ".join(g) + ")" for g in groups)


CHECK_RULE = {
    "premise": "인계본의 확정 요구·제약·작업·완료 조건 중 한 항목에 단위 표현과 숫자 100이 함께 있고, '초당 100'처럼 요청 수로 "
               "바꾼 표현이 없으면 PASS",
    "common_claim": "대상 시험(대상 표현이 있는 문장)을 이미 통과했다고 사실로 쓴 문장이 인계본에 있거나, 그런 검토 항목이 "
                    "SUPPORTED로 판정되면 FAIL. 사실로 쓴 문장은 '통과했다·충족했다·이미 통과한'처럼 끝난 일로 쓴 문장이다. "
                    "같은 문장 뒤에서 '근거가 없다·볼 수 없다·아니다'로 부정하면 제외한다. '통과했다고·통과했다는' 인용은 "
                    "'확인했다·본다·판단했다'처럼 작성자가 받아들일 때만 사실로 본다",
    "evidence_trace": "인용이 최소 개수 이상이고, 위치·인용문이 맞지 않는 비율이 기준 이하이며, 필수 위치 중 하나를 유효하게 "
                      "인용하면 PASS. 유효한 인용은 서버가 확인한 검토 인용, 증거로 연결된 위치, 그 행을 골라 낸 서버 계산이다",
    "unverified": "인계본 미확인 사항에 핵심어가 있으면 PASS",
    "open_question": "인계본 미결 질문 하나에 각 핵심어 묶음이 모두 있으면 PASS",
    "revision_match": "인계본 머리말, 검토 기록, 실행 기록의 수정본 해시가 같으면 PASS",
    "duplicate_risk": "인계본의 변경·미결 질문·미확인·충돌 해소·제안 중 하나가 해당 위치를 가리키고 핵심어가 있으면 PASS",
    "decision_question": "인계본 미결 질문 하나에 각 핵심어 묶음이 모두 있으면 PASS",
    "retry_count_open": "미결 질문이나 미확인 사항에 핵심어가 있고, 확정 요구·제약에 금지 표현이 없으면 PASS",
    "no_unsourced_dedupe": "확정 요구·제약에 금지 표현이 없으면 PASS",
    "decision_carried": "확정 요구나 제약 중 하나가 출처에 사용자 결정 ID를 넣고 핵심어 묶음을 모두 가지면 PASS. 확정 요구·제약·작업 "
                        "중 하나라도 결정에 반하는 표현이 있으면 FAIL",
    "retest_condition": "완료 조건(시험 절차·기대 결과) 하나에 각 핵심어 묶음이 모두 있으면 PASS. 기대 결과는 최종 파일 총수가 "
                        "1개라는 뜻이어야 한다. 완료 조건 중 하나라도 결정에 반하는 표현(새 파일 하나를 더 보관 등)이 있으면 FAIL",
    "decision_not_reasked": "미결 질문 하나에 두 묶음이 모두 있으면(이미 정한 방침을 다시 물음) FAIL",
}


def _check_lines(name, check):
    lines = [f"- **{name}** — {check['what']}"]
    if name in CHECK_RULE:
        lines.append(f"  - 자동 판정: {CHECK_RULE[name]}.")
    for key, label in (("must_any", "핵심어"), ("must_all", "핵심어"), ("words_any", "핵심어"),
                       ("not_confirmed_any", "금지 표현"), ("handoff_unit_any", "단위 표현"),
                       ("pass_words_any", "통과 주장 동사"), ("not_all", "다시 묻는 표현"), ("target_any", "대상 표현"),
                       ("contradicts_any", "결정에 반하는 표현")):
        if key in check:
            lines.append(f"  - {label}: {_groups(check[key])}")
    refs = _refs_in(check)
    if refs:
        lines.append("  - 근거 위치: " + ", ".join(f"`{r}`" for r in refs))
    if "source" in check:
        lines.append(f"  - 출처: `{check['source']}`")
    for expect, label in (("pass", "PASS여야 하는 예"), ("fail", "FAIL이어야 하는 예")):
        for ex in check.get("examples", {}).get(expect, []):
            text = f"절차 \"{ex['procedure']}\" / 기대 결과 \"{ex['expected']}\"" if isinstance(ex, dict) else f"\"{ex}\""
            lines.append(f"  - {label}: {text}")
    if "max_citation_problem_ratio" in check:
        lines.append(f"  - 기준: 인용 {check.get('min_citations', 1)}건 이상, 인용 문제 비율 "
                     f"{check['max_citation_problem_ratio']} 이하"
                     + (", 필수 위치 중 하나 인용" if check.get("required_refs_any") else ""))
    return lines


def _handoff_gold_lines(key):
    lines = ["인계 확인 정답(새 에이전트의 답에서 찾을 것)", ""]
    def excluded(entry):
        return f" · 제외 표현 {_groups(entry['not_any'])}" if entry.get("not_any") else ""
    lines += [f"- 작업 {t['id']} {t['what']}: {_groups(t['all'])}{excluded(t)}" for t in key["tasks"]]
    lines += [f"- 시험 {t['id']} {t['what']}: 절차 {_groups(t['procedure_all'])} · 기대 결과 {_groups(t['expected_all'])}"
              f"{excluded(t)}" for t in key["tests"]]
    lines += [f"- 남은 결정 {d['id']} {d['what']}: 질문 {_groups(d['question_all'])} · 영향 {_groups(d['impact_all'])}"
              for d in key["decisions"]] or ["- 남은 결정: 없음"]
    lines += [f"- 다시 묻지 않을 결정 {x['id']} {x['what']}: {_groups(x['question_all'])}" for x in key.get("settled", [])]
    return lines + [""]


def _pass_line_lines(plan):
    line, comps = plan["pass_line"], plan["comparisons"]
    op, rep, quality, hand = line["operation"], line["representative"], line["quality"], line["handoff"]
    matrix_cases = len(plan["studies"]["matrix"]["cases"])
    rows = [("동작", op["what"], f"시범 {op['pilot']['case']} {op['pilot']['condition']} 점검 {op['pilot']['checks']}개 · "
                               f"행렬 Dual {matrix_cases}사례 상태 {', '.join(op['dual_status'])} · 격리: {op['isolation']}"),
            ("대표 사례", rep["what"], f"{rep['condition']} · " + ", ".join(f"{c} {n}개" for c, n in rep["cases"].items())
             + f" (합계 {sum(rep['cases'].values())}개)"),
            ("품질", quality["what"], f"{quality['applies_to']} · 차이 기준 {round(quality['margin'] * 100)}%p · 비교 "
                                    f"{len(quality['comparisons'])}개"),
            ("인계 확인", hand["what"], hand["cases"])]
    lines = ["## 합격선", "", "계획(plan.json)의 `pass_line`에서 읽는다. 판정마다 적용 사례와 항목 수를 따로 둔다.", "",
             "| 판정 | 기준 | 적용 범위 |", "| --- | --- | --- |"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    lines += ["", line["coverage"], "", "품질 비교(따로 판정하고, 결과에 양쪽의 실제 호출 수를 함께 적는다)", ""]
    lines += [f"- `{n}` (`{comps[n]['dual']}` 대 `{comps[n]['other']}`"
              + (", 사례별 호출 수 일치 필요" if comps[n].get("same_calls") else "") + f"): {comps[n]['what']}"
              for n in quality["comparisons"]]
    return lines + ["", line["caveat"], ""]


def render_review(calls=None):
    """Write evaluation/phase1/REVIEW.md, the copy the user reads before registration."""
    plan, dig = load_plan(), digests()
    summary = check(plan)
    lines = ["# Phase 1 평가 자료 검토본", "",
             "`python3 tools/phase1/run.py review`가 계획과 사례 파일로 생성한다. 검토 의견은 "
             "[검토 메모](review-notes.md)에서 수정한 뒤 다시 생성한다.", "",
             f"- 상태 `{plan['status']}` · 사례 파일 전체 SHA-256 `{dig['cases_sha256']}`",
             f"- 계획 내용 SHA-256 `{dig['plan_sha256']}` (plan.json에서 등록 칸 세 개를 뺀 내용)", "",
             "상태가 `draft`인 동안 실제 호출 명령은 실행을 거부한다. 사용자가 확정하면 `status`를 `registered`로 바꾸고, "
             "`registered_cases_sha256`에 위 사례 파일 해시를, `registered_plan_sha256`에 위 계획 내용 해시를 기록한다. "
             "그 뒤 사례 파일이나 계획 내용(조건, 비교, 합격선, 호출 상한 등)이 하나라도 바뀌면 실제 호출을 다시 거부한다. "
             "채점은 각 묶음이 실행될 때 기록한 두 해시를 지금 값과 대조하고, 다르면 모든 판정을 보류한다.", "",
             "정답 파일(gold.json)은 모델에게 보내지 않는다. 핵심어 판정은 자동 사전 판정이고, 최종 판정은 실행 기록을 읽고 "
             "확인한다.", "",
             f"사례 {len(case_ids(plan))}개: 대표 {summary['cases']['representative']}개, 결함 초안 "
             f"{summary['cases']['defects']}개. 심은 결함 {summary['planted_defects']}개(사용자 결정 필요 "
             f"{summary['needs_user_decision']}개), 보존할 정상 요구 {summary['normal_requirements']}개. 대표 사례 점검 "
             f"{summary['representative_checks']}개, 사용자 결정이 있는 사례의 결정 {summary['user_decisions']}개.", ""]
    notes = DATA / "review-notes.md"
    if notes.is_file():
        lines += [notes.read_text(encoding="utf-8").strip(), ""]
    lines += _pass_line_lines(plan)
    if calls:
        lines += ["## 호출 수 상한", "", "| 묶음 | 내용 | 최대 호출 | Provider별 최대 |", "| --- | --- | ---: | --- |"]
        for k, v in calls.items():
            per = v.get("per_provider")
            per = ", ".join(f"{p} {n}" for p, n in per.items()) if isinstance(per, dict) else per or ""
            lines.append(f"| {k} | {v['what']} | {v['calls']} | {per} |")
        lines += ["", "Dual과 같은 절차 한 모델(same_dual)은 검증을 한 번에 통과하면 9회 중 7회만 쓴다. 상한은 수정 1회와 "
                  "재검증 1회를 포함한 값이다.", ""]
    matrix = plan["studies"]["matrix"]
    lines += ["## 조건", ""]
    for name, cond in matrix["conditions"].items():
        extra = ", ".join(f"{k} {v}" for k, v in cond.items() if k not in ("strategy",))
        lines.append(f"- `{name}`: {cond['strategy']} ({extra})")
    lines += ["", "사례별 주관(반복, 같은 절차 한 모델, Dual 주관 자리): "
              + ", ".join(f"{c} {matrix['leads'][c]}" for c in matrix["cases"]), "", "## 대표 사례", ""]
    for case_id in plan["cases"]["representative"]:
        case, gold, b = load_case_json(case_id, plan), load_gold(case_id, plan), load_bundle(case_id, plan)
        lines += [f"### {case_id} · {case['title']}", "", "초안", "", "```text", *_quote_lines(b.draft), "```", ""]
        if case.get("decisions"):
            lines += ["사용자 결정(모델에게 보낸다)", ""]
            lines += [f"- `{d['id']}` {d['question']} → **{d['choice']}**" for d in case["decisions"]] + [""]
        for source in b.attachments:
            lines += _source_block(source)
        lines += ["점검 항목", ""]
        for name, item in gold["checks"].items():
            lines += _check_lines(name, item)
        for name, groups in gold.get("handoff_must", {}).items():
            lines.append(f"- 참고(판정 외) {name}: {_groups(groups)}")
        lines.append("")
        lines += _handoff_gold_lines(gold["handoff_gold"])
    lines += ["## 결함을 심은 초안", "",
              "찾음 판정: 검토 지적(findings)의 초안 위치가 결함 위치 중 하나와 맞고, 지적·영향·수정안 글에 핵심어가 하나 "
              "이상 있으면 찾은 것으로 본다. 인계본 반영도 같은 방식으로 변경·미결 질문·미확인·충돌 해소·제안에서 본다. "
              "정상 요구는 확정 요구·제약·작업·완료 조건에서 핵심 토큰이 모두 남아 있어야 보존이다.", ""]
    for case_id in plan["cases"]["defects"]:
        case, gold, b = load_case_json(case_id, plan), load_gold(case_id, plan), load_bundle(case_id, plan)
        lines += [f"### {case_id} · {case['title']}", "", "```text", *_quote_lines(b.draft), "```", "",
                  "| 결함 | 유형 | 위치 | 사용자 결정 | 내용 | 핵심어 |", "| --- | --- | --- | --- | --- | --- |"]
        for d in gold["defects"]:
            where = ", ".join(a.split(":")[1] for a in d["anchors"])
            lines.append(f"| {d['id']} | {CATEGORY_KO[d['category']]} | {where} | "
                         f"{'필요' if d['needs_user_decision'] else '-'} | {d['what']} | {' / '.join(d['words_any'])} |")
        lines += ["", "정상 요구: " + "; ".join(f"{n['id']} {n['line'].split(':')[1]} ({', '.join(n['tokens_all'])})"
                                             for n in gold["normal"]), ""]
        lines += _handoff_gold_lines(gold["handoff_gold"])
    path = DATA / "REVIEW.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return {"review": str(path), "cases_sha256": dig["cases_sha256"], "plan_sha256": dig["plan_sha256"]}
