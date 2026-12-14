"""Check the proposed client boundary with the existing engine and synthetic reviewers."""
import asyncio
import hashlib
import json
import tempfile
import unittest

import jsonschema

from support import ROOT, MockCaller, sessions_dir, write_case
from thinkmesh.api.result import run_result
from thinkmesh.engine import bundle, pipeline


def mock_record(scenario="", strategy="dual"):
    """Finalize a deterministic synthetic case without invoking any real CLI."""
    reviewers = ["claude", "codex"] if strategy == "dual" else ["claude"]
    plan = {"strategy": strategy, "lead": "claude", "reviewers": reviewers}
    with tempfile.TemporaryDirectory(dir=sessions_dir(), prefix="client-contract-") as work:
        case = bundle.load_case(write_case(work))
        return asyncio.run(pipeline.run_case(case, plan, MockCaller(scenario), "2026-12-12", 1, "Mock · 서버 개선"))


class ResultContractTest(unittest.TestCase):
    def test_engine_results_match_schema(self):
        """Validate completion, independent validation status and strategy against OpenAPI."""
        spec = json.loads((ROOT / "contracts/client-result.openapi.json").read_text(encoding="utf-8"))
        schema = spec["components"]["schemas"]["RunResult"]
        validator = getattr(jsonschema, "Draft202012Validator", jsonschema.Draft7Validator)
        validator.check_schema(schema)
        for scenario, strategy, expected, revision in (
            ("", "dual", "passed", 1),
            ("fail_once", "dual", "passed", 2),
            ("validate_fail", "dual", "with_issues", None),
            ("", "direct", "not_run", None),
            ("empty_review_claude", "dual", "passed", 1),
        ):
            with self.subTest(scenario=scenario, strategy=strategy):
                rec = mock_record(scenario, strategy)
                dto = run_result("mock-001", rec)
                validator(schema).validate(dto)
                self.assertEqual((dto["validation"], dto["validated_revision"]), (expected, revision))
                self.assertEqual(dto["official_handoff"], "blocked")
                if scenario == "empty_review_claude":
                    self.assertEqual((dto["effective_strategy"], dto["responded"]), ("single", ["codex"]))

    def test_shared_client_fixture(self):
        """Reproduce the Flutter fixture byte-for-byte at the Markdown boundary."""
        path = ROOT / "client/test/fixtures/run_with_issues.json"
        record = mock_record("validate_fail")
        dto = run_result("mock-001", record)
        self.assertEqual(dto, json.loads(path.read_text(encoding="utf-8")))
        self.assertEqual(dto["markdown_sha256"], hashlib.sha256(record["handoff_md"].encode()).hexdigest())
        self.assertNotEqual(dto["markdown_sha256"], dto["delivered_sha256"])

    def test_rejects_invalid_revision_or_unfinished_run(self):
        """Never project a failed call or inconsistent revision as a verified document."""
        record = mock_record()
        for field, value in (
            ("status", "FAILED"), ("status", "ABORTED"), ("status", "OUTCOME_UNKNOWN"),
            ("delivered_revision", 0), ("validated_revision", 2), ("validated_revision", True),
            ("delivered_sha256", "0" * 64), ("revision_hashes", []), ("handoff_md", ""),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                run_result("mock-001", {**record, field: value})
        record["revisions"][-1]["goal"] = "변경된 내용"
        with self.assertRaises(ValueError):
            run_result("mock-001", record)
