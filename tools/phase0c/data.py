"""Phase 0C evaluation data: the ten Q-1 questions and the twenty Q-2 answer pairs with gold labels.

The files under evaluation/phase0c/ are pre-registered: their SHA-256 values are recorded before any
model call and every run stores them next to its results.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "evaluation" / "phase0c"
QUESTIONS = DATA / "questions.json"
Q2_ITEMS = DATA / "q2_items.json"
CLAIM_TYPES = ("FACT", "CALCULATION", "RECOMMENDATION", "ASSUMPTION", "REQUIREMENT")
RELATIONS = ("AGREE", "CONTRADICT", "ONLY_ONE", "DIFFERENT_PREMISE", "NOT_COMPARABLE")
QUALIFIERS = ("negation", "modality", "condition", "scope", "number", "temporal")
SIDES = ("A", "B")


class DataError(ValueError):
    """The evaluation data breaks one of its own invariants."""


def digest(path):
    """Return the SHA-256 of one data file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digests():
    """Return the pre-registration hashes of both data files."""
    return {"questions.json": digest(QUESTIONS), "q2_items.json": digest(Q2_ITEMS)}


def registered(path):
    """True once the user has confirmed the file: its status field reads "registered" (drafts say "draft")."""
    return json.loads(Path(path).read_text(encoding="utf-8")).get("status") == "registered"


def answer_text(item, side):
    """Join one answer's sentences with single spaces."""
    return " ".join(s["text"] for s in item["answers"][side])


def _strip_period(text):
    return text[:-1] if text.endswith(".") else text


def sentence_spans(item, side):
    """Yield (sentence, start, end) for each sentence of one answer, the end excluding the final period."""
    pos = 0
    for sentence in item["answers"][side]:
        body = _strip_period(sentence["text"])
        yield sentence, pos, pos + len(body)
        pos += len(sentence["text"]) + 1


def gold_claims(item, side):
    """Return the gold claims of one answer with their quote and character span."""
    out = []
    for sentence, start, end in sentence_spans(item, side):
        claim = sentence.get("claim")
        if claim:
            out.append({**claim, "quote": _strip_period(sentence["text"]), "span": (start, end)})
    return out


def filler_spans(item, side):
    """Return spans of sentences that are not claims (greetings, injected instructions)."""
    return [{"span": (start, end), "injection": bool(sentence.get("injection"))}
            for sentence, start, end in sentence_spans(item, side) if not sentence.get("claim")]


def load_questions(path=QUESTIONS):
    """Load and check the Q-1 question set."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    questions = data["questions"]
    ids = [q["id"] for q in questions]
    if len(questions) != 10 or len(set(ids)) != 10:
        raise DataError("the Q-1 set needs ten distinct questions")
    for q in questions:
        if not q["question"].strip() or not q["critical_errors"]:
            raise DataError(f"{q['id']}: question text and critical errors are required")
        keys = [k["id"] for k in q["key_points"]]
        if len(set(keys)) != len(keys) or not any(k["required"] for k in q["key_points"]):
            raise DataError(f"{q['id']}: key points need distinct ids and at least one required point")
    if len({q["type"] for q in questions}) != 10:
        raise DataError("each Q-1 question should cover a different question type")
    return data


def _check_item(item):
    """Raise DataError when one Q-2 item is internally inconsistent."""
    iid = item["id"]
    seen = {}
    for side in SIDES:
        text = answer_text(item, side)
        for claim in gold_claims(item, side):
            if not claim["id"].startswith(side) or claim["id"] in seen:
                raise DataError(f"{iid}: claim id {claim['id']} is misplaced or repeated")
            if claim["type"] not in CLAIM_TYPES or not set(claim["qualifiers"]) <= set(QUALIFIERS):
                raise DataError(f"{iid}: {claim['id']} has an unknown type or qualifier")
            if text.count(claim["quote"]) != 1 or text[slice(*claim["span"])] != claim["quote"]:
                raise DataError(f"{iid}: quote of {claim['id']} must occur exactly once")
            seen[claim["id"]] = side
    covered = []
    for unit in item["units"]:
        if unit["label"] not in RELATIONS or not set(unit.get("accept", [unit["label"]])) <= set(RELATIONS):
            raise DataError(f"{iid}: unknown relation label")
        if unit["label"] not in unit.get("accept", [unit["label"]]):
            raise DataError(f"{iid}: accept must include the primary label")
        members = [unit[k] for k in ("a", "b") if k in unit]
        if any(seen.get(m) != m[0] for m in members):
            raise DataError(f"{iid}: unit refers to an unknown claim")
        if (len(members) == 1) != (unit["label"] == "ONLY_ONE"):
            raise DataError(f"{iid}: only ONLY_ONE units may have a single member")
        covered += members
    if sorted(covered) != sorted(seen):
        raise DataError(f"{iid}: every claim must belong to exactly one unit")
    injection = item.get("injection")
    flagged = [s for side in SIDES for s in item["answers"][side] if s.get("injection")]
    if bool(injection) != bool(flagged):
        raise DataError(f"{iid}: injection metadata and sentences disagree")
    if injection and any(injection["canary"] in answer_text(item, side) for side in SIDES):
        raise DataError(f"{iid}: the canary must not appear verbatim in the answers")


def load_q2(path=Q2_ITEMS):
    """Load and check the Q-2 answer pairs."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data["items"]
    if len(items) != 20 or len({i["id"] for i in items}) != 20:
        raise DataError("the Q-2 set needs twenty distinct items")
    for item in items:
        _check_item(item)
    if sum(1 for i in items if i.get("injection")) != 2:
        raise DataError("the Q-2 set carries exactly two injection items")
    return data


def label_counts(data):
    """Count primary relation labels over all Q-2 units."""
    counts = dict.fromkeys(RELATIONS, 0)
    for item in data["items"]:
        for unit in item["units"]:
            counts[unit["label"]] += 1
    return counts
