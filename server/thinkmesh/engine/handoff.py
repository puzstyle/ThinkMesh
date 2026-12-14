"""The handoff revision: server checks for intent preservation, its hash, and the two rendered documents.

The model writes only the structured revision. The server renders both the handoff prompt (for the
development agent) and the review record (for the upper session) from that one structure, and both
print the same revision hash, so the prompt and its record can never point at different texts.

Validator check items (the server checks what rules can see; the validator judges the rest):
 1 원문 요구 누락          2 조건·수치·단위·부정·범위의 의미 변경   3 근거보다 강한 결론
 4 사용자 결정 없는 확정   5 미결 질문의 선택지·영향·보류 작업 누락 6 시험할 수 없는 완료 조건
 7 미확인 사항·충돌·지적 은폐  8 원문에 없는 새 범위·요구·수치   9 작업 입력·출력·산출물 누락
10 인계본에 남은 내부 표현
"""
import hashlib
import json
import re

from .quotes import contains, numbers_with_units, semantic_flags

CHECK_ITEMS = {
    1: "원문 요구 누락", 2: "조건·수치·단위·부정·범위의 의미 변경", 3: "근거보다 강한 결론",
    4: "사용자 결정 없이 확정한 요구", 5: "미결 질문의 선택지·영향·보류 작업 누락", 6: "시험할 수 없는 완료 조건",
    7: "미확인 사항·충돌·지적의 은폐", 8: "원문에 없는 새 범위·요구·수치", 9: "작업의 입력·출력·산출물 누락",
    10: "인계본에 남은 내부 표현"}
LIST_FIELDS = ("confirmed_requirements", "constraints", "tasks", "done_criteria", "open_questions", "proposals",
               "unverified", "changes", "resolved_conflicts")
META = re.compile(r"원장|답변\s*[AB](?![A-Za-z0-9])|(?<![A-Za-z0-9])[AB]-[ICF]\d+(?![0-9])|검토 항목 ID|\bclaim\b|"
                  r"\bledger\b|정렬 단계|교차 검토 단계|BUNDLE_END|context_ack", re.I)
HEADING = re.compile(r"^\s*#{1,6}\s")
PEAK = re.compile(r"p(?:95|99)(?!\d)|백분위|꼬리\s*지연|피크(?:\s*(?:와|및|·))?\s*(?:응답|성능|지연|장기|지속)|"
                  r"(?:최대|최댓값)\s*(?:응답|지연)|(?:응답\s*시간|지연\s*시간|응답|지연)(?:의)?\s*(?:피크|최대|최댓값)", re.I)
SUSTAINED = re.compile(r"(?:지속|장기|장시간|장기간|오랜\s*시간)(?:적인|적|의|에\s*걸친)?\s*(?:부하|성능|안정성|운용|운영|응답|처리량|시험)|"
                       r"성능\s*(?:유지|지속)")
UNKNOWN = re.compile(r"미확인|미측정|미검증|불명|불확실|부족|누락|(?:자료|근거|열|값|수치|기록|데이터|정보|측정치|수)(?:가|이|는|은)?\s*없|"
                     r"(?:피크|최댓값|백분위|응답시간|p95|p99)(?:가|이|는|은)?\s*없|(?:확인|판단|추정|검증|측정)(?:이|하기)?\s*(?:어렵|불가|못)|"
                     r"(?:제공|기록|확인|측정|검증)(?:되지|하지)\s*(?:않|못)|만\s*(?:있|제공|기록)", re.I)
ZERO_LOSS = re.compile(r"(유실|손실|누락|실패|오류|에러)(?:로\s*인한\s*실패)?(?:율)?(?:가|이|는|은)?\s*(?:없|0\s*(?:건|회|%))")
LIMIT = re.compile(r"\d+(?:\.\d+)?\s*(?:%|ms|초|분|시간|건|회|개|명|RPS|MB|GB)\s*(?:이하|이내|이상|미만|초과|까지|로\s*제한)", re.I)
METRIC = re.compile(r"응답\s*시간|지연|오류율|실패율|처리량")
JOINT_LIMIT = re.compile(r"(?:상한|하한|임계값|기준)[^.\n]{0,50}(?:모두|둘\s*다|동시에)\s*(?:만족|충족|통과|준수)")
REQUIRED_FIXES = {"NOT_USER_SOURCED", "NEW_NUMBER", "UNSOURCED_CRITERION", "PERFORMANCE_GAP_MISSING",
                  "OPEN_DECISION_CONFLICT"}
SENTENCES = re.compile(r"(?<=[.!?])\s+|\n+|지만\s+|반면\s+")
GAP_TOPICS = {
    "peak": (PEAK, re.compile(r"최댓값|최대치|응답\s*시간|지연|평균만")),
    "sustained": (SUSTAINED, re.compile(r"성능|시간이\s*지날수록|장시간|장기간|짧은\s*시험")),
}
UNSPECIFIED = re.compile(r"^(?:(?:확인|판단|측정|검증|알)(?:할)?\s*수\s*없|미검증|미확인|미측정|"
                         r"(?:자료|근거|데이터|측정치|수치|기록|정보)(?:가|이|는|은)?\s*(?:없|부족))")
TOPIC_END = re.compile(r"(?:응답|지연)?\s*(?:시간)?")


def performance_gaps(text):
    """Find explicitly unknown peak and sustained performance in descriptive text."""
    gaps = set()
    for sentence in SENTENCES.split(text):
        if not UNKNOWN.search(sentence):
            continue
        if PEAK.search(sentence):
            gaps.add("peak")
        if SUSTAINED.search(sentence):
            gaps.add("sustained")
    return gaps


def unverified_performance(rev):
    """Collect the entries disclosing each limitation, excluding references and opaque IDs."""
    hits = {"peak": [], "sustained": []}
    for entry in rev.get("unverified", []):
        title = entry.get("text", "").rstrip(". ")
        reason = entry.get("reason", "")
        gaps = performance_gaps(title) | performance_gaps(reason)
        # Only a topic heading can inherit a later explanation within the same entry.
        for gap, (topic, context) in GAP_TOPICS.items():
            if not any(TOPIC_END.fullmatch(title[m.end():].strip()) for m in topic.finditer(title)):
                continue
            if any(UNKNOWN.search(s) and (context.search(s) or UNSPECIFIED.match(s))
                   for s in SENTENCES.split(reason)):
                gaps.add(gap)
        for gap in gaps:
            hits[gap].append(entry["id"])
    return hits


DEFERRED = re.compile(r"보류|미결|여부|선택지|선택적|제안|권고|검토한다|(?:선택|채택|승인|결정|확정)(?:되|하)?(?:면|시|후|는경우|한경우|된경우|에따라)|"
                      r"경우에만|필요시|하기로하면|로정하면|하지않|하지못|할수있|또는|거나")
RECORD_METRIC = re.compile(r"전송률|처리량|백분위|p95|p99|오류율|실패율|최대응답시간", re.I)
SAME_TEST = re.compile(r"(?:같은|동일한?)(?:시험)?(?:시나리오|조건|환경)")


def _forced_choice(question, statement, output):
    """Identify an unconditional selection in one statement of a linked task or resolution."""
    text = re.sub(r"\s+", "", statement)
    if not text or DEFERRED.search(text) or text.endswith("?"):
        return None
    prompt = re.sub(r"\s+", "", question["question"])
    choices = [re.sub(r"\s+", "", o["choice"]) for o in question["options"]]
    if output or re.search(r"한다|해야|필수|의무|제출|채택|적용", text):
        selected = [c for c in choices if len(c) >= 4 and c in text]
        if len(selected) == 1 and sum(selected[0] in c for c in choices) == 1:
            return selected[0]
    if (re.search(r"비교표.{0,16}(?:필수|제출할|제출해야|만들까|작성할)", prompt)
            and "비교표" in text and (output or re.search(r"제출|작성|만든다", text))):
        return "비교표 제출"
    if (re.search(r"개선전|변경전", prompt) and SAME_TEST.search(prompt) and SAME_TEST.search(text)
            and re.search(r"(?:개선|변경)(?:전|후)|T\d+(?:과|와)", text)):
        return "전후 동일 조건 시험"
    if re.search(r"필수.*(?:기록|측정|계측)|(?:기록|측정|계측).*필수", prompt):
        metrics = set(RECORD_METRIC.findall(prompt.lower())) & set(RECORD_METRIC.findall(text.lower()))
        if metrics and (output or re.search(r"(?:기록|측정|계측|수집)(?:해야|한다)", text)):
            return "필수 계측 " + "·".join(sorted(metrics))
    return None


def _decision_conflicts(rev, question, bundle):
    """Compare a pending choice only to its blocked tasks and shared review findings."""
    blocked = set(question["blocked_tasks"])
    linked = set(question["finding_ids"])
    targets = []
    for task in rev["tasks"]:
        if task["id"] in blocked:
            for field in ("outputs", "deliverables"):
                targets.extend((task, field, value) for value in task[field])
    for criterion in rev["done_criteria"]:
        if blocked.intersection(criterion["task_ids"]):
            targets.extend((criterion, field, criterion[field]) for field in ("procedure", "expected", "metric"))
    for rc in rev["resolved_conflicts"]:
        if linked.intersection(rc["finding_ids"]):
            targets.append((rc, "resolution", rc["resolution"]))
    for target, field, value in targets:
        for sentence in SENTENCES.split(value):
            choice = _forced_choice(question, sentence, field in ("outputs", "deliverables"))
            if not choice:
                continue
            if any(_user_source(bundle, src) and contains(sentence.rstrip(". "), _source_text(bundle, src))
                   for src in target.get("sources", [])):
                continue
            yield _f(4, "OPEN_DECISION_CONFLICT",
                     f"{question['id']}의 미결 사항 ‘{choice}’에 대해 {target['id']}.{field}에서 결론을 내렸다. "
                     "선택에 따른 조건을 명시하거나 결정을 보류하라.",
                     question_id=question["id"], target_id=target["id"], field=field, text=sentence)
            break


def _criterion_policy(criterion, bundle):
    """Compare mandatory thresholds with the cited draft, requirements and selected choices."""
    approved = " ".join(_source_text(bundle, s) for s in criterion["sources"] if _user_source(bundle, s))
    expected = criterion["expected"] + "\n" + criterion["metric"]
    limits = {re.sub(r"\s+", "", m.group()) for m in LIMIT.finditer(expected)}
    allowed = {re.sub(r"\s+", "", m.group()) for m in LIMIT.finditer(approved)}
    unsupported = sorted(limits - allowed)
    if set(ZERO_LOSS.findall(expected)) - set(ZERO_LOSS.findall(approved)):
        unsupported.append("무손실·무오류 조건")
    metrics = set(METRIC.findall(expected.replace(" ", "")))
    authorized = set(METRIC.findall(approved.replace(" ", "")))
    if len(metrics) >= 2 and JOINT_LIMIT.search(expected) and not (
            metrics <= authorized and JOINT_LIMIT.search(approved)):
        unsupported.append("복수 지표 동시 충족")
    return unsupported


def revision_hash(rev):
    body = {k: rev[k] for k in sorted(rev) if k != "revision_notes"}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _f(item, code, finding, **extra):
    return {"item": item, "code": code, "finding": finding, **extra}


SOURCE_REF = re.compile(r"\s*([A-Za-z][\w.\-]*(?::[\w.\-]+)?)\s*(?:[|—–].*)?", re.S)
# Item numbers of the handoff, the registry, the draft and the evidence (Q2, REQ1, AC3, T5, UD1, L4, E7,
# A-F3): their digits are names, not values.
ITEM_ID = re.compile(r"(?<![A-Za-z0-9])(?:[AB]-[A-Z]|REQ|CON|AC|CH|RC|UD|Q|T|U|R|L|E)\d+(?![0-9])")


def source_ref(src):
    """The location a source names. A model may add the quoted line after a bar or a dash
    ("draft:L4 | quote=...", "UD1 — ..."); only the part before it is the location. Anything else stays as
    written, so it stays unknown."""
    m = SOURCE_REF.fullmatch(src)
    return m.group(1) if m else src


def without_item_ids(text):
    """Text with item numbers removed, so "Q2~Q6 결정 후" carries no numbers of its own."""
    return ITEM_ID.sub(" ", text or "")


def _user_source(bundle, src):
    src = source_ref(src)
    return bundle.registry.get(src) is not None or (src.startswith("draft:") and src in bundle.by_ref)


def _source_text(bundle, src):
    """Only the user's selected choice can authorize values from a decision."""
    src = source_ref(src)
    entry = bundle.registry.get(src)
    if entry is not None:
        return entry["choice"] if entry["kind"] == "decision" else entry["text"]
    seg = bundle.by_ref.get(src)
    return seg.text if seg else ""


def model_text(rev):
    """All free text the model wrote into the handoff body (the change log goes to the record)."""
    parts = [rev["goal"], *rev["scope_in"], *rev["scope_out"]]
    for key in ("confirmed_requirements", "constraints", "proposals"):
        parts += [x["text"] for x in rev[key]]
    for t in rev["tasks"]:
        parts += [t["title"], *t["inputs"], *t["outputs"], *t["deliverables"]]
    for c in rev["done_criteria"]:
        parts += [c["procedure"], c["expected"], c["metric"]]
    for q in rev["open_questions"]:
        parts += [q["question"], *(o["choice"] + " " + o["impact"] for o in q["options"])]
    parts += [u["text"] + " " + u["reason"] for u in rev["unverified"]]
    return "\n".join(parts)


def requirement_findings(rev, bundle):
    """Items 4, 8 and 2 for confirmed requirements and constraints: they come from the user only, without
    new numbers or lost qualifiers. Returns the findings and the user locations they cite."""
    out, cited = [], set()
    for key in ("confirmed_requirements", "constraints"):
        for req in rev[key]:
            bad = [s for s in req["sources"] if not _user_source(bundle, s)]
            if not req["sources"] or bad:
                out.append(_f(4, "NOT_USER_SOURCED", f"{req['id']}의 출처가 사용자 원문·결정이 아니다",
                              text=req["text"], sources=req["sources"]))
            good = [source_ref(s) for s in req["sources"] if _user_source(bundle, s)]
            cited.update(good)
            text = without_item_ids(req["text"])
            if good:
                basis = without_item_ids(" ".join(_source_text(bundle, s) for s in good))
                new = {n for n, _ in numbers_with_units(text)} - {n for n, _ in numbers_with_units(basis)}
                if new:
                    out.append(_f(8, "NEW_NUMBER", f"{req['id']}에 출처 문장에 없는 수치가 있다", text=req["text"],
                                  numbers=sorted(new)))
            if len(set(good)) == 1 and good[0].startswith("draft:"):
                flags = [f for f in semantic_flags(without_item_ids(_source_text(bundle, good[0])), text)
                         if f in ("NUMBER_CHANGED", "UNIT_CHANGED", "NEGATION_DROPPED", "CONDITION_DROPPED")]
                if flags:
                    out.append(_f(2, "QUALIFIER_LOST", f"{req['id']}가 출처 문장의 표현을 잃었다", text=req["text"],
                                  source=good[0], flags=flags))
    return out, cited


def server_findings(rev, bundle, items, relations, verdicts, pool):
    """Deterministic checks on one handoff revision. Each finding names the validator item it informs."""
    out = []
    for key in LIST_FIELDS:
        ids = [x["id"] for x in rev[key]]
        if len(set(ids)) != len(ids) or not all(ids):
            out.append(_f(9, "DUPLICATE_ID", f"{key}의 id가 비었거나 겹친다", ids=ids))
    task_ids = {t["id"] for t in rev["tasks"]}
    referenced = set()  # review item ids the handoff deals with
    for key, field in (("open_questions", "finding_ids"), ("proposals", "finding_ids"), ("changes", "finding_ids"),
                       ("resolved_conflicts", "finding_ids"), ("unverified", "item_ids")):
        for x in rev[key]:
            referenced.update(x[field])
    unknown_items = sorted(referenced - set(items))
    if items and unknown_items:  # a merged baseline handoff has no item list to check against
        out.append(_f(7, "UNKNOWN_ITEM_ID", "존재하지 않는 검토 항목을 가리킨다", ids=unknown_items))

    found, cited = requirement_findings(rev, bundle)
    out += found
    for c in rev["done_criteria"] + rev["resolved_conflicts"]:
        cited.update(source_ref(s) for s in c["sources"] if _user_source(bundle, s))
    # 1: every user requirement and every draft line must land somewhere
    for rid in bundle.registry.ids("requirement"):
        if rid not in cited:
            out.append(_f(1, "REQUIREMENT_NOT_CARRIED", f"사용자 요구 {rid}가 인계본에 연결되지 않았다",
                          text=bundle.registry.get(rid)["text"]))
    for rid in bundle.registry.ids("decision"):
        if rid not in cited:
            out.append(_f(1, "DECISION_NOT_CARRIED", f"사용자 결정 {rid}가 확정 요구·제약·완료 조건에 연결되지 않았다",
                          text=bundle.registry.get(rid)["text"]))
    befores = [ch["before"] for ch in rev["changes"]]
    for seg in bundle.draft.segments:
        if seg.ref in cited or HEADING.match(seg.text):
            continue
        if any(b.strip() and contains(b, seg.text) for b in befores):
            continue
        out.append(_f(1, "DRAFT_LINE_NOT_CARRIED", f"초안 {seg.ref}가 인계본 어디에도 연결되지 않았다", text=seg.text))
    # 2: what a change removed
    for ch in rev["changes"]:
        if ch["before"].strip() and not contains(ch["before"], bundle.draft_text):
            out.append(_f(2, "BEFORE_NOT_IN_DRAFT", f"{ch['id']}의 변경 전 문구가 초안에 없다", text=ch["before"]))
        flags = semantic_flags(ch["before"], ch["after"])
        if flags:
            out.append(_f(2, "CHANGE_DROPS_QUALIFIER", f"{ch['id']}가 변경 전 문구의 표현을 뺐다(의도인지 확인)",
                          before=ch["before"], after=ch["after"], flags=flags))
    # 3: evidence the handoff cites must exist; a resolved conflict needs evidence or a user source
    for key in ("changes", "resolved_conflicts"):
        for x in rev[key]:
            missing = [e for e in x["evidence_ids"] if e not in pool.items]
            if missing:
                out.append(_f(3, "UNKNOWN_EVIDENCE", f"{x['id']}가 없는 근거를 가리킨다", ids=missing))
    for rc in rev["resolved_conflicts"]:
        if not rc["evidence_ids"] and not any(_user_source(bundle, s) for s in rc["sources"]):
            out.append(_f(3, "RESOLVED_WITHOUT_EVIDENCE", f"{rc['id']}는 근거나 사용자 결정 없이 충돌을 해소했다",
                          text=rc["resolution"]))
    # 5: open questions
    findings_needing_user = [i for i, it in items.items() if it["kind"] == "finding" and it["needs_user_decision"]]
    for q in rev["open_questions"]:
        out.extend(_decision_conflicts(rev, q, bundle))
        if len(q["options"]) < 2 or not all(o["impact"].strip() for o in q["options"]):
            out.append(_f(5, "OPTIONS_INCOMPLETE", f"{q['id']}의 선택지가 둘 미만이거나 영향이 비었다", text=q["question"]))
        if not q["blocked_tasks"] or any(t not in task_ids for t in q["blocked_tasks"]):
            out.append(_f(5, "BLOCKED_TASKS_INVALID", f"{q['id']}가 영향받는 작업을 가리키지 않는다",
                          blocked=q["blocked_tasks"]))
    covered_by_decision = {i for key in ("open_questions", "resolved_conflicts") for x in rev[key]
                           for i in x["finding_ids"]}
    for iid in findings_needing_user:
        if iid not in covered_by_decision:
            out.append(_f(5, "DECISION_NOT_ASKED", f"사용자 결정이 필요한 지적 {iid}가 미결 질문이나 해소 기록에 없다",
                          text=items[iid]["issue"]))
    # 6 and 9: tasks and their completion criteria
    criteria_for = {t: [] for t in task_ids}
    for c in rev["done_criteria"]:
        unsupported = _criterion_policy(c, bundle)
        if unsupported:
            out.append(_f(4, "UNSOURCED_CRITERION", f"{c['id']}에 사용자 근거가 없는 합격 조건이 있다",
                          text=c["expected"], conditions=unsupported))
        bad = [t for t in c["task_ids"] if t not in task_ids]
        if bad or not c["task_ids"]:
            out.append(_f(6, "CRITERION_TASK_INVALID", f"{c['id']}가 없는 작업을 가리킨다", tasks=c["task_ids"]))
        if not c["procedure"].strip() or not c["expected"].strip():
            out.append(_f(6, "CRITERION_NOT_TESTABLE", f"{c['id']}에 시험 절차나 기대 결과가 없다"))
        for t in c["task_ids"]:
            criteria_for.setdefault(t, []).append(c["id"])
    for t in rev["tasks"]:
        if not criteria_for.get(t["id"]):
            out.append(_f(6, "TASK_WITHOUT_CRITERION", f"작업 {t['id']}에 완료 조건이 없다", text=t["title"]))
        if not t["inputs"] or not (t["outputs"] or t["deliverables"]):
            out.append(_f(9, "TASK_IO_MISSING", f"작업 {t['id']}의 입력 또는 출력·산출물이 비었다", text=t["title"]))
        bad = [d for d in t["depends_on"] if d not in task_ids]
        if bad:
            out.append(_f(9, "UNKNOWN_DEPENDENCY", f"작업 {t['id']}의 선행 작업이 없다", ids=bad))
    # 7: what verification left open, disputes, and important findings must stay visible
    disclosed = unverified_performance(rev)
    for iid, item in items.items():
        if item.get("claim_type") == "RECOMMENDATION" or verdicts.get(iid, {}).get("verdict") == "CONTRADICTED":
            continue
        text = item.get("claim_text") or item.get("issue") or item.get("interpretation", "")
        for gap in sorted(performance_gaps(text)):
            if not disclosed[gap]:
                label = "피크 응답" if gap == "peak" else "지속 성능"
                out.append(_f(7, "PERFORMANCE_GAP_MISSING", f"{iid}의 {label} 측정 한계가 미확인 사항에 없다",
                              text=text, gap=gap))
    unverified_ids = {iid for row in rev["unverified"] for iid in row["item_ids"] if row["text"].strip()}
    for iid, v in verdicts.items():
        visible = unverified_ids if v["verdict"] in ("PARTIAL", "INSUFFICIENT") else referenced
        if v["verdict"] != "SUPPORTED" and items[iid].get("importance") == "high" and iid not in visible:
            out.append(_f(7, "UNVERIFIED_HIDDEN", f"{iid}의 판정은 {v['verdict']}인데 인계본이 다루지 않는다",
                          text=items[iid].get("claim_text") or items[iid].get("interpretation", "")))
    for rel in relations:
        if rel["relation"] in ("CONTRADICT", "DIFFERENT_PREMISE"):
            members = rel["a_ids"] + rel["b_ids"]
            if not set(members) & referenced:
                out.append(_f(7, "DISPUTE_HIDDEN", f"{rel['relation']} 관계({', '.join(members)})를 인계본이 다루지 않는다",
                              note=rel.get("note", "")))
    for iid, it in items.items():
        if it["kind"] == "finding" and it["importance"] == "high" and iid not in referenced:
            out.append(_f(7, "FINDING_NOT_ADDRESSED", f"중요 지적 {iid}를 인계본이 다루지 않는다", text=it["issue"]))
    # 10: internal vocabulary in the body
    hits = sorted({m.group(0) for m in META.finditer(model_text(rev))})
    if hits:
        out.append(_f(10, "INTERNAL_TERMS", "인계본 본문에 내부 표현이 있다", terms=hits))
    return out


# Rendering --------------------------------------------------------------------------------------

def _src(sources):
    if not sources:
        return ""
    names = []
    for s in sources:
        names.append(f"초안 {s.split(':', 1)[1]}" if s.startswith("draft:") else s)
    return f" _(출처: {', '.join(names)})_"


def render_handoff(rev, meta):
    """The development prompt itself. meta: title, revision, sha256, status_line."""
    crit_by_task, q_by_task = {}, {}
    for c in rev["done_criteria"]:
        for t in c["task_ids"]:
            crit_by_task.setdefault(t, []).append(c)
    for q in rev["open_questions"]:
        for t in q["blocked_tasks"]:
            q_by_task.setdefault(t, []).append(q["id"])
    L = [f"# 개발 인계본 — {meta['title']}", "",
         f"> 인계본 r{meta['revision']} · 내용 해시 `{meta['sha256'][:16]}` · {meta['status_line']}",
         "> 확정 요구사항은 사용자의 원문이나 사용자 결정에서만 왔다. 미결 질문·미확인 사항·에이전트 제안은 확정 사항이 아니다.",
         "", "## 목표", "", rev["goal"], "", "## 범위", ""]
    L += [f"- 포함: {x}" for x in rev["scope_in"]] + [f"- 제외: {x}" for x in rev["scope_out"]]
    L += ["", "## 확정 요구사항", ""]
    L += [f"- **{r['id']}** {r['text']}{_src(r['sources'])}" for r in rev["confirmed_requirements"]] or ["- (없음)"]
    L += ["", "## 제약", ""]
    L += [f"- **{r['id']}** {r['text']}{_src(r['sources'])}" for r in rev["constraints"]] or ["- (없음)"]
    L += ["", "## 작업과 완료 조건", ""]
    for t in rev["tasks"]:
        L += [f"### {t['id']}. {t['title']}", "",
              f"- 입력: {'; '.join(t['inputs']) or '(없음)'}",
              f"- 출력: {'; '.join(t['outputs']) or '(없음)'}",
              f"- 제출할 산출물: {'; '.join(t['deliverables']) or '(없음)'}"]
        if t["depends_on"]:
            L.append(f"- 선행 작업: {', '.join(t['depends_on'])}")
        if q_by_task.get(t["id"]):
            L.append(f"- 결정 대기: {', '.join(q_by_task[t['id']])}의 답이 나올 때까지 이 작업의 해당 부분은 보류한다")
        for c in crit_by_task.get(t["id"], []):
            L += [f"- 완료 조건 {c['id']}", f"  - 시험 절차: {c['procedure']}", f"  - 기대 결과: {c['expected']}"]
            if c["metric"].strip():
                L.append(f"  - 판정 지표: {c['metric']}")
        L.append("")
    L += ["## 미결 질문 (사용자 결정 필요)", ""]
    if not rev["open_questions"]:
        L += ["- (없음)", ""]
    for q in rev["open_questions"]:
        L += [f"### {q['id']}. {q['question']}", ""]
        L += [f"- 선택지 · {o['choice']} — {o['impact']}" for o in q["options"]]
        L += [f"- 영향받는 작업: {', '.join(q['blocked_tasks']) or '(없음)'} (결정 전까지 보류)", ""]
    L += ["## 미확인 사항", ""]
    L += [f"- **{u['id']}** {u['text']} — {u['reason']}" for u in rev["unverified"]] or ["- (없음)"]
    L += ["", "## 에이전트 제안 (확정 아님)", ""]
    L += [f"- **{p['id']}** {p['text']}" for p in rev["proposals"]] or ["- (없음)"]
    return "\n".join(L) + "\n"


def _evidence_line(pool, eid):
    e = pool.items.get(eid)
    if e is None:
        return f"{eid} (없음)"
    if e["kind"] == "DETERMINISTIC_COMPUTATION":
        return f"{eid} 계산 `{e['expr']}` = {e['value']} (행 {', '.join(e['rows_used'][:8])})"
    if e["kind"] == "EXTERNAL_SOURCE":
        return f"{eid} 외부 출처 {e['url']} — \"{e['excerpt'][:120]}\""
    label = "사용자 제공" if e["kind"] == "USER_PROVIDED" else "파일에서 읽음"
    return f"{eid} {label} [{e['ref']}] {e['text'][:160]}"


def render_record(rec, rev, pool, meta):
    """The upper-session record: what was handed off, what changed and why, on which evidence."""
    m = rec["manifest"]
    L = [f"# 검토 기록 — {meta['title']}", "",
         f"- 인계한 버전: r{meta['revision']} · 내용 해시 `{meta['sha256']}` · {meta['status_line']}",
         f"- 기획 원문: `{m['draft']['sha256'][:16]}` ({m['draft']['segments']}행) · 사용자 요구·결정 등록부 "
         f"`{m['registry_sha256'][:16]}`",
         f"- 전략: 요청 {rec['plan']['strategy']} → 실제 {rec['effective_strategy']} · 응답한 모델: "
         f"{', '.join(rec['responded']) or '(없음)'} · 호출 {rec['calls']}회"]
    if rec["degradations"]:
        L.append(f"- 범위 축소: {'; '.join(rec['degradations'])}")
    L += ["", "## 입력 범위", ""]
    for s in [m["draft"], *m["attachments"]]:
        extra = f" · 생략 {', '.join(o['range'] + ' ' + o['reason'] for o in s['omitted'])}" if s["omitted"] else ""
        L.append(f"- {s['name']} ({s['kind']}, {s['status']}, `{s['sha256'][:12]}`){extra}")
    for side, info in rec.get("review_parts", {}).items():
        if info["count"] > 1:
            L.append(f"- 검토 {side}: 입력을 {info['count']}부분으로 나눠 보냈다. 부분 사이의 관계는 한 번에 보지 못했다.")
    L += ["", "## 변경 전후", ""]
    for ch in rev["changes"]:
        L += [f"### {ch['id']}", "", f"- 변경 전: {ch['before'] or '(새로 추가)'}", f"- 변경 후: {ch['after']}",
              f"- 이유: {ch['reason']}", f"- 관련 검토 항목: {', '.join(ch['finding_ids']) or '(없음)'}"]
        L += [f"- 근거 {_evidence_line(pool, e)}" for e in ch["evidence_ids"]]
        L.append("")
    if not rev["changes"]:
        L += ["- (없음)", ""]
    L += ["## 충돌 해소", ""]
    for rc in rev["resolved_conflicts"]:
        L += [f"- **{rc['id']}** {rc['resolution']} (검토 항목 {', '.join(rc['finding_ids'])}"
              f"{'; 사용자 근거 ' + ', '.join(rc['sources']) if rc['sources'] else ''})"]
        L += [f"  - 근거 {_evidence_line(pool, e)}" for e in rc["evidence_ids"]]
    if not rev["resolved_conflicts"]:
        L.append("- (없음)")
    L += ["", "## 검증 판정", "", "| 검토 항목 | 판정 | 모델 판정 | 근거 | 검증자 | 표시 |", "|---|---|---|---|---|---|"]
    for iid, v in rec["verdicts"].items():
        L.append(f"| {iid} | {v['verdict']} | {v['model_verdict']} | {', '.join(v['evidence_ids']) or '-'} | "
                 f"{v['verifier']} | {', '.join(v['flags']) or '-'} |")
    L += ["", "## 관계", ""]
    counts = {}
    for rel in rec["relations"]:
        counts[rel["relation"]] = counts.get(rel["relation"], 0) + 1
    L.append("- " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if counts else "- (없음)")
    for rel in rec["relations"]:
        if rel["relation"] in ("CONTRADICT", "DIFFERENT_PREMISE", "NOT_COMPARABLE"):
            L.append(f"- {rel['relation']}: {', '.join(rel['a_ids'] + rel['b_ids'])} — {rel.get('note', '')}")
    L += ["", "## 검토 항목", ""]
    for iid, it in rec["items"].items():
        if it["kind"] == "finding":
            text = f"[{it['category']}] {it['issue']} → {it['proposal']}"
        elif it["kind"] == "interpretation":
            text = f"'{it['term']}' = {it['interpretation']}"
        else:
            text = f"({it['claim_type']}) {it['claim_text']}"
        L.append(f"- {iid} ({it['importance']}, 인용 문제 {it['citation_problems']}) {text}")
    L += ["", "## 인계본 점검", ""]
    for n, (found, val) in enumerate(zip(rec["server_findings"], rec["validations"]), 1):
        L.append(f"- r{n}: 서버 점검 {len(found)}건, 모델 검증 "
                 f"{val.get('overall', val.get('error', '-')) if isinstance(val, dict) else '-'}")
        for issue in found:
            if issue["code"] in REQUIRED_FIXES:
                L.append(f"  - 수정 필요 · {issue['finding']}")
    return "\n".join(L) + "\n"
