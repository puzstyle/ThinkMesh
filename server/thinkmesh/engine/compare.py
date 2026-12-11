"""Compare two reviews: keep the alignment honest, then pick what must be verified (master §16.1, reduced).

The aligner sees both reviews and labels relations between their items. The server keeps only
known IDs on the right side, turns one-sided relations into ONLY_ONE, and adds ONLY_ONE for every
item the aligner left out, so no item silently disappears.
"""
VERIFY_KINDS = {"claim", "interpretation"}
ROUTE_CAP = 8


def side_of(item_id):
    return item_id.split("-", 1)[0]


def natural(item_id):
    """Sort key for A-C10 after A-C2: (side, kind letter, number)."""
    side, rest = item_id.split("-", 1)
    return side, rest[0], int(rest[1:])


def normalize_relations(payload, items):
    known = {s: {i for i in items if side_of(i) == s} for s in ("A", "B")}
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
    for iid in added:
        kept.append({"a_ids": [iid] if side_of(iid) == "A" else [], "b_ids": [iid] if side_of(iid) == "B" else [],
                     "relation": "ONLY_ONE", "reason_codes": [], "note": "server: missing from alignment"})
    return kept, {"unknown_ids_dropped": dropped, "server_added_only_one": added}


def single_relations(items):
    """With one review there is nothing to align: every item stands alone."""
    return [{"a_ids": [i], "b_ids": [], "relation": "ONLY_ONE", "reason_codes": [], "note": "single review"}
            for i in items], {"unknown_ids_dropped": 0, "server_added_only_one": []}


def labels_by_item(items, relations):
    labels = {i: set() for i in items}
    for rel in relations:
        for iid in rel["a_ids"] + rel["b_ids"]:
            labels.setdefault(iid, set()).add(rel["relation"])
    return labels


def route(items, relations, cap=ROUTE_CAP):
    """Items to verify per side, most disputed first. Agreement does not exempt an important claim."""
    labels = labels_by_item(items, relations)
    ranked = []
    for iid, item in items.items():
        if item["kind"] not in VERIFY_KINDS or item.get("claim_type") == "RECOMMENDATION":
            continue
        have, imp = labels[iid], item.get("importance")
        if "CONTRADICT" in have:
            rank = 0
        elif have & {"DIFFERENT_PREMISE", "NOT_COMPARABLE"} or item["citation_problems"] or item.get("computations"):
            rank = 1
        elif "ONLY_ONE" in have and imp == "high":
            rank = 2
        elif "AGREE" in have and imp == "high":
            rank = 3
        elif "ONLY_ONE" in have and imp == "medium":
            rank = 4
        else:
            continue
        ranked.append((rank, iid))
    chosen = {"A": [], "B": []}
    for _, iid in sorted(ranked, key=lambda r: (r[0], *natural(r[1]))):
        side = side_of(iid)
        if len(chosen[side]) < cap:
            chosen[side].append(iid)
    return chosen
