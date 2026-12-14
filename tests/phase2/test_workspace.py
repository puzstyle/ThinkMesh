"""Offline tests for the single-worker development service."""
from concurrent.futures import ThreadPoolExecutor
import base64
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import time
import unittest

from fastapi.testclient import TestClient
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/client"))
from demo import create_app, review, Store, sessions_dir  # noqa: E402
from thinkmesh.api.store import Problem  # noqa: E402


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        """Use a separate synthetic database and credentials per test."""
        folder = tempfile.TemporaryDirectory(dir=sessions_dir(), prefix="api-test-")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "workspace.sqlite"
        self.db = Store(self.path)
        self.sid = self.db.create("샘플")
        self.data = dict(draft="동시 사용자 100명 지원", version=0, strategy="dual", attachment="5분 평균")
        self.user = self.db.register(self.db.issue_code())

    def submit(self):
        """Simulate a retry after losing an acknowledgement."""
        return self.db.submit(self.user["device"], self.sid, "same-key", self.data)

    def test_duplicate_and_conflict(self):
        """Concurrent duplicate sends create one durable job and reject changed content."""
        with ThreadPoolExecutor(4) as pool:
            ids = list(pool.map(lambda _: self.submit(), range(8)))
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(len(self.db.session(self.sid)["runs"]), 1)
        self.assertEqual(self.db.claim(), ids[0])
        self.assertIsNone(self.db.claim())
        self.data["draft"] = "다른 전송"
        with self.assertRaisesRegex(Problem, "key_conflict"):
            self.submit()

    def test_restart(self):
        """Quarantine running attempts but keep untouched requests queued across migrations."""
        rid = self.submit()
        self.assertEqual(self.db.claim(), rid)
        new = self.db.submit("dev", self.sid, "new-key", self.data)
        db = Store(self.path)
        db.recover()
        db.recover()
        self.assertEqual(db.snapshot(rid)["state"], "outcome_unknown")
        self.assertEqual(db.claim(), new)
        self.assertIsNone(db.claim())
        self.assertEqual(rid, self.submit())

    def test_event_replay(self):
        """Verify a thousand snapshot-to-replay boundaries and ordering after a write."""
        rid = self.submit()
        with self.db.db() as db:
            for _ in range(1000):
                self.db._event(db, rid, "running", "review")
        for after in range(1, 1001):
            self.assertEqual(self.db.events(rid, after)[0]["seq"], after+1)
        snap = self.db.snapshot(rid)
        self.db.cancel(rid)
        self.db.finish(rid, {"run_id": rid})
        self.assertEqual([r["state"] for r in self.db.events(rid, snap["last_seq"])], ["cancelling", "cancelled"])
        self.assertIsNone(self.db.snapshot(rid)["result"])

    def test_decision_conflict(self):
        """Keep the original run immutable when a second device makes a decision."""
        old = self.submit()
        self.db.decide(self.sid, 0, "대상", "A")
        with self.assertRaisesRegex(Problem, "stale_version"):
            self.db.decide(self.sid, 0, "대상", "B")
        self.assertEqual(self.submit(), old)
        new = self.db.submit("dev", self.sid, "new", {**self.data, "version": 1})
        self.assertEqual(self.db.snapshot(old)["input"]["decisions"], [])
        self.assertEqual(self.db.snapshot(new)["input"]["decisions"][0]["choice"], "A")

    def test_concurrent_replay(self):
        """Race a thousand commits with snapshots, then join each outbox replay."""
        rid = self.submit()
        start = Barrier(2, timeout=10)

        def publish():
            """Release one concurrent SQLite writer for each read boundary."""
            start.wait()
            with self.db.db() as db:
                self.db._event(db, rid, "running", "review")

        with ThreadPoolExecutor(1) as pool:
            for previous in range(1, 1001):
                writer = pool.submit(publish)
                start.wait()
                cursor = self.db.snapshot(rid)["last_seq"]
                early = self.db.events(rid, cursor)
                writer.result()
                late = self.db.events(rid, early[-1]["seq"] if early else cursor)
                observed = [*range(previous+1, cursor+1), *(e["seq"] for e in early+late)]
                self.assertEqual(observed, [previous+1])

    def test_revocation(self):
        """Only one enrollment per code, with immediate rejection after revocation."""
        with TestClient(create_app(self.db, review)) as client:
            url = "/api/v1/devices/register"
            code = self.db.issue_code()
            response = client.post(url, json={"code": code})
            token = response.json()["token"]
            self.assertEqual(client.post(url, json={"code": code}).status_code, 401)
            self.assertEqual(client.get("/api/v1/sessions").status_code, 401)
            client.headers["Authorization"] = "Bearer " + token
            self.assertEqual(client.get("/api/v1/sessions").status_code, 200)
            self.assertEqual(client.delete("/api/v1/devices/current").status_code, 200)
            self.assertEqual(client.get("/api/v1/sessions").status_code, 401)

    def test_sheet(self):
        """Preserve uploaded bytes, locate static cells and never evaluate formulas."""
        book = Workbook()
        sheet = book.active
        sheet.title = "부하"
        sheet["C2"], sheet["C3"] = 1450, "=C2*2"
        source = BytesIO()
        book.save(source)
        encoded = base64.b64encode(source.getvalue()).decode()
        with TestClient(create_app(self.db, review)) as client:
            client.headers.update({"Authorization": "Bearer " + self.user["token"],
                                   "Idempotency-Key": "sheet-send"})
            url = "/api/v1/sessions/" + self.sid + "/messages"
            body = dict(self.data, attachment="", workbook="AAAA", strategy="single")
            self.assertEqual(client.post(url, json=body).status_code, 422)
            self.assertFalse(self.db.session(self.sid)["runs"])
            body["workbook"] = encoded
            rid = client.post(url, json=body).json()["run_id"]
            run = "/api/v1/runs/" + rid
            client.get(run + "/events?since_seq=0")
            snap = client.get(run).json()
            self.assertEqual(snap["input"]["workbook"], encoded)
            self.assertEqual(snap["review"]["cells"], {"'부하'!C2": "1450"})
            self.assertEqual(snap["result"]["effective_strategy"], "single")

    def test_cancel_queued(self):
        """A request cancelled before claim never starts, even after restart."""
        rid = self.submit()
        self.assertEqual(self.db.cancel(rid)["state"], "cancelled")
        self.db.recover()
        self.assertIsNone(self.db.claim())

    def test_newer_schema(self):
        """Refuse an unknown schema without changing the existing database."""
        with self.db.db() as db:
            db.execute("PRAGMA user_version=2")
        with self.assertRaisesRegex(Problem, "unsupported_schema"):
            Store(self.path)
        self.assertEqual(self.db.session(self.sid)["title"], "샘플")

    def test_two_devices(self):
        """Use HTTP, a real engine with fake models, and a second device's SSE replay."""
        app = create_app(self.db, review)
        self.assertIn("/api/v1/runs/{rid}/result", app.openapi()["paths"])
        with TestClient(app) as client:
            client.headers["Authorization"] = "Bearer " + self.user["token"]
            url = "/api/v1/sessions/" + self.sid + "/messages"
            headers = {"Idempotency-Key": "test-send"}
            rid = client.post(url, json=self.data, headers=headers).json()["run_id"]
            self.assertEqual(client.post(url, json=self.data, headers=headers).json()["run_id"], rid)
            other = self.db.register(self.db.issue_code())
            client.headers["Authorization"] = "Bearer " + other["token"]
            run = "/api/v1/runs/" + rid
            self.assertEqual(client.get(run+"/events?since_seq=900").status_code, 409)
            lines = client.get(run+"/events?since_seq=1").text.splitlines()
            events = [json.loads(line[6:]) for line in lines if line.startswith("data: ")]
            self.assertEqual([x["state"] for x in events], ["running", "completed"])
            self.assertEqual(client.post(run+"/cancel").json()["state"], "completed")
            result = client.get(run+"/result").json()
            self.assertEqual(result["validation"], "with_issues")
            self.assertEqual(result["official_handoff"], "blocked")
            self.assertIn("100명", result["handoff_md"])
            self.assertEqual(client.get(run).json()["input"]["attachment"], "5분 평균")
