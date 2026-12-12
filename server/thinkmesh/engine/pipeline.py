"""Phase 1 run: planning draft -> independent reviews -> compare -> evidence -> handoff -> intent check.

    review (each reviewer, the bundle split if a provider's input limit needs it)
    -> align (lead; Dual only)  -> route (server)  -> evidence (non-author; self-check if only one reviewer)
    -> synth (lead)  -> server checks  -> validate (non-lead)  -> one revise and one revalidate on failure
    -> finalize (server renders the handoff and the record from the same revision)

caller(stage, provider, prompt, schema, search) runs one model call and returns its result dict
({"code", "payload", "urls", ...}); it raises errors.Stop on a stop code, which ends the run without
another call. Strategies: dual (two providers), same_dual (one provider in both reviewer seats,
the "same procedure, one model" baseline), single (one reviewer, self-checked, reported as no cross
review). The direct and repeat baselines are separate functions below.
"""
import random

from . import bundle as bl, compare, evidence as ev, handoff, prompts, review as rv, schemas
from .errors import Stop

# Characters per call. Codex rejects more than 1,048,576 input characters (Phase 0B); the same cap
# for Claude keeps one call's subscription usage bounded (a 2 MB read used ~70x the 500 KB cache reads).
DEFAULT_MAX_CHARS = {"claude": 1_000_000, "codex": 1_000_000}
EVIDENCE_RESERVE = 60_000  # room in an evidence call for the items and server evidence besides the bundle


def max_calls(plan, parts=None):
    """Upper bound of model calls for one run (parts: bundle parts per reviewer seat, default 1)."""
    parts = parts or [1] * len(plan["reviewers"])
    if plan["strategy"] == "direct":
        return parts[0]
    if plan["strategy"] == "repeat":
        return plan["repeat"] * parts[0] + 1
    reviews = sum(parts)
    two = len(plan["reviewers"]) == 2
    return reviews + (1 if two else 0) + len(plan["reviewers"]) + 1 + 1 + 2


def _limit(plan, provider):
    return plan.get("max_chars", DEFAULT_MAX_CHARS)[provider]


def review_parts(bundle, plan, provider, date):
    """The bundle parts one reviewer gets, sized for the provider's input limit."""
    probe = {"text": "", "index": 1, "count": 2}
    reserve = len(prompts.review(probe, date)) + 200
    return bundle.render_parts(_limit(plan, provider), reserve=reserve)


def parts_per_seat(bundle, plan, date):
    return [len(review_parts(bundle, plan, p, date)) for p in plan["reviewers"]]


def _new_record(bundle, plan, seed):
    return {"case": bundle.case_id, "plan": plan, "seed": seed, "manifest": bundle.manifest(),
            "registry": bundle.registry.snapshot(), "calls": 0, "degradations": [], "responded": [],
            "review_parts": {}, "reviews": {}, "items": {}, "relations": [], "align_integrity": None,
            "routed": {}, "verdicts": {}, "evidence": {}, "revisions": [], "revision_hashes": [],
            "server_findings": [], "validations": [], "status": None, "effective_strategy": None}


async def run_case(bundle, plan, caller, date, seed, title):
    """Run one case. On a stop code the partial record rides on the re-raised Stop as .rec (ABORTED)."""
    rec = _new_record(bundle, plan, seed)
    try:
        if plan["strategy"] == "direct":
            return await _direct(bundle, plan, caller, date, title, rec)
        if plan["strategy"] == "repeat":
            return await _repeat(bundle, plan, caller, date, title, rec)
        return await _run(bundle, plan, caller, date, seed, title, rec)
    except Stop as stop:
        rec.update(status="ABORTED", reason=f"{stop.result.get('stage')} {stop.result.get('code')}")
        stop.rec = rec
        raise


def _asker(rec, caller):
    async def ask(stage, provider, prompt, schema, search=False):
        rec["calls"] += 1
        return await caller(stage, provider, prompt, schema, search)
    return ask


async def _review_seat(ask, bundle, plan, provider, date, side, rec, schema=None, make_prompt=None):
    """Run one reviewer over all bundle parts. Returns the merged payload or None if any part failed."""
    parts = review_parts(bundle, plan, provider, date)
    rec["review_parts"][side] = {"provider": provider, "count": len(parts),
                                 "refs_per_part": [len(p["refs"]) for p in parts], "acks": []}
    payloads = []
    for part in parts:
        prompt = make_prompt(part) if make_prompt else prompts.review(part, date)
        res = await ask("review" if make_prompt is None else "direct", provider, prompt, schema or schemas.REVIEW)
        if res["code"] != "OK":
            rec["degradations"].append(f"review {side} ({provider}) part {part['index']}/{part['count']} "
                                       f"{res['code']}: reviewer left out")
            return None, parts
        ack = res["payload"].get("context_ack", "").strip()
        rec["review_parts"][side]["acks"].append(ack == part["marker"])
        if ack != part["marker"]:
            rec["degradations"].append(f"review {side} part {part['index']}: end marker not returned "
                                       f"(INCOMPLETE_CONTEXT_READ signal; kept, coverage uncertain)")
        payloads.append(res["payload"])
    return payloads, parts


async def _run(bundle, plan, caller, date, seed, title, rec):
    ask = _asker(rec, caller)
    reviewers = list(plan["reviewers"])
    sides = "AB"[:len(reviewers)]
    # 1. independent reviews; seats are shuffled so the prompts' A and B do not reveal a provider
    random.Random(seed).shuffle(reviewers)
    seat = dict(zip(sides, reviewers))
    rec["seats"] = dict(seat)
    items, done = {}, []
    for side in sides:
        payloads, _ = await _review_seat(ask, bundle, plan, seat[side], date, side, rec)
        if payloads is None:
            continue
        payload = rv.merge_parts(payloads)
        got, summary = rv.register(bundle, side, seat[side], payload)
        rec["reviews"][side] = {"summary": summary, "payload": payload}
        items.update(got)
        done.append(side)
    rec["responded"] = sorted({seat[s] for s in done})
    rec["items"] = items
    if not done:
        rec.update(status="FAILED", reason="no review", effective_strategy="none")
        return rec
    cross = len(done) == 2
    if len(reviewers) == 2 and not cross:
        rec["degradations"].append(f"only {seat[done[0]]} reviewed: no cross review, verification by the same provider")
    rec["effective_strategy"] = plan["strategy"] if cross else "single"
    if cross and set(reviewers) == {seat[done[0]]}:
        rec["effective_strategy"] = "same_dual"
    # rename a lone B review to A so later stages always see side A
    if done == ["B"]:
        items = {f"A{iid[1:]}": {**it, "id": f"A{iid[1:]}", "side": "A"} for iid, it in items.items()}
        rec["items"], seat = items, {"A": seat["B"]}
        rec["reviews"] = {"A": rec["reviews"]["B"]}
        done = ["A"]
    lead = plan["lead"] if plan["lead"] in [seat[s] for s in done] else seat[done[0]]
    other = {"A": seat.get("B", seat["A"]), "B": seat["A"]}
    validator = plan.get("validator") or (other["A"] if lead == seat["A"] else seat["A"])
    if not cross:
        validator = seat["A"]
    rec.update(lead=lead, validator=validator, self_checked=not cross or validator == lead)
    # 2. compare
    draft_block = bundle.header()
    if cross:
        res = await ask("align", lead, prompts.align(draft_block, items), schemas.ALIGN)
        if res["code"] != "OK":
            rec["degradations"].append(f"align {res['code']}: every item treated as ONLY_ONE")
        relations, integrity = compare.normalize_relations(res["payload"] if res["code"] == "OK" else None, items)
    else:
        relations, integrity = compare.single_relations(items)
    rec.update(relations=relations, align_integrity=integrity)
    # 3. route and verify: a reviewer's items go to the other seat; alone, the reviewer checks itself
    routed = compare.route(items, relations)
    rec["routed"] = routed
    pool = ev.Pool(bundle)
    ev.prepare(pool, items, routed["A"] + routed["B"])
    verdicts = {}
    web = bool(bundle.options.get("web_search"))
    for side in done:
        asked = routed[side]
        if not asked:
            continue
        verifier = other[side] if cross else seat["A"]
        try:
            parts = bundle.render_parts(_limit(plan, verifier), reserve=EVIDENCE_RESERVE)
        except bl.BundleError:
            parts = []
        bundle_text = parts[0]["text"] if len(parts) == 1 else None
        if bundle_text is None:
            rec["degradations"].append(f"evidence {side}: bundle too large for one call; server evidence only")
        res = await ask("evidence", verifier, prompts.evidence(date, [items[i] for i in asked], pool.for_items(asked),
                                                               bundle_text, web), schemas.EVIDENCE, search=web)
        if res["code"] != "OK":
            rec["degradations"].append(f"evidence by {verifier} {res['code']}: items left INSUFFICIENT")
        verdicts.update(ev.normalize_verdicts(res["payload"] if res["code"] == "OK" else None, asked, verifier, pool,
                                              web, res.get("urls", [])))
    rec["verdicts"] = verdicts
    # 4. handoff
    res = await ask("synth", lead, prompts.synth(date, draft_block, items, relations, verdicts,
                                                 list(pool.items.values()), title, single=not cross), schemas.HANDOFF)
    rec["evidence"] = pool.items
    if res["code"] != "OK":
        rec.update(status="FAILED", reason=f"synth {res['code']}")
        return rec
    return await _check_and_finalize(ask, bundle, rec, res["payload"], items, relations, verdicts, pool, date, title,
                                     lead, validator)


async def _check_and_finalize(ask, bundle, rec, first, items, relations, verdicts, pool, date, title, lead, validator):
    """Allow one correction for validation failures and mandatory server findings."""
    draft_block = bundle.header()
    revisions = [first]

    def check(rev):
        """Store server findings and the matching revision digest together."""
        found = handoff.server_findings(rev, bundle, items, relations, verdicts, pool)
        rec["server_findings"].append(found)
        rec["revision_hashes"].append(handoff.revision_hash(rev))
        return found

    async def validate(rev, found, n):
        """Validate each revision against the same review items and evidence used for synthesis."""
        meta = {"title": title, "revision": n, "sha256": handoff.revision_hash(rev), "status_line": "검증 중"}
        prompt = prompts.validate(date, draft_block, handoff.render_handoff(rev, meta), rev, found, verdicts,
                                  items.values(), pool.items.values())
        res = await ask("validate", validator, prompt, schemas.VALIDATE)
        rec["validations"].append(res["payload"] if res["code"] == "OK" else {"error": res["code"]})
        if res["code"] != "OK":
            rec["degradations"].append(f"validate r{n} {res['code']}")
            return None
        fails = [c for c in res["payload"]["checks"] if c["status"] == "fail"]
        fails.extend({"item": issue["item"], "reason": issue["finding"]}
                     for issue in found if issue["code"] in handoff.REQUIRED_FIXES)
        return res["payload"]["overall"] == "pass" and not fails, fails

    found = check(first)
    validated = None
    outcome = await validate(first, found, 1)
    if outcome is not None and outcome[0]:
        validated = 1
    elif outcome is not None:
        rec["revision_requested"] = True
        failures = outcome[1] or [{"item": 0, "reason": "validator returned overall fail"}]
        res = await ask("revise", lead, prompts.revise(date, draft_block, first, failures, found, items, verdicts,
                                                       list(pool.items.values())), schemas.REVISE)
        if res["code"] != "OK":
            rec["degradations"].append(f"revise {res['code']}: first revision kept")
        else:
            second = {k: v for k, v in res["payload"].items() if k != "revision_notes"}
            rec["revision_notes"] = res["payload"]["revision_notes"]
            revisions.append(second)
            found = check(second)
            outcome = await validate(second, found, 2)
            if outcome is not None and outcome[0]:
                validated = 2
    return finalize(rec, revisions, validated, pool, title)


def finalize(rec, revisions, validated, pool, title):
    delivered = len(revisions)
    rev = revisions[-1]
    if validated == delivered:
        status = "VALIDATED" if delivered == 1 else "VALIDATED_AFTER_REVISION"
        line = "검증 통과" if delivered == 1 else "1회 수정 후 검증 통과"
    elif validated is None and not rec["validations"]:
        status, line = "UNCHECKED", "의도 보존 검증 없음(기준선)"
    else:
        status, line = "COMPLETED_WITH_ISSUES", "검증에서 문제가 남음 — 검토 기록의 인계본 점검 참고"
    sha = handoff.revision_hash(rev)
    meta = {"title": title, "revision": delivered, "sha256": sha, "status_line": line}
    rec.update(revisions=revisions, delivered_revision=delivered, validated_revision=validated, status=status,
               delivered_sha256=sha, evidence=pool.items)
    if status == "COMPLETED_WITH_ISSUES":
        rec["degradations"].append("delivered revision not validated")
    rec["handoff_md"] = handoff.render_handoff(rev, meta)
    rec["record_md"] = handoff.render_record(rec, rev, pool, meta)
    return rec


# Baselines ---------------------------------------------------------------------------------------

def _direct_items(bundle, provider, payload):
    """Register a direct answer's findings as side A items; its F1, F2 ids become A-F1, A-F2."""
    items, summary = rv.register(bundle, "A", provider, {"findings": payload["findings"], "interpretations": [],
                                                          "claims": []})
    rev = dict(payload["handoff"])
    for key, field in (("open_questions", "finding_ids"), ("proposals", "finding_ids"), ("changes", "finding_ids"),
                       ("resolved_conflicts", "finding_ids"), ("unverified", "item_ids")):
        rev[key] = [{**x, field: [f"A-{i}" if not i.startswith("A-") else i for i in x[field]]} for x in rev[key]]
    return items, summary, rev


async def _direct(bundle, plan, caller, date, title, rec):
    ask = _asker(rec, caller)
    provider = plan["reviewers"][0]
    payloads, parts = await _review_seat(ask, bundle, plan, provider, date, "A", rec, schemas.DIRECT,
                                         lambda part: prompts.direct(part, date, title))
    rec["effective_strategy"] = "direct"
    if payloads is None:
        rec.update(status="FAILED", reason="direct answer failed")
        return rec
    if len(payloads) > 1:
        rec["degradations"].append("direct answer split over parts: only the last part's handoff is kept")
    rec["responded"] = [provider]
    items, summary, rev = _direct_items(bundle, provider, payloads[-1])
    rec.update(items=items, reviews={"A": {"summary": summary, "payload": payloads[-1]}})
    rec["relations"], rec["align_integrity"] = compare.single_relations(items)
    pool = ev.Pool(bundle)
    rec["server_findings"].append(handoff.server_findings(rev, bundle, items, rec["relations"], {}, pool))
    rec["revision_hashes"].append(handoff.revision_hash(rev))
    return finalize(rec, [rev], None, pool, title)


async def _repeat(bundle, plan, caller, date, title, rec):
    """The same provider answers directly k times, then merges its own answers once."""
    ask = _asker(rec, caller)
    provider = plan["reviewers"][0]
    handoffs, items = [], {}
    for n in range(plan["repeat"]):
        side_rec = {"review_parts": {}, "degradations": rec["degradations"]}
        payloads, _ = await _review_seat(ask, bundle, plan, provider, date, f"R{n + 1}", side_rec, schemas.DIRECT,
                                         lambda part: prompts.direct(part, date, title))
        rec["review_parts"].update(side_rec["review_parts"])
        if payloads is None:
            continue
        got, _, rev = _direct_items(bundle, provider, payloads[-1])
        handoffs.append(rev)
        for iid, it in got.items():  # keep every repetition's findings for scoring under R{n}-F{k}
            items[f"R{n + 1}{iid[1:]}"] = {**it, "id": f"R{n + 1}{iid[1:]}"}
    rec.update(effective_strategy="repeat", responded=[provider] if handoffs else [], items=items)
    if not handoffs:
        rec.update(status="FAILED", reason="no direct answer")
        return rec
    res = await ask("merge", provider, prompts.merge(date, bundle.header(), handoffs, title), schemas.MERGE)
    if res["code"] != "OK":
        rec["degradations"].append(f"merge {res['code']}: first direct handoff kept")
        rev = handoffs[0]
    else:
        rev = res["payload"]
    pool = ev.Pool(bundle)
    rec["relations"], rec["align_integrity"] = [], None
    rec["server_findings"].append(handoff.server_findings(rev, bundle, {}, [], {}, pool))
    rec["revision_hashes"].append(handoff.revision_hash(rev))
    return finalize(rec, [rev], None, pool, title)
