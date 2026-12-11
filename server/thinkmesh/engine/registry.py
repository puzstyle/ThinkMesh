"""The user's own requirements and decisions, frozen for one run (master §3: Requirement Registry).

Only the user writes here. An AI suggestion, even one both reviewers make, never enters the registry;
it can become a confirmed requirement in a handoff only after the user decides and the next run's
registry carries that decision.
"""
import hashlib
import json
import re

ID_RULES = {"requirement": re.compile(r"^R\d+$"), "decision": re.compile(r"^UD\d+$")}


class RegistryError(ValueError):
    pass


class Registry:
    def __init__(self, requirements=(), decisions=()):
        self.entries = {}
        for kind, items in (("requirement", requirements), ("decision", decisions)):
            for item in items:
                rid = item.get("id", "")
                if not ID_RULES[kind].match(rid) or rid in self.entries:
                    raise RegistryError(f"{kind} id {rid!r} is malformed or repeated")
                if kind == "requirement":
                    text = item["text"].strip()
                else:
                    text = f"{item['question'].strip()} → {item['choice'].strip()}"
                if not text:
                    raise RegistryError(f"{rid} is empty")
                self.entries[rid] = {**item, "id": rid, "kind": kind, "text": text}
        snapshot = json.dumps(sorted(self.entries.values(), key=lambda e: e["id"]), ensure_ascii=False,
                              sort_keys=True)
        self.sha256 = hashlib.sha256(snapshot.encode()).hexdigest()

    def get(self, rid):
        return self.entries.get(rid)

    def ids(self, kind=None):
        return [k for k, v in self.entries.items() if kind is None or v["kind"] == kind]

    def lines(self, kind):
        rows = [f"[{e['id']}] {e['text']}" for e in self.entries.values() if e["kind"] == kind]
        return rows or ["(없음)"]

    def snapshot(self):
        return {"sha256": self.sha256, "entries": list(self.entries.values())}
