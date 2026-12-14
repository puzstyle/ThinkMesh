# ThinkMesh Phase 1 재개 프롬프트 · 비교 평가 b3

> ThinkMesh Phase 1을 이어서 진행해. 먼저 Windows와 Ubuntu의 작업 상태, 등록 해시, 기존 실행 기록을 확인해. b1과 b2는 끝났고, 다음 작업은 `D02`와 `D03`의 다섯 조건을 비교하는 `b3`야. b2에서 찾은 서버 점검 오탐 두 가지(출처의 긴 줄표, 질문 번호의 숫자)는 엔진을 고치고 b1·b2를 다시 채점해 정리했어. 실제 호출을 승인받기 전에는 오프라인 점검까지만 진행해. 승인받으면 해당 묶음만 실행하고 채점과 기록 대조, 문서 갱신까지 마쳐 줘.

## 인계 시점 · 2026-12-13 KST

**Phase 1 진행 중.** 기획 초안을 교차검토해 개발 에이전트에 넘길 프롬프트를 만드는 단계다. 9개 사례와 평가 계획 등록, 이관 시험, 시범 두 차례, 오프라인 보강, 기록 이전, 첫 비교 `b1`, 출처 표기 판정 수정과 b1 재채점, 비교 `b2`, 출처 줄표·항목 번호 판정 수정과 b1·b2 재채점은 끝났다. `b3`는 아직 실행하지 않았고 승인도 받지 않았다. 다음 세션에서 새로 확인한 기록과 사용자 결정을 우선한다.

- [등록](../poc/phase-1.md#registration) 후 [Codex 분할 전달](../poc/phase-1.md#codex-split) 2/2와 [Claude 쓰기·삭제 제한](../poc/phase-1.md#claude-write-delete) 1/1을 통과했다. 재등록이나 시범 재실행은 필요 없다.
- [첫 시범](../poc/phase-1.md#pilot)과 [재시범](../poc/phase-1.md#pilot-v2)은 각각 실제 9회 실행했다. 두 기록을 [보강한 코드로 다시 채점](../poc/phase-1.md#pilot-v2-fix)한 결과는 각각 5/6 FAIL, 6/6 PASS로 수동 검토와 일치한다. 최초 점수와 판정지는 보존한다.
- 재시범 인계본은 `COMPLETED_WITH_ISSUES`다. 별도 의도 검증에서 10항목 중 8개에 지적이 남았다. 보강한 서버 규칙은 미결 선택을 의무화한 2건을 탐지했고 표 계산은 두 시범 합계 10/10 성공했다. 새 프롬프트가 실제 인계 품질을 개선했는지는 아직 확인하지 않았다.
- [b1](../poc/phase-1.md#b1)은 사용자 승인으로 실제 54회를 모두 썼다(응답 OK·격리 PASS 54/54, 재시도 0). Dual 대표 점검은 자동 9/10, 기록 대조 10/10이다. 자동 FAIL 1건은 재시도 횟수를 다른 표현으로 남긴 오탐이다.
- [출처 표기 수정](../poc/phase-1.md#source-fix): Codex가 주관한 인계본은 출처 칸에 인용문을 붙였다(`draft:L4 | quote=…`). 그래서 서버 점검이 `NOT_USER_SOURCED`(근거 없는 확정) 3건을 잘못 냈다. 사용자 결정에 따라 2026-12-13에 서버 점검이 첫 `|` 앞의 위치만 읽도록 고쳤다. 채점의 '근거 없는 확정 수'는 전달된 수정본을 지금 엔진으로 다시 검사해 센다. 모델 지시문과 등록 자료는 바꾸지 않았고 등록 해시도 그대로다. b1을 모델 호출 없이 다시 채점하자 upload-retry의 Dual과 같은 모델 교차에서 3건이 0건이 됐다. 다른 점수와 상태는 같았다. 처음 판정은 `.before-source-fix` 사본으로 보관했다. 회귀는 Ubuntu Phase 1 64/64, 0A 12/12, 0C 34/34, 실행기 19/19 PASS다.
- [b2](../poc/phase-1.md#b2)는 사용자 승인으로 실제 54회를 모두 썼다(응답 OK·격리 PASS 54/54, 재시도 0, 2026-12-13 12:06~13:21 KST). upload-retry-decided Dual은 처음으로 `VALIDATED_AFTER_REVISION`이 됐다. D01 Dual은 `COMPLETED_WITH_ISSUES`다. Dual 대표 점검은 자동 3/4, 기록 대조 4/4다. 자동 FAIL은 이번에도 재시도 횟수를 다른 표현으로 남긴 오탐이다. D01에서는 다섯 조건 모두 결함 4/4를 인계본에 반영해 조건 사이의 차이가 없었다. Codex 단독만 공지 충돌을 사용자에게 묻지 않고 스스로 해소했다. b1·b2 합산 채점(`score-b1-b2.json`)은 중간 결과이고 판정은 보류다.
- [줄표·항목 번호 수정](../poc/phase-1.md#dash-id-fix): b2에서 서버 점검 오탐 두 가지가 나왔다. 하나는 Codex가 출처를 긴 줄표로 적은 형식(`UD1 — …`)이고, 다른 하나는 `Q2~Q6` 같은 질문 번호의 숫자를 새 수치로 센 것이다. 사용자 결정에 따라 두 규칙을 고쳤다. 이제 출처 칸은 `|`, 긴 줄표, 짧은 줄표를 구분자로 읽고, 수치 점검은 항목 번호 안의 숫자를 뺀다. b1·b2를 모델 호출 없이 다시 채점하니 근거 없는 확정 오탐 7건(D01 단독 1, 반복 2, upload-retry-decided 같은 모델 교차 첫 수정본 4)이 0이 됐다. 같은 첫 수정본의 결정 반영도 PASS가 됐다. 다른 점수와 판정선은 같았다. 처음 판정은 `.before-dash-id-fix` 사본으로 보관했다. 회귀는 Ubuntu Phase 1 65/65, 0A 12/12, 0C 34/34, 실행기 19/19 PASS다. 모델이 또 다른 출처 형식을 쓰면 다시 오탐이 날 수 있으니 b3 기록에서도 확인한다.
- b1 기록과 첫 출처 표기 수정은 2026-12-13에 커밋해 push했다(`ebb5364`). 2026-12-15에는 사용자 요청으로 남은 작업을 Windows에서 함께 커밋해 push했다. 여기에는 b2 기록, 줄표·항목 번호 수정, 다른 세션의 클라이언트 개발본(client/, contracts/, server/thinkmesh/api/, tools/client/, tests/phase2/ 등)이 들어 있다.
- **Ubuntu 맞추기 필요.** 그때 Ubuntu는 VPN 문제로 접속되지 않아 이 커밋을 받지 못했다. Ubuntu에는 같은 내용의 코드 3개(`server/thinkmesh/engine/handoff.py`, `tests/phase1/test_engine.py`, `tests/phase1/test_tools.py`)가 커밋 전 변경으로 남아 있다. 접속되면 다음 순서로 맞춘다. 먼저 `git status`와 세 파일의 해시가 Windows 커밋과 같은지 확인한다. 같으면 세 파일을 `git add`하고, `git fetch`한 뒤 `git merge --ff-only origin/main`으로 맞춘다. 다른 세션의 서버 쪽 작업이 있으면 보존한다.
- [기록 이전 후 최신 회귀](../poc/phase-1.md#private-records)는 Ubuntu 127/127, Windows 57/57 PASS다. 실제 원본 3,944개를 `~/tmps/ThinkMesh/`로 옮기고 무결성을 확인했다. 이 폴더는 일괄 삭제하지 않는다.

## 1. 실제 호출 없이 시작하기

1. [AGENTS.md](../../AGENTS.md)와 [CLAUDE.md](../../CLAUDE.md)를 따르고 [진행표](../phase-status.md), [결정 로그](../decisions.md), [위험 목록](../risks.md), [PoC 추적표](../poc/matrix.md)를 읽는다. 판정 기준은 [Phase 1 기록](../poc/phase-1.md), [등록 계획](../../evaluation/phase1/plan.json), [검토본](../../evaluation/phase1/REVIEW.md)에서 확인한다.
2. Windows `C:\Works\flutter-projects\ThinkMesh`와 Ubuntu `puzzle@192.168.12.182:/home/puzzle/work/repo/ThinkMesh`에서 각각 `pwd`, `git rev-parse --show-toplevel`, `git status --short --branch`, `git rev-parse HEAD`를 확인한다. 두 곳의 커밋과 변경분이 다르면 원인을 확인하고 다른 작업을 보존한다.
3. Ubuntu의 `puzzle` 계정으로 아래 명령을 실행한다. 시험과 임시 파일은 실행별로 저장소의 `sessions/` 아래에 둔다. 이후 명령도 같은 작업 폴더와 변수를 사용한다.

```bash
repo=/home/puzzle/work/repo/ThinkMesh
records="$HOME/tmps/ThinkMesh/phase1-private"
run="$repo/tools/phase1/run.py"
umask 077
mkdir -p "$repo/sessions"
work=$(mktemp -d "$repo/sessions/phase1-b3-XXXXXXXX") || exit 1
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
| `matrix-3` | `D02`, `D03` · 최대 54회(Claude 27, Codex 27) |

등록 상태나 해시가 다르면 실제 호출을 중지하고 차이를 보고한다. 등록한 사례·정답·계획을 임의로 수정하지 않는다. `$records/matrix/b3`가 있으면 실행을 다시 시작하지 말고 진행 중인 프로세스와 `summary.json`, 기존 채점 결과부터 확인한다.

## 2. b3 승인과 실행

사용자에게 결함을 심은 두 기획 초안(D02 주문 내역 CSV 내보내기·주관 Codex, D03 야간 DB 백업 자동화·주관 Claude)에서 Claude 단독, Codex 단독, 주관 모델 반복, 같은 모델끼리의 교차검토, 두 모델 간 교차검토를 비교한다고 설명한다. **실제 구독 호출은 최대 54회(Claude 27회, Codex 27회)**이며 5시간·주간 사용 한도에 반영된다. 해당 묶음에 대한 명시적 승인이 없으면 여기서 요청한다. 이미 승인받았다면 그 범위 안에서 진행한다.

승인 후 `puzzle` 계정과 전용 프로필 `~/.local/share/thinkmesh/providers/<provider>`, CLI 버전, 로그인, 정책과 남은 호출 예산을 확인한다. 비대화형 SSH에서 CLI를 찾지 못하면 기존 NVM과 `~/.local/bin` 경로를 확인한다. 인증 파일은 읽거나 복사하지 않는다. 유료 추가 사용·크레딧·API 키는 쓰지 않는다.

```bash
python3 -B "$run" matrix --label b3 --cases D02,D03 --approved 54
```

- 한도·인증 오류, 시간 초과, 허용 밖 도구 사용, 격리 실패가 발생하면 중단하고 보고한다. 임의 재시도와 라벨 재사용을 금지한다.
- SSH 연결이 끊기면 재접속해 서버의 실행 상태를 먼저 확인한다. 기존 시범에서도 연결이 끊긴 뒤 서버 실행은 완료됐다.
- `$records/matrix/b3/summary.json`에서 중단 사유, 실제 호출 수, 사례별 다섯 조건의 상태와 격리 결과를 확인한다. 원본 출력·인증 상태 전체를 채팅이나 Git에 남기지 않는다.

## 3. 채점과 인계

실행이 완료되면 아래 명령으로 채점한다. 추가 모델 호출은 없다.

```bash
python3 -B "$run" score matrix --labels b1,b2,b3
```

- `$records/matrix/score-b1-b2-b3.json`과 `$repo/sessions/phase1-sheets/matrix-b1-b2-b3.md`를 실행 기록과 대조한다. 따로 확인할 것은 다음과 같다: 자동 판정의 핵심어 오탐, 새로운 형태의 출처 표기, 질문 번호 같은 숫자 오탐, 결함별 검토·인계 반영, 결정이 필요한 결함을 사용자에게 물었는지, 인계본 검증 상태.
- b1~b3 여섯 사례의 결과는 중간 집계다. 전체 비교 우위와 Phase 1 Go/No-go 판정은 보류한다. 실행 시각(KST), 환경·버전, 명령, 실제 호출 수, 중단·미실행 사유, 증거 위치를 기록한다.
- Phase 1 기록, 진행표, 결정 로그, 위험 목록, PoC 추적표와 이 프롬프트를 갱신한다. 등록 해시와 기존 기록을 보존한다. 커밋·푸시는 사용자 요청이 있을 때만 진행한다.

## 이후 순서

각 묶음은 별도 승인 대상이다. 완료한 행렬 묶음만 `score matrix --labels b1,b2,b3`처럼 누적 채점한다.

| 묶음 | 대상 | 최대 호출(Claude/Codex) |
| --- | --- | --- |
| b4 | D04, D05 | 54 (27/27) |
| b5 | D06 | 27 (5/22) |
| handoff-check | b1~b5의 Dual 인계본을 새 에이전트가 이해하는지 확인 | 9 (사례별 주관의 반대편) |
