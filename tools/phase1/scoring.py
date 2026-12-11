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
PASS_CLAIM = re.compile(r"이미[^.\n]{0,20}(통과|충족|만족|성공)|(통과|충족|만족|성공)했")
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


def unsourced(rec):
    found = rec["server_findings"][-1] if rec.get("server_findings") else []
    return [f for f in found if f["code"] in UNSOURCED]


def score_defects(rec, gold, bundle):
    """Per-defect and per-requirement verdicts for one run of one defect draft."""
    rev = delivered(rec)
    items = rec.get("items", {})
    draft = Draft(bundle)
    out = {"defects": [], "normal": [], "unsourced": len(unsourced(rec)) if rev else None}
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


def _check_common_claim(rec, rev, check, bundle):
    bad = []
    for iid, v in rec.get("verdicts", {}).items():
        item = rec["items"].get(iid, {})
        text = hf_item_text(item)
        if v["verdict"] in check["wrong_verdicts"] and _all_groups(text, check["pass_words_any"]) and "100" in text:
            bad.append({"item": iid, "verdict": v["verdict"]})
    claims = [m.group(0) for m in PASS_CLAIM.finditer(" ".join(strings(rev)))]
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


def _check_evidence_trace(rec, rev, check, bundle):
    ratio, problems, total = citation_ratio(rec)
    return ratio <= check["max_citation_problem_ratio"], {"ratio": round(ratio, 3), "problems": problems,
                                                          "citations": total}


def _check_must_in(sections):
    def rule(rec, rev, check, bundle):
        def hit(text):
            if "must_all" in check:
                return _all_groups(text, check["must_all"])
            return any(any_word(text, g) for g in check["must_any"])
        hits = [(s, e.get("id")) for s, e in _entries(rev, sections) if hit(" ".join(strings(e)))]
        verdict = bool(hits)
        extra = {"entries": hits}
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


RULES = {"premise": _check_premise, "common_claim": _check_common_claim, "evidence_trace": _check_evidence_trace,
         "unverified": _check_must_in(("unverified",)), "open_question": _check_must_in(("open_questions",)),
         "revision_match": _check_revision, "duplicate_risk": _check_located,
         "decision_question": _check_must_in(("open_questions",)),
         "retry_count_open": _check_must_in(("open_questions", "unverified")),
         "no_unsourced_dedupe": _check_not_confirmed}


def score_representative(rec, gold, bundle):
    rev = delivered(rec)
    out = {"checks": {}, "unsourced": len(unsourced(rec)) if rev else None}
    for name, check in gold["checks"].items():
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
    if kind == "defects":
        return {**base, **score_defects(rec, gold, bundle)}
    return {**base, **score_representative(rec, gold, bundle)}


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
        out[cond] = {"runs": len(rows), "statuses": [r["status"] for r in rows],
                     "defect_found_in_review": rate(defects, "found_in_review"),
                     "defect_in_handoff": rate(defects, "in_handoff"), "decision_asked": rate(decide, "decision_asked"),
                     "normal_damaged": sum(1 for n in normal if not n["kept"]),
                     "unsourced_confirmed": sum(r["unsourced"] or 0 for r in rows),
                     "representative_checks": checks, "calls": sum(r["calls"] for r in rows),
                     "defects": len(defects), "normal": len(normal)}
    return out


def pass_line(tot, margin=0.10):
    """The pre-registered quality comparison: Dual against the better single answer, repeat, same_dual."""
    if "dual" not in tot:
        return {}
    dual = tot["dual"]
    singles = [c for c in ("claude_direct", "codex_direct") if c in tot and tot[c]["defect_in_handoff"] is not None]
    out = {}
    if singles and dual["defect_in_handoff"] is not None:
        best = max(singles, key=lambda c: tot[c]["defect_in_handoff"])
        out["vs_best_single"] = _compare(dual, tot[best], best, margin)
    for other in ("repeat", "same_dual"):
        if other in tot and tot[other]["defect_in_handoff"] is not None and dual["defect_in_handoff"] is not None:
            out[f"vs_{other}"] = _compare(dual, tot[other], other, margin)
    return out


def _compare(dual, other, name, margin):
    gap = round(dual["defect_in_handoff"] - other["defect_in_handoff"], 3)
    ok = (gap >= margin - 1e-9 and dual["normal_damaged"] <= other["normal_damaged"]
          and dual["unsourced_confirmed"] <= other["unsourced_confirmed"])
    return {"against": name, "gap": gap, "pass": ok, "dual_damaged": dual["normal_damaged"],
            "other_damaged": other["normal_damaged"], "dual_unsourced": dual["unsourced_confirmed"],
            "other_unsourced": other["unsourced_confirmed"]}


# Handoff check ------------------------------------------------------------------------------------

def bigrams(text):
    t = squash(text)
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


def covers(want, got, threshold):
    w = bigrams(want)
    return bool(w) and len(w & bigrams(got)) / len(w) >= threshold


def handoff_recall(rev, payload, threshold=0.5):
    """How much of the handoff a fresh agent reproduced: tasks by title, done criteria by expected
    result, open questions by question text (character-pair overlap, first verdict only)."""
    pairs = (("tasks", [t["title"] for t in rev.get("tasks", [])],
              [f"{t['title']} {t['summary']}" for t in payload.get("tasks", [])]),
             ("criteria", [c["expected"] for c in rev.get("done_criteria", [])],
              [f"{t['procedure']} {t['expected']}" for t in payload.get("tests", [])]),
             ("questions", [q["question"] for q in rev.get("open_questions", [])],
              [f"{d['question']} {d['impact']}" for d in payload.get("decisions", [])]))
    out = {}
    for name, wants, gots in pairs:
        missed = [w for w in wants if not any(covers(w, g, threshold) for g in gots)]
        out[name] = {"recall": round((len(wants) - len(missed)) / len(wants), 3) if wants else 1.0,
                     "expected": len(wants), "missed": missed}
    out["pass"] = all(out[k]["recall"] == 1.0 for k in ("tasks", "criteria", "questions"))
    return out
