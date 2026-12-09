"""JSON Schemas for every Phase 0C model output (master §11.7, §14.1, §14.3, reduced for the PoC).

Every object closes additionalProperties and lists all properties as required, which is what Codex
--output-schema accepts; optional values are nullable instead of absent.
"""
from jsonschema import Draft7Validator

from data import CLAIM_TYPES, RELATIONS


def obj(**props):
    """A closed object whose properties are all required."""
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


def arr(items):
    return {"type": "array", "items": items}


STR = {"type": "string"}
CLAIM = obj(
    claim_type={"type": "string", "enum": list(CLAIM_TYPES)},
    claim_text=STR,
    source_quote=STR,
    importance={"type": "string", "enum": ["high", "medium", "low"]},
    assumptions=arr(STR),
    temporal_scope={"type": ["string", "null"]},
)
ANSWER = obj(answer_markdown=STR, claims=arr(CLAIM))
EXTRACT = obj(claims_a=arr(CLAIM), claims_b=arr(CLAIM))
ALIGN = obj(relations=arr(obj(
    a_ids=arr(STR), b_ids=arr(STR),
    relation={"type": "string", "enum": list(RELATIONS)},
    reason_codes=arr(STR), note=STR)))
EVIDENCE = obj(verdicts=arr(obj(
    claim_id=STR,
    verdict={"type": "string", "enum": ["SUPPORTED", "CONTRADICTED", "PARTIAL", "INSUFFICIENT"]},
    sources=arr(obj(url=STR, title=STR, excerpt=STR)),
    note=STR)))
CONCLUSION = obj(
    text=STR,
    kind={"type": "string", "enum": ["fact", "conclusion", "explanation", "uncertainty", "recommendation"]},
    supported_by=arr(STR),
    conditions=arr(STR))
SYNTH = obj(final_markdown=STR, conclusion_map=arr(CONCLUSION), unresolved=arr(STR))
REVISE = obj(final_markdown=STR, conclusion_map=arr(CONCLUSION), unresolved=arr(STR), changes=arr(STR))
VALIDATE = obj(
    overall={"type": "string", "enum": ["pass", "fail"]},
    checks=arr(obj(
        item={"type": "integer"},
        status={"type": "string", "enum": ["pass", "fail", "not_applicable"]},
        severity={"type": "string", "enum": ["high", "medium", "low"]},
        reason=STR, quote=STR)),
    new_fact_claims=arr(obj(text=STR, importance={"type": "string", "enum": ["high", "medium", "low"]})))

# Blind-sheet judges (AI cross grading, user decision 2026-12-08). Numbers travel as string enums: string
# enums are the form both CLIs have already accepted in this study.
CHECKED = arr(obj(url=STR, finding=STR))
JUDGE_SIDE = obj(missing_required=arr(STR), critical_errors=arr(STR))
JUDGE_Q1 = obj(
    answer_1=JUDGE_SIDE, answer_2=JUDGE_SIDE,
    verdict={"type": "string", "enum": ["ANSWER_1_WORSE", "ANSWER_2_WORSE", "SIMILAR"]},
    reason=STR, checked=CHECKED)
JUDGE_VALUE = obj(
    scores=arr(obj(
        answer={"type": "string", "enum": ["1", "2", "3"]},
        score={"type": "string", "enum": ["0", "1", "2"]},
        missing_required=arr(STR), critical_errors=arr(STR), reason=STR)),
    checked=CHECKED)

ALL = {"answer": ANSWER, "extract": EXTRACT, "align": ALIGN, "evidence": EVIDENCE,
       "synth": SYNTH, "revise": REVISE, "validate": VALIDATE, "judge_q1": JUDGE_Q1, "judge_value": JUDGE_VALUE}


def valid(schema, payload):
    """True when the payload matches the schema."""
    return Draft7Validator(schema).is_valid(payload)


def strict_problems(schema, path="$"):
    """List places that break the closed-object rule Codex needs."""
    problems = []
    if schema.get("type") == "object":
        if schema.get("additionalProperties") is not False:
            problems.append(f"{path}: additionalProperties must be false")
        if sorted(schema.get("required", [])) != sorted(schema.get("properties", {})):
            problems.append(f"{path}: every property must be required")
        for name, sub in schema.get("properties", {}).items():
            problems += strict_problems(sub, f"{path}.{name}")
    if schema.get("type") == "array":
        problems += strict_problems(schema["items"], f"{path}[]")
    return problems
