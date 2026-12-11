# Phase 1 이어서 진행하기 · 평가 자료 등록과 실제 호출

다른 세션이 Phase 1을 이어받을 때 이 프롬프트로 시작한다. 2026-12-12에 작성했다. 이 파일을 담은 커밋이 출발점이다.

## 지금까지

- Phase 1의 1~3단계(착수 점검, 평가 자료 초안, 엔진과 Mock 회귀)는 끝났다. 모델 호출은 아직 0회다.
- 사용자가 평가 자료를 네 차례 검토했고, 지적 12개(5·4·2·1)를 모두 반영했다. 검토 의견과 처리 결과는 [검토 메모](../../evaluation/phase1/review-notes.md)에 있다.
- 마지막 '최종 검토 의견'은 사전 등록을 권고했다. 사용자는 2026-12-12에 "확정했어"라고 답했다. 사용자가 확정한 값은 다음 두 해시다.
  - 사례 파일 해시 `b374d25c47def154e31319249b4ac2fcebb0d61579cc58859e8582215520ae62`
  - 계획 내용 해시 `97f070b75449baf3d85a8c815209637a6fe7996ac79ce4f9a343d65b2caad0db`
- 아직 하지 않은 일: `plan.json`은 `draft` 그대로다. 등록 칸은 이번 세션에서 채운다. 사용자 지시는 "다른 세션에서 이어서 진행"이었다.
- 대상 서버에서 마지막으로 통과한 회귀: Phase 1 49/49(엔진 19, 도구 25, 실제 bubblewrap 리허설 5), Runner 19/19, 0A 12/12, 0C 34/34.

## 시작 전에 읽을 것

1. [공통 규칙](../../AGENTS.md)의 세션 시작 절차와 [CLAUDE.md](../../CLAUDE.md)
2. [단계 진행표](../phase-status.md)의 Phase 1 부분과 최근 기록
3. [결정 로그](../decisions.md)의 2026-12-12 항목
4. [Phase 1 기록](../poc/phase-1.md), [평가 자료 설명](../../evaluation/phase1/README.md), [검토 메모](../../evaluation/phase1/review-notes.md), [검토본](../../evaluation/phase1/REVIEW.md)

실행·검증은 대상 서버 `puzzle@192.168.12.182:/home/puzzle/work/repo/ThinkMesh`에서 한다. 리허설에는 bubblewrap이 필요하다. Windows 개발 PC에도 같은 저장소가 있고, 프로젝트 가상환경 `.venv`로 리허설을 뺀 시험을 돌릴 수 있다. 두 곳의 작업 트리가 같은지 확인하고 시작한다. 다른 세션이 같은 서버에서 작업 중일 수 있으니, 서버 파일을 쓰기 전에 `git status`와 해시를 확인한다.

## 할 일

### 1. 등록 전에 시험 하나를 고친다

`tests/phase1/test_tools.py`의 `test_refusals_before_any_call`은 아래 줄로 실제 실행 문맥의 묶음이 거부되는지 본다.

```python
self.assertIn("draft", go(run.run_batch(ctx, "matrix", "x", ["D01"], 27))["refused"])
```

이 줄은 `plan.json`이 `draft`라서 거부된다는 데 기대고 있다. 등록하면 이 거부가 사라져 실행이 Provider 열기(실제 네트워크 사전 점검)와 `~/phase1-private/matrix/x` 예약까지 갈 수 있다. 그래서 등록보다 먼저 고친다.

- 디스크의 계획 상태에 기대지 않게 한다. `unittest.mock.patch.object(evalset, "registration_problem", return_value=사유)`로 '초안' 사유와 '등록 뒤 계획 변경' 사유를 각각 주고, 거부 사유가 그대로 돌아오는지 본다.
- 그 뒤 `~/phase1-private/matrix/x`가 생기지 않았는지 확인한다.
- 지킴 시험을 하나 더한다. `plan.json`이 `registered`이면 `evalset.registration_problem()`이 `None`이어야 한다. 등록 뒤 사례나 계획이 바뀌면 이 시험이 실패해 새 등록 결정이 필요함을 알린다.
- 대상 서버에서 Phase 1 전체를 돌려 통과를 확인한다.

### 2. 평가 자료를 등록한다

1. `python3 tools/phase1/run.py check`의 `cases_sha256`과 `plan_sha256`이 위 두 해시와 같은지 확인한다. 다르면 등록하지 말고 사용자에게 무엇이 바뀌었는지 보고한다.
2. `evaluation/phase1/plan.json`에서 세 칸만 바꾼다.
   - `status`: `"registered"`
   - `registered_cases_sha256`: 사례 파일 해시
   - `registered_plan_sha256`: 계획 내용 해시
3. `note`를 포함해 다른 칸은 건드리지 않는다. 계획 내용 해시는 등록 칸 세 개를 뺀 전체 내용으로 계산하므로, 다른 칸을 바꾸면 사용자가 확정한 내용과 달라진다.
4. 다시 `run.py check`로 상태가 `registered`인지 본다. `evalset.registration_problem()`이 `None`인지도 확인한다.
5. 대상 서버에서 회귀를 모두 돌린다.
   - `tests/phase1`, `tests/phase0a`, `tests/phase0c`: 저장소 루트에서 `python3 -m unittest discover -s tests/<묶음> -t tests/<묶음>`
   - Runner: `server/`에서 `python3 -m unittest discover -s tests -t .`
6. `run.py review`로 검토본을 다시 만든다.
7. 결정 로그, 진행표, Phase 1 기록, README에 등록 사실과 시험 결과를 적는다.

### 3. 실제 호출은 묶음마다 승인을 받는다

등록만으로 실제 호출이 승인된 것은 아니다. 묶음마다 무엇을 확인하는지와 호출 수를 쉬운 말로 설명하고, 사용자가 그 묶음을 명시적으로 승인한 뒤에만 실행한다. `--approved`는 그 묶음의 정확한 호출 수여야 하며, 다르면 도구가 거부한다.

| 순서 | 묶음 | 명령 | 최대 호출 (Claude/Codex) |
| --- | --- | --- | --- |
| 1 | 이관 확인: Codex 분할 전달 | `run.py carryover codex-split --approved 2` | 2 (0/2) |
| 1 | 이관 확인: Claude 쓰기·삭제 재확인 | `run.py carryover claude-write-delete --approved 1` | 1 (1/0) |
| 2 | 시범: load-100 Dual | `run.py pilot --approved 9` | 9 (5/4) |
| 3 | 행렬 1: load-100, upload-retry | `run.py matrix --label b1 --cases load-100,upload-retry --approved 54` | 54 (27/27) |
| 4 | 행렬 2: upload-retry-decided, D01 | `run.py matrix --label b2 --cases upload-retry-decided,D01 --approved 54` | 54 (27/27) |
| 5 | 행렬 3: D02, D03 | `run.py matrix --label b3 --cases D02,D03 --approved 54` | 54 (27/27) |
| 6 | 행렬 4: D04, D05 | `run.py matrix --label b4 --cases D04,D05 --approved 54` | 54 (27/27) |
| 7 | 행렬 5: D06 | `run.py matrix --label b5 --cases D06 --approved 27` | 27 (5/22) |
| 8 | 인계 확인 | `run.py handoff-check --labels b1,b2,b3,b4,b5 --approved 9` | 9 (사례별 주관의 반대편) |

명령은 모두 `python3 tools/phase1/`로 시작한다. 호출 수는 `run.py calls`로 다시 확인한다. 시범이 끝나면 `run.py score pilot`, 행렬이 끝날 때마다 `run.py score matrix --labels b1,...`로 첫 판정을 본다. 이 판정은 모델을 호출하지 않는다. 판정지는 `sessions/phase1-sheets/`에 생기고, 기록은 `~/phase1-private/`(Git 밖)에 남는다. 일부 묶음만 채점하면 중간 결과로 표시되고 판정은 보류된다.

## 지킬 것

- 호출 한도는 비용이 아니라 구독의 5시간·주간 사용 한도로 설명한다. 유료 추가 사용, 크레딧, API 키는 쓰지 않는다.
- 한도·인증 오류, 시간 초과, 도구 사용, 격리 실패가 나오면 묶음은 그 자리에서 멈춘다. 재시도하지 않고 사용자에게 보고한다. 한 번 쓴 기록 폴더(라벨)는 다시 쓰지 않는다. 다시 하려면 새 라벨과 사용자 결정이 필요하다.
- 등록 뒤에는 사례 파일과 `plan.json` 내용을 바꾸지 않는다. 바꿔야 하면 실제 호출을 멈추고 새 등록을 사용자에게 받는다.
- 토큰과 인증 파일은 열거나 복사하지 않는다. 원본 출력, 기록, DB, 첨부는 Git에 넣지 않는다.
- CLI 버전은 고정하지 않고 기록만 한다.
- 커밋과 push는 사용자가 요청할 때만 한다. 이전 커밋처럼 서버 저장소에서 커밋하고 push한 뒤, Windows 저장소를 같은 커밋으로 맞춘다.
- 사용자에게는 쉬운 한국어로, 시험의 목적과 결과를 중심으로 설명한다. 내부 약어는 풀어 쓴다.
