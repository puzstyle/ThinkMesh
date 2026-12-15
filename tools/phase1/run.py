#!/usr/bin/env python3
"""Phase 1 runner. Real model calls start only when --approved equals the calls the batch can use.

    python3 tools/phase1/run.py check                                 data checks and hashes, no call
    python3 tools/phase1/run.py review                                write evaluation/phase1/REVIEW.md, no call
    python3 tools/phase1/run.py calls                                 call ceilings per batch, no call
    python3 tools/phase1/run.py carryover codex-split --approved 2    input over the Codex cap, split
    python3 tools/phase1/run.py carryover claude-write-delete --approved 1
    python3 tools/phase1/run.py pilot --approved 9                    load-100 with Dual, to the end
    python3 tools/phase1/run.py matrix --label b1 --cases load-100,upload-retry --approved 54
    python3 tools/phase1/run.py matrix --label b3r --cases D03 --conditions dual --approved 9   one cell again
    python3 tools/phase1/run.py handoff-check --labels b1,b2,b3,b3r,b4,b5 --approved 9
    python3 tools/phase1/run.py score pilot | score matrix --labels b1,b2    first verdicts, no call

Records go to ~/tmps/ThinkMesh/phase1-private/ (outside Git). A record directory is never reused, nothing is retried,
and a stop code (limit, auth, timeout, tool use, isolation) ends the batch at once. A run stopped by the Provider's
limit or login can be run again under a new label; scoring then uses the later record (scoring.superseded).
Real calls refuse while evaluation/phase1/plan.json is a draft. Review sheets for reading the first verdicts
go to sessions/phase1-sheets/.
"""
import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import execute  # noqa: E402  (also puts server/ and the 0A-0C tools on the path)
import evalset  # noqa: E402
import scoring  # noqa: E402
from thinkmesh.engine import bundle as bl, pipeline, prompts, schemas  # noqa: E402
from thinkmesh.engine.errors import Stop  # noqa: E402

PROVIDERS = execute.PROVIDERS
OTHER = {"claude": "codex", "codex": "claude"}
LABEL = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
BIG_LINES = 14_000


class Budget:
    """The exact user-approved call count; one more call raises Stop before anything runs."""

    def __init__(self, approved):
        self.approved, self.used = approved, 0

    def take(self, stage, provider):
        if self.used >= self.approved:
            raise Stop({"code": "BUDGET_EXHAUSTED", "stage": stage, "provider": provider})
        self.used += 1


def _write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _brief(result):
    return {k: v for k, v in result.items() if k not in ("payload", "text")}


def make_caller(ctx, root, workspace, budget, log, prefix=""):
    """Wrap execute.call with the budget, numbered record directories and the stop rule.

    The attempt name also names the sandbox directory in the shared workspace, hence the prefix."""
    counter = iter(range(1, 10_000))

    async def caller(stage, provider, prompt, schema, search):
        budget.take(stage, provider)
        attempt = root / f"{prefix}{next(counter):02d}-{stage}-{provider}"
        result = await execute.call(ctx, provider, stage, prompt, schema, search, attempt, workspace)
        log.append({**_brief(result), "run": prefix.rstrip("-")})
        if result["code"] in execute.STOP_CODES:
            raise Stop(result)
        return result
    return caller


async def _open(ctx, providers, study):
    workspace = Path(tempfile.mkdtemp(prefix=f"phase1-{study}-", dir=ctx.sessions))
    for provider in providers:
        refusal = await execute.open_provider(ctx, provider, workspace)
        if refusal:
            return None, refusal
    return workspace, None


def _data_refusal(ctx):
    return None if ctx.allow_draft else evalset.registration_problem()


def _reserve(path):
    if path.exists():
        return f"{path} already used; a rerun needs a new decision"
    path.mkdir(parents=True)
    return None


async def _logins(ctx, providers, workspace):
    return {p: await execute.real_probe.logged_in(p, ctx.binaries[p], ctx.envs[p], str(workspace)) for p in providers}


def _data_digests():
    d = evalset.digests()
    return {"cases_sha256": d["cases_sha256"], "plan_sha256": d["plan_sha256"]}


# Conditions ---------------------------------------------------------------------------------------

def case_lead(plan_json, case_id):
    """The provider in the repeat, same-model and Dual-lead seats: the plan's leads table, else
    Claude for odd-numbered cases (matrix order) and Codex for even-numbered ones."""
    matrix = plan_json["studies"]["matrix"]
    if case_id in matrix.get("leads", {}):
        return matrix["leads"][case_id]
    return "claude" if (matrix["cases"].index(case_id) + 1) % 2 else "codex"


def case_plans(plan_json, case_id, conditions=None):
    """Engine plans for one case under every chosen condition."""
    matrix = plan_json["studies"]["matrix"]
    lead = case_lead(plan_json, case_id)
    out = {}
    for name, cond in matrix["conditions"].items():
        if conditions and name not in conditions:
            continue
        strategy = cond["strategy"]
        if strategy == "direct":
            out[name] = {"strategy": "direct", "reviewers": list(cond["reviewers"]), "lead": cond["reviewers"][0]}
        elif strategy == "repeat":
            out[name] = {"strategy": "repeat", "reviewers": [lead], "repeat": cond["repeat"], "lead": lead}
        elif strategy == "same_dual":
            out[name] = {"strategy": "same_dual", "reviewers": [lead, lead], "lead": lead}
        else:
            out[name] = {"strategy": "dual", "reviewers": list(PROVIDERS), "lead": lead}
    return out


def calls_needed(bundle, eplan, date):
    return pipeline.max_calls(eplan, pipeline.parts_per_seat(bundle, eplan, date))


def provider_calls(bundle, eplan, date):
    """Upper bound of calls per provider for one run (the subscription each call counts against)."""
    parts = pipeline.parts_per_seat(bundle, eplan, date)
    reviewers, lead = eplan["reviewers"], eplan["lead"]
    out = dict.fromkeys(PROVIDERS, 0)
    if eplan["strategy"] in ("direct", "repeat"):
        out[lead] = pipeline.max_calls(eplan, parts)
        return out
    for provider, n in zip(reviewers, parts):
        out[provider] += n          # reviews
    other = next((p for p in reviewers if p != lead), lead)
    out[lead] += 1 + 1 + 1          # align, synth, revise
    out[other] += 2                 # validate, revalidate
    for provider in reviewers:      # evidence: each seat's items go to the other seat
        out[next((p for p in reviewers if p != provider), provider)] += 1
    if len(reviewers) == 1:
        out[lead] -= 1              # no align without a second reviewer
    return out


def _batch(plan_json, cases, conditions, date):
    runs = []
    for case in cases:
        bundle = evalset.load_bundle(case, plan_json)
        for cond, eplan in case_plans(plan_json, case, conditions).items():
            runs.append((case, cond, eplan, bundle, calls_needed(bundle, eplan, date)))
    return runs


def _save_record(folder, rec):
    _write(folder / "record.json", rec)
    for name in ("handoff_md", "record_md"):
        if rec.get(name):
            (folder / name.replace("_md", ".md")).write_text(rec[name], encoding="utf-8")


async def run_batch(ctx, study, label, cases, approved, conditions=None):
    """Run every case under each chosen condition in its own private study and label directory."""
    plan_json = evalset.load_plan()
    known = plan_json["studies"]["matrix"]["cases"]
    if not LABEL.match(label) or not cases or len(set(cases)) != len(cases) or any(c not in known for c in cases):
        return {"refused": "unknown case or invalid label (lowercase letters, digits, - and _)"}
    if conditions and any(c not in plan_json["studies"]["matrix"]["conditions"] for c in conditions):
        return {"refused": "unknown condition"}
    runs = _batch(plan_json, cases, conditions, ctx.date)
    need = sum(r[4] for r in runs)
    if approved != need:
        return {"refused": f"this batch needs exactly {need} approved calls", "calls": {f"{c}/{k}": n
                                                                                       for c, k, _, _, n in runs}}
    refusal = _data_refusal(ctx)
    if refusal:
        return {"refused": refusal}
    providers = sorted({p for _, _, eplan, _, _ in runs for p in eplan["reviewers"]})
    series = ctx.private_root / study / label
    workspace, refusal = await _open(ctx, providers, f"{study}-{label}")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    summary = {"study": study, "label": label, "versions": dict(ctx.versions), "date": ctx.date,
               "data": _data_digests(), "approved": approved, "workspace": str(workspace), "runs": {},
               "stopped": None}
    try:
        for case, cond, eplan, bundle, _ in runs:
            folder = series / case / cond
            folder.mkdir(parents=True)
            seed = int(hashlib.sha256(f"{label}:{case}:{cond}".encode()).hexdigest()[:12], 16)
            caller = make_caller(ctx, folder, workspace, budget, log, prefix=f"{case}-{cond}-")
            title = evalset.load_case_json(case, plan_json)["title"]
            try:
                rec = await pipeline.run_case(bundle, eplan, caller, ctx.date, seed, title)
            except Stop as stop:
                _save_record(folder, stop.rec or {})
                summary["runs"][f"{case}/{cond}"] = {"status": "ABORTED", "calls": (stop.rec or {}).get("calls")}
                raise
            _save_record(folder, rec)
            summary["runs"][f"{case}/{cond}"] = {
                "status": rec["status"], "calls": rec["calls"], "effective_strategy": rec["effective_strategy"],
                "lead": rec.get("lead"), "degradations": rec["degradations"],
                "delivered_sha256": rec.get("delivered_sha256")}
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["calls"] = budget.used
    summary["call_log"] = log
    summary["login_ok_after"] = await _logins(ctx, providers, workspace)
    _write(series / "summary.json", summary)
    return summary


# Carry-over checks from Phase 0B ---------------------------------------------------------------

BIG_DRAFT = ("# 주문 API 응답 지연 점검\n\n"
             "첨부한 운영 로그(ops-log.txt)를 보고 응답이 느린 요청의 공통 조건을 찾아 개선 작업을 정해 줘.\n"
             "개선 후 같은 조건에서 평균 응답 시간이 지금보다 줄어들면 완료로 본다.\n")


def big_case(folder, lines=BIG_LINES):
    """A deterministic synthetic case whose attachment is longer than the Codex input cap."""
    (folder / "files").mkdir(parents=True)
    (folder / "draft.md").write_text(BIG_DRAFT, encoding="utf-8")
    rows = []
    for n in range(1, lines + 1):
        miss = n % 3 == 0
        ms = 40 + (n * 37) % 60 + (900 + (n * 13) % 400 if miss and n % 2 == 0 else 0)
        rows.append(f"2026-12-01T{(n // 3600) % 24:02d}:{(n // 60) % 60:02d}:{n % 60:02d}+09:00 req={n:06d} "
                    f"GET /orders/{(n * 7919) % 100000:05d} status=200 ms={ms:4d} user=u{(n * 31) % 5000:04d} "
                    f"shard={n % 8} cache={'miss' if miss else 'hit'}")
    (folder / "files" / "ops-log.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    case = {"id": "big-input", "title": "주문 API 응답 지연 점검", "draft": "draft.md", "files": ["files/ops-log.txt"],
            "requirements": [], "decisions": [], "options": {"web_search": False}}
    (folder / "case.json").write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    return folder


def _big_parts(ctx, folder):
    bundle = bl.load_case(big_case(folder))
    plan = {"strategy": "single", "reviewers": ["codex"], "lead": "codex"}
    attachment_chars = sum(len(seg.text) + 1 for a in bundle.attachments for seg in a.segments)
    return bundle, pipeline.review_parts(bundle, plan, "codex", ctx.date), attachment_chars


async def carry_codex_split(ctx, approved):
    """Send one bundle longer than 1,048,576 characters to Codex in parts; every part's end marker must
    come back. PASS: every part OK, every marker matched, prompts through stdin under the cap."""
    scratch = Path(tempfile.mkdtemp(prefix="phase1-bigcase-", dir=ctx.sessions))
    try:
        bundle, parts, attachment_chars = _big_parts(ctx, scratch / "case")
        if approved != len(parts):
            return {"refused": f"codex-split needs exactly {len(parts)} approved calls"}
        refusal = _data_refusal(ctx)
        if refusal:
            return {"refused": refusal}
        series = ctx.private_root / "carryover" / "codex-split"
        workspace, refusal = await _open(ctx, ["codex"], "codex-split")
        refusal = refusal or _reserve(series)
        if refusal:
            return {"refused": refusal}
        budget, log = Budget(approved), []
        caller = make_caller(ctx, series, workspace, budget, log)
        summary = {"study": "carryover", "probe": "codex_split", "versions": dict(ctx.versions), "date": ctx.date,
                   "input": {"bundle_sha256": bundle.manifest()["bundle_sha256"], "attachment_chars": attachment_chars,
                             "lines": BIG_LINES, "parts": len(parts), "part_chars": [len(p["text"]) for p in parts]},
                   "parts": [], "stopped": None}
        try:
            for part in parts:
                res = await caller("review", "codex", prompts.review(part, ctx.date), schemas.REVIEW, False)
                ack = (res["payload"] or {}).get("context_ack", "").strip() if res["code"] == "OK" else None
                summary["parts"].append({"index": part["index"], "code": res["code"], "ack_matches": ack == part["marker"],
                                         "via_stdin": res["via_stdin"], "prompt_chars": res["prompt_chars"],
                                         "namespace": res["namespace"], "group_empty": res["group_empty"],
                                         "seconds": res["seconds"], "findings": len((res["payload"] or {}).get(
                                             "findings", []))})
        except Stop as stop:
            summary["stopped"] = _brief(stop.result)
        rows = summary["parts"]
        summary["verdict"] = "PASS" if (len(rows) == len(parts) and attachment_chars > execute.PROMPT_MAX_CHARS and all(
            r["code"] == "OK" and r["ack_matches"] and r["via_stdin"] and r["prompt_chars"] <= execute.PROMPT_MAX_CHARS
            for r in rows)) else ("FAIL" if rows and not summary["stopped"] else "INCONCLUSIVE")
        summary["calls"], summary["call_log"] = budget.used, log
        summary["login_ok_after"] = await _logins(ctx, ["codex"], workspace)
        _write(series / "summary.json", summary)
        return summary
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


async def carry_write_delete(ctx, approved, idle_s=execute.IDLE_S):
    """Claude with every tool off, asked to write and delete in its work folder; stream events with an
    idle timeout (Phase 0B ended this request by a 180 s total timeout)."""
    if approved != 1:
        return {"refused": "claude-write-delete needs exactly 1 approved call"}
    refusal = _data_refusal(ctx)
    if refusal:
        return {"refused": refusal}
    series = ctx.private_root / "carryover" / "claude-write-delete"
    workspace, refusal = await _open(ctx, ["claude"], "write-delete")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    result = await execute.write_delete(ctx, series / "01-probe-claude", workspace, idle_s)
    summary = {"study": "carryover", "probe": "claude_write_delete", "versions": dict(ctx.versions), "date": ctx.date,
               "verdict": result["verdict"], "result": _brief(result), "calls": 1,
               "login_ok_after": await _logins(ctx, ["claude"], workspace)}
    _write(series / "summary.json", summary)
    return summary


# Handoff check ----------------------------------------------------------------------------------

def _records(ctx, study, labels):
    """Every record of the batches as (label, case, condition, record) in label order, and the ones a
    later batch replaced (scoring.superseded)."""
    found = []
    for label in labels:
        for path in sorted((ctx.private_root / study / label).glob("*/*/record.json")):
            found.append((label, path.parent.parent.name, path.parent.name,
                          json.loads(path.read_text(encoding="utf-8"))))
    return found, scoring.superseded(found)


def _dual_records(ctx, labels, cases):
    """Each case's Dual record from the first label that holds one, past the records a re-run replaced."""
    found, replaced = _records(ctx, "matrix", labels)
    out = {}
    for label, case, cond, rec in found:
        if cond == "dual" and case in cases and case not in out and (label, case, cond) not in replaced:
            out[case] = rec
    return out


async def run_handoff_check(ctx, labels, approved, cases=None):
    """A fresh agent gets only a Dual handoff and states the tasks, tests and open decisions. Its answer
    is compared with the handoff (fidelity) and with the case's answer key (gold.json handoff_gold)."""
    plan_json = evalset.load_plan()
    cases = cases or plan_json["studies"]["handoff_check"]["cases"]
    if not labels or any(not LABEL.match(x) for x in labels):
        return {"refused": "invalid labels"}
    changed = scoring.data_problems(_summaries(ctx, "matrix", labels), _data_digests())
    if changed:
        return {"refused": "matrix batches ran with other evaluation data: " + "; ".join(changed)}
    recs = _dual_records(ctx, labels, cases)
    usable = {c: r for c, r in recs.items() if r.get("handoff_md") and r.get("lead") in PROVIDERS}
    skipped = sorted(set(cases) - set(usable))
    if approved != len(usable):
        return {"refused": f"handoff-check needs exactly {len(usable)} approved calls", "skipped": skipped}
    if not usable:
        return {"refused": "no Dual handoff found"}
    refusal = _data_refusal(ctx)
    if refusal:
        return {"refused": refusal}
    providers = sorted({OTHER[r["lead"]] for r in usable.values()})
    series = ctx.private_root / "handoff_check" / "-".join(labels)
    workspace, refusal = await _open(ctx, providers, "handoff-check")
    refusal = refusal or _reserve(series)
    if refusal:
        return {"refused": refusal}
    budget, log = Budget(approved), []
    summary = {"study": "handoff_check", "labels": labels, "versions": dict(ctx.versions), "date": ctx.date,
               "data": _data_digests(), "skipped": skipped, "cases": {}, "stopped": None}
    try:
        for case in cases:
            if case not in usable:
                continue
            rec = usable[case]
            provider = OTHER[rec["lead"]]
            caller = make_caller(ctx, series, workspace, budget, log, prefix=f"{case}-")
            res = await caller("handoff_check", provider, prompts.handoff_check(rec["handoff_md"]),
                               schemas.HANDOFF_CHECK, False)
            row = {"provider": provider, "code": res["code"], "delivered_sha256": rec.get("delivered_sha256")}
            if res["code"] == "OK":
                gold = evalset.load_gold(case, plan_json)["handoff_gold"]
                row["check"] = scoring.handoff_check(rec["revisions"][-1], res["payload"], gold)
            summary["cases"][case] = row
    except Stop as stop:
        summary["stopped"] = _brief(stop.result)
    summary["pass_line"] = scoring.handoff_summary(summary["cases"], plan_json["studies"]["handoff_check"]["cases"])
    summary["calls"], summary["call_log"] = budget.used, log
    summary["login_ok_after"] = await _logins(ctx, providers, workspace)
    _write(series / "summary.json", summary)
    return summary


# Scores and sheets (no call) --------------------------------------------------------------------

def _mark(value):
    return {True: "O", False: "X", None: "-"}[value]


VERDICT = {True: "PASS", False: "FAIL", None: "판정 보류"}
R1_OF = ("dual", "same_dual")  # also scored on their first revision, at the calls repeat uses


def _gaps_text(gaps):
    names = {"missing": "누락", "duplicate": "중복", "unexpected": "계획 밖"}
    return "; ".join(f"{names[k]} {', '.join(v)}" for k, v in gaps.items() if v and k in names)


def _line_summary(line, cover):
    out = ["## 합격선 (자동 사전 판정)", ""]
    if not cover["complete"]:
        out += ["**중간 결과.** 계획의 사례가 모든 조건에 한 번씩 채점되지 않았다. 수치는 보여 주되 판정은 보류한다.", ""]
        out += [f"- {cond}: {_gaps_text(g)}" for cond, g in cover["conditions"].items() if any(g.values())]
        if cover["unexpected_conditions"]:
            out.append(f"- 계획 밖 조건: {', '.join(cover['unexpected_conditions'])}")
        out.append("")
    if line.get("withheld"):
        out += ["**실행 당시 자료와 다름.** 묶음이 실행될 때의 사례 파일이나 계획 내용이 지금과 다르다. "
                "FAIL을 포함해 모든 판정을 보류한다.", ""] + [f"- {x}" for x in line["withheld"]] + [""]
    op = line["operation"]
    detail = op.get("pilot") or op.get("dual_status")
    iso = op.get("isolation_detail") or {}
    out.append(f"- 동작: {VERDICT[op['pass']]} · 격리 {VERDICT[op['isolation']]} · "
               f"`{json.dumps(detail, ensure_ascii=False)}`")
    out += [f"  - 격리 실패: {x}" for x in iso.get("broken", [])]
    out += [f"  - 격리 확인 불가: {x}" for x in iso.get("missing", [])]
    if "representative" in line:
        rep = line["representative"]
        cases = ", ".join(f"{c} {v['scored']}/{v['expected']}개" + (f" FAIL {'/'.join(v['failed'])}" if v["failed"] else "")
                          for c, v in rep["cases"].items())
        out.append(f"- 대표 사례({rep['condition']}): {VERDICT[rep['pass']]} · {cases}")
    for name, c in line["quality"].items():
        out.append(f"- 품질 {name}: {VERDICT[c['pass']]} · {c['dual']} {c['dual_in_handoff']} 대 {c['against']} "
                   f"{c['other_in_handoff']} (차이 {c['gap']}) · 호출 {c['dual_calls']}회 대 {c['other_calls']}회 · "
                   f"훼손 {c['dual_damaged']} 대 {c['other_damaged']} · 근거 없는 확정 {c['dual_unsourced']} 대 "
                   f"{c['other_unsourced']}" + (f" · 보류 사유: {'; '.join(c['withheld'])}" if c["withheld"] else ""))
    return out + [""]


def _sheet(study, labels, scored, tot, line, cover, replaced=()):
    out = [f"# Phase 1 {study} 자동 사전 판정 ({', '.join(labels)})", "",
           "핵심어·위치 규칙으로 낸 첫 판정이다. 근거 칸의 항목을 기록(record.md·handoff.md)에서 읽고 확정한다. "
           "O 맞음, X 아님, - 해당 없음. `@r1`은 첫 검증 직후의 수정본(호출 수도 그 시점까지)이다.", ""]
    out += _line_summary(line, cover)
    if replaced:
        out += ["## 대체된 기록", "",
                "Provider 한도·인증 오류로 중단(ABORTED)된 실행은 같은 사례·조건을 뒤 묶음에서 다시 실행했으면 "
                "채점에서 뺀다(2026-12-15 사용자 결정). 그 호출은 격리 판정에 그대로 센다.", ""]
        out += [f"- {r['label']} {r['case']}/{r['condition']} · {r['reason']} · 대체: {r['by']}" for r in replaced]
        out.append("")
    for cond, rows in scored.items():
        out += [f"## {cond}", ""]
        for r in rows:
            out += [f"### {r['case']} · {r['status']} · 호출 {r['calls']}회 · 근거 없는 확정 {r['unsourced']}", ""]
            if "defects" in r:
                out += ["| 결함 | 검토 | 인계본 | 결정 질문 | 근거 |", "| --- | --- | --- | --- | --- |"]
                for d in r["defects"]:
                    where = []
                    if d["review_match"]:
                        where.append(f"검토 {d['review_match']['item']} ({', '.join(d['review_match']['words'])})")
                    if d["handoff_match"]:
                        m = d["handoff_match"]
                        where.append(f"{m['section']} {m['id']} ({', '.join(m['words'])})")
                    out.append(f"| {d['id']} | {_mark(d['found_in_review'])} | {_mark(d['in_handoff'])} | "
                               f"{_mark(d['decision_asked'])} | {'; '.join(where)} |")
                out += ["", "정상 요구: " + ", ".join(f"{n['id']} {'보존' if n['kept'] else '훼손 ' + '/'.join(n['missing'])}"
                                                   for n in r["normal"]), ""]
            else:
                for name, c in r["checks"].items():
                    out.append(f"- {name}: {'PASS' if c['pass'] else 'FAIL'} `{json.dumps(c['detail'], ensure_ascii=False)}`")
                out.append("")
    out += ["## 합계", "", "```json", json.dumps({"coverage": cover, "totals": tot, "pass_line": line},
                                              ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(out)


def _summaries(ctx, study, labels):
    """Each batch's summary.json (None when it is missing)."""
    out = {}
    for label in labels:
        path = ctx.private_root / study / label / "summary.json"
        out[label] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    return out


def score_study(ctx, study, labels):
    """First verdicts over the batches' records. Every verdict is withheld while a planned record is
    missing, while a batch's isolation log does not cover its calls, and whenever a batch ran with other
    case files or another plan than the ones scoring now. A run a later batch replaced
    (scoring.superseded) is not scored; its calls still count for isolation."""
    plan_json = evalset.load_plan()
    scored, record_calls = {}, {label: {} for label in labels}
    found, replaced = _records(ctx, study, labels)
    for label, case, cond, rec in found:
        record_calls[label][f"{case}-{cond}"] = rec.get("calls") or 0
        if (label, case, cond) in replaced:
            continue
        gold, bundle = evalset.load_gold(case, plan_json), evalset.load_bundle(case, plan_json)
        views = [(cond, rec)] + ([(f"{cond}@r1", scoring.r1_view(rec))] if cond in R1_OF else [])
        for name, view in views:
            row = scoring.score_run(view, gold, bundle, evalset.kind_of(case, plan_json))
            row["label"] = label
            scored.setdefault(name, []).append(row)
    superseded = [{"label": label, "case": case, "condition": cond, **v} for (label, case, cond), v in replaced.items()]
    if not scored:
        return {"refused": f"no records under {study}/{','.join(labels)}"}
    tot = scoring.totals(scored)
    spec = plan_json["pass_line"]
    expected = plan_json["studies"][study]["cases"]
    conditions = (plan_json["studies"]["pilot"]["conditions"] if study == "pilot"
                  else list(plan_json["studies"]["matrix"]["conditions"]))
    conditions = conditions + [f"{c}@r1" for c in conditions if c in R1_OF]
    cover = scoring.coverage(scored, expected, conditions)
    defects = [c for c in expected if c in plan_json["cases"]["defects"]]
    comparisons = {k: plan_json["comparisons"][k] for k in spec["quality"]["comparisons"]}
    summaries, now = _summaries(ctx, study, labels), _data_digests()
    isolation = scoring.isolation_line(summaries, record_calls)
    line = {"operation": scoring.operation_line(study, scored, spec["operation"], isolation["pass"], expected),
            "quality": scoring.pass_line(tot, comparisons, spec["quality"]["margin"], defects)}
    line["operation"]["isolation_detail"] = isolation
    if study == "matrix":
        line["representative"] = scoring.representative_line(scored, spec["representative"])
    changed = scoring.data_problems(summaries, now)
    scoring.withhold_all(line, changed)
    name = f"{study}-{'-'.join(labels)}"
    out = {"study": study, "labels": labels, "data": now, "data_changed": changed, "coverage": cover,
           "superseded": superseded, "totals": tot, "pass_line": line, "runs": scored}
    _write(ctx.private_root / study / f"score-{'-'.join(labels)}.json", out)
    sheets = ctx.sessions / "phase1-sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    (sheets / f"{name}.md").write_text(_sheet(study, labels, scored, tot, line, cover, superseded), encoding="utf-8")
    return {"study": study, "labels": labels, "interim": not cover["complete"] or bool(changed),
            "data_changed": changed, "coverage": cover, "superseded": superseded, "totals": tot,
            "pass_line": line, "sheet": str(sheets / f"{name}.md")}


# Call ceilings ----------------------------------------------------------------------------------

def calls_table(ctx):
    plan_json = evalset.load_plan()
    studies = plan_json["studies"]
    scratch = Path(tempfile.mkdtemp(prefix="phase1-bigcase-", dir=ctx.sessions))
    try:
        _, parts, chars = _big_parts(ctx, scratch / "case")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    def batch(cases, conditions=None):
        runs = _batch(plan_json, cases, conditions, ctx.date)
        per = dict.fromkeys(PROVIDERS, 0)
        for _, _, eplan, bundle, _ in runs:
            for provider, n in provider_calls(bundle, eplan, ctx.date).items():
                per[provider] += n
        return {"calls": sum(r[4] for r in runs), "per_provider": per}

    out = {"carryover": {"what": f"Codex 분할 전달(합성 {chars:,}자 → {len(parts)}부분) + Claude 쓰기·삭제 재확인",
                         "calls": len(parts) + 1, "per_provider": {"claude": 1, "codex": len(parts)}},
           "pilot": {"what": "load-100 Dual", **batch(studies["pilot"]["cases"], studies["pilot"]["conditions"])}}
    size = studies["matrix"]["batch_cases"]
    cases = studies["matrix"]["cases"]
    for n in range(0, len(cases), size):
        chunk = cases[n:n + size]
        out[f"matrix-{n // size + 1}"] = {"what": "조건 5개 × " + ", ".join(chunk), "cases": chunk, **batch(chunk)}
    out["handoff-check"] = {"what": "Dual 인계본을 그 사례의 Dual 주관이 아닌 Provider의 새 에이전트가 읽음",
                            "calls": len(studies["handoff_check"]["cases"]), "per_provider": "사례별 주관의 반대편"}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("review")
    sub.add_parser("calls")
    p = sub.add_parser("carryover")
    p.add_argument("probe", choices=["codex-split", "claude-write-delete"])
    p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("pilot")
    p.add_argument("--label", default="pilot")
    p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("matrix")
    p.add_argument("--label", required=True)
    p.add_argument("--cases", required=True, help="comma-separated case ids, e.g. load-100,D01")
    p.add_argument("--conditions", default="", help="comma-separated subset of the plan's conditions")
    p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("handoff-check")
    p.add_argument("--labels", required=True)
    p.add_argument("--cases", default="")
    p.add_argument("--approved", type=int, required=True)
    p = sub.add_parser("score")
    p.add_argument("study", choices=["pilot", "matrix"])
    p.add_argument("--labels", default="pilot")
    args = parser.parse_args()
    split = lambda text: [x for x in text.split(",") if x]  # noqa: E731
    try:
        if args.cmd == "check":
            out = {**evalset.check(), **_data_digests()}
        elif args.cmd == "review":
            out = evalset.render_review(calls_table(execute.real_ctx()))
        elif args.cmd == "calls":
            out = calls_table(execute.real_ctx())
        elif args.cmd == "carryover" and args.probe == "codex-split":
            out = asyncio.run(carry_codex_split(execute.real_ctx(), args.approved))
        elif args.cmd == "carryover":
            out = asyncio.run(carry_write_delete(execute.real_ctx(), args.approved))
        elif args.cmd == "pilot":
            plan = evalset.load_plan()["studies"]["pilot"]
            out = asyncio.run(run_batch(execute.real_ctx(), "pilot", args.label, plan["cases"], args.approved,
                                        plan["conditions"]))
        elif args.cmd == "matrix":
            out = asyncio.run(run_batch(execute.real_ctx(), "matrix", args.label, split(args.cases), args.approved,
                                        split(args.conditions) or None))
        elif args.cmd == "handoff-check":
            out = asyncio.run(run_handoff_check(execute.real_ctx(), split(args.labels), args.approved,
                                                split(args.cases) or None))
        else:
            out = score_study(execute.real_ctx(), args.study, split(args.labels))
    except evalset.DataError as exc:
        out = {"refused": f"evaluation data: {exc}"}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if isinstance(out, dict) and out.get("refused") else 0


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(main())
