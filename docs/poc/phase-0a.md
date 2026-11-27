# Phase 0A 검증 기록

**2026-11-27 KST · 실제 Dual No-go(보류)**. 저장소 기초 구성, 정책 자료 확인, 설치 CLI의 로컬 점검, 오프라인 테스트를 수행했다. 실제 서비스에 보낸 모델 요청은 Codex 0, Claude 0, Antigravity 0이다. 실행 계정 `puzzle`에서 Claude Pro 구독 로그인을 확인했다. 실제 구조화 출력·독립성·한도 동작의 실측은 대기 중이다.

## 저장소와 환경

- 시작 시 `pwd`와 `git rev-parse --show-toplevel` 모두 `/home/puzzle/work/repo/ThinkMesh`였다. `git status --short --branch`는 최초 커밋 없는 main, 로컬에서 origin/main 추적 참조 없음, 미추적 마스터 파일 1개였다. `git ls-files`에는 기존 추적 파일이 없었다. origin 이름만 확인했다. 원격의 실제 상태나 공개 여부는 조회하지 않았다.
- 기존 저장소용 AGENTS.md·CLAUDE.md·README.md는 없었다. 사용자 전달 지침을 반영했다. 지시서 2,099줄(170,259바이트)을 부록의 마지막 출처까지 읽고 보존 사본과 바이트 대조했다. Git 설정 `core.autocrlf=input`에서 두 원본 경로가 혼합 줄바꿈을 유지하도록 `.gitattributes`에 등록했다.
- Ubuntu 22.04.5 LTS x86_64, Linux 6.8.0-138-generic, 실행 사용자 puzzle (UID 1000). 최초 환경 조사 후 사용자가 이 계정을 지정했다. 개발 환경이 지정된 상시 운영 호스트인지는 미확인이다.
- Python 3.10.12 / sqlite3 모듈 SQLite 3.37.2 / jsonschema 3.2.0 / Git 2.34.1 / uv 0.13.7 / Node v26.12.0 / systemd 249 / bubblewrap 0.6.1. Python에서 pytest·pydantic은 미발견. Flutter SDK 캐시 메타데이터는 Flutter 3.50.1 / Dart 3.14.0을 표시했다. 앱 빌드나 systemd·sandbox 실증은 후속 단계다.

## 실제 CLI와 정책

위 개발 호스트에서 최초 점검은 03:59~04:11 KST, puzzle 프로필 확인은 10:57 KST이다. 아래 help 명령은 설치된 바이너리가 노출하는 옵션을 확인한 것이다. 버전·미로그인 확인·로컬 테스트의 실행 시각과 종료 코드는 [실행 기록](local-evidence.txt)에 있다.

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

`python3 -m unittest discover -s tests/phase0a -v`에서 **12/12 테스트 메서드 PASS** (10:58 KST 재실행). 아래 20회 시도와 오류 사례는 이 스위트에 포함된다. Mock의 CLI 버전은 이 저장소의 [fake_cli.py](../../tests/phase0a/fake_cli.py)이며 모델은 없다. [테스트 목록·실제 종료 코드](local-evidence.txt)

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

## 미실행과 재개 조건

| 실측 항목 | 상태 | 다음 증거 |
|---|---|---|
| puzzle 전용 프로필의 구독 인증·인증 저장 위치 | Claude 로그인 PASS, Codex BLOCKED | Claude 지정 경로의 파일 메타데이터 확인. Codex 로그인 후 저장 위치 확인, 계정별 데이터 사용 설정 확인 |
| P0-CL-1 / P0-CX-1 | BLOCKED, 각각 0/20 시도 | 각 정책·인증·예산 충족 후 실제 envelope/최종 응답을 오프라인 채점 |
| 실제 새 세션·미저장·이전 표식 비전파 | BLOCKED | 새 cwd·ID 쌍, 표식 대조, 저장 경로 메타데이터 |
| 실제 한도·만료 오류 | NOT_RUN | 자연 발생 시만 오류 코드와 조치 기록. 로그아웃 로컬 검사와 Mock 오류만 관측 |
| P0-CX-3 | BLOCKED, 0/7, 경과 0일 | D0 로그인, 실제 7일 경과와 일별 성공 |
| Antigravity | BLOCKED | D-1, 공식 서면 확인. 문의 초안만 작성 |

실제 모델·토큰·지연·구독 잔량은 미측정이다. 대상 계정의 파일·토큰 열람, 패키지 설치, 서비스·VPN 변경, 외부 문의 전송 또는 원격 Git 작업은 수행하지 않았다. [사용자 승인과 재개 명령](target.md)
