"""Shared fixtures for the Phase 1 tests: a small load-test case and a Mock caller."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import mockmodels  # noqa: E402
from session_workspace import sessions_dir  # noqa: E402
from thinkmesh.engine import schemas  # noqa: E402
from thinkmesh.engine.errors import Stop  # noqa: E402

DRAFT = """# 서버 개선 요청
동시 사용자 100명을 지원하도록 서버를 개선해 줘.
첨부한 설계안과 부하 측정표를 참고해.

개선 후 부하 시험을 통과해야 한다.
"""
DESIGN = """# 설계안
- 동시 사용자는 동시에 세션을 유지하는 사용자 수를 뜻한다.
- API 서버 2대와 DB 1대로 구성한다.
"""
LOAD = """시험ID,동시_사용자,초당_요청,시험_시간_분,평균_응답_ms
T1,50,20,10,180
T2,100,45,10,420
T3,100,100,5,950
"""


def write_case(root, extra_files=None, requirements=None, decisions=None, options=None):
    """A case directory like evaluation/phase1/cases/*: case.json, draft.md, files/."""
    root = Path(root)
    (root / "files").mkdir(parents=True)
    (root / "draft.md").write_text(DRAFT, encoding="utf-8")
    (root / "files" / "design.md").write_text(DESIGN, encoding="utf-8")
    (root / "files" / "load.csv").write_text(LOAD, encoding="utf-8")
    (root / "files" / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    files = ["files/design.md", "files/load.csv", "files/photo.png"]
    for name, text in (extra_files or {}).items():
        (root / "files" / name).write_text(text, encoding="utf-8")
        files.append(f"files/{name}")
    case = {"id": "test-load", "title": "서버 동시 사용자 개선", "draft": "draft.md", "files": files,
            "requirements": requirements if requirements is not None else
            [{"id": "R1", "text": "기존 API 응답 형식은 바꾸지 않는다."}],
            "decisions": decisions if decisions is not None else [],
            "options": options or {"web_search": False}}
    (root / "case.json").write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    return root


class MockCaller:
    """Answers each call with mockmodels; records calls and checks every payload against its schema."""

    def __init__(self, scenario="", stop_at=None):
        self.scenario, self.stop_at, self.log = scenario, stop_at, []

    async def __call__(self, stage, provider, prompt, schema, search):
        detected = mockmodels.stage_of(schema, prompt)
        assert detected == stage, (detected, stage)
        self.log.append({"stage": stage, "provider": provider, "prompt": prompt, "search": search})
        if self.stop_at == stage:
            raise Stop({"code": "RATE_LIMITED", "stage": stage, "provider": provider})
        payload = mockmodels.respond(stage, prompt, provider, self.scenario)
        if payload is None:
            return {"code": "INVALID_JSON", "payload": None, "stage": stage, "provider": provider}
        assert schemas.valid(schema, payload), (stage, payload)
        return {"code": "OK", "payload": payload, "stage": stage, "provider": provider, "urls": []}

    def stages(self):
        return [c["stage"] for c in self.log]
