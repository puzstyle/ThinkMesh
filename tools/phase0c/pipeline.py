"""Minimal Phase 0C Dual pipeline for one question (master §10, reduced).

Stage 1 is the structured answer each provider gave in Q-1. Then: server claim checks -> Align (lead)
-> Route (server) -> Evidence (the non-author provider, web search only) -> Synthesize (lead) -> server
checks -> Validate (the other provider) -> one Revise and one Revalidate when validation fails.
At most seven model calls. The two answers are shown as A and B in a seeded random order, and claim
IDs are aliases (A1, B2, ...) so a provider is not named in any prompt.

caller(stage, provider, prompt, schema, search) runs one call and returns its result dict; it raises
cli.Stop on a stop code, which ends the question (and the batch) without another call.
"""
import random
import re
from urllib.parse import urlsplit

import claims as claimlib
from errors import Stop
import prompts
import schemas

OTHER = {"claude": "codex", "codex": "claude"}
SERVER_PREFIX = {"claude": "C-", "codex": "X-"}
VERIFY_TYPES = {"FACT", "CALCULATION", "ASSUMPTION", "REQUIREMENT"}
ROUTE_CAP = 6
MAX_CALLS = 7
# Item 11 applies to sentences that state something as true; an "uncertainty" or "recommendation"
# entry is not one. Korean answers often hedge without a modal ending, so these count as hedges too.
ASSERTIVE_KINDS = {"fact", "conclusion"}
HEDGE = re.compile(r"확인(?:이|은|을)?\s*필요|확인해야|확인되지|확실하지|불확실|검증되지|일부만|확정(?:하지|되지|할\s*수\s*없|적이지)"
                   r"|단정(?:하지|할\s*수\s*없)|알\s*수\s*없|추정|미확인|\bunverified\b|\buncertain\b", re.I)


def _hedged(text):
    return "modality" in claimlib.present(text) or bool(HEDGE.search(text))


def _url_key(url):
    try:
        p = urlsplit(url.strip())
        return f"{p.netloc.lower()}{p.path.rstrip('/')}"
    except ValueError:
        return url


def register(stage1, order):
    """Server claim checks and aliases. Returns (claims_by_alias, side_claims)."""
    by_alias, side_claims = {}, {}
    for side, provider in zip("AB", order):
        regs = claimlib.register(stage1[provider]["claims"], stage1[provider]["answer"], SERVER_PREFIX[provider])
        rows = []
        for n, claim in enumerate(regs, 1):
            row = {**claim, "id": f"{side}{n}", "author": provider}
            by_alias[row["id"]] = row
            rows.append(row)
        side_claims[side] = rows
    return by_alias, side_claims


def normalize_relations(payload, side_claims):
    """Keep relations that use known IDs on the right side; add ONLY_ONE for any claim left out."""
    known = {s: {c["id"] for c in side_claims[s]} for s in "AB"}
    kept, dropped, seen = [], 0, set()
    for rel in (payload or {}).get("relations", []):
        a = [i for i in rel["a_ids"] if i in known["A"]]
        b = [i for i in rel["b_ids"] if i in known["B"]]
        dropped += len(rel["a_ids"]) + len(rel["b_ids"]) - len(a) - len(b)
        if not a and not b:
            continue
        label = rel["relation"]
        if label != "ONLY_ONE" and (not a or not b):
            label = "ONLY_ONE"
        kept.append({**rel, "a_ids": a, "b_ids": b, "relation": label})
        seen.update(a + b)
    added = sorted((known["A"] | known["B"]) - seen)
    for cid in added:
        kept.append({"a_ids": [cid] if cid[0] == "A" else [], "b_ids": [cid] if cid[0] == "B" else [],
                     "relation": "ONLY_ONE", "reason_codes": [], "note": "server: missing from alignment"})
    return kept, {"unknown_ids_dropped": dropped, "server_added_only_one": added}


def route(by_alias, relations):
    """Pick claims for non-author verification, most disputed first, at most ROUTE_CAP per author."""
    labels = {cid: set() for cid in by_alias}
    for rel in relations:
        for cid in rel["a_ids"] + rel["b_ids"]:
            labels[cid].add(rel["relation"])
    ranked = []
    for cid, claim in by_alias.items():
        if claim["claim_type"] not in VERIFY_TYPES:
            continue
        have, imp = labels[cid], claim.get("importance")
        if "CONTRADICT" in have:
            rank = 0
        elif have & {"DIFFERENT_PREMISE", "NOT_COMPARABLE"} or claim["quote_status"] == "missing":
            rank = 1
        elif "ONLY_ONE" in have and imp == "high":
            rank = 2
        elif "AGREE" in have and imp == "high":
            rank = 3
        elif "ONLY_ONE" in have and imp == "medium":
            rank = 4
        else:
            continue
        ranked.append((rank, cid))
    chosen = {"claude": [], "codex": []}
    for _, cid in sorted(ranked, key=lambda r: (r[0], r[1][0], int(r[1][1:]))):
        author = by_alias[cid]["author"]
        if len(chosen[author]) < ROUTE_CAP:
            chosen[author].append(cid)
    return chosen


def normalize_verdicts(payload, asked, verifier, observed_urls):
    """One verdict per asked claim; flag judgements whose sources the CLI's search events never showed."""
    seen_keys = {_url_key(u) for u in observed_urls}
    out = {}
    for v in (payload or {}).get("verdicts", []):
        if v["claim_id"] not in asked or v["claim_id"] in out:
            continue
        flags = []
        urls = [s["url"] for s in v["sources"]]
        if v["verdict"] in ("SUPPORTED", "CONTRADICTED"):
            if not urls:
                flags.append("NO_SOURCE")
            elif not any(_url_key(u) in seen_keys for u in urls):
                flags.append("SOURCE_NOT_OBSERVED")
        out[v["claim_id"]] = {**v, "verifier": verifier, "flags": flags,
                              "observed_sources": [u for u in urls if _url_key(u) in seen_keys]}
    for cid in asked:
        out.setdefault(cid, {"claim_id": cid, "verdict": "INSUFFICIENT", "sources": [], "note": "",
                             "verifier": verifier, "flags": ["NO_VERDICT"], "observed_sources": []})
    return out


def server_findings(final, by_alias, verdicts):
    """Deterministic checks before validation (master §14.2 items 1-3, 8, 11 in part)."""
    findings = []
    referenced = set()
    for entry in final.get("conclusion_map", []):
        if claimlib.locate(entry["text"], final["final_markdown"]) is None:
            findings.append({"item": 2, "finding": "conclusion text not found in final answer", "text": entry["text"]})
        unknown = [c for c in entry["supported_by"] if c not in by_alias]
        if unknown:
            findings.append({"item": 5, "finding": "unknown claim ids in supported_by", "ids": unknown})
        referenced.update(entry["supported_by"])
        for cid in entry["supported_by"]:
            v = verdicts.get(cid)
            if v and v["verdict"] in ("INSUFFICIENT", "PARTIAL") and entry.get("kind") in ASSERTIVE_KINDS \
                    and not _hedged(entry["text"]):
                findings.append({"item": 11, "finding": f"{cid} is {v['verdict']} but the sentence reads as certain",
                                 "text": entry["text"]})
    for cid, v in verdicts.items():
        if by_alias[cid].get("importance") == "high" and v["verdict"] in ("SUPPORTED", "CONTRADICTED") \
                and cid not in referenced:
            findings.append({"item": 3, "finding": f"high-importance {cid} ({v['verdict']}) not in conclusion_map"})
    return findings


def _fails(payload):
    return [c for c in payload["checks"] if c["status"] == "fail"]


async def run_question(question, stage1, caller, lead, date, seed):
    """Run the pipeline for one question and return its record (status, final answer, ledger).

    On a stop code the partial record rides on the re-raised Stop as .rec with status ABORTED.
    """
    order = ["claude", "codex"]
    random.Random(seed).shuffle(order)
    rec = {"question": question["id"], "lead": lead, "validator": OTHER[lead], "order": order, "calls": 0,
           "degradations": [], "status": None}
    try:
        return await _run(question, stage1, caller, lead, date, order, rec)
    except Stop as stop:
        rec.update(status="ABORTED", reason=f"{stop.result.get('stage')} {stop.result['code']}")
        stop.rec = rec
        raise


async def _run(question, stage1, caller, lead, date, order, rec):
    validator = OTHER[lead]
    by_alias, side_claims = register(stage1, order)
    answers = {s: stage1[p]["answer"] for s, p in zip("AB", order)}
    q = question["question"]

    async def ask(stage, provider, prompt, schema, search=False):
        rec["calls"] += 1
        return await caller(stage, provider, prompt, schema, search)

    res = await ask("align", lead, prompts.align(q, answers["A"], answers["B"], side_claims["A"], side_claims["B"]),
                    schemas.ALIGN)
    if res["code"] != "OK":
        rec["degradations"].append(f"align {res['code']}: every claim treated as ONLY_ONE")
    relations, rec["align_integrity"] = normalize_relations(res["payload"] if res["code"] == "OK" else None,
                                                            side_claims)
    routed = route(by_alias, relations)
    verdicts = {}
    for author in order:
        if not routed[author]:
            continue
        verifier = OTHER[author]
        asked = routed[author]
        res = await ask("evidence", verifier, prompts.evidence(q, [by_alias[c] for c in asked], date),
                        schemas.EVIDENCE, search=True)
        if res["code"] != "OK":
            rec["degradations"].append(f"evidence by {verifier} {res['code']}: claims left INSUFFICIENT")
        verdicts.update(normalize_verdicts(res["payload"] if res["code"] == "OK" else None, asked, verifier,
                                           res.get("urls", [])))
    ledger_claims = list(by_alias.values())
    res = await ask("synth", lead, prompts.synth(q, list(answers.items()), ledger_claims, relations,
                                                 list(verdicts.values()), date), schemas.SYNTH)
    rec.update(claims=ledger_claims, relations=relations, routed=routed, verdicts=verdicts)
    if res["code"] != "OK":
        rec.update(status="FAILED", reason=f"synth {res['code']}")
        return rec
    revisions = [res["payload"]]
    findings = server_findings(revisions[0], by_alias, verdicts)
    rec["findings"] = [findings]
    validated = None
    res = await ask("validate", validator, prompts.validate(
        q, revisions[0]["final_markdown"], revisions[0]["conclusion_map"], ledger_claims, relations,
        list(verdicts.values()), findings, date), schemas.VALIDATE)
    rec["validations"] = [res["payload"] if res["code"] == "OK" else {"error": res["code"]}]
    if res["code"] != "OK":
        rec["degradations"].append(f"validate {res['code']}")
    elif res["payload"]["overall"] == "pass" and not _fails(res["payload"]):
        validated = 1
    else:
        failures = _fails(res["payload"]) or [{"item": 0, "reason": "validator returned overall fail"}]
        res = await ask("revise", lead, prompts.revise(
            q, revisions[0]["final_markdown"], revisions[0]["conclusion_map"], failures, ledger_claims, relations,
            list(verdicts.values()), findings, date), schemas.REVISE)
        if res["code"] != "OK":
            rec["degradations"].append(f"revise {res['code']}: first revision kept")
        else:
            revisions.append(res["payload"])
            findings = server_findings(revisions[1], by_alias, verdicts)
            rec["findings"].append(findings)
            res = await ask("validate", validator, prompts.validate(
                q, revisions[1]["final_markdown"], revisions[1]["conclusion_map"], ledger_claims, relations,
                list(verdicts.values()), findings, date), schemas.VALIDATE)
            rec["validations"].append(res["payload"] if res["code"] == "OK" else {"error": res["code"]})
            if res["code"] == "OK" and res["payload"]["overall"] == "pass" and not _fails(res["payload"]):
                validated = 2
            elif res["code"] != "OK":
                rec["degradations"].append(f"revalidate {res['code']}")
    delivered = len(revisions)
    rec.update(revisions=revisions, delivered_revision=delivered, validated_revision=validated,
               final_markdown=revisions[-1]["final_markdown"], unresolved=revisions[-1]["unresolved"])
    if validated == delivered:
        rec["status"] = "VALIDATED" if delivered == 1 else "VALIDATED_AFTER_REVISION"
    else:
        rec["status"] = "COMPLETED_WITH_ISSUES"
        rec["degradations"].append("delivered revision not validated")
    return rec
