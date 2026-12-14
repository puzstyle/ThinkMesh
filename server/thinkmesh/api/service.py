"""Private Phase 2 development API. A caller must supply the offline review function."""
import asyncio
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .store import Problem, encode
from .spreadsheet import project

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Auth = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]
TERMINAL = {"completed", "failed", "cancelled", "outcome_unknown"}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Registration(Model):
    code: Text


class Session(Model):
    title: Text = Field(max_length=100)


class Decision(Model):
    version: int = Field(ge=0)
    question: Text
    choice: Text


class Submission(Model):
    version: int = Field(ge=0)
    draft: Text
    strategy: Literal["dual", "single"]
    attachment: str = Field(default="", max_length=32000)
    workbook: str = Field(default="", max_length=170668)


async def worker(store, review):
    """Run the sandboxed demo independently of request and client lifetimes."""
    while True:
        rid = store.claim()
        if rid is None:
            await asyncio.sleep(.1)
            continue
        try:
            result, report = await review(rid, store.snapshot(rid)["input"])
        except Exception:
            store.finish(rid)
        else:
            store.finish(rid, result, report)


def create_app(store, review):
    """Wire one exclusive development worker to the authenticated workspace."""
    @asynccontextmanager
    async def lifespan(_app):
        """Recover after a stopped process without repeating started work."""
        store.recover()
        task = asyncio.create_task(worker(store, review))
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="ThinkMesh mock workspace", version="0.2", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(Problem)
    async def error(request, exc):
        """Report typed errors without raw payloads."""
        return JSONResponse({"code": exc.code, "message": "Request rejected", "retryable": False},
                            status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        """Redact request fields from validation responses."""
        return JSONResponse({"code": "invalid_request", "message": "Invalid request", "retryable": False},
                            status_code=422)

    @app.middleware("http")
    async def bound(request, call_next):
        """Accept only bounded submissions on the private test transport."""
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if "transfer-encoding" in request.headers or not size.isdigit() or len(size) > 6 or int(size) > 200000:
                return JSONResponse({"code": "size_limit", "message": "Size limit", "retryable": False},
                                    status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    def device(auth: Auth):
        """Resolve the device on every request."""
        return store.authorize(auth.credentials if auth else "")

    @app.post("/api/v1/devices/register")
    def register(body: Registration):
        """Consume a server-created one-time pairing code."""
        return store.register(body.code)

    api = APIRouter(prefix="/api/v1", dependencies=[Depends(device)])

    @api.delete("/devices/current")
    def revoke(current: str = Depends(device)):
        """Revoke the current device and invalidate its event streams."""
        store.revoke(current)
        return {"revoked": True}

    @api.get("/capabilities")
    def capabilities():
        """Explicitly advertise test-only behavior."""
        return {"mock": True, "strategies": ["dual", "single"], "handoff": False, "attachments": ["text", "xlsx"]}

    @api.get("/sessions")
    def sessions():
        """List shared sessions."""
        return store.sessions()

    @api.post("/sessions")
    def create(body: Session):
        """Start a workspace."""
        return store.session(store.create(body.title))

    @api.get("/sessions/{sid}")
    def session(sid: str):
        """Read run references and versioned choices."""
        return store.session(sid)

    @api.post("/sessions/{sid}/decisions")
    def decide(sid: str, body: Decision):
        """Save only against the version the user saw."""
        return {"version": store.decide(sid, body.version, body.question, body.choice)}

    @api.post("/sessions/{sid}/messages")
    def submit(sid: str, body: Submission, idempotency_key: str = Header(min_length=8, max_length=128),
               current: str = Depends(device)):
        """Queue a review without waiting for its completion."""
        if body.workbook and body.attachment:
            raise Problem("one_attachment_only", 422)
        if body.workbook:
            project(body.workbook)
        return {"run_id": store.submit(current, sid, idempotency_key, body.model_dump())}

    @api.get("/runs/{rid}")
    def snapshot(rid: str):
        """Read the consistent run snapshot."""
        return store.snapshot(rid)

    @api.post("/runs/{rid}/cancel")
    def cancel(rid: str):
        """Ask the worker to cancel, without predicting the final state."""
        return store.cancel(rid)

    @api.get("/runs/{rid}/result")
    def result(rid: str):
        """Return the selected immutable Markdown and validation metadata."""
        value = store.snapshot(rid)["result"]
        if not value:
            raise Problem("not_finalized")
        return value

    @api.get("/runs/{rid}/events", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}})
    async def events(rid: str, request: Request, auth: Auth, since_seq: int = Query(ge=0)):
        """Replay from the durable outbox, then follow updates until terminal."""
        if since_seq > store.snapshot(rid)["last_seq"]:
            raise Problem("snapshot_required")

        async def stream():
            """Replay strictly after the cursor and recheck revocation while following."""
            cursor = since_seq
            heartbeat = 0
            while not await request.is_disconnected():
                try:
                    device(auth)
                except Problem:
                    return
                page = store.events(rid, cursor)
                for event in page:
                    cursor = event["seq"]
                    yield f"id: {cursor}\ndata: {encode(event)}\n\n"
                    if event["state"] in TERMINAL:
                        return
                if not page:
                    snap = store.snapshot(rid)
                    if snap["last_seq"] == cursor and snap["state"] in TERMINAL:
                        return
                    heartbeat += 1
                    if heartbeat == 60:
                        yield ": heartbeat\n\n"
                        heartbeat = 0
                    await asyncio.sleep(.25)

        return StreamingResponse(stream(), media_type="text/event-stream")

    app.include_router(api)
    return app
