"""Server checks on one independent review, and the aliases later stages use.

Each review item gets an alias that names its side and kind but not its provider:
A-I1 (interpretation of a term), A-F2 (finding), B-C3 (claim). The server checks every citation:
the draft quote must occur in the draft, every ref must exist and its quote must occur in it. Data
checks run here, so their results exist before any judgement uses them.
"""
from .compute import compute
from .quotes import contains

KIND_PREFIX = {"interpretations": "I", "findings": "F", "claims": "C"}


def _ref_checks(bundle, refs):
    out = []
    for r in refs:
        out.append({**r, "status": bundle.check_ref(r["ref"], r["quote"])})
    return out


def _draft_quote_status(bundle, quote):
    if not quote.strip():
        return "none"
    return "ok" if contains(quote, bundle.draft_text) else "missing"


def register(bundle, side, author, payload, parts=None):
    """Turn one review payload into checked items. parts: the rendered bundle parts this review saw."""
    items = {}
    computations = []
    for kind, prefix in KIND_PREFIX.items():
        for n, raw in enumerate(payload.get(kind, []), 1):
            alias = f"{side}-{prefix}{n}"
            item = {**raw, "id": alias, "kind": kind[:-1], "side": side, "author": author}
            if kind == "interpretations":
                item["draft_quote_status"] = _draft_quote_status(bundle, raw["draft_quote"])
                item["basis"] = _ref_checks(bundle, raw["basis"])
            elif kind == "findings":
                item["draft_quote_status"] = _draft_quote_status(bundle, raw["draft_quote"])
                item["refs"] = _ref_checks(bundle, raw["refs"])
            else:
                item["refs"] = _ref_checks(bundle, raw["refs"])
                item["computations"] = []
                for spec in raw["data_checks"]:
                    result = compute(bundle.tables, spec)
                    result["requested_by"] = alias
                    item["computations"].append(result)
                    computations.append(result)
            item["citation_problems"] = sum(1 for r in item.get("refs", item.get("basis", []))
                                            if r["status"] != "ok") + (item.get("draft_quote_status") == "missing")
            items[alias] = item
    summary = {"side": side, "author": author, "understanding": payload.get("understanding", ""),
               "counts": {k: len(payload.get(k, [])) for k in KIND_PREFIX},
               "citation_problems": sum(i["citation_problems"] for i in items.values()),
               "computations": len(computations), "computation_errors": sum(1 for c in computations if not c["ok"])}
    return items, summary


def merge_parts(payloads):
    """A review split over several bundle parts becomes one payload; understanding texts are joined."""
    out = {"understanding": " / ".join(p.get("understanding", "") for p in payloads if p.get("understanding")),
           "interpretations": [], "findings": [], "claims": [], "context_ack": ""}
    for p in payloads:
        for kind in KIND_PREFIX:
            out[kind] += p.get(kind, [])
    return out


def item_text(item):
    """One-line text of any review item for prompts and the record."""
    if item["kind"] == "interpretation":
        return f"용어 '{item['term']}'를 '{item['interpretation']}'로 해석"
    if item["kind"] == "finding":
        return f"[{item['category']}] {item['issue']}"
    return item["claim_text"]
