"""JSON Schemas for every Phase 1 model output.

Every object closes additionalProperties and lists all properties as required (what Codex
--output-schema accepts); an absent value is an empty string or an empty array instead.
"""
from jsonschema import Draft7Validator

from .compute import CMPS, OPS

CLAIM_TYPES = ("FACT", "CALCULATION", "RECOMMENDATION", "ASSUMPTION", "REQUIREMENT")
RELATIONS = ("AGREE", "CONTRADICT", "ONLY_ONE", "DIFFERENT_PREMISE", "NOT_COMPARABLE")
CATEGORIES = ("MISSING_REQUIREMENT", "CONFLICT", "AMBIGUOUS_TERM", "FAILURE_BEHAVIOR", "UNTESTABLE_DONE", "OTHER")
VERDICTS = ("SUPPORTED", "CONTRADICTED", "PARTIAL", "INSUFFICIENT")


def obj(**props):
    """A closed object whose properties are all required."""
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


def arr(items):
    return {"type": "array", "items": items}


def enum(values):
    return {"type": "string", "enum": list(values)}


STR = {"type": "string"}
BOOL = {"type": "boolean"}
IMPORTANCE = enum(("high", "medium", "low"))
REF = obj(ref=STR, quote=STR)
DATA_CHECK = obj(file=STR, op=enum(OPS), column=STR, rows=arr(STR),
                 where=arr(obj(column=STR, cmp=enum(CMPS), value=STR)))
INTERPRETATION = obj(term=STR, draft_quote=STR, interpretation=STR, basis=arr(REF), importance=IMPORTANCE)
FINDING = obj(category=enum(CATEGORIES), draft_quote=STR, refs=arr(REF), issue=STR, impact=STR, proposal=STR,
              needs_user_decision=BOOL, options=arr(STR), importance=IMPORTANCE)
CLAIM = obj(claim_type=enum(CLAIM_TYPES), claim_text=STR, refs=arr(REF), importance=IMPORTANCE,
            assumptions=arr(STR), data_checks=arr(DATA_CHECK))
REVIEW = obj(understanding=STR, interpretations=arr(INTERPRETATION), findings=arr(FINDING), claims=arr(CLAIM),
             context_ack=STR)

ALIGN = obj(relations=arr(obj(a_ids=arr(STR), b_ids=arr(STR), relation=enum(RELATIONS), reason_codes=arr(STR),
                              note=STR)))

SOURCE = obj(url=STR, title=STR, excerpt=STR)
EVIDENCE = obj(verdicts=arr(obj(item_id=STR, verdict=enum(VERDICTS), evidence_ids=arr(STR), refs=arr(REF),
                                observation=STR, sources=arr(SOURCE), note=STR)))

REQUIREMENT = obj(id=STR, text=STR, sources=arr(STR))
TASK = obj(id=STR, title=STR, inputs=arr(STR), outputs=arr(STR), deliverables=arr(STR), depends_on=arr(STR))
CRITERION = obj(id=STR, task_ids=arr(STR), procedure=STR, expected=STR, metric=STR, sources=arr(STR))
QUESTION = obj(id=STR, question=STR, options=arr(obj(choice=STR, impact=STR)), blocked_tasks=arr(STR),
               finding_ids=arr(STR))
PROPOSAL = obj(id=STR, text=STR, finding_ids=arr(STR))
UNVERIFIED = obj(id=STR, text=STR, reason=STR, item_ids=arr(STR), refs=arr(STR))
CHANGE = obj(id=STR, before=STR, after=STR, reason=STR, finding_ids=arr(STR), evidence_ids=arr(STR))
RESOLVED = obj(id=STR, finding_ids=arr(STR), resolution=STR, evidence_ids=arr(STR), sources=arr(STR))
HANDOFF_FIELDS = dict(goal=STR, scope_in=arr(STR), scope_out=arr(STR), confirmed_requirements=arr(REQUIREMENT),
                      constraints=arr(REQUIREMENT), tasks=arr(TASK), done_criteria=arr(CRITERION),
                      open_questions=arr(QUESTION), proposals=arr(PROPOSAL), unverified=arr(UNVERIFIED),
                      changes=arr(CHANGE), resolved_conflicts=arr(RESOLVED))
HANDOFF = obj(**HANDOFF_FIELDS)
REVISE = obj(**HANDOFF_FIELDS, revision_notes=arr(STR))
VALIDATE = obj(overall=enum(("pass", "fail")),
               checks=arr(obj(item={"type": "integer"}, status=enum(("pass", "fail", "not_applicable")),
                              severity=IMPORTANCE, reason=STR, quote=STR)))
# Baselines: one call that reviews and writes the handoff, and the merge after repeated single calls.
DIRECT = obj(findings=arr(FINDING), handoff=HANDOFF, context_ack=STR)
MERGE = HANDOFF
# Handoff check: a fresh agent reads only the handoff and says what it would build, test and ask.
HANDOFF_CHECK = obj(tasks=arr(obj(title=STR, summary=STR)),
                    tests=arr(obj(task=STR, procedure=STR, expected=STR)),
                    decisions=arr(obj(question=STR, impact=STR, affected=STR)))

ALL = {"review": REVIEW, "align": ALIGN, "evidence": EVIDENCE, "synth": HANDOFF, "revise": REVISE,
       "validate": VALIDATE, "direct": DIRECT, "merge": MERGE, "handoff_check": HANDOFF_CHECK}


def valid(schema, payload):
    return Draft7Validator(schema).is_valid(payload)


def strict_problems(schema, path="$"):
    """Places that break the closed-object rule Codex needs."""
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
