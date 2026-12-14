"""Single-worker SQLite store for the private, mock-only workspace."""
from contextlib import contextmanager
from hashlib import sha256
import json
import secrets
import sqlite3
import time
from uuid import uuid4


class Problem(Exception):
    """A client-safe failure with a stable code."""

    def __init__(self, code, status=409):
        """Keep raw request and provider text out of errors."""
        super().__init__(code)
        self.code, self.status = code, status


def digest(value):
    """Hash a text value without normalizing it."""
    return sha256(value.encode()).hexdigest()


def encode(obj):
    """Canonicalize the request before testing key reuse."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS codes(hash TEXT PRIMARY KEY, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(
    id TEXT PRIMARY KEY, title TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0, updated REAL NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(
    session TEXT REFERENCES sessions, version INTEGER, question TEXT, choice TEXT, created REAL,
    PRIMARY KEY(session,version));
CREATE TABLE IF NOT EXISTS runs(
    id TEXT PRIMARY KEY, session TEXT NOT NULL REFERENCES sessions, device TEXT NOT NULL, key TEXT NOT NULL,
    fingerprint TEXT NOT NULL, input TEXT NOT NULL, state TEXT NOT NULL, phase TEXT NOT NULL,
    seq INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL, result TEXT, review TEXT,
    UNIQUE(device,key));
CREATE TABLE IF NOT EXISTS events(
    run TEXT REFERENCES runs, seq INTEGER, state TEXT, phase TEXT, created REAL,
    PRIMARY KEY(run,seq));
CREATE INDEX IF NOT EXISTS runs_by_session ON runs(session,created);
PRAGMA user_version=1;
COMMIT;
"""


class Store:
    def __init__(self, path):
        """Open a file-backed store, rejecting newer schemas before any migration."""
        self.path = path
        with self.db(False) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] > 1:
                raise Problem("unsupported_schema")
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)

    @contextmanager
    def db(self, write=True):
        """Serialize writers and keep snapshots on one SQLite read boundary."""
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()

    def issue_code(self):
        """Issue a short-lived, high-entropy pairing code to the trusted host only."""
        code = secrets.token_urlsafe(24)
        with self.db() as db:
            db.execute("DELETE FROM codes WHERE expires<=?", (time.time(),))
            db.execute("INSERT INTO codes VALUES(?,?)", (digest(code), time.time() + 300))
        return code

    def register(self, code):
        """Consume the code once and return a token only to the registering device."""
        with self.db() as db:
            if not db.execute("DELETE FROM codes WHERE hash=? AND expires>?", (digest(code), time.time())).rowcount:
                raise Problem("invalid_code", 401)
            device, token = uuid4().hex, secrets.token_urlsafe(32)
            db.execute("INSERT INTO devices VALUES(?,?)", (device, digest(token)))
            return {"device": device, "token": token}

    def authorize(self, token):
        """Validate a token without returning its hash."""
        with self.db(False) as db:
            row = db.execute("SELECT id FROM devices WHERE token=?", (digest(token),)).fetchone()
            if not row:
                raise Problem("unauthorized", 401)
            return row[0]

    def revoke(self, device):
        """Remove a single device credential."""
        with self.db() as db:
            db.execute("DELETE FROM devices WHERE id=?", (device,))

    def create(self, title):
        """Create one session for the shared personal workspace."""
        sid = uuid4().hex
        with self.db() as db:
            db.execute("INSERT INTO sessions(id,title,updated) VALUES(?,?,?)", (sid, title, time.time()))
        return sid

    def sessions(self):
        """Return recent sessions without embedding uploaded data."""
        with self.db(False) as db:
            return [dict(r) for r in db.execute("SELECT * FROM sessions ORDER BY updated DESC")]

    def session(self, sid):
        """Read decisions and ordered run references consistently across devices."""
        with self.db(False) as db:
            db.execute("BEGIN")
            row = db.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
            if not row:
                raise Problem("session_missing", 404)
            runs = db.execute("SELECT id,state,created FROM runs WHERE session=? ORDER BY rowid DESC", (sid,))
            return {**dict(row), "runs": [dict(r) for r in runs], "decisions": self._choices(db, sid)}

    @staticmethod
    def _choices(db, sid):
        """Return append-only user choices in server order."""
        return [dict(r) for r in db.execute(
            "SELECT version,question,choice FROM decisions WHERE session=? ORDER BY version", (sid,))]

    def decide(self, sid, version, question, choice):
        """Reject stale decisions without overwriting the other device's choice."""
        with self.db() as db:
            changed = db.execute("UPDATE sessions SET version=version+1,updated=? WHERE id=? AND version=?",
                                 (time.time(), sid, version))
            if not changed.rowcount:
                raise Problem("stale_version")
            db.execute("INSERT INTO decisions VALUES(?,?,?,?,?)", (sid, version+1, question, choice, time.time()))
            return version+1

    @staticmethod
    def _event(db, rid, state, phase):
        """Publish state and the corresponding replayable event in one transaction."""
        db.execute("UPDATE runs SET state=?,phase=?,seq=seq+1 WHERE id=?", (state, phase, rid))
        db.execute("INSERT INTO events SELECT id,seq,state,phase,? FROM runs WHERE id=?", (time.time(), rid))

    def submit(self, device, sid, key, body):
        """Reserve the immutable submission and queue exactly one internal job."""
        fingerprint = digest(encode([sid, body]))
        with self.db() as db:
            old = db.execute("SELECT id,fingerprint FROM runs WHERE device=? AND key=?", (device, key)).fetchone()
            if old:
                if old["fingerprint"] != fingerprint:
                    raise Problem("key_conflict")
                return old["id"]
            if not db.execute("UPDATE sessions SET updated=? WHERE id=? AND version=?",
                              (time.time(), sid, body["version"])).rowcount:
                raise Problem("stale_version")
            rid = uuid4().hex
            data = encode({**body, "decisions": self._choices(db, sid)})
            db.execute("INSERT INTO runs(id,session,device,key,fingerprint,input,state,phase,created) "
                       "VALUES(?,?,?,?,?,?,'queued','waiting',?)", (rid, sid, device, key, fingerprint, data, time.time()))
            self._event(db, rid, "queued", "waiting")
            return rid

    def snapshot(self, rid):
        """Load one run and cursor including the immutable result once available."""
        with self.db(False) as db:
            row = db.execute("SELECT id,session,state,phase,seq AS last_seq,input,result,review FROM runs WHERE id=?",
                             (rid,)).fetchone()
            if not row:
                raise Problem("run_missing", 404)
            return {key: json.loads(value) if value and key in ("input", "result", "review") else value
                    for key, value in dict(row).items()}

    def events(self, rid, after):
        """Return the next page in sequence order even if the subscriber arrived late."""
        with self.db(False) as db:
            return [dict(r) for r in db.execute("SELECT * FROM events WHERE run=? AND seq>? ORDER BY seq LIMIT 128",
                                                 (rid, after))]

    def recover(self):
        """On exclusive worker startup quarantine interrupted calls and retain queued jobs."""
        with self.db() as db:
            for (rid,) in db.execute("SELECT id FROM runs WHERE state IN ('running','cancelling')").fetchall():
                self._event(db, rid, "outcome_unknown", "interrupted")

    def claim(self):
        """Claim the oldest queued job without retrying any previously started call."""
        with self.db() as db:
            row = db.execute("SELECT id FROM runs WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
            if row:
                self._event(db, row[0], "running", "review")
                return row[0]
        return None

    def cancel(self, rid):
        """Record cancellation intent only while the run is still live."""
        with self.db() as db:
            row = db.execute("SELECT state FROM runs WHERE id=?", (rid,)).fetchone()
            if not row:
                raise Problem("run_missing", 404)
            if row[0] in ("queued", "running"):
                self._event(db, rid, "cancelled" if row[0] == "queued" else "cancelling", "cancel")
        return self.snapshot(rid)

    def finish(self, rid, result=None, review=None):
        """Commit one terminal outcome without letting a late completion replace a cancellation."""
        with self.db() as db:
            state = db.execute("SELECT state FROM runs WHERE id=?", (rid,)).fetchone()[0]
            if state == "cancelling":
                self._event(db, rid, "cancelled", "cancel")
            elif state == "running":
                if result is not None:
                    if result["run_id"] != rid:
                        raise Problem("wrong_run")
                    db.execute("UPDATE runs SET result=?,review=? WHERE id=?", (encode(result), encode(review), rid))
                self._event(db, rid, "completed" if result else "failed", "finished")
