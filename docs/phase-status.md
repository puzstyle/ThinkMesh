# 개발 진행 상태

**2026-11-27 KST · 현재 Phase 0A · 판정 No-go(실제 Dual 보류)**

완료한 작업은 저장소/환경 조사, 마스터 보존, 공통 CLI 지침, 전체 단계·PoC·결정·위험 추적, 공식 정책 검토, 로컬 검증 도구와 테스트다. 로컬 테스트 12개 통과, 두 형식의 정상 시료 각각 20/20, 설치된 CLI의 빈 프로필 미로그인 판별 2/2를 확인했다. 실제 모델 요청 0회. Phase 0A 완료 조건은 열려 있다.

**실행 계정은 `puzzle`로 확정했다.** Claude Pro 전용 프로필의 구독 로그인을 12:00 KST에 확인했다. Claude 실측은 유료 초과 사용 설정 확인과 호출 예산 승인 대기 중이다. 계정별 데이터 설정은 P0-POL-4에 기록한다. Codex는 D-4 판단과 직접 로그인이 남았다. 이 조건을 충족한 Provider만 대상 절차에 따라 한 번씩 실측한다. 현재 Antigravity는 비활성이며, 0B 착수에는 별도 지시가 필요하다.

[실행 결과와 차단 항목](poc/phase-0a.md) · [정책 근거](poc/policy.md) · [대상 명령](poc/target.md) · [전체 43개 PoC](poc/matrix.md) · [결정 로그](decisions.md) · [위험 목록](risks.md)

| Phase | 상태 | 단계 종료 기준 |
|---|---|---|
| 0A | BLOCKED (로컬 준비 완료) | Codex·Claude 정책·실계정 인증, headless, 각각 실제 19/20 이상, 새 세션·오류 관측 범위, 7일 유지 기록. Google 독립 게이트. |
| 0B | NOT_RUN | 최소 ProcessRunner, fake CLI 취소·timeout 100회 잔존 0, 실제 허용 CLI의 입력/첨부·권한·동시성·선택 격리 검증 |
| 0C | NOT_RUN | 최소 검증 파이프라인, 자유/구조화 10문항, 한국어 claim 20문항, 단일 기준선 대비 가치 측정 |
| 1 | NOT_RUN | FastAPI 없는 Python 공통 엔진·평가 하네스, Mock 회귀 및 실 Dual, 동일 예산·동일 단일 Provider 파이프라인 비교 |
| 2 | NOT_RUN | FastAPI/SQLite WAL/outbox/TLS/첨부/복구/systemd, 장애 주입, SSE 1,000회 유실·중복 0, OUTCOME_UNKNOWN 별도 |
| 3 | NOT_RUN | 공통 Flutter·Ubuntu 기초, 실제 채팅·첨부·검증·재접속 |
| 4 | NOT_RUN | Fold7 LTE·기존 VPN·Local Proxy·SSE 10분 이상, 앱 복귀와 SnapSeek 동시 사용 |
| 5 | NOT_RUN | Windows·Ubuntu 실제 빌드/설치, Desktop 비교 레이아웃·복사 |
| 6 | NOT_RUN | Adaptive/Deep/Council 및 UI 개선, 사전 등록 지표 개선 |
| 7 | NOT_RUN | 보안 회귀, 72시간 안정성, 백업 복원 리허설 |
| 8 | NOT_RUN | Phase 7 이후 iOS 별도 승인 |
| 9 | NOT_RUN | MCP, 추가 입력·Provider·코드 실행 근거 등 기능별 승인과 보안 검증 |

## 인계 기록

| 날짜 | 변경 파일 | 검증과 판단 |
|---|---|---|
| 2026-11-27 | 루트 README·AGENTS·CLAUDE·Git 제외/원본 속성, docs/design·architecture·decisions·risks·phase-status·poc | 원문 SHA-256 일치, D-1~10·O-1~17 상태 기록. 실제 Dual과 조건부 Triple 보류. |
| 2026-11-27 | tools/phase0a의 스키마·판정기·빈 프로필 확인·단일 호출 스크립트·의존성 목록, tests/phase0a의 fake CLI·회귀 테스트 | unittest 11/11, 실제 미로그인 상태 2/2, Bash 문법·무승인 가드 확인. 실계정 경로 미실행. |
| 2026-11-27 10:58 KST | 사용자 결정 D-3, 공통 규칙·실행 스크립트·운영 절차·계정 회귀 테스트 갱신 | puzzle 프로필 2개 준비(0700), 공식 CLI 모두 미로그인. unittest 12/12 통과. 모델 호출 0회. |
| 2026-11-27 12:00 KST | Claude 공식 CLI 인증 재확인 | puzzle 전용 프로필·Claude Pro·구독 로그인 일치. 실측 0/20, 예산 대기. |
| 2026-11-27 18:56 KST | 0A 운영 호출 스크립트를 격리된 임시 홈과 두 fake CLI로 실행 | 각 CLI에서 정상 2회·한도 오류 1회, 중복 번호와 예산 밖 번호 차단. 회귀 12/12 통과, 실제 모델 호출 0회. |

새 측정에는 시각·환경·버전·실제/Mock·명령·기대와 관측·증거 경로를 남긴다. 승인 범위나 판정이 바뀌면 이 요약과 해당 PoC 행을 함께 갱신한다.
