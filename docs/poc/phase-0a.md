# Phase 0A 검증 기록

**2026-11-29 KST 갱신 · Phase 0A Go (Codex·Claude 게이트 통과)**. 2026-11-27에 저장소 기초 구성, 정책 자료 확인, 설치 CLI의 로컬 점검, 오프라인 테스트를 수행했다. 실행 계정 `puzzle`에서 Claude Pro와 Codex(ChatGPT) 구독 로그인을 확인했다. 2026-11-29 실제 서비스에 보낸 모델 요청은 Claude 20(모두 VALID), Codex 21(시범 1회 한도 오류, 새 시리즈 20회 모두 VALID), Antigravity 0이다. 두 Provider 모두 구조화 출력 20/20과 새 세션 판정 PASS로 0A 기술 게이트를 통과했다. 종료 판정은 맨 아래 절에 있다.

## 저장소와 환경

- 시작 시 `pwd`와 `git rev-parse --show-toplevel` 모두 `/home/puzzle/work/repo/ThinkMesh`였다. `git status --short --branch`는 최초 커밋 없는 main, 로컬에서 origin/main 추적 참조 없음, 미추적 마스터 파일 1개였다. `git ls-files`에는 기존 추적 파일이 없었다. origin 이름만 확인했다. 원격의 실제 상태나 공개 여부는 조회하지 않았다.
- 기존 저장소용 AGENTS.md·CLAUDE.md·README.md는 없었다. 사용자 전달 지침을 반영했다. 지시서 2,099줄(170,259바이트)을 부록의 마지막 출처까지 읽고 보존 사본과 바이트 대조했다. Git 설정 `core.autocrlf=input`에서 두 원본 경로가 혼합 줄바꿈을 유지하도록 `.gitattributes`에 등록했다.
- Ubuntu 22.04.5 LTS x86_64, Linux 6.8.0-138-generic, 실행 사용자 puzzle (UID 1000). 최초 환경 조사 후 사용자가 이 계정을 지정했다. 개발 환경이 지정된 상시 운영 호스트인지는 미확인이다.
- Python 3.10.12 / sqlite3 모듈 SQLite 3.37.2 / jsonschema 3.2.0 / Git 2.34.1 / uv 0.13.7 / Node v26.12.0 / systemd 249 / bubblewrap 0.6.1. Python에서 pytest·pydantic은 미발견. Flutter SDK 캐시 메타데이터는 Flutter 3.50.1 / Dart 3.14.0을 표시했다. 앱 빌드나 systemd·sandbox 실증은 후속 단계다.

## 실제 CLI와 정책

위 개발 호스트에서 최초 점검은 03:59~04:11 KST, puzzle 프로필 확인은 10:57 KST이다. 아래 help 명령은 설치된 바이너리가 노출하는 옵션을 확인한 것이다. 버전·미로그인 확인·로컬 테스트의 실행 시각과 종료 코드는 [실행 기록](phase-0a-evidence.md#local-evidence)에 있다.

| 대상·실제 명령 | 기대 | 실측·판정 |
|---|---|---|
| `codex --version`, `codex exec --help`, `codex --help`, `codex login --help`, `codex features list` | 계정·실행 후보 옵션 식별 | PASS 로컬 설치/help. 0.172.0, NVM의 @openai/codex 경로. exec의 `--json`, `--output-schema`, `-o`, `--ephemeral`, read-only, `--skip-git-repo-check`, `--ignore-user-config`, 전역 `--search`·`-a`, login status 확인. 별칭 생성 경고는 샌드박스의 읽기 전용 경로에서 발생했고 help·버전 반환은 성공했다. |
| `claude --version`, `claude --help`, `claude auth --help`, `claude auth login --help`, `claude auth status --help` | 플랜 인증·JSON·새 세션 후보 확인 | PASS 로컬 설치/help. 2.1.331, 사용자 로컬 버전 경로. `-p`, `--json-schema`, JSON/stream-json, `--no-session-persistence`, `--tools`, `auth login --claudeai`, `auth status --json` 확인. |
| `command -v agy` | 로컬 경로·버전 | BLOCKED, 현재 PATH에 없음. 정책 게이트도 차단. |
| `python3 tools/phase0a/anonymous-status.py` | 빈 일회용 프로필에서 명시적 미로그인 상태 및 종료 1 | PASS 실제 바이너리 **2/2**, 모델 요청 0. 파일 저장 방식을 지정한 Codex login status, Claude auth status --json을 실행하고 상태 필드만 검사했다. 이 테스트는 빈 임시 프로필을 사용했다. |
| puzzle 전용 프로필에서 공식 `codex login status`와 `claude auth status --json` | 지정 프로필의 인증 상태 확인 | 10:57 KST 두 디렉터리 모두 소유자 puzzle·0700, 두 CLI 모두 미로그인(종료 1). 모델 호출 0회. |
| Claude Pro 직접 로그인 후 `claude auth status --json` | 구독 로그인 방식과 지정 설정 경로 일치 | 12:00 KST PASS. 종료 0, 로그인 상태 참, 인증 방식 claude.ai, 설정 경로 일치. 프로필 0700, 자격증명 파일 메타데이터 0600·puzzle 소유 확인. 모델 호출 0회. |
| 공식 정책 원문 조회 | 플랜·허용 범위·해석 근거와 확인일 기록 | Claude 본인용 CLI 경로 문서 확인. Codex 적용 범위 D-4 미결. Antigravity 소비자 래핑 제한. 계정별 데이터 설정 미확인. [출처와 판정](policy.md) |

## 로컬 검증

`python3 -m unittest discover -s tests/phase0a -v`에서 **12/12 테스트 메서드 PASS** (10:58 KST 재실행). 아래 20회 시도와 오류 사례는 이 스위트에 포함된다. Mock의 CLI 버전은 이 저장소의 [fake_cli.py](../../tests/phase0a/fake_cli.py)이며 모델은 없다. [테스트 목록·실제 종료 코드](phase-0a-evidence.md#local-evidence)

| 종류 | 기대 | 실측 |
|---|---|---|
| Mock / Codex | JSONL 완료 이벤트 + 별도 최종 JSON 파일, 20회 중 19회 이상 유효 | 20/20 유효, 고유 thread ID와 표식 대조 PASS |
| Mock / Claude | result envelope의 structured_output, 같은 기준 | 20/20 유효, 고유 session ID와 표식 대조 PASS |
| Mock / 오류 | 인증 필요·만료·quota·rate limit 구별. exit 0 + 빈 출력/깨진 JSON/스키마 오류/Provider 오류 거부 | 두 출력 형식 모두 기대 코드 일치. 누락된 Codex 완료 이벤트와 잘못된 Claude envelope도 거부 |
| Mock / 독립성 | 세션 ID 재사용 또는 이전 표식 노출 감지. 관측값 부족 시 유보 | FAIL / INCONCLUSIVE 분기가 테스트 기대와 일치 |
| 로컬 판정 로직 | 19·20 PASS, 18 INCONCLUSIVE, 17 FAIL. 미실행·불완전 자료 별도 표시 | 경계값·미완료 구별 PASS. 합성 timeout 종료 코드와 캡처 읽기 상한도 검사 |
| 로컬 실행 가드 | 승인 상한 없이 실행하면 인증 전에 중단 | 종료 2 확인. 추가 회귀 테스트에서 두 CLI가 puzzle 전용 설정으로 인증 상태를 확인하고 미로그인 시 슬롯 예약 전에 중단하는지 확인. 실제 모델 호출 경로는 BLOCKED |
| 정적·무결성 | Python 컴파일, JSON Schema 메타검증, Bash 문법, 원문 보존, 민감 파일 Git 제외 | 모두 PASS. `cmp` 종료 0, 원본·사본 SHA-256 일치, 민감 경로 표본 11/11 제외 |
| 문서 인계 | 마스터와 추적표의 ID 집합·순서 대조, 로컬 Markdown 링크 대상 확인 | 12개 단계, 43개 고유 PoC, D 10개, O 17개 일치. 인계 문서의 로컬 링크 43개가 모두 실제 파일을 가리킴 |

0A의 스키마는 답변·단일 claim·인용·표식의 구조만 검사한다. 산술의 사실성·인용의 함의나 운영 수준의 격리·프로세스 회수까지 평가한 수치로 사용할 수 없다.

## 실제 시범 호출 (2026-11-29)

사용자 승인 범위는 Provider마다 `schema` 1·2번(새 세션 쌍) 2회다. 사용자는 유료 경로를 허용하지 않았다([결정 로그](../decisions.md)). Windows 개발 PC의 세션이 VPN과 SSH 키 인증으로 대상 호스트에 접속했다. 대상은 Ubuntu 22.04.5, Linux 6.8.0-138-generic, `puzzle`(UID 1000)이다. SSH 비대화형 셸에는 NVM과 `~/.local/bin`이 PATH에 없어서, 대화형 셸과 같은 두 경로를 앞에 지정했다. 버전은 Codex 0.172.0, Claude Code 2.1.331로 이전 기록과 같다. 호출 전에 스크립트의 Claude·Codex 옵션이 설치된 버전의 help에 모두 있는지 대조했다. 명령·시각·종료 코드·판정 코드는 [시범 실행 기록](phase-0a-evidence.md#pilot-2026-11-29)에 있다. 원본 stdout/stderr·표식·세션 ID는 대상의 `~/phase0a-private/<provider>/schema/NN/`에 기록했다(Git 제외). Codex 시범 1회는 2026-11-29에 `~/phase0a-private/codex/schema-pilot-quota-20261129/`로 옮겼다.

| 시도 (실제) | 시각 KST | 종료 | 판정 코드 | 관측 |
|---|---|---|---|---|
| Claude 01 | 00:06:51~00:06:56 | 0 | VALID | 모델 `claude-opus-5-5`, num_turns 2, duration_ms 2,665. 1번 표식 정확히 재현 |
| Claude 02 | 00:07:07~00:07:11 | 0 | VALID | 새 cwd. 세션 ID가 01과 다름, marker `NONE`. 01 표식이 02의 argv·stdout에 없음. duration_ms 2,980 |
| Codex 01 | 00:07:26~00:07:30 | 1 | QUOTA_EXCEEDED | 이벤트 `thread.started`→`turn.started`→`error`→`turn.failed`, 최종 결과 파일 0바이트, 모델 미보고. 계정 사용량 한도 메시지(시간대 표기 없이 2026-12-02 16:37 이후 재개, Pro 업그레이드·크레딧 구매 안내). 크레딧 안내는 따르지 않았다 |
| Codex 02 | — | — | NOT_RUN | 한도 오류가 나서 절차대로 중단했다 |

- 시리즈 판정(`check.py --mode real`) 결과는 다음과 같다.
  - Claude: `VALID, VALID` + NOT_RUN 18 → schema INCONCLUSIVE, fresh_session_probe **PASS**.
  - Codex: `QUOTA_EXCEEDED` + NOT_RUN 19 → schema INCONCLUSIVE, fresh_session_probe INCONCLUSIVE.
  - 시범 2회는 게이트 판정(20회 중 19회 이상)이 아니다.
- 한도 오류는 실제로 자연 발생했고, 판정기의 오류 분류(QUOTA_EXCEEDED)가 실제 메시지와 일치했다. 이 계정은 ThinkMesh의 첫 Codex 호출 전에 이미 한도에 도달해 있었다. 같은 호스트에서 개발용 Codex 세션이 실행 중이었지만, 같은 ChatGPT 계정인지는 확인하지 않았다.
- 미저장·생성 위치 관측(메타데이터만, 내용은 열지 않음):
  - Claude 프로필: `.claude.json`, 그 백업, 모델 목록 캐시, 플러그인 저장소 파일만 갱신됐고 `projects/` 대화 기록은 생기지 않았다.
  - Codex 프로필: 첫 실행에서 상태 DB(logs·memories·goals·queue 등)와 캐시가 생겼고, `sessions/`·`archived_sessions/`·`rollout-*`은 없었다. memories DB가 세션 사이에 정보를 전파하는지는 유효한 Codex 시도에서 확인해야 한다.
  - 세 호출 시간대와 Codex 로그인 시간대(2026-11-27 21:30~22:00)에 기본 위치 `~/.codex`·`~/.claude`의 파일 변경은 없었다.
- Codex 로그인: 사용자가 2026-11-27에 SSH 환경에서 공식 명령에 `--device-auth`를 붙여 기기 코드 방식으로 직접 로그인했다. 전용 프로필의 `auth.json`(0600, puzzle 소유)이 21:44에 생성됐다.

## Claude 20회 실측 (2026-11-29)

사용자가 `schema` 3~20번 18회를 추가로 승인했다. 같은 방식으로 00:18:29~00:19:49에 3·9·15번부터 6회씩 세 묶음으로, 한 번에 한 회씩 실행했다. 매 회 다음을 확인하고, 하나라도 어긋나면 멈추도록 했다.
- 실행 전 CLI 버전 2.1.331 유지
- 판정 코드 VALID
- marker `NONE`, argv·stdout에 1번 표식 없음

중단 조건은 한 번도 발생하지 않았다. 매 회 결과는 [시범 실행 기록](phase-0a-evidence.md#pilot-2026-11-29)에 있다.

| 항목 | 기대 | 실측 |
|---|---|---|
| 구조화 출력 P0-CL-1 | 20회 중 19회 이상 VALID | **20/20 VALID**, schema PASS. 모든 종료 코드 0, is_error 거짓, num_turns 2 |
| 새 세션 P0-CL-4 | 고유 세션 ID, 1번 표식 재현, 이후 비전파, 미저장 | 세션 ID 20개 고유, fresh_session_probe PASS. 2~20번 marker `NONE`. 프로필에 `projects/`·`*.jsonl` 없음. 호출 시간대 기본 위치 `~/.claude`·`~/.claude.json` 변경 없음 |
| 버전·모델 | 시리즈 중 불변 | 20회 모두 Claude Code 2.1.331, 모델 `claude-opus-5-5` |
| 지연 | 시작·종료 시각 기록 | 전체 p50 3.48초·p95 4.58초(최소 3.27, 최대 4.94). duration_ms p50 2,512·p95 2,980. duration_api_ms p50 2,254·p95 2,777. 첫 이벤트 기동 지연은 미측정 |
| 잔존 프로세스 | 캡처 디렉터리를 cwd로 둔 프로세스 없음 | 0개(실행 직후 확인, 0B의 100회 종료 검증을 대체하지 않음) |

토큰 사용량과 구독 잔량은 기록하지 않았다. 판정 대상은 합성 산술 질문의 구조뿐이다(위 로컬 검증 절의 한계와 같다).

## Codex 20회 실측 (2026-11-29)

사용자가 한도 해제 뒤 새 `schema` 시리즈 20회를 승인했다. 같은 날 사용자가 계정의 사용량 한도를 초기화했다고 알렸고, 초기화 방법은 기록하지 않았다. 한도에 걸린 시범 1회는 `~/phase0a-private/codex/schema-pilot-quota-20261129/`로 옮겨 보존하고 집계하지 않았다. 00:35:44~00:37:52에 1번(표식)을 먼저 실행해 한도 해제를 확인했다. 이어서 2~8·9~14·15~20번을 한 번에 한 회씩 실행했다. 매 회 다음을 확인하고, 하나라도 어긋나면 멈추도록 했다.
- 실행 전 CLI 버전 0.172.0 유지
- 판정 코드 VALID
- 1번은 표식 재현, 2~20번은 marker `NONE`이고 argv·stdout·최종 결과 파일에 1번 표식 없음

중단 조건은 한 번도 발생하지 않았다.

| 항목 | 기대 | 실측 |
|---|---|---|
| 구조화 출력 P0-CX-1 | 20회 중 19회 이상 VALID | **20/20 VALID**, schema PASS. 모든 종료 코드 0, 매 회 이벤트 4개(`thread.started`·`turn.started`·`item.completed`·`turn.completed`) |
| 새 thread·미저장 P0-CX-2(0A) | 고유 thread ID, 1번 표식 재현, 이후 비전파, 미저장 | 스레드 ID 20개 고유, fresh_session_probe PASS. `sessions/`·`archived_sessions/`·`rollout-*` 없음 |
| 버전·모델 | 시리즈 중 불변 | 20회 모두 codex-cli 0.172.0. 모델명은 JSONL에 보고되지 않아 미상 |
| 지연 | 시작·종료 시각 기록 | 전체 p50 5.04초·p95 5.99초(최소 4.66, 최대 6.13). 첫 이벤트 기동 지연은 미측정 |
| 잔존 프로세스 | 캡처 디렉터리를 cwd로 둔 프로세스 없음 | 0개(실행 직후 확인, 0B의 100회 종료 검증을 대체하지 않음) |

- 생성 위치(메타데이터만): 실행 중 전용 프로필에서 상태 DB(logs·memories·goals·queue·state), 캐시, `shell_snapshots`, `tmp/arg0-linux`가 갱신됐다. 셸 도구를 끈 상태에서 `shell_snapshots`가 갱신된 의미는 0B의 도구 차단 검증(P0-CX-2 0B, P0-SEC-1)에서 확인한다.
- 기본 위치 `~/.codex`에서는 `logs_2.sqlite-shm`·`-wal`이 바뀌었다. 이 파일은 11-24·11-27부터 실행 중인 개발용 Codex 프로세스 2개(CODEX_HOME 미지정)가 열고 있었으므로 그 프로세스들이 쓴 것으로 판단했다. 시범 1회 때는 같은 위치에 변경이 없었다. 종료된 호출 프로세스의 쓰기는 직접 추적할 수 없다는 한계를 남긴다.
- 토큰 사용량은 이벤트에 있지만 기록하지 않았다.

## 미실행과 재개 조건

| 실측 항목 | 상태 | 다음 증거 |
|---|---|---|
| puzzle 전용 프로필의 구독 인증·인증 저장 위치 | Claude·Codex 로그인 PASS, P0-ISO-1 PASS(메타데이터) | 계정별 데이터 사용 설정(P0-POL-4)을 사용자가 확인. 0A 완료 조건은 아님 |
| P0-CL-1 / P0-CL-4 | **PASS**, 20/20 VALID, 새 세션 PASS | 버전·모델이 바뀌면 회귀 확인 |
| P0-CX-1 / P0-CX-2(0A) | **PASS**, 새 시리즈 20/20 VALID, 새 세션 PASS | 버전이 바뀌면 회귀 확인 |
| 실제 새 세션·미저장·이전 표식 비전파 | Claude·Codex PASS(각 20회) | Codex memories 상태 DB의 장기 영향은 Phase 1 독립성 회귀에서 확인 |
| 실제 한도·만료 오류 | Codex 한도 오류 1회 자연 발생, 분류 일치. 만료 NOT_RUN | 만료는 자연 발생할 때만 오류 코드와 조치를 기록한다 |
| P0-CX-3 | NOT_RUN, 사용자 결정으로 0A에서 제외(2026-11-29) | 로그인 만료는 앱의 인증 오류 감지(AUTH_REQUIRED/AUTH_EXPIRED)와 재로그인 안내로 대응한다 |
| Antigravity | BLOCKED | D-1, 공식 서면 확인. 문의 초안만 작성 |

실측값은 Claude·Codex 각 20회의 버전·모델명(Codex는 미보고)과 응답 지연(위 표)뿐이다. 토큰과 구독 잔량은 기록하지 않았다. 인증 파일은 경로·모드·시각만 확인했다. 토큰 열람, 패키지 설치, 서비스·VPN 변경, 외부 문의 전송, 원격 Git 작업은 수행하지 않았다. 이 PC의 SSH `known_hosts`에는 사용자가 지문을 확인한 서버 호스트 키를 등록했다. 서버 `authorized_keys`에는 사용자가 직접 공개키를 추가했다. [사용자 승인과 재개 명령](#phase-0a-target)

## Phase 0A 종료 판정

**판정: Go (2026-11-29 KST).** 마스터 §4의 0A 완료 기준을 충족했다. 기준은 Codex·Claude 정책·기술 게이트, 실제 구조화 출력 20회 중 19회 이상, 실제 계정 인증 확인이다. 실제 Dual 개발 착수 보류를 해제한다. Phase 0B는 사용자 지시를 기다린다.

| 항목 | 결과 |
|---|---|
| 정책 | Claude P0-POL-1 PASS(문서 범위), Codex P0-POL-2 PASS(D-4 사용자 판단) |
| 인증·생성 위치 | 두 전용 프로필의 구독 로그인 확인, P0-ISO-1 PASS(메타데이터 한정) |
| 구조화 출력 | 실제 Claude 20/20, Codex 20/20 |
| 새 세션·미저장 | 두 Provider 모두 fresh_session_probe PASS, 세션·스레드 ID 각 20개 고유, 대화 기록 미생성 |
| 오류 관측 | 실제 오류는 Codex 한도 오류 1회로, 분류가 일치했다. 인증 필요·만료·rate limit은 Mock 검증만 있다 |
| 7일 유지 | 사용자 결정으로 제외(2026-11-29) |
| Antigravity | BLOCKED. 독립 게이트이며 개발 중단 사유가 아니다 |

- 실행 기록: 실제 모델 요청은 Claude 20회, Codex 21회(시범 한도 오류 1회 포함), Antigravity 0회다.
  - 각 요청은 승인 범위 안에서 `capture-one.sh`로 한 번씩 실행했고, 재시도는 없었다.
  - 판정은 `check.py --mode real`로 했다. 회귀 `python3 -m unittest discover -s tests/phase0a`는 12/12 통과했다.
  - 명령과 시각은 [시범 실행 기록](phase-0a-evidence.md#pilot-2026-11-29)에 있다.
- 미실행·한계:
  - Codex 시범 2번은 한도로 미실행했다.
  - 실제 인증 만료는 자연 발생 시에만 관측한다.
  - 첫 이벤트 기동 지연은 미측정이고, Codex 모델명은 미보고다.
  - 스키마는 합성 산술 질문의 구조만 검사했다.
- 0A 완료 조건이 아닌 남은 항목:
  - P0-POL-4 계정 학습 데이터 설정 기록(사용자 확인)
  - Codex 한도 초기화 방법(유료 경로 불허 결정과의 관계)
- 승인 필요: Phase 0B 착수 지시. 이 문서 변경의 커밋·push.

<a id="phase-0a-target"></a>

## 대상 Ubuntu에서 Phase 0A 이어서 검증하기

운영 OS 계정은 `puzzle`이다. 현재 Ubuntu에서 ThinkMesh 전용 Claude·Codex 프로필의 구독 로그인을 확인했다. 실제 모델 호출은 Claude 20회, Codex 21회(시범 1회 한도 오류 + 새 시리즈 20회)다(2026-11-29, [기록](phase-0a.md)). 두 Provider의 스키마 20회 시리즈는 완료됐다(각 20/20 PASS). 이 절차의 호출 단위는 한 번이다. 자동 반복이나 스케줄 등록은 없다. 아래의 20과 7은 전체 게이트에 필요한 **호출 횟수 제안값**이다. 사용자 합의 전에는 적용하지 않는다. 호출은 구독 사용량 한도 안에서만 하며, 사용자는 유료 경로를 허용하지 않았다.

### 운영자 준비

1. 대상 Ubuntu에서 `puzzle`로 로그인한다. 현재 호스트에서 `id -un`은 `puzzle`, `id -u`는 1000을 반환했다. 계정을 새로 만들 필요가 없다.
2. 이 호스트에는 다음 전용 디렉터리를 생성했고 두 디렉터리 모두 소유자 `puzzle`, 권한 `0700`을 확인했다. 신규 호스트에서도 같은 계정으로 아직 없는 경로만 준비한다.

   ```sh
   (umask 077 && mkdir -p "$HOME/.local/share/thinkmesh/providers/codex" "$HOME/.local/share/thinkmesh/providers/claude")
   ```

3. 이 계정의 비공개 작업 사본과 PATH의 공식 바이너리를 사용한다. 저장소 루트에서 아래를 확인한다.

   ```sh
   id -un
   command -v codex claude
   codex --version
   codex exec --help
   claude --version
   claude --help
   python3 -c 'from importlib.metadata import version; print(version("jsonschema"))'
   python3 -m unittest discover -s tests/phase0a -v
   ```

   SSH 비대화형 셸에서는 Ubuntu `.bashrc`가 NVM과 `~/.local/bin`을 PATH에 넣지 않아 `command -v`가 실패한다. 2026-11-29에는 대화형 셸과 같은 경로를 `export PATH="$HOME/.nvm/versions/node/v26.12.0/bin:$HOME/.local/bin:$PATH"`로 앞에 지정했다. Node 버전이 바뀌면 이 경로도 바꾼다.

   이 개발 환경의 버전은 Codex 0.172.0, Claude Code 2.1.331이다. 버전이 다르면 help·결과 envelope·인증 방식·회귀 결과를 다시 기록한다. 필요한 Python 의존성은 [목록](../../tools/phase0a/requirements.txt)에 있다. 설치 승인 후 사용할 선택적 환경은 `python3 -m venv .venv`와 `.venv/bin/python -m pip install -r tools/phase0a/requirements.txt`로 만든다. 사용 시 venv를 활성화해 스크립트의 `python3`도 같은 환경을 쓰도록 한다.

### 정책·인증·예산

- Provider별로 [정책 기록](policy.md)을 갱신한다. Codex는 D-4의 적용 판단과 비공개 신뢰 환경을 확인한다. Google에는 승인된 테스트 경로가 없다.
- 사용자는 본인의 구독 플랜, 계정의 모델 개선 설정과 유료 초과 사용·크레딧 전환 설정을 확인한다. 구독 한도를 넘어 유료 요청이 발생할 수 있는 경로는 이 PoC에서 사용하지 않는다. 해당 Provider가 허용된 뒤에만 그 계정에 직접 로그인한다.
- 올바른 계정·경로에서 수행할 공식 로그인 명령은 다음과 같다. 화면의 계정 식별자·일회용 코드·토큰은 기록하거나 공유하지 않는다. 기존에 해당 위치에 올바르게 로그인했다면 상태만 확인한다.

  ```sh
  env CODEX_HOME="$HOME/.local/share/thinkmesh/providers/codex" codex -c 'cli_auth_credentials_store="file"' login
  env CODEX_HOME="$HOME/.local/share/thinkmesh/providers/codex" codex -c 'cli_auth_credentials_store="file"' login status
  env CLAUDE_CONFIG_DIR="$HOME/.local/share/thinkmesh/providers/claude" claude auth login --claudeai
  env CLAUDE_CONFIG_DIR="$HOME/.local/share/thinkmesh/providers/claude" claude auth status --text
  ```

- 2026-11-27 Codex 로그인은 SSH 환경이라 첫 명령 끝에 `--device-auth`를 붙여 기기 코드 방식으로 진행했다. 저장 위치와 상태 확인 결과는 위 명령과 같다.
- P0-ISO-1에서는 로그인 전후 **파일의 경로·생성 시각·모드**만 비교한다. 기존 운영 자격증명을 지우거나 열지 않는다. 기본 설정 위치에도 생성된 흔적이 있는지 확인하고 OS 키체인을 쓰는 버전은 관측 한계를 기록한다. 두 디렉터리의 권한이 UID 간 격리를 증명하지는 않는다.
- 대상과 예산을 Provider별로 합의한다. 스키마 20회에는 새 세션 쌍(1·2번)이 포함된다. Codex 7일 확인은 사용자 결정으로 제외했다(2026-11-29). 승인 현황은 [결정 로그](../decisions.md)에 있다. 내부 모델 턴·도구 호출·토큰은 달라질 수 있다. 재시도 예산은 0이다. 사용량 제한이나 인증 문제를 의도적으로 만들지 않는다.

### 한 번 실행하고 판정하기

예시는 해당 Provider에 스키마 20회가 승인된 뒤의 첫 시도다. 한 줄당 최대 한 번 요청한다. 첫 호출 뒤 로그인을 포함한 운영 프로필이나 버전이 바뀌면 같은 실험으로 합산하기 전에 영향을 기록한다.

```sh
THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh codex schema 1
THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh claude schema 1
```

스크립트는 현재 사용자가 `puzzle`인지, 구독 방식, 예산, 시도 번호를 검사한 뒤 전용 디렉터리를 예약한다. 호출 환경에 API 키를 상속하지 않는다. Codex는 ChatGPT 모드·읽기 전용·ephemeral·JSONL·최종 결과 파일을 사용한다. Claude는 `-p --no-session-persistence --tools '' --output-format json --json-schema`를 사용한다. `--bare`는 이 버전에서 구독 로그인을 읽지 않는다. 빈 cwd, MCP·도구 제한, 합성 산술 질문으로 검사한다. 실제 도구 차단 효과와 잔존 프로세스 검증은 0B에 배정했다.

2026-12-12에 [기록 위치를 통합](phase-1.md#private-records)했다. 당시 홈에 0A 폴더가 없어 기존 0A 원본은 이동하지 않았다. 아래 명령은 새 경로에 시리즈가 있을 때 사용한다.

재개 번호: Claude `schema` 시리즈는 20번까지 완료했다. 다시 측정하려면 새 시리즈 디렉터리와 승인이 필요하다. Codex 새 시리즈도 20번까지 완료했다(2026-11-29 00:35~00:37). 한도에 걸린 시범 1회는 `~/phase0a-private/codex/schema-pilot-quota-20261129/`로 옮겨 보존했고 집계하지 않는다.

각 시도 후 상태를 확인하며 다음 번호를 수동 지정한다. 1번에는 무작위 표식을 주고, 2번 이후는 새 cwd에서 그 값을 프롬프트에 넣지 않는다. 실패는 같은 슬롯에 덮어쓰지 않는다. 인증·한도·정책·시간초과·결과 불명은 중단하고 시도를 집계한다. 실제 오류가 자연 발생하면 정상화된 오류 코드와 시각만 기록한다. 오류 문구가 낯설면 미분류로 남긴다.

```sh
python3 tools/phase0a/check.py codex "$HOME/tmps/ThinkMesh/phase0a-private/codex/schema" --mode real
python3 tools/phase0a/check.py claude "$HOME/tmps/ThinkMesh/phase0a-private/claude/schema" --mode real
```

- 각 20개 슬롯의 스키마 결과를 분모 고정으로 집계한다. 19~20건 유효는 PASS, 18건은 INCONCLUSIVE(재검토), 17건 이하는 FAIL이다. 0회는 NOT_RUN, 미완료 시도는 INCONCLUSIVE다. 전체 실제 게이트에는 별도로 정책·인증·세션 근거가 필요하다.
- 세션 판정은 고유 thread/session ID, 1번 표식 재현, 이후 비전파를 조합한다. ID 재사용이나 실제 표식 누출은 FAIL이다. 결과만으로 CLI의 미저장까지 확정하지 않는다. 운영 프로필의 세션 저장 경로에서 전후 파일 생성 여부(메타데이터만)를 확인한다. 시작·종료 시각에서 응답 지연을 기록하고, 첫 이벤트를 계측할 수 없으면 기동 지연은 미측정으로 남긴다.
- 원본 stdout/stderr, Codex 최종 응답, CLI 명령·버전과 시각은 전용 `$HOME/tmps/ThinkMesh/phase0a-private/<provider>/<study>/<번호>/`에 보관한다. Git에는 공유 가능한 요약만 둔다. 보고 항목은 PoC ID, 실제/Mock, 대상 OS·계정 종류, 인증 방식, CLI 버전·모델(미보고는 미상), 시각, 비밀 제거 명령, 시도 수, 기대/실측, 상태, 비공개 증거 위치다. `--mode`는 시료의 출처 표기이므로 fixture 출력을 real로 표기하지 않는다.

### 7일 유지 확인 (사용자 결정으로 제외)

2026-11-29 사용자가 이 측정을 0A 완료 조건에서 뺐다. 아래는 나중에 필요할 때를 위해 남겨 둔 기존 절차다.

D0에 Codex 직접 로그인과 기준 시각을 기록한다. 그로부터 D1~D7에 하루 최대 1회, D7은 **최초 시각에서 168시간 이상 경과 후** 검사한다. 로그인 갱신을 위해 사람이 재로그인했거나 날짜가 누락됐다면 이번 관측으로 연속 유지 성공을 확정할 수 없다. 승인된 예산에서 아래의 마지막 인자만 일차(1~7)로 바꾼다.

```sh
THINKMESH_APPROVED_CALLS=7 bash tools/phase0a/capture-one.sh codex retention 1
```

비밀 없는 합성 질문에 대한 유효 결과, 일차별 시각·경과 시간·재로그인 유무를 진행표에 기록한다. 스키마 20회 점수와 별도로 집계한다. 현재 Codex D0는 2026-11-27 21:44 KST(전용 프로필 `auth.json` 생성 시각)다. D1(11-28) 확인이 없었고 계정 한도 때문에 12-02 16:37 전에는 호출할 수 없다. 그래서 이번 로그인으로는 연속 유지 성공을 확정할 수 없다. 일별 측정값은 0/7이고 retention 호출은 승인되지 않았다.
