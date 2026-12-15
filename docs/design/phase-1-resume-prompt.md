# ThinkMesh Phase 1 재개 프롬프트 · 비교 평가 b4

> ThinkMesh Phase 1을 이어서 진행해. 먼저 Windows와 Ubuntu의 작업 상태, 등록 해시, 기존 실행 기록을 확인해. b1~b3은 끝났고, 다음 작업은 `D04`와 `D05`의 다섯 조건을 비교하는 `b4`야. b3에서 D03 Dual이 Claude 5시간 한도로 중단돼 그 칸만 `b3r`로 다시 실행했고, 사용자 결정으로 Provider 한도·인증 오류로 중단된 기록은 뒤 묶음의 재실행본으로 대체해 채점해. 실제 호출을 승인받기 전에는 오프라인 점검까지만 진행해. 승인받으면 해당 묶음만 실행하고 채점과 기록 대조, 문서 갱신까지 마쳐 줘.

## 인계 시점 · 2026-12-15 KST

**Phase 1 진행 중.** 기획 초안을 교차검토해 개발 에이전트에 넘길 프롬프트를 만드는 단계다. 9개 사례와 평가 계획 등록, 이관 시험, 시범 두 차례, 오프라인 보강, 기록 이전, 비교 `b1`·`b2`·`b3`(+`b3r`), 출처 표기 판정 수정 두 차례, Provider 중단 기록 대체 규칙은 끝났다. `b4`는 아직 실행하지 않았고 승인도 받지 않았다. 다음 세션에서 새로 확인한 기록과 사용자 결정을 우선한다.

- [등록](../poc/phase-1.md#registration) 후 [Codex 분할 전달](../poc/phase-1.md#codex-split) 2/2와 [Claude 쓰기·삭제 제한](../poc/phase-1.md#claude-write-delete) 1/1을 통과했다. 재등록이나 시범 재실행은 필요 없다.
- [첫 시범](../poc/phase-1.md#pilot)과 [재시범](../poc/phase-1.md#pilot-v2)은 각각 실제 9회 실행했다. 보강한 코드로 다시 채점한 결과는 각각 5/6 FAIL, 6/6 PASS로 수동 검토와 일치한다.
- [b1](../poc/phase-1.md#b1)과 [b2](../poc/phase-1.md#b2)는 각각 실제 54회를 모두 썼다(응답 OK·격리 PASS 54/54, 재시도 0). Dual 대표 점검의 자동 FAIL은 모두 재시도 횟수를 다른 표현으로 남긴 오탐이고, 기록 대조로는 대표 사례 셋 모두 통과다. 서버 점검의 출처 표기 오탐은 [첫 수정](../poc/phase-1.md#source-fix)과 [줄표·항목 번호 수정](../poc/phase-1.md#dash-id-fix)으로 정리했다.
- [b3](../poc/phase-1.md#b3)(D02·D03)는 2026-12-15 09:30~10:52에 53회를 썼다. 53번째 호출(D03 Dual 수정 단계)이 Claude 5시간 한도(`QUOTA_EXCEEDED`)로 끝나 묶음이 멈췄다. 재시도는 0회다. 사용자 승인으로 D03 Dual만 새 라벨 `b3r`로 다시 실행해(13:58~14:12) 9/9 OK였다. 격리는 62/62 PASS다.
  - 기록 대조: 다섯 조건 모두 결함 6/6을 인계본에 넣었고, D02 이메일 충돌도 모두 사용자에게 물었다. 반복 조건의 자동 '질문 없음'은 합치기 단계가 없는 검토 항목 ID(`A-F1`)를 근거로 적어 생긴 오탐이다.
  - 새 출처 형식과 질문 번호 숫자 오탐은 나오지 않았다.
  - D03 Dual(b3r)은 재검증 지적 7건(높음 4)으로 `COMPLETED_WITH_ISSUES`다. D02 같은 모델 교차만 `VALIDATED_AFTER_REVISION`이다.
- [Provider 중단 기록 대체 규칙](../poc/phase-1.md#superseded): 채점 라벨 순서에서 뒤 묶음에 같은 사례·조건 기록이 있으면, `QUOTA_EXCEEDED`·`RATE_LIMITED`·`AUTH_REQUIRED`·`AUTH_EXPIRED`로 ABORTED된 앞 기록은 채점과 인계 확인 기록 선택에서 뺀다. 그 호출은 격리 판정에 계속 센다. ThinkMesh 쪽 중단과 재실행이 없는 중단은 등록 규칙대로 FAIL이다. 등록 자료와 해시는 그대로다.
- 중간 집계(b1~b3r, 9사례 중 6사례): Dual 6사례 모두 허용 상태, 격리 170/170 PASS. 결함 초안 D01~D03에서 다섯 조건 모두 결함 반영률 1.0, 훼손 0, 근거 없는 확정 0으로 차이가 없다. 판정은 보류다.
- **커밋 상태.** b2 기록, 줄표·항목 번호 수정, 다른 세션의 클라이언트 개발본은 2026-12-15 Windows에서 커밋·push했다(`b270a86`). Ubuntu는 같은 날 09:26에 이 커밋으로 맞췄다. b3·b3r 기록, 대체 규칙(`tools/phase1/scoring.py`·`run.py`, `tests/phase1/test_tools.py`)과 문서 갱신은 같은 날 사용자 요청으로 Ubuntu에서 커밋·push했다. Windows는 `git fetch` 후 `git merge --ff-only origin/main`으로 맞춘다. 이후 커밋·push도 사용자 요청이 있을 때만 한다.
- Ubuntu 최신 회귀는 Phase 1 70/70, 0A 12/12, 0C 34/34, 실행기 19/19 PASS다(2026-12-15 14:55). Phase 2 시험(`tests/phase2`)은 시스템 Python에 FastAPI가 없어 Ubuntu에서 NOT_RUN이다.
- 실제 원본은 `~/tmps/ThinkMesh/`에 있다. 이 폴더는 일괄 삭제하지 않는다.

## 1. 실제 호출 없이 시작하기

1. [AGENTS.md](../../AGENTS.md)와 [CLAUDE.md](../../CLAUDE.md)를 따르고 [진행표](../phase-status.md), [결정 로그](../decisions.md), [위험 목록](../risks.md), [PoC 추적표](../poc/matrix.md)를 읽는다. 판정 기준은 [Phase 1 기록](../poc/phase-1.md), [등록 계획](../../evaluation/phase1/plan.json), [검토본](../../evaluation/phase1/REVIEW.md)에서 확인한다.
2. Windows `C:\Works\flutter-projects\ThinkMesh`와 Ubuntu `puzzle@192.168.12.182:/home/puzzle/work/repo/ThinkMesh`에서 각각 `pwd`, `git rev-parse --show-toplevel`, `git status --short --branch`, `git rev-parse HEAD`를 확인한다. 두 곳의 커밋과 변경분이 다르면 원인을 확인하고 다른 작업을 보존한다. 위 커밋 전 변경이 Ubuntu에 그대로 있는지 확인한다.
3. Ubuntu의 `puzzle` 계정으로 아래 명령을 실행한다. 시험과 임시 파일은 실행별로 저장소의 `sessions/` 아래에 둔다. 이후 명령도 같은 작업 폴더와 변수를 사용한다.

```bash
repo=/home/puzzle/work/repo/ThinkMesh
records="$HOME/tmps/ThinkMesh/phase1-private"
run="$repo/tools/phase1/run.py"
umask 077
mkdir -p "$repo/sessions"
work=$(mktemp -d "$repo/sessions/phase1-b4-XXXXXXXX") || exit 1
cd "$work" || exit 1
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"   # 비대화형 SSH에서 codex를 찾기 위해
export PATH="$HOME/.local/bin:$PATH"
python3 -B "$run" check
python3 -B "$run" calls
```

확인할 값은 다음과 같다.

| 항목 | 기대값 |
| --- | --- |
| 등록 상태 | `registered` |
| `cases_sha256` | `b374d25c47def154e31319249b4ac2fcebb0d61579cc58859e8582215520ae62` |
| `plan_sha256` | `97f070b75449baf3d85a8c815209637a6fe7996ac79ce4f9a343d65b2caad0db` |
| `matrix-4` | `D04`, `D05` · 최대 54회(Claude 27, Codex 27) |

등록 상태나 해시가 다르면 실제 호출을 중지하고 차이를 보고한다. 등록한 사례·정답·계획을 임의로 수정하지 않는다. `$records/matrix/b4`가 있으면 실행을 다시 시작하지 말고 진행 중인 프로세스와 `summary.json`, 기존 채점 결과부터 확인한다.

회귀는 같은 작업 폴더에서 `bash -n "$repo/tools/phase0a/capture-one.sh"`와 네 가지 `python3 -B -m unittest discover`(`tests/phase1`, `tests/phase0a`, `tests/phase0c`, `server/tests` → `-t server`)로 확인한다. 명령은 [등록 기록](../poc/phase-1.md#registration)에 있다.

## 2. b4 승인과 실행

사용자에게 결함을 심은 두 기획 초안(D04 로그인 실패 잠금·주관 Codex·결정 필요 결함 2개, D05 프로필 이미지 업로드·주관 Claude·결정 필요 결함 1개)에서 Claude 단독, Codex 단독, 주관 모델 반복, 같은 모델끼리의 교차검토, 두 모델 간 교차검토를 비교한다고 설명한다. **실제 구독 호출은 최대 54회(Claude 27회, Codex 27회)**이며 5시간·주간 사용 한도에 반영된다. b3에서는 Claude 27번째 호출이 5시간 한도에 걸렸으므로, 사용자가 남은 사용량을 확인하거나 시작 시각을 정하게 한다. 해당 묶음에 대한 명시적 승인이 없으면 여기서 요청한다. 이미 승인받았다면 그 범위 안에서 진행한다.

승인 후 `puzzle` 계정과 전용 프로필 `~/.local/share/thinkmesh/providers/<provider>`, CLI 버전, 로그인, 정책과 남은 호출 예산을 확인한다. b3에서 쓴 사전 점검 스크립트는 `sessions/phase1-b3-Wo9VUlCW/precheck.py`에 있다(CLI 상태 조회만 하며 모델 호출과 인증 파일 읽기가 없다). 인증 파일은 읽거나 복사하지 않는다. 유료 추가 사용·크레딧·API 키는 쓰지 않는다.

```bash
python3 -B "$run" matrix --label b4 --cases D04,D05 --approved 54
```

- 한 시간 넘게 걸리므로 세션과 분리해 실행한다(b3의 `driver.sh` 방식).
- 한도·인증 오류, 시간 초과, 허용 밖 도구 사용, 격리 실패가 발생하면 중단하고 보고한다. 임의 재시도와 라벨 재사용을 금지한다.
- Provider 한도·인증 오류로 멈췄다면 중단된 칸만 새 라벨(예: `b4r`)과 `--conditions`로 다시 실행하는 안을 사용자에게 제시하고, 승인받은 뒤에만 실행한다. 승인 횟수는 그 칸의 최대 호출 수와 같아야 한다(`run.py`가 계산해 확인한다). 채점에서는 대체 규칙으로 재실행본을 쓴다.
- `$records/matrix/b4/summary.json`에서 중단 사유, 실제 호출 수, 사례별 다섯 조건의 상태와 격리 결과를 확인한다. 원본 출력·인증 상태 전체를 채팅이나 Git에 남기지 않는다.

## 3. 채점과 인계

실행이 완료되면 아래 명령으로 채점한다. 추가 모델 호출은 없다. 재실행 라벨이 생기면 해당 묶음 뒤에 넣는다(예: `b1,b2,b3,b3r,b4,b4r`).

```bash
python3 -B "$run" score matrix --labels b1,b2,b3,b3r,b4
```

- `$records/matrix/score-b1-b2-b3-b3r-b4.json`과 `$repo/sessions/phase1-sheets/matrix-b1-b2-b3-b3r-b4.md`를 실행 기록과 대조한다. 따로 확인할 것은 다음과 같다.
  - 자동 판정의 핵심어 오탐, 그리고 근거로 짚은 항목이 실제 결함과 맞는지
  - 새로운 형태의 출처 표기, 질문 번호 같은 숫자 오탐
  - 반복 조건 합치기 단계의 없는 항목 ID(결정 질문 미탐의 원인)
  - 결함별 검토·인계 반영, 결정이 필요한 결함(D04 2개, D05 1개)을 사용자에게 물었는지
  - 인계본 검증 상태
- b1~b4 여덟 사례의 결과는 중간 집계다. 전체 비교 우위와 Phase 1 Go/No-go 판정은 보류한다. 실행 시각(KST), 환경·버전, 명령, 실제 호출 수, 중단·미실행 사유, 증거 위치를 기록한다.
- Phase 1 기록, 진행표, 결정 로그, 위험 목록, PoC 추적표와 이 프롬프트를 갱신한다. 등록 해시와 기존 기록을 보존한다. 커밋·푸시는 사용자 요청이 있을 때만 진행한다.

## 이후 순서

각 묶음은 별도 승인 대상이다. 완료한 행렬 묶음만 `score matrix --labels b1,b2,b3,b3r,b4`처럼 누적 채점한다.

| 묶음 | 대상 | 최대 호출(Claude/Codex) |
| --- | --- | --- |
| b5 | D06 | 27 (5/22) |
| handoff-check | b1~b5의 Dual 인계본을 새 에이전트가 이해하는지 확인(`--labels`에 `b3r` 포함) | 9 (사례별 주관의 반대편) |
