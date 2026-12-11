"""Evidence linked to judgements, with each piece's kind kept apart (master §3 evidence kinds).

USER_PROVIDED          a draft line or a registry entry, quoted by the server
PARSER_OUTPUT          an attachment segment as the server parsed it (text line, table row, PDF line)
DETERMINISTIC_COMPUTATION  a table computation the server ran
EXTERNAL_SOURCE        a web page the verifier's search events show it actually retrieved
MODEL_OBSERVATION      what the verifier says it read; recorded, never counted as evidence by itself

A SUPPORTED or CONTRADICTED verdict without at least one piece of the first four kinds is kept as
the model said it but counted as INSUFFICIENT (flag NO_EVIDENCE): no judgement without evidence.
"""
from urllib.parse import urlsplit

DECISIVE = ("SUPPORTED", "CONTRADICTED")


def _url_key(url):
    try:
        p = urlsplit(url.strip())
        return f"{p.netloc.lower()}{p.path.rstrip('/')}"
    except ValueError:
        return url


class Pool:
    """Evidence pieces of one run, numbered E1, E2, ... in the order they are added."""

    def __init__(self, bundle):
        self.bundle = bundle
        self.items = {}
        self._by_key = {}

    def _add(self, key, piece):
        if key in self._by_key:
            eid = self._by_key[key]
            for f in piece.get("for_items", []):
                if f not in self.items[eid]["for_items"]:
                    self.items[eid]["for_items"].append(f)
            return eid
        eid = f"E{len(self.items) + 1}"
        self.items[eid] = {"id": eid, **piece}
        self._by_key[key] = eid
        return eid

    def add_ref(self, ref, for_item, cited_by="server"):
        entry = self.bundle.registry.get(ref)
        if entry is not None:
            return self._add(("ref", ref), {"kind": "USER_PROVIDED", "ref": ref, "text": entry["text"],
                                            "for_items": [for_item], "cited_by": cited_by})
        seg = self.bundle.by_ref.get(ref)
        if seg is None:
            return None
        kind = "USER_PROVIDED" if ref.startswith("draft:") else "PARSER_OUTPUT"
        source = next((s for s in [self.bundle.draft, *self.bundle.attachments] if s.name == seg.source), None)
        return self._add(("ref", ref), {"kind": kind, "ref": ref, "text": seg.text, "for_items": [for_item],
                                        "parser": source.parser if source else "", "cited_by": cited_by})

    def add_computation(self, result, for_item):
        key = ("calc", result["expr"])
        return self._add(key, {"kind": "DETERMINISTIC_COMPUTATION", "expr": result["expr"], "ok": result["ok"],
                               "value": result["value"], "rows_used": result["rows_used"], "error": result["error"],
                               "for_items": [for_item], "cited_by": "server"})

    def add_web(self, source, for_item, verifier):
        return self._add(("web", _url_key(source["url"])), {"kind": "EXTERNAL_SOURCE", "url": source["url"],
                                                            "title": source["title"], "excerpt": source["excerpt"],
                                                            "for_items": [for_item], "cited_by": verifier})

    def for_items(self, ids):
        wanted = set(ids)
        return [e for e in self.items.values() if wanted & set(e["for_items"])]


def prepare(pool, items, routed_ids):
    """Server evidence for the items about to be verified: their valid citations and computations."""
    for iid in routed_ids:
        item = items[iid]
        for r in item.get("refs", item.get("basis", [])):
            if r["status"] == "ok":
                pool.add_ref(r["ref"], iid)
        for result in item.get("computations", []):
            pool.add_computation(result, iid)


def normalize_verdicts(payload, asked, verifier, pool, web, observed_urls):
    """One verdict per asked item, every cited piece checked, decisive verdicts need evidence."""
    seen_keys = {_url_key(u) for u in observed_urls}
    out = {}
    for v in (payload or {}).get("verdicts", []):
        iid = v["item_id"]
        if iid not in asked or iid in out:
            continue
        flags, linked = [], []
        for eid in v["evidence_ids"]:
            piece = pool.items.get(eid)
            if piece is None or iid not in piece["for_items"]:
                flags.append(f"UNKNOWN_EVIDENCE:{eid}")
            elif piece["kind"] != "DETERMINISTIC_COMPUTATION" or piece["ok"]:
                linked.append(eid)
        for r in v["refs"]:
            status = pool.bundle.check_ref(r["ref"], r["quote"])
            if status == "ok":
                eid = pool.add_ref(r["ref"], iid, cited_by=verifier)
                if eid and eid not in linked:
                    linked.append(eid)
            else:
                flags.append(f"REF_{status.upper()}:{r['ref']}")
        for s in v["sources"]:
            if not web:
                flags.append("WEB_SOURCE_WITHOUT_SEARCH")
            elif _url_key(s["url"]) in seen_keys:
                linked.append(pool.add_web(s, iid, verifier))
            else:
                flags.append("SOURCE_NOT_OBSERVED")
        verdict = v["verdict"]
        if verdict in DECISIVE and not linked:
            flags.append("NO_EVIDENCE")
            verdict = "INSUFFICIENT"
        out[iid] = {"item_id": iid, "verdict": verdict, "model_verdict": v["verdict"], "evidence_ids": linked,
                    "observation": v["observation"], "note": v["note"], "verifier": verifier, "flags": flags}
    for iid in asked:
        out.setdefault(iid, {"item_id": iid, "verdict": "INSUFFICIENT", "model_verdict": None, "evidence_ids": [],
                             "observation": "", "note": "", "verifier": verifier, "flags": ["NO_VERDICT"]})
    return out
