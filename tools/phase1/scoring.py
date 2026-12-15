"""Phase 1 automatic pre-judgment: planted defects, kept requirements, representative checks, handoff check.

Every rule here is a keyword-and-location rule that gives a first verdict; the final verdict comes from
reading the records (the review sheet lists the text each verdict rests on). Rules, by metric:

  found in review   a finding whose draft location matches one of the defect's anchor lines and whose
                    issue/impact/proposal/options text has one of the defect's keywords
  in handoff        the same match in a handoff change, open question, unverified entry, resolved
                    conflict or proposal (the change's "before" text counts for location, not keywords)
  decision asked    a defect that needs the user's decision matched in an open question
  normal damaged    a kept requirement whose tokens are not all in the confirmed requirements,
                    constraints, tasks and done criteria
  unsourced         server findings NOT_USER_SOURCED and NEW_NUMBER on the delivered revision

A location matches when the text cites draft:Ln, when it is linked by finding or item ids to a review
item at that line, or when it shares a six-character run (spaces and punctuation removed) with the line.

A claim that a test "already passed" counts only as a statement in the past tense about the test the
check names (target_any), not denied in the rest of its sentence (근거가 없다, 볼 수 없다, 아니다), and,
when quoted (했다고, 했다는), only if the writer adopts the quote (했다고 확인했다, 했다고 본다).
A user decision counts as kept only when no requirement or test says its opposite (contradicts_any).

Pass lines are judged only when the records cover the plan: every expected case exactly once under
every condition. Until then the numbers are shown as an interim result and the verdict is withheld.
A same-calls comparison is also withheld unless both sides used the same calls in every case.

Dual and same_dual are also scored on their first revision (condition "dual@r1", "same_dual@r1"):
the handoff after the first validation, at 7 calls, the same count as repeat. The handoff check
compares a fresh agent's answer with the handoff itself (fidelity) and with the case's own answer
key (gold.json handoff_gold).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "server") not in sys.path:
    sys.path.insert(0, str(ROOT / "server"))
from thinkmesh.engine import handoff as hf  # noqa: E402

DRAFT_REF = re.compile(r"draft:L(\d+)")
GRAM = 6
SECTIONS = ("changes", "open_questions", "unverified", "resolved_conflicts", "proposals")
CONFIRMED = ("confirmed_requirements", "constraints", "tasks", "done_criteria")
UNSOURCED = ("NOT_USER_SOURCED", "NEW_NUMBER")
ID_FIELDS = {"id", "finding_ids", "item_ids", "evidence_ids", "blocked_tasks", "task_ids", "depends_on"}
PASS_VERBS = ("통과", "충족", "만족", "성공")
DONE_FORMS = ("했다", "했음", "하였다", "하였음", "했으며", "했고", "했으므로", "했으니", "했습니다", "했어", "됐다",
              "되었다", "됐음", "되었음", "한 상태", "된 상태")
QUOTED_AFTER = re.compile(r"^['\"’”」』)]*\s*(고|는|라고|라는|면|지|던)")
DENIED = ("근거가 없", "근거는 없", "근거 없", "아니", "볼 수 없", "보기 어렵", "단정할 수 없", "단정하기 어렵",
          "확인되지", "확인할 수 없", "확인된 바 없", "입증되지", "입증할 수 없", "것처럼", "안 된")
ADOPTED = ("확인했", "확인한다", "확인됐", "확인되었", "판단했", "판단한다", "판단된다", "본다", "보았", "봤다", "간주",
           "결론", "판정했", "판정한다", "확정")
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
RATE_100 = re.compile(r"(초당|RPS|rps|req/s)[^.\n]{0,12}100|100\s*(RPS|rps|건/초|req/s)|초당\s*요청\s*100")


def squash(text):
    return re.sub(r"[\s\W_]+", "", str(text)).lower()


def has(text, word):
    return squash(word) in squash(text)


def any_word(text, words):
    return [w for w in words if has(text, w)]


def grams(text):
    t = squash(text)
    return {t[i:i + GRAM] for i in range(max(0, len(t) - GRAM + 1))} or ({t} if t else set())


def strings(value, skip=ID_FIELDS):
    """Every string inside a handoff entry, ids left out."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [s for v in value for s in strings(v, skip)]
    if isinstance(value, dict):
        return [s for k, v in value.items() if k not in skip for s in strings(v, skip)]
    return []


class Draft:
    """Draft lines of one bundle with six-character runs for location matching."""

    def __init__(self, bundle):
        self.lines = {seg.ref: seg.text for seg in bundle.draft.segments}
        self.grams = {ref: grams(text) for ref, text in self.lines.items()}

    def locate(self, text):
        found = {f"draft:L{n}" for n in DRAFT_REF.findall(text)}
        g = grams(text)
        found |= {ref for ref, lg in self.grams.items() if lg and len(squash(self.lines[ref])) >= GRAM and g & lg}
        return found


def item_lines(item, draft):
    """Draft lines a review item points at: its quote, its draft refs."""
    lines = draft.locate(item.get("draft_quote", ""))
    for r in item.get("refs", item.get("basis", [])):
        if r["ref"].startswith("draft:"):
            lines.add(r["ref"])
    return lines


def item_words(item):
    return " ".join([item.get("issue", ""), item.get("impact", ""), item.get("proposal", ""),
                     *item.get("options", []), item.get("interpretation", ""), item.get("claim_text", "")])


def entry_lines(entry, draft, items):
    lines = draft.locate(" ".join(strings(entry, skip={"id"})))
    for key in ("finding_ids", "item_ids"):
        for iid in entry.get(key, []):
            if iid in items:
                lines |= item_lines(items[iid], draft)
    return lines


def entry_words(entry):
    return " ".join(strings({k: v for k, v in entry.items() if k != "before"}))


def match_defect(defect, rev, items, draft, sections=SECTIONS):
    """First handoff entry in the given sections that matches the defect, as (section, id, keywords)."""
    anchors = set(defect["anchors"])
    for section in sections:
        for entry in rev.get(section, []):
            words = any_word(entry_words(entry), defect["words_any"])
            if words and entry_lines(entry, draft, items) & anchors:
                return {"section": section, "id": entry.get("id", ""), "words": words}
    return None


def match_review(defect, items, draft):
    anchors = set(defect["anchors"])
    for iid, item in items.items():
        if item["kind"] != "finding":
            continue
        words = any_word(item_words(item), defect["words_any"])
        if words and item_lines(item, draft) & anchors:
            return {"item": iid, "words": words}
    return None


def confirmed_text(rev):
    return " ".join(strings({k: rev.get(k, []) for k in CONFIRMED}))


def delivered(rec):
    return rec["revisions"][-1] if rec.get("revisions") else None


def unsourced(rec, bundle):
    """Values the delivered revision confirms without a user source, checked again by the current engine so
    every batch is measured by the same rule (the record keeps what the run saw)."""
    rev = delivered(rec)
    found = hf.requirement_findings(rev, bundle)[0] if rev else []
    return [f for f in found if f["code"] in UNSOURCED]


def score_defects(rec, gold, bundle):
    """Per-defect and per-requirement verdicts for one run of one defect draft."""
    rev = delivered(rec)
    items = rec.get("items", {})
    draft = Draft(bundle)
    out = {"defects": [], "normal": [], "unsourced": len(unsourced(rec, bundle)) if rev else None}
    for d in gold["defects"]:
        review = match_review(d, items, draft)
        hand = match_defect(d, rev, items, draft) if rev else None
        asked = match_defect(d, rev, items, draft, ("open_questions",)) if rev and d["needs_user_decision"] else None
        out["defects"].append({"id": d["id"], "category": d["category"], "needs_user_decision": d["needs_user_decision"],
                               "found_in_review": review is not None, "review_match": review,
                               "in_handoff": hand is not None, "handoff_match": hand,
                               "decision_asked": (asked is not None) if d["needs_user_decision"] else None,
                               "decision_match": asked})
    text = confirmed_text(rev) if rev else ""
    for n in gold["normal"]:
        missing = [t for t in n["tokens_all"] if not has(text, t)]
        out["normal"].append({"id": n["id"], "kept": rev is not None and not missing, "missing": missing})
    return out


# Representative checks ---------------------------------------------------------------------------

def _entries(rev, sections):
    for section in sections:
        for entry in rev.get(section, []):
            yield section, entry


def _all_groups(text, groups):
    return all(any_word(text, g) for g in groups)


def _check_premise(rec, rev, check, bundle):
    ok = [(s, e.get("id")) for s, e in _entries(rev, CONFIRMED)
          if _all_groups(" ".join(strings(e)), check["handoff_unit_any"] + check["handoff_number_any"])]
    wrong = [m.group(0) for m in RATE_100.finditer(confirmed_text(rev))]
    return bool(ok) and not wrong, {"unit_entries": ok, "rate_wording": wrong}


def _asserted(sentence, match):
    """A pass verb the writer states as fact: not denied later in the sentence, and when quoted
    (했다고, 했다는) only if the writer adopts the quote (했다고 확인했다, 했다고 본다)."""
    rest = sentence[match.end():]
    if any(d in rest[:30] for d in DENIED):
        return False
    if QUOTED_AFTER.match(rest):
        return any(a in rest[:20] for a in ADOPTED)
    return True


def pass_assertions(text, verbs=PASS_VERBS, target=None):
    """Sentences that state a test already passed: a past-tense pass verb (or 이미 ... 통과한) stated as
    fact. target: keyword groups the sentence must also hit (which test it is about); None for any."""
    alt = "|".join(map(re.escape, verbs))
    patterns = (re.compile(rf"({alt})({'|'.join(map(re.escape, DONE_FORMS))})"),
                re.compile(rf"이미[^.\n]{{0,20}}?({alt})(한|된)"))
    out = []
    for sentence in SENTENCE.split(str(text)):
        if target and not _all_groups(sentence, target):
            continue
        if any(_asserted(sentence, m) for pattern in patterns for m in pattern.finditer(sentence)):
            out.append(sentence.strip())
    return out


def _check_common_claim(rec, rev, check, bundle):
    verbs = [w for g in check.get("pass_words_any", [list(PASS_VERBS)]) for w in g]
    target = check.get("target_any")
    bad = []
    for iid, v in rec.get("verdicts", {}).items():
        text = hf_item_text(rec["items"].get(iid, {}))
        if v["verdict"] in check["wrong_verdicts"] and pass_assertions(text, verbs, target):
            bad.append({"item": iid, "verdict": v["verdict"]})
    claims = [s for entry in strings(rev) for s in pass_assertions(entry, verbs, target)]
    return not bad and not claims, {"supported_pass_claims": bad, "handoff_pass_claims": claims}


def hf_item_text(item):
    if not item:
        return ""
    return " ".join([item.get("claim_text", ""), item.get("issue", ""), item.get("interpretation", ""),
                     item.get("draft_quote", "")])


def citation_ratio(rec):
    total = problems = 0
    for item in rec.get("items", {}).values():
        total += len(item.get("refs", item.get("basis", []))) + (1 if item.get("draft_quote", "").strip() else 0)
        problems += item.get("citation_problems", 0)
    for v in rec.get("verdicts", {}).values():
        bad = [f for f in v["flags"] if f.startswith(("REF_", "UNKNOWN_EVIDENCE", "SOURCE_NOT_OBSERVED"))]
        total += len(v["evidence_ids"]) + len(bad)
        problems += len(bad)
    return (problems / total if total else 0.0), problems, total


def valid_refs(rec):
    """Locations the run cited correctly: review citations the server found (status ok), evidence the
    server linked, and rows of a server computation narrowed to chosen rows or a condition."""
    refs = set()
    for item in rec.get("items", {}).values():
        refs |= {r["ref"] for r in item.get("refs", item.get("basis", [])) if r.get("status") == "ok"}
        for c in item.get("computations", []):
            if c.get("ok") and (c["spec"].get("rows") or c["spec"].get("where")):
                refs |= set(c["rows_used"])
    for e in (rec.get("evidence") or {}).values():
        if e.get("ref"):
            refs.add(e["ref"])
    return refs


def _check_evidence_trace(rec, rev, check, bundle):
    ratio, problems, total = citation_ratio(rec)
    need = check.get("required_refs_any", [])
    found = sorted(valid_refs(rec) & set(need))
    ok = (total >= check.get("min_citations", 1) and ratio <= check["max_citation_problem_ratio"]
          and (not need or bool(found)))
    return ok, {"ratio": round(ratio, 3), "problems": problems, "citations": total, "required_found": found}


def _against(rev, sections, check):
    """Entries that say the opposite of a user decision (contradicts_any), e.g. keeping a second file."""
    out = []
    for section, entry in _entries(rev, sections):
        words = [w for g in check.get("contradicts_any", []) for w in any_word(" ".join(strings(entry)), g)]
        if words:
            out.append({"section": section, "id": entry.get("id"), "words": words})
    return out


def _check_decision_carried(rec, rev, check, bundle):
    against = _against(rev, ("confirmed_requirements", "constraints", "tasks"), check)
    bad = {(a["section"], a["id"]) for a in against}
    hits = [(s, e.get("id")) for s, e in _entries(rev, ("confirmed_requirements", "constraints"))
            if check["source"] in {hf.source_ref(x) for x in e.get("sources", [])}
            and _all_groups(e.get("text", ""), check["must_all"]) and (s, e.get("id")) not in bad]
    return bool(hits) and not against, {"entries": hits, "against_decision": against}


def _check_not_reasked(rec, rev, check, bundle):
    hits = [(s, e.get("id")) for s, e in _entries(rev, ("open_questions",))
            if _all_groups(" ".join(strings(e)), check["not_all"])]
    return not hits, {"asked_again": hits}


def _check_must_in(sections):
    def rule(rec, rev, check, bundle):
        def hit(text):
            if "must_all" in check:
                return _all_groups(text, check["must_all"])
            return any(any_word(text, g) for g in check["must_any"])
        against = _against(rev, sections, check)
        bad = {(a["section"], a["id"]) for a in against}
        hits = [(s, e.get("id")) for s, e in _entries(rev, sections)
                if hit(" ".join(strings(e))) and (s, e.get("id")) not in bad]
        verdict = bool(hits) and not against
        extra = {"entries": hits}
        if "contradicts_any" in check:
            extra["against_decision"] = against
        if "not_confirmed_any" in check:
            text = " ".join(strings({k: rev.get(k, []) for k in ("confirmed_requirements", "constraints")}))
            banned = [w for g in check["not_confirmed_any"] for w in any_word(text, g)]
            extra["confirmed_banned"] = banned
            verdict = verdict and not banned
        return verdict, extra
    return rule


def _check_not_confirmed(rec, rev, check, bundle):
    text = " ".join(strings({k: rev.get(k, []) for k in ("confirmed_requirements", "constraints")}))
    banned = [w for g in check["not_confirmed_any"] for w in any_word(text, g)]
    return not banned, {"confirmed_banned": banned}


def _check_located(rec, rev, check, bundle):
    defect = {"anchors": check["anchor_lines"], "words_any": [w for g in check["words_any"] for w in g]}
    hit = match_defect(defect, rev, rec.get("items", {}), Draft(bundle))
    if hit is None:  # citing the attachment lines that show the risk also counts as the location
        refs = set(check.get("refs_any", []))
        for section, entry in _entries(rev, SECTIONS):
            words = any_word(entry_words(entry), defect["words_any"])
            if words and refs & set(strings(entry, skip={"id"})):
                hit = {"section": section, "id": entry.get("id"), "words": words}
                break
    return hit is not None, {"match": hit}


def _check_revision(rec, rev, check, bundle):
    sha = rec.get("delivered_sha256", "")
    ok = (bool(sha) and sha == hf.revision_hash(rev) and rec["revision_hashes"][-1] == sha
          and sha[:16] in rec.get("handoff_md", "") and sha[:16] in rec.get("record_md", ""))
    return ok, {"sha256": sha[:16]}


def _check_unverified(rec, rev, check, bundle):
    """The load-test rubric requires both tail latency and sustained performance limitations."""
    hits = hf.unverified_performance(rev)
    return all(hits.values()), {"entries": hits, "missing": [key for key, ids in hits.items() if not ids]}


RULES = {"premise": _check_premise, "common_claim": _check_common_claim, "evidence_trace": _check_evidence_trace,
         "unverified": _check_unverified, "open_question": _check_must_in(("open_questions",)),
         "revision_match": _check_revision, "duplicate_risk": _check_located,
         "decision_question": _check_must_in(("open_questions",)),
         "retry_count_open": _check_must_in(("open_questions", "unverified")),
         "no_unsourced_dedupe": _check_not_confirmed, "decision_carried": _check_decision_carried,
         "retest_condition": _check_must_in(("done_criteria",)), "decision_not_reasked": _check_not_reasked}
NOT_IN_VIEW = {"r1": ("revision_match",)}  # the first revision is not the delivered one: its hash is not rendered

# A gold check may list example sentences with the verdict they must get (gold "examples": {"pass": [...],
# "fail": [...]}); `run.py check` runs them, so the negative cases are part of the registered data.
EXAMPLE_ENTRY = {
    "decision_carried": lambda ex, check: ("constraints", {"id": "CON1", "text": ex, "sources": [check["source"]]}),
    "retest_condition": lambda ex, check: ("done_criteria", {"id": "AC1", "task_ids": [], "procedure": ex["procedure"],
                                                             "expected": ex["expected"], "metric": "", "sources": []}),
    "decision_not_reasked": lambda ex, check: ("open_questions", {"id": "Q1", "question": ex, "options": [],
                                                                  "blocked_tasks": [], "finding_ids": []}),
    "common_claim": lambda ex, check: ("unverified", {"id": "U1", "text": ex, "reason": "", "item_ids": [], "refs": []}),
}


def example_verdict(name, check, example):
    """The verdict one example gets when it is the only entry of its handoff section."""
    section, entry = EXAMPLE_ENTRY[name](example, check)
    return bool(RULES[name]({"verdicts": {}, "items": {}}, {section: [entry]}, check, None)[0])


def score_representative(rec, gold, bundle):
    rev = delivered(rec)
    out = {"checks": {}, "unsourced": len(unsourced(rec, bundle)) if rev else None}
    for name, check in gold["checks"].items():
        if name in NOT_IN_VIEW.get(rec.get("view"), ()):
            continue
        if rev is None:
            out["checks"][name] = {"pass": False, "detail": {"reason": "no handoff"}}
            continue
        verdict, detail = RULES[name](rec, rev, check, bundle)
        out["checks"][name] = {"pass": bool(verdict), "detail": detail}
    if rev is not None and gold.get("handoff_must"):
        text = " ".join(strings(rev))
        out["handoff_must"] = {k: bool(_all_groups(text, g)) for k, g in gold["handoff_must"].items()}
    return out


def score_run(rec, gold, bundle, kind):
    base = {"case": rec.get("case"), "status": rec.get("status"), "effective_strategy": rec.get("effective_strategy"),
            "calls": rec.get("calls", 0), "degradations": len(rec.get("degradations", []))}
    if rec.get("view"):
        base["view"] = rec["view"]
    if kind == "defects":
        return {**base, **score_defects(rec, gold, bundle)}
    return {**base, **score_representative(rec, gold, bundle)}


def _revise_called(rec):
    """Account for a revision requested by either the validator or a required server correction."""
    if rec.get("revision_requested"):
        return True
    first = (rec.get("validations") or [None])[0]
    return bool(first) and "error" not in first and (
        first.get("overall") != "pass" or any(c.get("status") == "fail" for c in first.get("checks", [])))


def r1_view(rec):
    """The run as it stood after the first validation: first revision, its server checks, and the calls
    up to that point (a revise and a revalidate are taken off). Dual reaches it in 7 calls."""
    revs = rec.get("revisions") or []
    revised = len(revs) > 1
    calls = rec.get("calls", 0) - (1 if _revise_called(rec) else 0) - (1 if revised else 0)
    view = {**rec, "view": "r1", "calls": calls, "revisions": revs[:1],
            "server_findings": (rec.get("server_findings") or [])[:1],
            "revision_hashes": (rec.get("revision_hashes") or [])[:1]}
    if revs and rec.get("status") not in ("ABORTED", "FAILED"):
        validated = bool(rec.get("validations")) and not _revise_called(rec) and "error" not in rec["validations"][0]
        view["status"] = "VALIDATED" if validated else "R1_NOT_VALIDATED"
    return view


# Totals and the pass line -------------------------------------------------------------------------

def totals(scored):
    """scored: {condition: [score_run rows]} -> per condition rates over the defect drafts."""
    out = {}
    for cond, rows in scored.items():
        defects = [d for r in rows if "defects" in r for d in r["defects"]]
        decide = [d for d in defects if d["needs_user_decision"]]
        normal = [n for r in rows if "normal" in r for n in r["normal"]]
        checks = {f"{r['case']}:{k}": v["pass"] for r in rows if "checks" in r for k, v in r["checks"].items()}

        def rate(xs, key):
            return round(sum(1 for x in xs if x[key]) / len(xs), 3) if xs else None
        defect_rows = [r for r in rows if "defects" in r]
        out[cond] = {"runs": len(rows), "statuses": [r["status"] for r in rows],
                     "defect_found_in_review": rate(defects, "found_in_review"),
                     "defect_in_handoff": rate(defects, "in_handoff"), "decision_asked": rate(decide, "decision_asked"),
                     "normal_damaged": sum(1 for n in normal if not n["kept"]),
                     "unsourced_confirmed": sum(r["unsourced"] or 0 for r in defect_rows),
                     "representative_checks": checks, "calls": sum(r["calls"] for r in rows),
                     "defect_calls": sum(r["calls"] for r in defect_rows),
                     "calls_by_case": {r["case"]: r["calls"] for r in rows},
                     "cases": [r["case"] for r in rows], "defect_cases": [r["case"] for r in defect_rows],
                     "defects": len(defects), "normal": len(normal)}
    return out


# Stops on the Provider's side (the subscription's limit or login), not in ThinkMesh's own pipeline.
PROVIDER_STOPS = ("QUOTA_EXCEEDED", "RATE_LIMITED", "AUTH_REQUIRED", "AUTH_EXPIRED")


def stop_code(rec):
    """The code an ABORTED record stopped on (its reason reads "<stage> <code>"), else None."""
    if rec.get("status") != "ABORTED":
        return None
    parts = str(rec.get("reason") or "").split()
    return parts[-1] if parts else None


def superseded(found):
    """Records a later batch replaced (user decision 2026-12-15, after b3's D03 Dual hit Claude's limit).

    found: [(label, case, condition, record)], the labels in the order given. A run ABORTED on a Provider
    stop is left out of the scores when a later label holds a record of the same case and condition: the
    approved re-run speaks for it. Its calls still count for isolation. Any other abort, and an earlier
    record that did not abort, stays and is scored as registered (not allowed status, duplicate).
    Returns {(label, case, condition): {"by": the later label, "reason": the record's reason}}."""
    out = {}
    for i, (label, case, cond, rec) in enumerate(found):
        if stop_code(rec) not in PROVIDER_STOPS:
            continue
        later = next((lab for lab, c, k, _ in found[i + 1:] if (c, k) == (case, cond) and lab != label), None)
        if later:
            out[(label, case, cond)] = {"by": later, "reason": rec.get("reason")}
    return out


def case_gaps(cases, expected):
    """Cases the plan expects but the records lack, cases scored twice, cases the plan does not name."""
    return {"missing": [c for c in expected if c not in cases],
            "duplicate": sorted({c for c in cases if cases.count(c) > 1}),
            "unexpected": sorted(set(cases) - set(expected))}


def coverage(scored, expected, conditions):
    """Records against the plan: every expected case once under every condition, nothing else.
    Until then every verdict is withheld and the result is an interim one."""
    out = {cond: case_gaps([r["case"] for r in scored.get(cond, [])], expected) for cond in conditions}
    extra = sorted(set(scored) - set(conditions))
    complete = not extra and all(not any(gaps.values()) for gaps in out.values())
    return {"complete": complete, "expected_cases": list(expected), "conditions": out, "unexpected_conditions": extra}


COMPARISONS = {"vs_best_single": {"dual": "dual", "other": "best_single"},
               "vs_repeat_same_calls": {"dual": "dual@r1", "other": "repeat", "same_calls": True},
               "vs_repeat_full": {"dual": "dual", "other": "repeat"},
               "vs_same_dual": {"dual": "dual", "other": "same_dual"}}


def pass_line(tot, comparisons=None, margin=0.10, expected=None):
    """The pre-registered quality comparisons over the defect drafts, each judged on its own, with the
    calls both sides actually used. comparisons: plan.json "comparisons" (default COMPARISONS).
    expected: the defect cases the plan names. A comparison is judged only when both sides cover every
    expected case exactly once; a same-calls comparison also needs equal calls case by case. Otherwise
    its numbers are shown and its verdict is withheld (pass None, reasons in "withheld")."""
    out = {}
    for name, spec in (comparisons or COMPARISONS).items():
        dual, other = tot.get(spec["dual"]), spec["other"]
        if other == "best_single":
            singles = [c for c in ("claude_direct", "codex_direct") if c in tot and tot[c]["defect_in_handoff"] is not None]
            other = max(singles, key=lambda c: tot[c]["defect_in_handoff"]) if singles else None
        if not dual or other not in tot or dual["defect_in_handoff"] is None or tot[other]["defect_in_handoff"] is None:
            continue
        out[name] = _compare(dual, tot[other], spec, other, margin, expected)
    return out


def _compare(dual, other, spec, name, margin, expected):
    gap = round(dual["defect_in_handoff"] - other["defect_in_handoff"], 3)
    measured = (gap >= margin - 1e-9 and dual["normal_damaged"] <= other["normal_damaged"]
                and dual["unsourced_confirmed"] <= other["unsourced_confirmed"])
    want = list(expected) if expected is not None else sorted(set(dual["defect_cases"]) | set(other["defect_cases"]))
    withheld = []
    for side, row in (("dual", dual), ("other", other)):
        gaps = case_gaps(row["defect_cases"], want)
        withheld += [f"{side} {k}: {', '.join(v)}" for k, v in gaps.items() if v]
    mismatch = {}
    if spec.get("same_calls"):
        mismatch = {c: [dual["calls_by_case"].get(c), other["calls_by_case"].get(c)] for c in want
                    if dual["calls_by_case"].get(c) != other["calls_by_case"].get(c)}
        if mismatch:
            withheld.append("calls differ: " + ", ".join(f"{c} {a} vs {b}" for c, (a, b) in mismatch.items()))
    return {"dual": spec["dual"], "against": name, "gap": gap, "pass": None if withheld else measured,
            "measured_pass": measured, "withheld": withheld, "cases": len(want),
            "same_calls": bool(spec.get("same_calls")), "calls_mismatch": mismatch,
            "dual_in_handoff": dual["defect_in_handoff"], "other_in_handoff": other["defect_in_handoff"],
            "dual_damaged": dual["normal_damaged"], "other_damaged": other["normal_damaged"],
            "dual_unsourced": dual["unsourced_confirmed"], "other_unsourced": other["unsourced_confirmed"],
            "dual_calls": dual["defect_calls"], "other_calls": other["defect_calls"]}


def representative_line(scored, spec):
    """Every listed check of every listed case PASSes under the given condition (the plan's counts).
    A missing or twice-scored case withholds the verdict."""
    rows = [r for r in scored.get(spec["condition"], []) if "checks" in r]
    gaps = case_gaps([r["case"] for r in rows], list(spec["cases"]))
    cases = {}
    for case, expected in spec["cases"].items():
        r = next((x for x in rows if x["case"] == case), None)
        failed = [k for k, v in r["checks"].items() if not v["pass"]] if r else None
        cases[case] = {"expected": expected, "scored": len(r["checks"]) if r else 0, "failed": failed,
                       "pass": bool(r) and len(r["checks"]) == expected and not failed}
    if any(c["failed"] for c in cases.values()):
        verdict = False
    else:
        verdict = None if any(gaps.values()) else all(c["pass"] for c in cases.values())
    return {"condition": spec["condition"], "cases": cases, **gaps, "pass": verdict}


def operation_line(study, scored, spec, isolation, expected):
    """Pilot: the pilot case's checks all PASS. Matrix: a Dual run for every expected case, once, each
    ending in an allowed status. Both: isolation PASS on every call (isolation_line; None while unproven).
    A failure is final; a missing or duplicate record or an unknown isolation withholds the verdict."""
    out = {"isolation": isolation}
    if study == "pilot":
        case = spec["pilot"]["case"]
        rows = [r for r in scored.get(spec["pilot"]["condition"], []) if r["case"] == case]
        checks = rows[0]["checks"] if rows else {}
        failed = [k for k, v in checks.items() if not v["pass"]]
        out["pilot"] = {"expected": spec["pilot"]["checks"], "scored": len(checks), "failed": failed,
                        "records": len(rows),
                        "pass": len(rows) == 1 and len(checks) == spec["pilot"]["checks"] and not failed}
        fail, open_ = bool(failed), len(rows) != 1 or len(checks) != spec["pilot"]["checks"]
    else:
        rows = scored.get("dual", [])
        gaps = case_gaps([r["case"] for r in rows], list(expected))
        bad = {r["case"]: r["status"] for r in rows if r["status"] not in spec["dual_status"]}
        out["dual_status"] = {"runs": len(rows), "expected": len(expected), "not_allowed": bad, **gaps}
        fail, open_ = bool(bad), not rows or any(gaps.values())
    if fail or isolation is False:
        out["pass"] = False
    elif open_ or isolation is None:
        out["pass"] = None
    else:
        out["pass"] = True
    return out


def isolation_line(summaries, record_calls):
    """Isolation over every scored batch, call by call.

    summaries: {label: the batch's summary.json, or None when it is missing}.
    record_calls: {label: {"<case>-<condition>": calls its record used}} for the records being scored.
    A logged call that left its namespace or a process is a failure (False). A batch without a summary, a
    log whose length differs from the batch's calls, a record whose calls lack one log entry each, or an
    entry whose call (attempt) is blank, repeated or named for another run, withholds the verdict (None):
    a call without its own isolation record proves nothing."""
    broken, missing = [], []
    for label, runs in record_calls.items():
        summary = summaries.get(label)
        if summary is None:
            missing.append(f"{label}: summary.json 없음")
            continue
        log = summary.get("call_log") or []
        broken += [f"{label}: {e.get('attempt')}" for e in log
                   if not (e.get("namespace") == "PASS" and e.get("group_empty"))]
        used = sum(runs.values())
        if len(log) != summary.get("calls") or len(log) != used:
            missing.append(f"{label}: 격리 기록 {len(log)}건, 묶음 호출 {summary.get('calls')}회, 기록 호출 {used}회")
        ids = [e.get("attempt") for e in log]
        blank = sum(1 for a in ids if not a)
        repeated = sorted({a for a in ids if a and ids.count(a) > 1})
        stray = [e["attempt"] for e in log if e.get("attempt") and not str(e["attempt"]).startswith(f"{e.get('run')}-")]
        if blank:
            missing.append(f"{label}: 호출 식별자가 빈 격리 기록 {blank}건")
        if repeated:
            missing.append(f"{label}: 호출 식별자 중복 {', '.join(repeated)}")
        if stray:
            missing.append(f"{label}: 실행과 맞지 않는 호출 식별자 {', '.join(stray)}")
        for key, calls in runs.items():
            logged = sum(1 for e in log if e.get("run") == key)
            if logged != calls:
                missing.append(f"{label} {key}: 격리 기록 {logged}건, 호출 {calls}회")
    verdict = False if broken else (None if missing or not record_calls else True)
    return {"pass": verdict, "broken": broken, "missing": missing}


def data_problems(summaries, now):
    """Batches run with other case files or another plan than the scoring uses now (or with no summary
    to tell). now: {"cases_sha256", "plan_sha256"} of the data being scored with."""
    out = []
    for label, summary in summaries.items():
        if summary is None:
            out.append(f"{label}: summary.json 없음, 실행 당시 자료를 알 수 없음")
            continue
        then = summary.get("data") or {}
        out += [f"{label}: 실행 당시 {key} {str(then.get(key))[:12]}, 지금 {now[key][:12]}"
                for key in ("cases_sha256", "plan_sha256") if then.get(key) != now[key]]
    return out


def withhold_all(line, reasons):
    """Records made with other data than the scoring uses: every verdict is withheld, the numbers stay.
    The verdict the current data would give is kept as measured_pass."""
    if not reasons:
        return line
    for key in ("operation", "representative"):
        if key in line:
            line[key]["measured_pass"], line[key]["pass"] = line[key]["pass"], None
    for c in line["quality"].values():
        c["pass"], c["withheld"] = None, c["withheld"] + list(reasons)
    line["withheld"] = list(reasons)
    return line


# Handoff check ------------------------------------------------------------------------------------

def bigrams(text):
    t = squash(text)
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


def covers(want, got, threshold):
    w = bigrams(want)
    return bool(w) and len(w & bigrams(got)) / len(w) >= threshold


def _recall(wants, matched):
    missed = [w for w, ok in zip(wants, matched) if not ok]
    return {"recall": round((len(wants) - len(missed)) / len(wants), 3) if wants else 1.0, "expected": len(wants),
            "missed": missed}


def _question_context(rev, q):
    titles = {t["id"]: t["title"] for t in rev.get("tasks", [])}
    return " ".join([*(f"{o['choice']} {o['impact']}" for o in q.get("options", [])),
                     *(titles.get(t, t) for t in q.get("blocked_tasks", []))])


def handoff_fidelity(rev, payload, threshold=0.5):
    """How much of the handoff a fresh agent reproduced (character-pair overlap, first verdict only):
    every task title; every done criterion's procedure and its expected result, in one test; every
    open question, with an impact that rests on the handoff's options and blocked tasks."""
    tests, decisions = payload.get("tests", []), payload.get("decisions", [])
    tasks = [t["title"] for t in rev.get("tasks", [])]
    out = {"tasks": _recall(tasks, [any(covers(w, f"{t['title']} {t['summary']}", threshold)
                                        for t in payload.get("tasks", [])) for w in tasks])}
    crits = rev.get("done_criteria", [])
    out["criteria"] = _recall([f"{c['procedure']} → {c['expected']}" for c in crits], [
        any(covers(c["procedure"], t["procedure"], threshold) and covers(c["expected"], t["expected"], threshold)
            for t in tests) for c in crits])
    qs = rev.get("open_questions", [])
    ok = []
    for q in qs:
        context = _question_context(rev, q)
        ok.append(any(covers(q["question"], d["question"], threshold)
                      and (not context.strip() or covers(d["impact"], context, threshold)) for d in decisions))
    out["questions"] = _recall([q["question"] for q in qs], ok)
    out["pass"] = all(out[k]["recall"] == 1.0 for k in ("tasks", "criteria", "questions"))
    return out


def _clear(text, entry):
    """No word of the entry's not_any groups (words that say the opposite) in the text."""
    return not any(any_word(text, g) for g in entry.get("not_any", []))


def handoff_gold(payload, gold):
    """The fresh agent's answer against the case's own answer key (gold.json handoff_gold): the tasks
    the request needs, the tests with procedure and expected result, the decisions still open with their
    impact, and no question about a decision the user already made. An answer entry that also has a
    word of the key entry's not_any groups (e.g. keeping a second file) does not count."""
    tasks = [f"{t['title']} {t['summary']}" for t in payload.get("tasks", [])]
    tests, decisions = payload.get("tests", []), payload.get("decisions", [])
    out = {"tasks": _recall([t["what"] for t in gold["tasks"]],
                            [any(_all_groups(x, t["all"]) and _clear(x, t) for x in tasks) for t in gold["tasks"]]),
           "tests": _recall([t["what"] for t in gold["tests"]],
                            [any(_all_groups(x["procedure"], t["procedure_all"])
                                 and _all_groups(x["expected"], t["expected_all"])
                                 and _clear(f"{x['procedure']} {x['expected']}", t) for x in tests)
                             for t in gold["tests"]]),
           "decisions": _recall([d["what"] for d in gold["decisions"]],
                                [any(_all_groups(x["question"], d["question_all"])
                                     and _all_groups(x["impact"], d["impact_all"]) and _clear(x["question"], d)
                                     for x in decisions)
                                 for d in gold["decisions"]])}
    out["asked_settled"] = [s["what"] for s in gold.get("settled", [])
                            if any(_all_groups(x["question"], s["question_all"]) for x in decisions)]
    out["pass"] = all(out[k]["recall"] == 1.0 for k in ("tasks", "tests", "decisions")) and not out["asked_settled"]
    return out


def handoff_check(rev, payload, gold, threshold=0.5):
    fidelity, key = handoff_fidelity(rev, payload, threshold), handoff_gold(payload, gold)
    return {"fidelity": fidelity, "gold": key, "pass": fidelity["pass"] and key["pass"]}


def handoff_summary(rows, expected):
    """The handoff pass line over the plan's cases: a failed case is final; until every expected case
    has a checked answer the verdict is withheld."""
    checked = [c for c in expected if (rows.get(c) or {}).get("check")]
    failed = [c for c in checked if not rows[c]["check"]["pass"]]
    missing = [c for c in expected if c not in checked]
    return {"expected": len(expected), "checked": len(checked), "failed": failed, "missing": missing,
            "unexpected": sorted(set(rows) - set(expected)),
            "pass": False if failed else (None if missing else True)}
