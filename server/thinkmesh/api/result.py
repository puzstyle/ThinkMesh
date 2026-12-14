"""Project a freshly finalized engine result into the offline client contract."""
from hashlib import sha256

from thinkmesh.engine.handoff import revision_hash


VALIDATION = {
    "VALIDATED": "passed",
    "VALIDATED_AFTER_REVISION": "passed",
    "COMPLETED_WITH_ISSUES": "with_issues",
    "UNCHECKED": "not_run",
}


def run_result(run_id, record):
    """Map a completed run without exporting private review payloads or granting handoff."""
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("missing run id")
    status = record.get("status")
    if status not in VALIDATION:
        raise ValueError("no completed result")
    number = record["delivered_revision"]
    revisions = record["revisions"]
    if type(number) is not int or number < 1 or number != len(revisions):
        raise ValueError("invalid delivered revision")
    digest = revision_hash(revisions[-1])
    if (record["delivered_sha256"] != digest or len(record["revision_hashes"]) != number
            or record["revision_hashes"][-1] != digest):
        raise ValueError("revision digest mismatch")
    validated = record["validated_revision"]
    if VALIDATION[status] == "passed":
        if type(validated) is not int or validated != number:
            raise ValueError("validation version mismatch")
    elif validated is not None:
        raise ValueError("unexpected validated revision")
    markdown = record["handoff_md"]
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("empty Markdown")

    # delivered_sha256 covers a structured revision, not the rendered UTF-8 bytes.
    return {
        "run_id": run_id,
        "lifecycle": "completed",
        "engine_status": status,
        "validation": VALIDATION[status],
        "requested_strategy": record["plan"]["strategy"],
        "effective_strategy": record["effective_strategy"],
        "responded": list(record["responded"]),
        "delivered_revision": number,
        "validated_revision": validated,
        "delivered_sha256": digest,
        "markdown_sha256": sha256(markdown.encode("utf-8")).hexdigest(),
        "handoff_md": markdown,
        "official_handoff": "blocked",
    }
