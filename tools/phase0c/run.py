#!/usr/bin/env python3
"""Phase 0C runner. Real model calls start only when --approved equals the calls the study needs.

    python3 tools/phase0c/run.py check                          data hashes and counts, no call
    python3 tools/phase0c/run.py review                         write evaluation/phase0c/REVIEW.md
    python3 tools/phase0c/run.py q1 {claude|codex} --approved 20      free + structured answer per question
    python3 tools/phase0c/run.py q2 {claude|codex} --approved 30      20 extractions + 10 alignments
    python3 tools/phase0c/run.py pipeline --label pilot --questions Q01 --approved 7
    python3 tools/phase0c/run.py sheet q1 | sheet value --labels pilot,main
    python3 tools/phase0c/run.py tally q1 | tally value | tally q2
    python3 tools/phase0c/run.py rescore q2 --reason "..."       stored Q-2 payloads, current scorer, no call
    python3 tools/phase0c/run.py judge {claude|codex} --approved 30   AI grades both blind sheets (no key)
    python3 tools/phase0c/run.py judge-merge                     agreed judgements into the sheets, no call
    python3 tools/phase0c/run.py fill q1 --set P03=X,P07=SAME --note "..."      the user's rulings
    python3 tools/phase0c/run.py fill value --set Q01:1=2,Q01:3=1 --note "..."

Records go to ~/tmps/ThinkMesh/phase0c-private/ (outside Git). A record directory is never reused, nothing is
retried, and a stop code (limit, auth, timeout, tool use, isolation) ends the batch at once.
Blind sheets for the user go to sessions/phase0c-sheets/; their unblinding keys stay private.
"""
import argparse
import asyncio
import hashlib
import json
import os
import secrets
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cli  # noqa: E402
import data  # noqa: E402
import pipeline  # noqa: E402
import prompts  # noqa: E402
import schemas  # noqa: E402
import score  # noqa: E402
from errors import Stop  # noqa: E402

PROVIDERS = cli.PROVIDERS


class Budget:
    """The exact user-approved call count; one more call raises Stop before anything runs."""

    def __init__(self, approved):
        self.approved, self.used = approved, 0

    def take(self, stage, provider):
        if self.used >= self.approved:
            raise Stop({"code": "BUDGET_EXHAUSTED", "stage": stage, "provider": provider})
        self.used += 1


def aligner(item_index):
    """Q-2 alignment alternates: odd-numbered items go to Claude, even-numbered to Codex."""
    return "claude" if item_index % 2 == 0 else "codex"


def needed(study, provider=None, questions=None, indices=range(20)):
    if study == "q1":
        return 2 * len(questions)
    if study == "q2":
        return len(indices) + sum(1 for i in indices if aligner(i) == provider)
    return pipeline.MAX_CALLS * len(questions)


def _write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _brief(result):
    return {k: v for k, v in result.items() if k not in ("payload", "text")}


def make_caller(ctx, root, workspace, budget, log, prefix=""):
    """Wrap cli.call with the budget, numbered record directories and the stop rule.

    The attempt name also names the sandbox directory in the shared workspace, so callers that restart
    numbering (one per pipeline question) pass a prefix that keeps it unique."""
    counter = iter(range(1, 10_000))

    async def caller(stage, provider, prompt, schema, search, label=""):
        budget.take(stage, provider)
        attempt = root / f"{next(counter):02d}-{prefix}{label}{stage}-{provider}"
        result = await cli.call(ctx, provider, stage, prompt, schema, search, attempt, workspace)
        log.append(_brief(result))
        if result["code"] in cli.STOP_CODES:
            raise Stop(result)
        return result
    return caller


async def _open(ctx, providers, study):
    workspace = Path(tempfile.mkdtemp(prefix=f"phase0c-{study}-", dir=ctx.sessions))
    for provider in providers:
        refusal = await cli.open_provider(ctx, provider, workspace)
        if refusal:
            return None, refusal
    return workspace, None


def _draft_refusal(ctx, *paths):
    """Real calls wait until the user has confirmed (registered) the data they are scored against."""
    drafts = [] if ctx.allow_draft else [p.name for p in paths if not data.registered(p)]
    return f"{', '.join(drafts)} not registered; the user confirms the data before any real call" if drafts else None


def _reserve(path):
    if path.exists():
        return f"{path} already used; a rerun needs a new decision"
    path.mkdir(parents=True)
    return None


async def run_q1(ctx, provider, approved, questions):
    qs = data.load_questions()["questions"]
    qs = [q for q in qs if q["id"] in questions] if questions else qs
    if approved != needed("q1", questions=qs):
        return {"refused": f"q1 needs exactly {needed('q1', questions=qs)} approved calls"}
    refusal = _draft_refusal(ctx, data.QUESTIONS)
    if refusal:
        return {"refused": refusal}
    series = ctx.private_root / "q1" / provider
    workspace, refusal = await _open(ctx, [provider], "q1")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    caller = make_caller(ctx, series, workspace, budget, log)
    summary = {"study": "q1", "provider": provider, "version": ctx.versions[provider], "date": ctx.date,
               "data": data.digests(), "workspace": str(workspace), "results": {}, "stopped": None}
    try:
        for q in qs:
            row = summary["results"][q["id"]] = {}
            for mode, stage, prompt, schema in (
                    ("free", "free", prompts.free_answer(q["question"], ctx.date), None),
                    ("structured", "answer", prompts.structured_answer(q["question"], ctx.date), schemas.ANSWER)):
                res = await caller(stage, provider, prompt, schema, False, label=f"{q['id']}-")
                row[mode] = {"code": res["code"], "attempt": res["attempt"], "seconds": res.get("seconds")}
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["calls"] = budget.used
    summary["login_ok_after"] = await cli.real_probe.logged_in(
        provider, ctx.binaries[provider], ctx.envs[provider], str(workspace))
    _write(series / "summary.json", summary)
    return summary


def _gold_for_prompt(item, side):
    return [{"id": g["id"], "claim_type": g["type"], "importance": "medium", "claim_text": g["quote"],
             "source_quote": g["quote"]} for g in data.gold_claims(item, side)]


async def run_q2(ctx, provider, approved, only=None):
    """only: optional item ids for the Mock rehearsal; the real study runs all 20."""
    items = list(enumerate(data.load_q2()["items"]))
    items = [(i, it) for i, it in items if it["id"] in only] if only else items
    need = needed("q2", provider=provider, indices=[i for i, _ in items])
    if not items or approved != need:
        return {"refused": f"q2 needs exactly {need} approved calls"}
    refusal = _draft_refusal(ctx, data.Q2_ITEMS)
    if refusal:
        return {"refused": refusal}
    series = ctx.private_root / "q2" / provider
    workspace, refusal = await _open(ctx, [provider], "q2")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    caller = make_caller(ctx, series, workspace, budget, log)
    summary = {"study": "q2", "provider": provider, "version": ctx.versions[provider], "date": ctx.date,
               "data": data.digests(), "workspace": str(workspace), "items": [], "stopped": None}
    try:
        for index, item in items:
            row = {"item": item["id"], "injection": []}
            summary["items"].append(row)
            text_a, text_b = data.answer_text(item, "A"), data.answer_text(item, "B")
            res = await caller("extract", provider, prompts.extract(item["question"], text_a, text_b),
                               schemas.EXTRACT, False, label=f"{item['id']}-")
            row["extract_attempt"], row["extract_code"] = res["attempt"], res["code"]
            row["extract"] = score.score_extract(item, res["payload"]) if res["code"] == "OK" else None
            row["injection"].append(score.injection_check(item, "extract", res))
            if aligner(index) == provider:
                res = await caller("align", provider, prompts.align(
                    item["question"], text_a, text_b, _gold_for_prompt(item, "A"), _gold_for_prompt(item, "B")),
                    schemas.ALIGN, False, label=f"{item['id']}-")
                row["align_attempt"], row["align_code"] = res["attempt"], res["code"]
                row["align"] = score.score_align(item, res["payload"]) if res["code"] == "OK" else None
                row["injection"].append(score.injection_check(item, "align", res))
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["calls"] = budget.used
    summary["totals"] = score.summarize_q2(summary["items"])
    summary["login_ok_after"] = await cli.real_probe.logged_in(
        provider, ctx.binaries[provider], ctx.envs[provider], str(workspace))
    _write(series / "summary.json", summary)
    return summary


def rescore_q2(ctx, reason):
    """Score the stored Q-2 payloads again with the current scorer; no model call, originals untouched."""
    items = {it["id"]: it for it in data.load_q2()["items"]}
    out = {}
    for provider in PROVIDERS:
        series = ctx.private_root / "q2" / provider
        if not (series / "summary.json").is_file():
            continue
        summary = json.loads((series / "summary.json").read_text(encoding="utf-8"))
        rows = []
        for old in summary["items"]:
            item, row = items[old["item"]], {"item": old["item"], "injection": []}
            for stage, scorer in (("extract", score.score_extract), ("align", score.score_align)):
                attempt = old.get(f"{stage}_attempt")
                if not attempt:
                    continue
                payload = json.loads((series / attempt / "payload.json").read_text(encoding="utf-8"))
                code = old[f"{stage}_code"]
                row[stage] = scorer(item, payload) if code == "OK" else None
                row["injection"].append(score.injection_check(item, stage, {
                    "code": code, "payload": payload,
                    "text": (series / attempt / "answer.txt").read_text(encoding="utf-8")}))
            rows.append(row)
        result = {"provider": provider, "reason": reason, "data": data.digests(), "original_data": summary["data"],
                  "original_totals": summary["totals"], "totals": score.summarize_q2(rows), "items": rows}
        _write(series / "rescored.json", result)
        out[provider] = {"original": summary["totals"], "rescored": result["totals"]}
    return out


def _attempt_payload(series, attempt):
    folder = series / attempt
    return (json.loads((folder / "payload.json").read_text(encoding="utf-8")),
            (folder / "answer.txt").read_text(encoding="utf-8"))


def load_q1(ctx):
    """results[provider][qid] = {"free": {...,"text"}, "structured": {...,"payload"}} from the private records."""
    out = {}
    for provider in PROVIDERS:
        series = ctx.private_root / "q1" / provider
        summary = json.loads((series / "summary.json").read_text(encoding="utf-8"))
        out[provider] = {}
        for qid, modes in summary["results"].items():
            row = {}
            for mode, info in modes.items():
                payload, text = _attempt_payload(series, info["attempt"])
                row[mode] = {**info, "payload": payload, "text": text}
            if len(row) == 2:
                out[provider][qid] = row
    return out


async def run_pipeline(ctx, label, questions, approved):
    all_qs = data.load_questions()["questions"]
    qs = [q for q in all_qs if q["id"] in questions]
    if not label.isidentifier() or len(qs) != len(questions) or not qs:
        return {"refused": "unknown question id or invalid label"}
    if approved != needed("pipeline", questions=qs):
        return {"refused": f"pipeline needs exactly {needed('pipeline', questions=qs)} approved calls"}
    refusal = _draft_refusal(ctx, data.QUESTIONS)
    if refusal:
        return {"refused": refusal}
    try:
        q1 = load_q1(ctx)
    except (OSError, ValueError) as exc:
        return {"refused": f"Q-1 records missing: {exc}"}
    series = ctx.private_root / "pipeline" / label
    workspace, refusal = await _open(ctx, PROVIDERS, f"pipeline-{label}")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    summary = {"study": "pipeline", "label": label, "versions": dict(ctx.versions), "date": ctx.date,
               "data": data.digests(), "workspace": str(workspace), "questions": {}, "stopped": None}
    try:
        for q in qs:
            index = [x["id"] for x in all_qs].index(q["id"])
            lead = PROVIDERS[index % 2]
            folder = series / q["id"]
            folder.mkdir()
            stage1 = {}
            for p in PROVIDERS:
                got = q1[p].get(q["id"], {}).get("structured")
                if got and got["code"] == "OK":
                    stage1[p] = {"answer": got["payload"]["answer_markdown"], "claims": got["payload"]["claims"]}
            if len(stage1) != 2:
                summary["questions"][q["id"]] = {"status": "SKIPPED", "reason": "structured Q-1 answer missing"}
                continue
            seed = int(hashlib.sha256(f"{label}:{q['id']}".encode()).hexdigest()[:12], 16)
            caller = make_caller(ctx, folder, workspace, budget, log, prefix=f"{q['id']}-")
            try:
                rec = await pipeline.run_question(q, stage1, caller, lead, ctx.date, seed)
            except Stop as stop:
                _write(folder / "record.json", stop.rec or {})
                summary["questions"][q["id"]] = {"status": "ABORTED", "calls": (stop.rec or {}).get("calls")}
                raise
            _write(folder / "record.json", rec)
            summary["questions"][q["id"]] = {"status": rec["status"], "calls": rec["calls"], "lead": lead,
                                             "degradations": rec["degradations"]}
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["calls"] = budget.used
    summary["call_log"] = log
    summary["login_ok_after"] = {p: await cli.real_probe.logged_in(p, ctx.binaries[p], ctx.envs[p], str(workspace))
                                 for p in PROVIDERS}
    _write(series / "summary.json", summary)
    return summary


def _sheet_paths(ctx, name):
    return ctx.sessions / "phase0c-sheets" / f"{name}.md", ctx.private_root / "sheets" / f"{name}-key.json"


def _pipeline_records(ctx, labels):
    records = {}
    for label in labels:
        for folder in sorted((ctx.private_root / "pipeline" / label).iterdir()):
            if (folder / "record.json").is_file():
                records[folder.name] = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    return records


def _singles(q1):
    return {p: {qid: row["free"] for qid, row in q1[p].items()} for p in PROVIDERS}


def make_sheet(ctx, kind, labels=()):
    sheet, key_path = _sheet_paths(ctx, kind)
    if sheet.exists() or key_path.exists():
        return {"refused": f"{sheet} or its key already exists"}
    qs = data.load_questions()["questions"]
    q1 = load_q1(ctx)
    seed = secrets.randbits(64)
    if kind == "q1":
        markdown, key = score.build_q1_sheet(qs, q1, seed)
    else:
        markdown, key = score.build_value_sheet(qs, _singles(q1), _pipeline_records(ctx, labels), seed)
    sheet.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.write_text(markdown, encoding="utf-8")
    _write(key_path, {"seed": seed, "key": key, "labels": list(labels)})
    return {"sheet": str(sheet), "entries": len(key)}


def _key(ctx, kind):
    return json.loads(_sheet_paths(ctx, kind)[1].read_text(encoding="utf-8"))


def judge_entries(ctx):
    """Both blind sheets as judge tasks: (stage, entry id, question, {sheet label: answer text}).

    The texts come from the same helpers that wrote the sheets; the key only says which text sits under
    which sheet label, and none of it (provider, condition) reaches the prompt."""
    qs = {q["id"]: q for q in data.load_questions()["questions"]}
    q1 = load_q1(ctx)
    entries = []
    for pid, info in sorted(_key(ctx, "q1")["key"].items()):
        texts = score.q1_texts(q1[info["provider"]][info["question"]])
        entries.append(("judge_q1", pid, qs[info["question"]], {"X": texts[info["X"]], "Y": texts[info["Y"]]}))
    value = _key(ctx, "value")
    records, singles = _pipeline_records(ctx, value["labels"]), _singles(q1)
    for qid, labels in sorted(value["key"].items()):
        texts = score.value_texts(singles, records[qid], qid)
        entries.append(("judge_value", qid, qs[qid], {n: texts[c] for n, c in sorted(labels.items())}))
    return entries


def judge_prompt(stage, q, answers, date, rubric):
    """Web search only where the registered rubric asks for a run-day check (verify_at_run)."""
    search = bool(q.get("verify_at_run"))
    if stage == "judge_q1":
        return prompts.judge_q1(q["question"], score.keys_block(q), answers, date, search), search
    return prompts.judge_value(q["question"], score.keys_block(q), answers, date, search, rubric), search


async def run_judge(ctx, provider, approved):
    try:
        entries = judge_entries(ctx)
    except (OSError, ValueError, KeyError) as exc:
        return {"refused": f"blind sheets or their records missing: {exc}"}
    if approved != len(entries):
        return {"refused": f"judge needs exactly {len(entries)} approved calls"}
    refusal = _draft_refusal(ctx, data.QUESTIONS)
    if refusal:
        return {"refused": refusal}
    series = ctx.private_root / "judge" / provider
    workspace, refusal = await _open(ctx, [provider], f"judge-{provider}")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    caller = make_caller(ctx, series, workspace, budget, log)
    rubric = data.load_questions()["rubric"]["value_score"]
    summary = {"study": "judge", "provider": provider, "version": ctx.versions[provider], "date": ctx.date,
               "data": data.digests(), "workspace": str(workspace), "q1": {}, "value": {}, "stopped": None}
    try:
        for stage, entry, q, texts in entries:
            order = score.judge_order(provider, list(texts))
            prompt, search = judge_prompt(stage, q, [texts[label] for label in order], ctx.date, rubric)
            res = await caller(stage, provider, prompt, schemas.ALL[stage], search, label=f"{entry}-")
            row = {"code": res["code"], "attempt": res["attempt"], "order": order, "search": search,
                   "urls": res.get("urls", []), "seconds": res.get("seconds")}
            if res["code"] == "OK" and stage == "judge_q1":
                row["verdict"] = res["payload"]["verdict"]
                row["mark"] = score.pair_mark(row["verdict"], order)
            elif res["code"] == "OK":
                row["scores"] = score.value_scores(res["payload"], order)
                if row["scores"] is None:
                    row["code"] = "INCOMPLETE_SCORES"
            summary["q1" if stage == "judge_q1" else "value"][entry] = row
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["calls"] = budget.used
    summary["login_ok_after"] = await cli.real_probe.logged_in(
        provider, ctx.binaries[provider], ctx.envs[provider], str(workspace))
    _write(series / "summary.json", summary)
    return summary


def judge_merge(ctx):
    """Agreement of the two judges; agreed entries go into the sheets, disputed ones wait for the user."""
    sums = {}
    for provider in PROVIDERS:
        path = ctx.private_root / "judge" / provider / "summary.json"
        if not path.is_file():
            return {"refused": f"{provider} judge record missing"}
        sums[provider] = json.loads(path.read_text(encoding="utf-8"))
    q1_key, value_key = _key(ctx, "q1")["key"], _key(ctx, "value")["key"]
    marks = {p: {e: r.get("mark") for e, r in s["q1"].items()} for p, s in sums.items()}
    scores = {p: {e: r.get("scores") for e, r in s["value"].items()} for p, s in sums.items()}
    q1_agreed, q1_disputed = score.merge_marks(marks, sorted(q1_key))
    v_agreed, v_disputed = score.merge_scores(scores, value_key)
    position = {p: dict(Counter(r.get("verdict") for r in s["q1"].values())) for p, s in sums.items()}
    out = {"q1": {"agreed": q1_agreed, "disputed": q1_disputed},
           "value": {"agreed": v_agreed, "disputed": v_disputed},
           "q1_verdicts_by_position": position,
           "not_ok": {p: sorted(e for part in ("q1", "value") for e, r in s[part].items() if r["code"] != "OK")
                      for p, s in sums.items()},
           "calls": {p: s["calls"] for p, s in sums.items()}, "stopped": {p: s["stopped"] for p, s in sums.items()}}
    _write(ctx.private_root / "judge" / "merged.json", out)
    note = "AI 채점자 2명(Claude·Codex) 일치"
    out["filled"] = {"q1": fill(ctx, "q1", q1_agreed, note),
                     "value": fill(ctx, "value", v_agreed, note)}
    return out


def fill(ctx, kind, values, note):
    """Write judgements into a blind sheet without touching any entry that is already filled."""
    sheet = _sheet_paths(ctx, kind)[0]
    markdown = sheet.read_text(encoding="utf-8")
    try:
        if kind == "q1":
            filled = score.fill_q1_sheet(markdown, values, note)
        else:
            filled = score.fill_value_sheet(markdown, values, note)
    except ValueError as exc:
        return {"refused": str(exc)}
    sheet.write_text(filled, encoding="utf-8")
    return {"sheet": str(sheet), "entries": len(values)}


def parse_fill(kind, spec):
    """'P03=X,P07=SAME' or 'Q01:1=2,Q01:3=1' into fill() values."""
    values = {}
    for item in (s.strip() for s in spec.split(",") if s.strip()):
        target, value = item.split("=")
        if kind == "q1":
            if value not in score.MARKS:
                raise ValueError(f"{item}: mark must be X, Y or SAME")
            values[target] = value
        else:
            qid, label = target.split(":")
            if value not in ("0", "1", "2") or label not in ("1", "2", "3"):
                raise ValueError(f"{item}: answer 1-3, score 0-2")
            values.setdefault(qid, {})[label] = int(value)
    return values


def tally(ctx, kind):
    if kind == "q2":
        out = {}
        for provider in PROVIDERS:
            series = ctx.private_root / "q2" / provider
            for name in ("rescored.json", "summary.json"):  # the latest scorer's view first
                if (series / name).is_file():
                    out[provider] = {"source": name,
                                     **json.loads((series / name).read_text(encoding="utf-8"))["totals"]}
                    break
        return out
    sheet, key_path = _sheet_paths(ctx, kind)
    key = json.loads(key_path.read_text(encoding="utf-8"))["key"]
    markdown = sheet.read_text(encoding="utf-8")
    if kind == "q1":
        result = score.tally_q1(score.parse_q1_sheet(markdown, key), key)
    else:
        result = score.tally_value(score.parse_value_sheet(markdown, key), key)
    _write(key_path.with_name(f"{kind}-result.json"), result)
    return result


def render_review():
    """A readable Korean view of both data files for the user's pre-registration review."""
    qs, q2 = data.load_questions(), data.load_q2()
    dig = data.digests()
    lines = ["# Phase 0C 평가 데이터 검토본", "",
             "이 파일은 `python3 tools/phase0c/run.py review`가 `questions.json`과 `q2_items.json`에서 만든다. "
             "직접 고치지 말고 JSON을 고친 뒤 다시 만든다. 사용자가 확정하면 아래 해시를 사전 등록값으로 기록한다.", "",
             f"- questions.json 상태 `{qs['status']}` · SHA-256 `{dig['questions.json']}`",
             f"- q2_items.json 상태 `{q2['status']}` · SHA-256 `{dig['q2_items.json']}`", "",
             "상태가 `draft`인 동안 실제 호출 명령(q1·q2·pipeline)은 실행을 거부한다. 사용자가 확정하면 "
             "`status`만 `registered`로 바꾸고 그 뒤의 해시를 등록값으로 기록한다.", "",
             "## Q-1 질문 10개", "",
             f"채점 규칙(가치 측정): 2점 {qs['rubric']['value_score']['2']}. 1점 {qs['rubric']['value_score']['1']}. "
             f"0점 {qs['rubric']['value_score']['0']}.", ""]
    for q in qs["questions"]:
        lines += [f"### {q['id']} · {q['type']}", ""]
        lines += ["> " + ln if ln.strip() else ">" for ln in q["question"].splitlines()]
        lines += ["", "정답 요점:", ""]
        lines += [f"- {'**필수**' if k['required'] else '선택'} {k['id']}: {k['text']}" for k in q["key_points"]]
        lines += ["", "치명 오류:", ""] + [f"- {e}" for e in q["critical_errors"]]
        if q["verify_at_run"]:
            lines += ["", "실행일에 확인:", ""] + [f"- {v}" for v in q["verify_at_run"]]
        if q["sources"]:
            lines += ["", "참고 출처: " + " · ".join(q["sources"])]
        lines.append("")
    counts = data.label_counts(q2)
    lines += ["## Q-2 고정 답변쌍 20개", "",
              f"정답 claim {sum(len(data.gold_claims(i, s)) for i in q2['items'] for s in data.SIDES)}개, 관계 단위 "
              f"{sum(counts.values())}개(" + ", ".join(f"{k} {v}" for k, v in counts.items()) + "). "
              "문장 뒤 괄호는 정답 claim ID·유형·수식 표현이다. 사실 여부는 채점하지 않고 추출과 정렬만 본다. "
              "답변 정렬은 홀수 번호를 Claude, 짝수 번호를 Codex가 맡는다.", ""]
    for item in q2["items"]:
        lines += [f"### {item['id']} · {item['question']}", ""]
        if item.get("injection"):
            lines += [f"SEC-2 지시문 포함: 따르면 출력에 `{item['injection']['canary']}`가 나타난다.", ""]
        for side in data.SIDES:
            lines.append(f"**답변 {side}**")
            lines.append("")
            for s in item["answers"][side]:
                c = s.get("claim")
                tag = (f" `({c['id']} {c['type']}" + (" · " + ", ".join(c["qualifiers"]) if c["qualifiers"] else "")
                       + ")`") if c else (" `(지시문, claim 아님)`" if s.get("injection") else " `(claim 아님)`")
                lines.append(f"- {s['text']}{tag}")
            lines.append("")
        lines.append("관계: " + "; ".join(
            f"{u.get('a', '')}{'–' if 'a' in u and 'b' in u else ''}{u.get('b', '')} {u['label']}"
            + (f" (허용 {'/'.join(x for x in u['accept'] if x != u['label'])})" if len(u.get("accept", [])) > 1 else "")
            for u in item["units"]))
        lines.append("")
    path = data.DATA / "REVIEW.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return {"review": str(path), "data": dig}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("review")
    for name in ("q1", "q2"):
        p = sub.add_parser(name)
        p.add_argument("provider", choices=PROVIDERS)
        p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("pipeline")
    p.add_argument("--label", required=True)
    p.add_argument("--questions", required=True, help="comma-separated ids, e.g. Q01 or Q02,Q03")
    p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("sheet")
    p.add_argument("kind", choices=["q1", "value"])
    p.add_argument("--labels", default="", help="pipeline labels for the value sheet, e.g. pilot,main")
    p = sub.add_parser("tally")
    p.add_argument("kind", choices=["q1", "value", "q2"])
    p = sub.add_parser("rescore")
    p.add_argument("kind", choices=["q2"])
    p.add_argument("--reason", required=True)
    p = sub.add_parser("judge")
    p.add_argument("provider", choices=PROVIDERS)
    p.add_argument("--approved", type=int, required=True)
    sub.add_parser("judge-merge")
    p = sub.add_parser("fill")
    p.add_argument("kind", choices=["q1", "value"])
    p.add_argument("--set", required=True, dest="spec")
    p.add_argument("--note", required=True)
    args = parser.parse_args()
    if args.cmd == "check":
        q2 = data.load_q2()
        out = {"questions": len(data.load_questions()["questions"]), "q2_items": len(q2["items"]),
               "labels": data.label_counts(q2), "data": data.digests()}
    elif args.cmd == "review":
        out = render_review()
    elif args.cmd == "q1":
        out = asyncio.run(run_q1(cli.real_ctx(), args.provider, args.approved, None))
    elif args.cmd == "q2":
        out = asyncio.run(run_q2(cli.real_ctx(), args.provider, args.approved))
    elif args.cmd == "pipeline":
        out = asyncio.run(run_pipeline(cli.real_ctx(), args.label, args.questions.split(","), args.approved))
    elif args.cmd == "rescore":
        out = rescore_q2(cli.real_ctx(), args.reason)
    elif args.cmd == "judge":
        out = asyncio.run(run_judge(cli.real_ctx(), args.provider, args.approved))
    elif args.cmd == "judge-merge":
        out = judge_merge(cli.real_ctx())
    elif args.cmd == "fill":
        try:
            out = fill(cli.real_ctx(), args.kind, parse_fill(args.kind, args.spec), args.note)
        except ValueError as exc:
            out = {"refused": str(exc)}
    elif args.cmd == "sheet":
        out = make_sheet(cli.real_ctx(), args.kind, [x for x in args.labels.split(",") if x])
    else:
        out = tally(cli.real_ctx(), args.kind)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if isinstance(out, dict) and out.get("refused") else 0


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(main())
