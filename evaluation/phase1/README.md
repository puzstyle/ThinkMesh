# Phase 1 평가 자료

기획 초안 검토와 개발 인계의 평가 자료다. 2026-12-12에 사례 9개와 계획 내용을 확정 해시로 등록했다. 묶음별 실제 호출은 별도 승인을 받는다. [실행·채점 도구](../../tools/phase1/) · [등록 검증 기록](../../docs/poc/phase-1.md#registration)

## 폴더

| 경로 | 내용 |
| --- | --- |
| `plan.json` | 사례 목록, 연구 묶음(이관 확인·시범·행렬·인계 확인), 사례별 주관(`matrix.leads`), 지표, 품질 비교(`comparisons`), 합격선(`pass_line`) |
| `cases/<id>/` | 대표 사례 3개: `load-100`(동시 사용자 100명), `upload-retry`(업로드 재시도), `upload-retry-decided`(같은 초안에 중복 보관 결정 `UD1`을 더한 짝 사례) |
| `defects/<id>/` | 결함을 심은 초안 6개(D01~D06) |
| `REVIEW.md` | 사용자가 읽는 검토본. `run.py review`가 만든다. 직접 고치지 않는다 |
| `review-notes.md` | 등록 전 검토 의견과 처리 결과. 검토본에 그대로 들어간다 |

## 사례 폴더

`case.json`은 엔진이 읽는 입력이다. `draft`는 기획 초안 파일이고 `files`는 첨부 목록이다. `requirements`와 `decisions`는 사용자가 이미 정한 요구(`R1`)와 결정(`UD1`)이다. `options.web_search`는 증거 단계의 웹 검색을 켠다. 모델은 초안과 첨부만 받는다. 초안 행은 `draft:L3`, 첨부 행은 `design.md:L8`, 표의 데이터 행은 `load.csv:R3`으로 가리킨다. 머리글은 행 번호에 넣지 않는다.

`gold.json`은 정답이다. 모델에게 보내지 않으며, 실행 중에는 샌드박스에서 이 폴더가 보이지 않는지 감시한다.

- 결함 초안: `defects[]`에는 심은 결함을 적는다. 결함마다 위치(`anchors`), 유형(`category`), 핵심어(`words_any`), 사용자 결정 필요 여부(`needs_user_decision`)가 있다. `normal[]`에는 보존해야 할 정상 요구의 행과 핵심 토큰(`tokens_all`)을 적는다.
- 대표 사례: `checks`에는 점검 항목별 설명(`what`)과 자동 판정에 쓰는 위치·핵심어 묶음을 적는다. 핵심어 묶음은 `[["a", "b"], ["c"]]` 형식이다. 바깥 목록의 묶음은 모두 만족해야 하고, 각 묶음 안에서는 하나만 있으면 된다. `required_refs_any`는 유효하게 인용해야 하는 위치, `source`는 확정 요구가 출처로 넣어야 하는 사용자 결정 ID다. `target_any`는 점검이 다루는 대상(예: 100명 부하 시험)을 가리키는 표현, `contradicts_any`는 사용자 결정에 반하는 표현이다. `examples`의 `pass`·`fail` 목록은 반드시 그 판정을 받아야 하는 예이며, `run.py check`가 실제 채점 규칙으로 돌려 보고 어긋나면 거부한다.
- 모든 사례: `handoff_gold`는 인계 확인의 정답이다. 원래 요청과 사용자 결정에서 나오는 작업(`tasks[].all`), 시험의 절차와 기대 결과(`tests[].procedure_all`, `expected_all`), 남은 사용자 결정과 영향(`decisions[].question_all`, `impact_all`)을 적는다. 이미 정한 결정을 다시 묻는지는 `settled[].question_all`로 본다. 항목의 `not_any`에 든 표현(결정에 반하는 말)이 있는 답은 맞은 것으로 치지 않는다. 새 에이전트의 답은 인계본 재현과 이 정답 대조를 모두 통과해야 한다.

합격선은 계획의 사례가 조건마다 한 번씩 모두 채점됐을 때만 판정한다. 일부 묶음만 채점한 결과는 중간 결과로 표시하고 판정을 보류한다. 자동 판정은 핵심어와 위치로 내는 첫 판정이다. 최종 판정은 기록(`record.md`, `handoff.md`)을 읽고 확정한다. 규칙은 [scoring.py](../../tools/phase1/scoring.py) 첫머리에 있다.

## 확인과 등록

```text
python3 tools/phase1/run.py check     # 형식·위치·토큰 점검, 해시 (호출 없음)
python3 tools/phase1/run.py review    # REVIEW.md 생성 (호출 없음)
python3 tools/phase1/run.py calls     # 묶음별 최대 호출 수 (호출 없음)
```

사용자가 확정하면 `plan.json`에서 세 곳을 바꾼다. `status`는 `registered`로 바꾸고, `registered_cases_sha256`에는 `check`가 보여 주는 `cases_sha256`을, `registered_plan_sha256`에는 `plan_sha256`을 넣는다. `plan_sha256`은 등록 칸 세 개를 뺀 `plan.json` 내용의 해시라서 조건·비교·합격선·호출 상한·메모가 바뀌면 달라진다. 이후 사례 파일이나 계획 내용이 하나라도 바뀌면 실제 호출을 다시 거부한다. 각 묶음의 요약에는 실행 당시 두 해시가 남고, 채점은 이를 지금 값과 대조해 다르면 모든 판정을 보류한다.
