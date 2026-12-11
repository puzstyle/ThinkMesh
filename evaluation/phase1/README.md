# Phase 1 평가 자료

기획 초안 검토와 개발 인계의 평가 자료다. 실행·채점 도구는 [tools/phase1/](../../tools/phase1/)에 있다. 사용자가 확정하기 전에는 `plan.json`의 `status`가 `draft`이다. 이 상태에서는 실제 호출 명령이 실행을 거부한다.

## 폴더

| 경로 | 내용 |
| --- | --- |
| `plan.json` | 사례 목록, 연구 묶음(이관 확인·시범·행렬·인계 확인), 지표, 통과선 |
| `cases/<id>/` | 대표 사례 2개: `load-100`(동시 사용자 100명), `upload-retry`(업로드 재시도) |
| `defects/<id>/` | 결함을 심은 초안 6개(D01~D06) |
| `REVIEW.md` | 사용자가 읽는 검토본. `run.py review`가 만든다. 직접 고치지 않는다 |

## 사례 폴더

`case.json`은 엔진이 읽는 입력이다. `draft`는 기획 초안 파일이고 `files`는 첨부 목록이다. `requirements`와 `decisions`는 사용자가 이미 정한 요구(`R1`)와 결정(`UD1`)이다. `options.web_search`는 증거 단계의 웹 검색을 켠다. 모델은 초안과 첨부만 받는다. 초안 행은 `draft:L3`, 첨부 행은 `design.md:L8`, 표의 데이터 행은 `load.csv:R3`으로 가리킨다. 머리글은 행 번호에 넣지 않는다.

`gold.json`은 정답이다. 모델에게 보내지 않으며, 실행 중에는 샌드박스에서 이 폴더가 보이지 않는지 감시한다.

- 결함 초안: `defects[]`에는 심은 결함을 적는다. 결함마다 위치(`anchors`), 유형(`category`), 핵심어(`words_any`), 사용자 결정 필요 여부(`needs_user_decision`)가 있다. `normal[]`에는 보존해야 할 정상 요구의 행과 핵심 토큰(`tokens_all`)을 적는다.
- 대표 사례: `checks`에는 점검 항목별 설명(`what`)과 자동 판정에 쓰는 위치·핵심어 묶음을 적는다. 핵심어 묶음은 `[["a", "b"], ["c"]]` 형식이다. 바깥 목록의 묶음은 모두 만족해야 하고, 각 묶음 안에서는 하나만 있으면 된다.

자동 판정은 핵심어와 위치로 내는 첫 판정이다. 최종 판정은 기록(`record.md`, `handoff.md`)을 읽고 확정한다. 규칙은 [scoring.py](../../tools/phase1/scoring.py) 첫머리에 있다.

## 확인과 등록

```text
python3 tools/phase1/run.py check     # 형식·위치·토큰 점검, 해시 (호출 없음)
python3 tools/phase1/run.py review    # REVIEW.md 생성 (호출 없음)
python3 tools/phase1/run.py calls     # 묶음별 최대 호출 수 (호출 없음)
```

사용자가 확정하면 `plan.json`에서 두 곳을 바꾼다. `status`는 `registered`로 바꾸고, `registered_cases_sha256`에는 `check`가 보여 주는 `cases_sha256`을 넣는다. 이후 사례 파일이 하나라도 바뀌면 실제 호출을 다시 거부한다. 실행 기록에는 사례 해시와 `plan.json` 해시가 함께 남는다.
