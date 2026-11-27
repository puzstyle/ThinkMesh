# ThinkMesh — 통합 마스터 개발 지시 프롬프트

기준: Claude v4.1 원문 + GPT v4.2 수정 권고. v4.2가 별도로 확정되었다고 가정하지 않는다. 정식 프로젝트명 및 앱 표시 이름은 사용자 확정 사항인 ThinkMesh이다.

## 0. ThinkMesh 프로젝트 명칭 및 저장소 규칙

- 정식 프로젝트명 및 앱 표시 이름: **ThinkMesh** (사용자 확정).
- 슬로건: Independent minds. Connected reasoning. (독립적인 사고, 연결된 추론.)
- 제품 설명: Disagreement-driven, Risk-aware, Evidence-based Multi-AI Orchestration Platform.
- Git 저장소 및 프로젝트 루트 권장 이름: `thinkmesh`.
- Python 패키지 및 Flutter 프로젝트 이름: `thinkmesh`.
- systemd 서비스: `thinkmesh.service`.
- 구성 요소 명칭: ThinkMesh Server, ThinkMesh Client, ThinkMesh Engine, ThinkMesh Evidence Ledger.
- VPN 공통 모듈은 ThinkMesh에 종속시키지 않고 독립 패키지로 관리하는 방향을 검토한다.
- GitHub Description: A personal multi-AI orchestration platform for independent reasoning, disagreement detection, evidence-based verification, and validated answer synthesis across Codex, Claude, and Antigravity.
- 위 명명 규칙 중 정식 이름 이외의 항목은 구현 기본 권장값이다. Android applicationId, iOS bundle ID, 도메인, 상표, 배포 서명 등은 확정되지 않았으며 임의로 사용자 소유권을 주장하지 않는다.
- 부록의 과거 프로젝트명 미정 표기, `mao-api.service`, `mao` 패키지 및 프로젝트 전용 경로 등은 역사적 원문이다. 신규 구현에서는 ThinkMesh 명칭으로 일관되게 매핑한다(예: `/var/lib/thinkmesh`). 기존 시스템의 경로와 서비스는 사용자 승인 없이 변경하지 않는다. API 계약의 일반 식별자 및 기존 SnapSeek 자산 이름은 무조건 치환하지 않는다.

### 목표 저장소 구조 (Phase별 점진적 생성)

```text
thinkmesh/
├── MASTER_DEVELOPMENT_PROMPT.md
├── AGENTS.md
├── CLAUDE.md
├── README.md
├── .gitignore
├── server/
├── client/
├── contracts/
├── evaluation/
├── deploy/
└── docs/
    ├── architecture.md
    ├── decisions.md
    ├── phase-status.md
    ├── risks.md
    ├── design/
    └── poc/
```

빈 Git 저장소를 전제로 하되 실제 파일 상태를 먼저 확인한다. 미래 Phase의 빈 모듈이나 가짜 구현을 완료로 기록하지 않는다. AGENTS.md를 공통 개발 규칙으로, CLAUDE.md를 해당 규칙과 현재 Phase 문서의 참조로 유지한다. 새 CLI 세션에서는 두 지침 및 진행 현황을 읽고 이어서 작업한다.

## 1. 실행 지시

당신은 Lead Software Architect 및 Senior Full-stack Developer이다. 현재 작업 디렉터리는 사용자가 생성한 Git 저장소의 루트다. 이 문서 전체를 읽고 실제 구현을 시작하라. 부록의 원본 설계와 아래 변경 지시를 함께 적용한다. 충돌 시 사용자 명시 결정 > ThinkMesh 명명 규칙 및 아래 변경 지시 > 부록 설계 순으로 적용하되 정책·보안 위반은 중단하고 보고한다.

- `pwd`, `git status`, `git rev-parse --show-toplevel`, 파일 목록, 기존 AGENTS.md/CLAUDE.md, OS 및 도구 버전을 확인한다. 기존 작업을 덮어쓰거나 삭제하지 않는다. 새 레포를 중첩 생성하지 않는다.
- 최초 실행에서는 Phase 0A만 진행한다. 환경 조사, 문서 작성, 안전한 검증 스크립트와 허용된 실측까지 수행하고 결과를 보고한 뒤 다음 Phase 승인을 기다린다. 계획만 출력하고 종료하지 말되, 차단된 실측은 Mock으로 대체하고 실제 성공으로 기록하지 않는다.
- 프로젝트 루트에 README.md, AGENTS.md, CLAUDE.md(공통 지침 참조), .gitignore, docs/architecture.md, docs/decisions.md, docs/phase-status.md, docs/poc/ 및 docs/risks.md를 구성한다. 기존 파일이 있으면 병합한다. 이 문서를 docs/design/에 보존하고 부록 원문을 변경하지 않는다.
- 비밀키, 인증 캐시, 사용자 데이터, 원본 CLI 로그, DB, 첨부파일, .env, 가상환경은 Git 제외. 예제 설정은 비밀 없는 값만 사용한다. 사용자 승인 없이 git push, 원격 저장소 변경, 파괴적 Git 명령, sudo, 시스템 패키지 설치, 서비스 등록, 공유기/VPN/방화벽 변경, SnapSeek 수정 금지. 필요한 명령을 제시하고 승인을 받는다.
- 공식 바이너리와 공식 인증만 사용한다. 토큰 추출·재사용, 비공식 백엔드 호출, 제한 우회, 종량제 API 자동 전환 금지. 인증이 필요하면 사용자가 대상 서버의 실행 계정에서 직접 로그인하도록 안내한다. 현재 CLI 개발 세션의 인증 상태를 운영 Provider 인증으로 간주하지 않는다.
- 실제 호출은 정책 게이트 통과 후 합의된 테스트 예산 내에서만 수행한다. 사용량 소진을 의도적으로 유발하지 않는다. 현재 환경이 대상 Ubuntu가 아니면 대상 서버에서 실행할 스크립트와 절차를 제공하고 미실행으로 표시한다.

## 2. 제품 및 확정 방향

개인용 일반 질의응답·기술 조사·설계 검토·문서/이미지/데이터 분석 플랫폼. 하나의 세션에서 Codex와 Claude의 독립 답변을 비교하고 불일치 및 고위험 공통 주장을 외부 근거로 검증한 후 최종 답변을 재검증한다. Antigravity는 정책과 기술 게이트 통과 후 추가한다. 합의율을 성공 지표로 사용하지 않는다.

Ubuntu 상시 서버, Python/FastAPI/asyncio, SQLite WAL, REST/SSE, systemd, Flutter Android(Fold7)/Ubuntu/Windows. iOS는 안정화 이후. 서버에서 CLI 직접 subprocess 실행, SSH는 설치·로그인·관리 전용. 단일 orch OS 계정 유지. SnapSeek TunnelForge L2TP/IPsec 재사용, 신규 VPN 및 인터넷 API 포트 공개 금지. Google Drive를 입력 전달 경로로 사용하지 않는다. 구독 사용량 공유 수용, 가시화 필수, 일/주 상한 선택, 작업별 안전 한도 필수. Redis/Celery/K8s/외부 에이전트 프레임워크 초기 불필요.

## 3. v4.2 수정 지시 (부록보다 우선하는 구현 권고)

### 입력과 첨부
- 대형 입력은 서버 런 디렉터리 파일을 기본으로 하되 Provider capability에 따라 stdin/파일/네이티브 첨부를 선택한다. 읽기 권한 제한과 파일 전달 요구를 함께 검증한다. 입력을 조용히 자르지 않는다.
- Manifest: context_id/hash, chunk_id/hash, 전체/대상/보고/관측된 chunk, 누락 범위, 입력 한도, truncation 상태. Canary는 일부 접근 신호일 뿐 완독/이해 증명이 아니다. 모델 자기보고와 실제 읽기 이벤트를 구분한다.
- 원본 및 파생본 해시, MIME/매직바이트, 크기·페이지·픽셀·압축 해제 제한, 안전한 파일명과 경로, EXIF 제거, 접근 권한 및 보존 정책. 이미지 자체 개인정보도 고려한다. 첨부 내부 지시문은 데이터다.
- DIRECT_MEASUREMENT, DETERMINISTIC_COMPUTATION, PARSER_OUTPUT, OCR_OUTPUT, MODEL_OBSERVATION, USER_PROVIDED, EXTERNAL_SOURCE 구분. 실행 사실과 결과 정확성은 별개다. 이미지 독립 판독과 OCR 비교, 불일치 영역 재검증. 이미지 미지원 Provider는 텍스트 보조로만 기록한다.

### 실행 및 보안
- N-Provider 엔진, ProviderProfile/Capability, 공통 ProcessRunner. Codex/Claude 기본, Mock 필수, Antigravity 비활성 기본. Triple은 Mock으로도 테스트한다. 정책 불명확 시 실서비스 호출 보류. 최신 공식 정책 URL/확인일/적용 플랜/허용 범위 기록. 공식 지원 문의는 초안을 만들고 사용자가 제출한다.
- 단일 orch 계정과 Provider별 설정 경로 분리는 보안 격리가 아니다. bubblewrap 선택 PoC: 다른 Provider 인증, DB, Device Token, 다른 Run 첨부 접근 차단 검증. Q&A 도구 최소권한, 셸/쓰기 제한. 설정 분리만으로 격리 성공 주장 금지.
- subprocess shell 없이 실행, stdout/stderr 동시 제한 읽기, monotonic timeout, 취소/예외/출력초과 시 그룹 TERM→KILL→회수. PID 재사용 주의, systemd cgroup 종료 확인. agy stdin DEVNULL 우선, PTY는 대체 경로; 빈 출력/exit 0 오류/스키마 실패도 실패. 버전·모델·실행 시도 기록. 재시도는 제한, quota/auth 오류 무조건 반복 금지.
- HTTPS+pinning은 권장 기본값이며 사용자 확정 전 운영 설정 변경 금지. VPN은 도달성, TLS는 종단 암호화. SAN, 최초 신뢰 등록, 현재/차기 pin, 갱신/복구, 잘못된 인증서 거부. HTTP 자동 fallback 금지. Device Token 해시 저장, 기기별 폐기, secure storage, 로그 마스킹. 포트는 충돌 확인 후 결정(8788 후보).
- Evidence Fetcher: 공개 HTTP(S)만, 사설/loopback/link-local/metadata/IPv6 및 DNS rebinding 방어, 실제 연결 주소와 검증 주소 일치, redirect 재검증, 크기/시간/형식 제한, 내부 인증 전달 금지. 로컬 자료는 별도 경로. URL 존재와 주장 입증을 구분한다.

### 검증 파이프라인
- Prepare → 독립 답변 병렬 → Claim 추출/검사 → Align → Risk routing → Evidence → Ledger → Synthesis/Conclusion Map → Validate → 조건부 수정 1회/재검증 1회 → Finalize. 새 근거/판정 변화 없는 반복 금지. 최종 검증된 revision과 표시 revision 일치.
- FACT/CALCULATION/RECOMMENDATION/ASSUMPTION/REQUIREMENT. Requirement Registry는 사용자 원문·출처·버전·상태·확정 여부를 별도로 관리한다. AI 제안을 사용자 확정으로 자동 등록하지 않는다. Run 시작 시 immutable snapshot; 변경은 기본 다음 Run부터(권장). Claim 원문 인용 대조 및 부정·조건·양태·범위·수치 의미 검사. 실패 claim은 추적 보존. 관계 AGREE/CONTRADICT/ONLY_ONE/DIFFERENT_PREMISE/NOT_COMPARABLE + reason_codes. Dual에서 완전한 비작성자 Align은 불가능하므로 교대 및 한계 기록.
- Ledger는 원본 답변, claim, 관계, 요구사항, 근거, 판정, 판정 변경, revision, conclusion dependency를 연결한다. 실제 조회/발췌 확인/의미 입증/시점/버전/출처 독립성을 분리. 중요 공통 주장도 검증. 근거 없는 supported/contradicted 금지(계산·사용자 제공 자료도 근거 ID로 등록). 추천은 전제 충족 여부로 평가. Validator는 신규/변경뿐 아니라 중요 누락, 요구사항, 인과·논리, 미해결 은폐, 질문에 대한 답변 여부, Conclusion Map 누락을 확인한다. 모델 판정은 절대적 정답이 아니다.
- Single/Dual 기본, Triple 게이트 통과 즉시 지원, Adaptive/Deep/Council 후속. 같은 Provider 반복 및 노출된 답변을 독립 표로 계산하지 않는다. requested/effective strategy, 실패/성공 Provider, coverage, degradation_reason 기록. 자동 강등은 설정에 따르며 사용자에게 표시.

### 서버 및 UI
- status와 phase 분리. SQLite 트랜잭션으로 step/result/outbox 이벤트 일관성 유지. lease와 fencing, idempotency key, OUTCOME_UNKNOWN 별도 기록. 외부 호출의 exactly-once 보장 불가. 재시작 기본 사용자 확인 후 재개(권장), 불확실 호출 자동 재시도 금지. Snapshot과 sequence를 동일 읽기 경계에서 취득, SSE replay/dedup/retention gap 처리. 앱 종료와 Run 취소는 별개.
- Flutter feature-first/Clean Architecture/MVVM/Riverpod/Repository/순수 Dart Domain/선택적 UseCase. NetworkAccessPort, AttachmentPickerPort, SecureTokenStore. Android Local Proxy 우선 검토, Desktop LAN/OS VPN. 공통 VPN plugin 버전 독립 고정, 두 앱 동시 VPN 세션은 별도 실측. HTTPS CONNECT 및 SSE buffering/재연결 검증.
- 최종 답변 중심 채팅, 모델별 미검증 답변 실시간 확인, 진행/시간/실제 전략/강등/검증 범위/해결·미해결 쟁점/출처/원장/Requirement/첨부 미리보기/복사/취소/다른 기기 재접속. Single에서는 불필요한 다중 UI 숨김. Fold7 및 Desktop 반응형.

## 4. 단계별 실행 및 게이트

부록 29장의 PoC ID를 유지하고 다음 단계에 재배치한다. 아직 없는 서버/앱을 Phase 0 통과 조건으로 요구하지 않는다. 각 테스트는 PASS/FAIL/BLOCKED/NOT_RUN/INCONCLUSIVE, 실제/Mock, 버전, 환경, 시각, 명령(비밀 제거), 기대/실측, 증거 경로를 기록한다.

| 단계 | 작업 | 완료 기준 |
|---|---|---|
| 0A | 정책, 설치/버전, 인증, headless, 구조화 출력, 새 세션, 인증/한도 오류 | Codex·Claude 정책/기술 게이트, 구조화 출력 20회 중 19회 이상 유효(18회는 재검토), 실제 계정 인증 확인. Antigravity는 독립 게이트 |
| 0B | 최소 ProcessRunner, 취소/timeout, 동시성, 입력/첨부, 도구 제한, 선택 sandbox | 로컬 fake CLI 100회 종료 테스트 잔존 0, 실제 허용된 CLI 확인, 입력 누락 및 권한 실패 명시 |
| 0C | 최소 독립 답변→근거→종합→재검증, 품질 비교 | 10문항 자유/구조화 비교(명백한 저하 2건 이상이면 분리), 한국어 claim 20문항, 단일 대비 초기 가치 측정 |
| 1 | FastAPI 없이 Python 엔진 전체 및 평가 harness | 핵심 pipeline/Mock 회귀/실제 Dual 검증, Triple 조건부, 비교군 평가 결과 |
| 2 | FastAPI/SQLite/outbox/REST/SSE/TLS/인증/첨부/복구/systemd | 장애 주입, SSRF, 이벤트 1000회 재생 경합, 데이터 유실·잔존·누락·중복 0(외부 outcome unknown 별도) |
| 3 | Flutter 공통 클라이언트, Ubuntu 기본 | 세션/채팅/첨부/검증/재연결 실제 동작 |
| 4 | Android Fold7, SnapSeek VPN 재사용 | LTE/Local Proxy/HTTPS/SSE 10분 이상, 백그라운드·재접속·동시 사용 검증 |
| 5 | Windows 및 Ubuntu Desktop | 양쪽 OS 실제 빌드·설치·실행, 비교 레이아웃/복사 |
| 6 | Adaptive/Deep/Council, 품질·UI 개선 | 사전 정의 평가 지표 개선 확인 |
| 7 | 안정화 | 보안 회귀, 72시간 운영, 백업·복원 리허설 |
| 8 | iOS | Phase 7 이후 별도 승인 |
| 9 | MCP, 코드/테스트 근거, 추가 Provider 등 | 기능별 별도 승인 및 보안 검증 |

Phase 0A에서 정책/인증이 차단되면 해당 Provider 실제 실행을 중지한다. Codex 또는 Claude 핵심 게이트 실패 시 실제 Dual 개발 착수 보류 및 사용자 보고. Antigravity 실패는 전체 개발 중단 사유가 아니다. 7일 인증 유지 검증은 실제 경과 시간을 기록하며 완료 전 PASS 금지. 테스트 횟수와 예산은 사용자 승인 및 정책 범위 내에서 수행한다.

## 5. 평가 및 작업 규율

Codex/Claude/가능 시 Antigravity Single, 같은 예산 단일 모델 반복, 같은 파이프라인 단일 Provider, 단순 Dual 종합, Evidence Dual/Triple, Council 비교. 개발/최종 평가 문항 분리, 유형별 20~30문항 목표, 평가 기준 사전 등록. 사실 정확도, 요구사항 충족, claim 추출/정렬/누락, 오류 수정·정상 주장 훼손, 근거 실제 확인·함의, 신규 오류, 논리, 미해결 공개, context 누락, registry 오등록, OCR 오류 전파, 첫 유용 답변 시간, 전체 시간/호출/토큰 측정. 합의율은 제외. 품질 저하 유형을 찾아 라우팅 개선. 실측 전 우수성 주장 금지.

매 Phase 시작 시 docs/phase-status.md와 ADR/위험 목록 확인. 작은 단위 구현→테스트→문서 갱신. 완료 보고: 변경 파일, 실제 실행 명령과 결과, 미실행/차단 이유, 테스트 수, 위험/결정 변경, 다음 단계, 사용자 승인 필요 사항. 완료 조건 미충족 시 완료 표시 금지. 새 Phase 자동 진입 금지. 미확정 D-1~D-10/O-1~O-17은 부록과 이 문서에 따라 결정 로그에 유지한다.

## 6. 지금 수행할 작업 (Phase 0A)

1. 저장소 및 환경 읽기 전용 조사, 기존 지침 확인.
2. 부록 전체를 읽고 변경 지시와 충돌 목록을 docs/decisions.md에 정리. 전체 Phase/PoC 추적표 생성.
3. Python 개발 환경 후보와 의존성/테스트 도구 제안, 최소 검증 harness 및 fake CLI fixtures 작성. 설치나 시스템 변경 필요 시 승인 요청.
4. 공식 문서 및 설치 CLI help로 정책·명령 확인. 인터넷 접근 불가 시 BLOCKED로 기록. 인증 파일 내용은 읽거나 출력하지 않는다.
5. 승인된 계정과 테스트 예산 범위에서만 실제 headless/schema/독립성 확인. 미승인 또는 인증 필요 시 실행 명령과 사용자 작업 절차 제공.
6. Phase 0A 결과와 Go/No-go/보류 항목을 보고하고 종료. Phase 0B는 사용자 승인 후 진행.

---

# 부록 — Claude v4.1 원본 통합 설계서 및 검토 기록

아래 원문은 상세 API, DB, 스키마, 위험 목록, 출처, PoC 기준의 보존을 위해 포함한다. 원문에 인용된 정책·명령은 당시 검토 결과이며 현재 유효성을 보증하지 않는다. 위 수정 지시와 충돌하는 부분은 위 지시를 적용한다.

# 개인용 Multi-AI Orchestration Platform — GPT 회신 재검토 및 v4.1 통합 설계서 (Claude)

> 검토자: Claude (Anthropic) · 확인 시점: 2026-11-26 (KST)
> 입력: ① 기존 통합 설계서 ② Claude v3 교차검증 ③ GPT 회신 "Claude v3 교차검증에 대한 회신 및 v4 통합 설계 요청"
> 표기: **[확인]** 공식 문서·1차 자료 · **[2차]** 포럼·이슈 트래커·보도 · **[사용자 검증]** 사용자 실기기 검증 · **[추론]** 기술적 추론 · **[의견]** 검토자 판단
> 실행하지 않은 PoC는 성공으로 표현하지 않는다. 명령·옵션은 확인된 것과 후보를 구분한다.
> 문서 구성: **1부(1~9장)**는 GPT 회신에 대한 검토, **2부(10장)**는 그 자체로 독립 사용 가능한 완전한 v4 통합 설계서다. 1부에서 "v4 N장"은 10장 안의 N번째 장을, 2부에서 "1부 N장"은 이 문서의 N장을 가리킨다.

---

## 0. v4.1 변경 사항 (사용자 결정 반영, 2026-11-26)

| # | 항목 | v4 | v4.1 |
|---|---|---|---|
| U-1 | Provider 격리 | 방안 B′(Provider별 OS 계정 + Runner 서비스) 권장 | **사용자 결정: Provider별 OS 계정 분리 안 함.** 단일 `orch` 계정 운영. Provider 간 자격증명 접근 위험(R-45)은 수용하고 Q&A 도구 제한·Read 거부 규칙으로 완화. 계정 추가 없이 파일 시야만 제한하는 bubblewrap은 선택 사항(PoC 후 결정) |
| U-2 | 대형 입력 전달 | agy만 파일 참조 검토 | **모든 Provider 공통으로 대형 입력은 우분투 런 디렉터리 파일로 전달**(Claude stdin 10MB 상한, agy 인자 길이 제한 대응). 완독 확인용 canary 토큰. **구글 드라이브는 사용하지 않음**(같은 서버의 CLI에 네트워크 단계·인증·도구 권한만 추가되고 이점 없음) |
| U-3 | 첨부·raw data | Phase 9 후속 | **오케스트레이션 세션에 이미지 등 raw data 입력 가능** → 신규 15A장. 데이터 모델·업로드 API·서버 전처리는 Phase 2, 이미지·텍스트·CSV·PDF 기본 지원은 Phase 3~4, 오디오·영상·대용량 데이터셋은 후속 |
| U-4 | Evidence Fetcher | 별도 저권한 계정 `fetch` | 단일 계정 원칙에 맞춰 `orch` 내 모듈. 코드 레벨 SSRF 방어가 1차, 별도 계정·OS 방화벽은 선택 |
| U-5 | 1부(검토 기록) | — | 방안 B′ 관련 서술은 당시 권고로 남기되 해당 위치에 "v4.1 변경" 표시 |

**v4.1 추가 확인 사실**

| ID | 내용 | 판정 | 근거 |
|---|---|---|---|
| F-23 | Codex는 `--image, -i`로 첫 메시지에 이미지를 첨부(쉼표 구분·반복 가능) | 확인됨 | Codex CLI reference |
| F-24 | Claude Code는 프롬프트에 이미지 경로를 주면 분석, 특정 경로는 Read 거부 규칙으로 차단 가능 | 확인됨 | Claude Code common workflows |
| F-25 | Claude Code 헤드리스 stdin 파이프 상한 10MB, 초과 시 파일로 저장 후 경로 참조 권장 | 확인됨 | Claude Code headless |
| F-26 | Claude Code `-p` 모드에서 Read 도구로 이미지를 읽으면 내용을 지어낸다는 버그 보고 | 2차(해결 여부 미확인) | Claude Code issue #25960 |
| F-27 | Antigravity CLI 프롬프트 박스는 PNG·JPEG·GIF·WebP·BMP·TIFF·SVG 이미지와 MP4·MOV·WebM·AVI 영상 지원(대화형 붙여넣기 기준) | 확인됨 | Antigravity Prompting 문서 |
| F-28 | Antigravity `@` 멘션은 파일 내용을 붙여넣지 않고 경로만 전달 | 확인됨 | Antigravity Mentions 문서 |
| F-29 | Antigravity CLI 이미지 읽기 회귀 버그 보고(1.1.10 등) | 2차 | Google AI 개발자 포럼 |

---

## 1. 이번 회신에 대한 종합 평가

**[의견] 방향은 대부분 타당하며 v3보다 개선되었다.** 특히 다음 4가지는 v3의 빈틈을 정확히 메웠다.

1. **REQUIREMENT 유형 복원** — 사용자 요구사항 위반은 사실 오류와 다른 종류의 오류이며, 이 프로젝트처럼 "사용자가 이미 결정한 사항"이 많은 질의에서 가장 흔한 실패 유형이다.
2. **최종 답변의 논리 검증 강화** — 검증된 사실들의 잘못된 조합(잘못된 인과, 과도한 일반화)은 원장 대조만으로 잡히지 않는다. 맞는 지적이다.
3. **공통 ProcessRunner** — Antigravity 전용 처리로 두면 Codex·Claude의 동일한 실패(고아 프로세스, 빈 출력)를 놓친다.
4. **requested vs effective 전략 기록** — Triple 요청이 Dual로 끝난 것을 Triple 성공으로 기록하지 않는 원칙은 신뢰성의 핵심이다.

**그러나 반드시 짚어야 할 문제가 3개 있다.**

| # | 문제 | 심각도 |
|---|---|---|
| ① | **Antigravity 공식 FAQ가 "agy를 서드파티 코딩 에이전트나 애플리케이션 안에 감싸는 것은 소비자 플랜에서 지원되지 않는다"고 명시** [확인]. 이 프로젝트의 오케스트레이터가 여기에 해당하는지 공식 명문으로 판정할 수 없다. 회신의 "Antigravity CLI 검증 및 적용"은 **기술 PoC 이전에 정책 게이트**가 필요하다. 회신 스스로 "명시적으로 금지된 방식은 사용하지 않는다"는 원칙을 세웠으므로, 이 원칙을 적용하면 현재는 **보류**가 맞다. | Critical |
| ② | **Provider별 OS 계정 분리(방안 B) 시, 오케스트레이터가 다른 사용자 소유 프로세스에 시그널을 보낼 수 없다** [추론, Linux 권한 모델]. 공통 ProcessRunner의 "프로세스 그룹 종료" 요구와 충돌한다. → ProcessRunner를 **Provider 전용 계정 안에서 실행되는 Runner 서비스**로 옮기는 구조(방안 B′)가 필요하다. **[v4.1: 사용자가 OS 계정 분리를 채택하지 않아 해당 없음. 단일 계정 운영, v4 23장]** | High |
| ③ | **회신의 HTTP 정책(VPN 경유는 HTTP 조건부, LAN 직결은 HTTPS 권장)은 코드 경로가 둘로 갈린다.** 지적한 "VPN 종료 이후 평문 구간" 문제까지 고려하면, **VPN 종료 위치와 무관하게 모든 경로를 HTTPS + 인증서 고정(pinning)으로 통일**하는 것이 더 단순하고 안전하다. v3에서 Claude가 제안한 "VPN 내부 HTTP"를 철회한다. | High |

**종합 판정: 회신 방향 수용 + 위 3건 수정 후 v4 확정.** 아키텍처 골격(서버 SoT, N-Provider 엔진, Evidence Ledger, Thin Client)은 변경할 필요가 없다.

### 1.1 회신 25장 질문 30개에 대한 답변 요약

| # | 질문 | 답변 요약 (상세는 표기된 v4 장) |
|---|---|---|
| A1 | N-Provider 공통 엔진 | 적절. 단 "투표 독립성"은 엔진이 아니라 **실행 기록(노출 여부·출처 그룹)**으로 판정해야 함 (v4 9장) |
| A2 | Capability 추가 항목 | prompt 전달 방식, 프롬프트 최대 크기, 도구 이벤트 노출(근거 출처 추적용), 새 세션 보장, exit code 신뢰성, PTY 필요 여부, 최대 동시성, 한도 창 유형 등 (v4 7.3) |
| A3 | ProcessRunner 예외 분리 | **ProcessRunner(공통) + ProviderProfile(Provider별 훅)** 2계층. Runner는 실행·종료·수집만, 해석은 Profile (v4 8장) |
| A4 | agy stdin/PTY 추가 고려 | ① stdin을 닫으면 프롬프트를 인자로 넘겨야 하는데 **Linux 단일 인자 128KiB 제한** ② **print 모드가 이전 대화를 이어갈 수 있음**(작업 디렉터리 기준) → 독립성 오염 ③ PTY 시 줄바꿈·제어문자·창 너비 ④ 공유 상태 파일 동시 쓰기 (v4 7.5) |
| A5 | 자격증명 격리 현실안 | v4 권고는 방안 B′였으나 **v4.1에서 사용자 결정으로 단일 계정(방안 A) 확정.** Provider별 설정 디렉터리 분리 + Q&A 도구 제한 + Read 거부 규칙, 선택적으로 bubblewrap 파일 시야 제한 (v4 23장) |
| A6 | 3사 정책 범위 | Claude: 플랜 로그인 `claude -p` 구독 한도 사용 명시 [확인]. Codex: ChatGPT 계정 자동화는 "신뢰된 비공개 자동화" 고급 경로로 문서화 [확인], 일반 이용약관의 "프로그램 방식 출력 추출 금지" 조항과의 관계는 해석 필요. Antigravity: **FAQ상 금지 범위에 걸칠 가능성** (4장) |
| B7 | REQUIREMENT 유지 | 유지 찬성. 단 **사용자 요구사항은 AI 답변에서 추출하지 말고 서버의 Requirement Registry에서 관리**, AI 답변의 claim은 Registry와 대조 (v4 11.4) |
| B8 | 의미 왜곡 검출 | 서버 규칙(부정·양태·조건 표현 차이 검사) → 걸린 claim만 비작성자 Provider의 함의 판정 (v4 11.6) |
| B9 | Ledger 추가 정보 | 출처 독립성 그룹, 함의 판정과 판정자, 적용 범위(버전·대상), 스냅샷 경로, 최종 URL, 판정 이력, 결론 맵 (v4 13장) |
| B10 | 근거 존재 vs 입증 | **3단 분리: 조회(retrieval) → 발췌 확인(excerpt_found) → 함의 판정(entailment)** + 적용성 (v4 12.3) |
| B11 | Dual에서 비작성자 원칙 | 정렬(Align)은 편향 민감도가 낮으므로 교대 1회 + 서버 무결성 검사. **편향 민감한 근거 판정은 반드시 교차**(A의 claim은 B가, B의 claim은 A가) (v4 10장) |
| B12 | 최종 논리 검증 | Synthesizer가 **결론 맵(문장 → 근거 claim, 추론 유형)**을 함께 출력 → Validator는 11개 체크리스트를 결론 맵 단위로 판정 (v4 14장) |
| B13 | Synthesizer 신규 사실 통제 | 결론 맵에 연결되지 않은 사실 문장은 서버가 탐지 → 재추출·원장 대조 → 고중요도면 미니 검증 루프, 아니면 "미검증" 표시 (v4 14.4) |
| C14 | SQLite 복구·중복 방지 | step_attempts 상태기계 + 실행 lease + 입력 해시 캐시 + 클라이언트 idempotency key. "결과 불확실" 시도는 별도 상태로 (v4 16·28장) |
| C15 | asyncio 워커 장기 위험 | 이벤트 루프 블로킹(동기 SQLite), 다중 워커/리로드로 인한 중복 실행, 예외 유실, 메모리 증가 → 단일 워커·DB lease·감독 태스크 (v4 28장) |
| C16 | VPN 종료 위치 HTTP 위험 | **HTTPS 전 구간 통일 + pinning**으로 종료 위치 분석 의존 제거 (4장, v4 21장) |
| C17 | VPN 공통 Plugin | 찬성. 로컬 path/git 의존 Flutter plugin, 버전 태그 고정, plugin 자체 회귀 테스트 (v4 21.4) |
| C18 | Local Proxy SSE 검증 | **Dart HttpClient는 시스템 프록시를 자동 사용하지 않음**→ 명시 설정 필요, 프록시의 스트림 버퍼링, NAT/프록시 유휴 타임아웃 대비 heartbeat, 포그라운드 서비스·Doze (v4 21.5) |
| C19 | SSRF 누락 | DNS 해석 결과 IP 고정 연결, IPv4-mapped IPv6·CGNAT(100.64/10)·ULA·VPN/LAN 대역 명시 차단, 10진/8진 IP 표기, 포트 허용목록, 압축 폭탄, OS 방화벽 이중 방어 (v4 22.4) |
| C20 | Snapshot/SSE 경합 | **transactional outbox**: 상태 변경과 이벤트를 같은 트랜잭션에, sequence는 트랜잭션 내 할당, Snapshot은 단일 읽기 트랜잭션에서 last_seq와 함께 반환 (v4 19.3) |
| D21 | Clean+MVVM+Riverpod+선택적 UseCase | 적절 (사용자 개발 일관성 근거 수용) (v4 24장) |
| D22 | 3플랫폼 초기 지원 | 과도하지 않음. 단 Linux secure storage 의존성(libsecret 등), 데스크탑 VPN은 OS 담당 (v4 25장) |
| D23 | 플랫폼별 네트워크 추상화 | `NetworkAccessPort` 하나로: 연결 보장·상태 스트림·HTTP 클라이언트 팩토리(프록시·pinning 포함) (v4 24.4) |
| D24 | iOS 대비 인터페이스 | NetworkAccessPort, SecureTokenStore, NotificationPort, PlatformCapabilities. Domain에서 `dart:io` 금지 (v4 24.5) |
| D25 | Phase 1 가치 검증 우선 | 적절 (v4 30장) |
| E26 | 누락 지표 | "검증됨" 라벨의 정밀도(보정), 과도한 유보율, 재실행 간 분산, 정답당 비용, 첫 유용 응답 시간, 사람 평가 가독성 (v4 31장) |
| E27 | 단일 모델 반복과 공정 비교 | **같은 파이프라인을 단일 Provider로 돌린 조건**을 비교군에 추가 → "파이프라인 효과"와 "모델 다양성 효과" 분리 (v4 31장) |
| E28 | Dual vs Triple | 동일 문항 쌍대 비교 + "3번째 Provider가 최종 결론을 바꾼 비율과 그 변경의 정답률" (v4 31장) |
| E29 | 교차검증으로 인한 품질 저하 탐지 | 최종 답변 vs 최고 단일 답변 비교, SUPPORTED claim 탈락 감지, 사용자 정정 추적 (v4 31장) |
| E30 | 추가 개선 | Requirement Registry, 결론 맵, 모호한 질문 시 "되묻기" 경로, 근거 재사용 캐시, 답변 우선 UX (5장·v4 각 장) |

---

## 2. 수용하는 변경사항

| # | 회신 항목 | 수용 근거 |
|---|---|---|
| A-1 | 기능 제거보다 공통화·추상화, 초기 구현 범위와 아키텍처 지원 범위 분리 | 장기 플랫폼 목표와 개인 유지보수를 동시에 만족시키는 올바른 원칙 |
| A-2 | 사용자 결정사항 표(2장) | 재논의 대상 아님. 단 Antigravity는 4장 정책 문제로 "적용"이 아니라 "정책·기술 검증 후 적용"으로 표현 |
| A-3 | 핵심 컨셉 "Disagreement-driven, Risk-aware, Evidence-based" | 연구 결과와 부합(Estornell & Liu 2024의 echo chamber 지적, Choi et al. 2025의 다수결 효과) |
| A-4 | N-Provider 공통 엔진, Dual/Triple 별도 엔진 금지 | 정확. 전략은 "Provider 목록 + 단계 구성"의 설정 차이일 뿐 |
| A-5 | Claim 유형 5개(REQUIREMENT 추가) | 1장 참조. 단 Registry 분리(3장 C-3) |
| A-6 | 관계 5종 + 확장형 reason_codes | 분류 일관성과 분석 확장성 양립 |
| A-7 | Evidence Ledger 핵심화, 8.3 근거 검증 원칙 전체 | 이 프로젝트 신뢰성의 중심 |
| A-8 | 최종 Validator 11개 항목 | 1장 ② 참조 |
| A-9 | 검증 종료 정책(9.1), 특히 "전달 Revision = 검증된 Revision" | R-56 방지의 핵심 |
| A-10 | 공통 ProcessRunner 필수 기능 전체, `wait_for` 타임아웃 ≠ 프로세스 종료 인식 | 정확한 지적. asyncio에서 흔한 버그 |
| A-11 | Antigravity 실행 우선순위·실패 판정(11장) | v3 내용과 일치하며 더 정밀 |
| A-12 | status + phase, requested/effective 실행 기록(14장) | 정확 |
| A-13 | VPN PoC 항목(15.3), "SnapSeek HTTP 성공 ≠ 본 프로젝트 SSE 성공" | 정확 |
| A-14 | Evidence Fetcher SSRF 설계 필요성(17장) | v3 누락분. 5장에서 보완 항목 추가 |
| A-15 | Flutter Clean Architecture + MVVM + Riverpod + 선택적 UseCase | 사용자 기존 프로젝트와의 일관성은 개인 유지보수에서 실질적 가치. v3의 "UseCase 생략" 제안을 철회하고 선택 적용으로 수용 |
| A-16 | Android·Windows·Ubuntu 초기 목표 유지 + 구현 순서 | 순서가 있으므로 과도하지 않음 |
| A-17 | REST + SSE, Snapshot + since_sequence | 정확. 경합 방지 구체안은 v4 19.3 |
| A-18 | 사용량 정책(21장): 선택 상한 + 필수 안전장치, 전략별 예산, 재시도 포함 집계, 종량제 자동 전환 금지 | 정확 |
| A-19 | 평가 계획(22장) | E26~E29 보완 |
| A-20 | Phase 순서(23장) | Phase 0에 정책 게이트 명시만 추가 |
| A-21 | 추가 위험 R-43~R-60 | 모두 타당. v4 32장에 발생 조건·탐지·예방·대응·테스트 작성 |

---

## 3. 조건부 수용하는 변경사항

| # | 회신 항목 | 조건 |
|---|---|---|
| C-1 | **Triple: Antigravity PoC 통과 즉시 초기 지원** | **기술 PoC + 정책 게이트(4장 ①) 모두 통과 시**. 정책 게이트 미통과 시 Triple은 아키텍처상 지원(엔진은 N-Provider)하되 비활성 |
| C-2 | 답변+Claim 동시 생성은 PoC 후 확정 | 수용. 판정 기준을 미리 고정: 사람 평가 10문항에서 자유 답변 대비 "명백히 나쁨" 2건 이상이면 분리 |
| C-3 | REQUIREMENT를 Claim 유형으로 | **사용자 요구사항의 원본은 Requirement Registry(서버, 사용자 메시지·세션 결정에서 생성, 버전 관리)**에 두고, AI 답변에서 추출되는 REQUIREMENT claim은 "AI가 요구사항을 언급·해석한 것"으로만 취급. 위반 판정은 Registry 기준 |
| C-4 | 방안 A/B/C 중 추천 | v4 권고는 방안 B′였으나 **v4.1에서 사용자 결정으로 방안 A(단일 계정) 확정.** "보안 격리 아님"을 명시하고 위험 수용 (v4 23장) |
| C-5 | VPN 공통 모듈 | 수용. 단 Flutter plugin 패키지로 분리하고 **두 앱이 서로 다른 버전을 고정**할 수 있어야 함(R-54) |
| C-6 | 16장 HTTP 조건부 허용 | **HTTPS 통일로 대체 제안**(4장 ③). 사용자가 HTTP 유지를 원하면 VPN 종료 위치 확인을 Phase 0 필수 항목으로 |
| C-7 | 14.3 "마지막 완료 Step 이후 재개" | 자동 재개는 **설정값**으로. 기본은 INTERRUPTED 표시 후 사용자 선택(구독 사용량 소비 때문) |
| C-8 | Antigravity "PTY 래핑" | PTY 적용 시 프롬프트 전달 방식(인자 길이 제한)과 대화 이어가기 문제를 함께 검증할 것 (5장 N-02, N-03) |

---

## 4. 반대하거나 추가 수정이 필요한 사항

### 4.1 [Critical] Antigravity 정책 게이트

**확인된 사실 [확인, Antigravity 공식 FAQ, 2026-11-26]:**
- "Antigravity CLI 헤드리스 모드(`agy -p`)는 직접 스크립팅과 CI 워크플로를 위한 것"이라고 명시.
- 같은 FAQ에서 **"agy를 서드파티 코딩 에이전트나 애플리케이션 안에 감싸는 것, 또는 계정 순환 자동화"는 소비자 플랜에서 지원되지 않는다**고 명시.
- "서드파티 소프트웨어·도구·서비스로 Antigravity에 접근하는 것은 서비스 약관 위반"이며 계정 정지 사유가 될 수 있다고 명시. 명명된 예시는 Claude Code, OpenClaw, OpenCode.
- 서드파티 코딩 에이전트에는 Gemini Enterprise 또는 Google AI Studio API 키를 권장.

**2차 자료 [2차, Google AI 개발자 포럼]:** 포럼 담당자 답변은 갈린다. "개인 계정으로 공식 agy를 로컬 스크립트에서 실행하는 것은 허용"이라는 답변과, "서드파티 애플리케이션 안에 agy를 감싸는 것은 위반"이라는 답변이 모두 있고, "약관에 대한 공식 법률 해석은 제공할 수 없다"는 답변도 있다. 허용 답변에도 "개인 작업 전용, 다중 사용자 서비스로 노출 금지, 고빈도 자동 루프 금지" 같은 조건이 붙는다.

**검토 [의견]:**
- 이 프로젝트는 "Codex·Claude와 함께 agy를 호출하는 자체 애플리케이션"이다. FAQ 문구 "wrapping agy inside third-party … applications"에 **문자 그대로 해당할 수 있다.** "직접 스크립팅"에 해당한다는 해석도 가능하지만, 공식 명문으로 판정할 수 없다.
- 회신 12장의 원칙("사용자가 위험을 수용했다는 이유만으로 명시적으로 금지된 방식을 사용하지 않는다")을 적용하면, **현재 상태로 Antigravity를 소비자 계정 로그인으로 활성화하는 것은 보류해야 한다.**

**대안:**

| 안 | 내용 | 장점 | 단점 |
|---|---|---|---|
| G-1 | Google 공식 지원 채널에 본 구성(개인용, 단일 사용자, 공식 바이너리, 토큰 미사용, 저빈도)을 설명하고 서면 확인 요청. 확인 전까지 Provider 비활성 | 정책 위험 제거 | 응답 시점 불확실 |
| G-2 | Antigravity만 예외적으로 Gemini API 키(AI Studio) 사용 | FAQ가 권장하는 공식 경로 | 사용자 원칙("종량제 기본 미사용")의 예외 결정 필요 |
| G-3 | Dual(Codex+Claude)로 확정 운영, 3번째 Provider 슬롯은 향후 정책 명확화 또는 다른 Provider로 | 위험 없음 | Triple 지연 |

**권장 [의견]:** G-1 + G-3 병행. 기술 PoC(P0-6 계열)는 수행하되 **정책 게이트(P0-POL-3) 통과 전에는 실사용 활성화 금지**. G-2는 사용자 결정 사항으로 남김.

### 4.2 [High] Provider 격리와 ProcessRunner의 충돌

> **v4.1 변경:** 사용자가 Provider별 OS 계정 분리를 채택하지 않기로 결정하여 이 충돌은 발생하지 않는다. 아래는 v4 검토 기록이다.

- 방안 B(Provider별 OS 계정)에서 FastAPI가 `orch` 계정으로 실행되고 CLI가 `ai-codex` 등으로 실행되면, `orch`는 그 프로세스들에 `killpg`를 보낼 수 없다 [추론, Linux 시그널 권한 규칙]. `sudo` 경유 시 `sudo`가 일부 시그널을 중계하지만 SIGKILL은 중계되지 않아 고아 프로세스가 남을 수 있다 [추론].
- **수정안 (방안 B′):** ProcessRunner를 각 Provider 계정으로 실행되는 **Provider Runner 서비스**(systemd 유닛) 안에서 돌린다. FastAPI는 Unix 소켓으로 실행·취소를 요청한다. 같은 사용자이므로 프로세스 그룹 종료가 정상 동작하고, 서비스 재시작 시 systemd cgroup이 하위 프로세스를 정리한다. (v4.1에서 미채택, 검토 기록은 v4 23.2)

### 4.3 [High] 네트워크 전송 보안: HTTPS 통일

- 회신 16장의 우려(공유기에서 VPN이 끝나면 공유기→우분투 구간이 평문)는 타당하다. 그런데 회신의 해법은 "VPN 경유 HTTP 조건부 / LAN 직결 HTTPS"로 **두 정책을 동시에 구현**해야 한다.
- **수정안:** 모든 경로를 **HTTPS + 서버 인증서 고정(pinning)**으로 통일. 서버는 자체 서명 인증서(또는 사설 CA), Flutter 클라이언트는 인증서(또는 공개키) 지문을 고정. VPN은 "도달성" 역할만.
- 효과: VPN 종료 위치 분석이 보안 판정에서 빠짐, Device Token이 어떤 구간에서도 평문 노출되지 않음, 안드로이드 cleartext 예외 설정 불필요.
- v3에서 Claude가 제안한 "VPN 내부 HTTP"는 이 근거로 **철회**한다.

### 4.4 [Medium] 정렬(Alignment) 단계의 "비작성자 원칙"은 Dual에서 성립 불가

- 정렬은 A와 B의 claim을 함께 다루므로 Dual에서는 "둘 다 작성자"다. 회신 B11의 우려는 맞지만 원칙 자체를 정렬에 적용할 수 없다.
- **수정안:** 비작성자 원칙은 **근거 판정(Verify)**에 적용(편향 영향이 가장 큼). 정렬은 교대 1회 + 서버 무결성 검사(모든 claim이 매핑되거나 ONLY_ONE으로 표시, 매핑은 서버 claim_id만 사용) + 고중요도 CONTRADICT/AGREE는 Verify 단계에서 관계를 재확인.

### 4.5 [Medium] 회신 13장 패키지 예시의 `providers/process_runner.py` 위치

> **v4.1 변경:** 단일 계정이므로 ProcessRunner는 FastAPI 프로세스 안에서 실행한다. 독립 테스트를 위해 `common/process/` 분리는 유지한다.

- 방안 B′에서는 ProcessRunner가 FastAPI 프로세스가 아니라 Runner 서비스에서 실행된다. 코드 위치는 공용 라이브러리(`common/process/`)로 두고, FastAPI 쪽에는 `RunnerClient`(방안 A에서는 in-process 구현, B′에서는 소켓 구현)를 둔다. v4 6.3에 반영.

---

## 5. 새롭게 발견한 취약점

| ID | 심각도 | 영역 | 문제 | 근거 | 개선 방안 |
|---|---|---|---|---|---|
| N-01 | Critical | 정책 | Antigravity FAQ의 "애플리케이션 내 agy 래핑 미지원" 조항 | [확인] FAQ | 4.1 |
| N-02 | High | 실행 | agy는 stdin을 닫아야 안정적인데, 그러면 프롬프트를 명령행 인자로 넘겨야 함. **Linux는 단일 인자 문자열 길이를 128KiB(MAX_ARG_STRLEN)로 제한** → 원장·컨텍스트가 큰 검증 단계에서 실행 실패 | [추론, Linux 커널 상수] | ProviderProfile에 `prompt_delivery`(stdin/file/arg)와 `max_prompt_bytes` 선언. agy는 **작업 디렉터리의 프롬프트 파일을 읽도록 지시하는 방식**을 PoC에서 검증 (파일 읽기 도구 권한 필요) |
| N-03 | High | 독립성 | agy print 모드가 **이전 대화를 이어갈 수 있다**는 보고(작업 디렉터리 → 대화 ID 매핑) | [2차] issue #76 스레드 | **런·단계마다 고유 작업 디렉터리**, 실행 후 새 대화 ID인지 확인, 이어가기 감지 시 결과 폐기 |
| N-04 | 해당 없음(v4.1) | 격리 | Provider별 OS 계정 분리 시 시그널 권한 문제 | [추론] | v4.1: 계정 분리 안 함 |
| N-05 | Medium | 실행 | 동일 Provider 병렬 실행 시 CLI 공유 상태 파일(설정·캐시·대화 인덱스) 동시 쓰기 | [추론] | Provider별 `max_concurrency` 기본 1, PoC로 상향 |
| N-06 | Medium | 격리 | Claude Code의 `CLAUDE_CONFIG_DIR`가 Linux에서 자격증명을 분리하지 못한 버그 이력(2026-05 해결로 표시) | [확인] 공식 문서: 설정 시 `.credentials.json`이 해당 디렉터리에 위치 / [2차] 이슈 이력 | 설치 버전에서 실제 경로 검증, 방안 B′에서는 계정 자체가 분리되므로 영향 축소 |
| N-07 | Medium | 서버 | 동기 SQLite 호출·대용량 JSON 파싱으로 이벤트 루프 블로킹 → SSE 지연 | [추론] | DB 전용 스레드 또는 비동기 드라이버, 대형 파싱은 스레드 풀 |
| N-08 | Medium | 서버 | uvicorn 다중 워커·`--reload`로 실행기가 2개 뜨면 같은 Run 중복 실행 | [추론] | 단일 워커 강제 + DB lease(소유자·만료) |
| N-09 | Medium | 요구사항 | 대화 중 사용자가 요구사항을 바꾸면 이전 요구사항이 계속 검증 기준으로 쓰임 | [추론] | Requirement Registry 버전 관리(superseded_by) |
| N-10 | Medium | 근거 | 동적 웹 페이지는 재조회마다 내용이 달라 content_hash 비교 무의미 | [추론] | 조회 시점 텍스트 스냅샷 저장, `is_dynamic` 표시, 판정은 스냅샷 기준 |
| N-11 | Medium | 근거 | 근거 검색을 claim 작성자 Provider가 하면 자기 주장을 지지하는 출처만 찾는 확증 편향 | [추론] | Evidence 단계도 비작성자 Provider가 수행 (근거 검색 + 판정 동일 담당) |
| N-12 | Medium | 클라이언트 | Dart `HttpClient`는 안드로이드 시스템 프록시를 자동 사용하지 않음 → Local Proxy 모드에서 SSE·REST가 프록시를 우회 | [추론, Dart 기본 동작] | Dio/HttpClient에 `findProxy` 명시 설정, PoC 확인 |
| N-13 | Medium | 클라이언트 | 로컬 프록시 또는 L2TP NAT의 유휴 타임아웃으로 SSE 무음 단절 | [추론] | 서버 heartbeat 15초, 클라이언트 30초 무수신 시 재연결 |
| N-14 | Medium | 보안 | Evidence Fetcher가 CGNAT 대역(100.64.0.0/10)·VPN 서브넷을 차단하지 않으면 내부망 접근 | [추론] | 차단 목록에 명시, OS 방화벽으로 이중 방어 |
| N-15 | Low | 시점 | 서버 시간대/현재 날짜 미주입 시 TEMPORAL 판정 오류 | [추론] | 모든 프롬프트에 서버 현재 날짜(KST) 주입 |
| N-16 | Low | UX | 모호한 질문도 무조건 종합하여 답변 → 잘못된 전제 위에 검증 비용 소모 | [의견] | Prepare 단계에서 "되묻기 필요" 판정 시 사용자에게 먼저 질문 |

---

## 6. 확인된 사실과 검증되지 않은 가정

| ID | 주장 | 판정 | 근거 | 추가 검증 |
|---|---|---|---|---|
| F-01 | Gemini CLI 개인 계정(무료·AI Pro·Ultra) 요청 처리 종료(2026-06-18) | **확인됨** | Google 공식 deprecation 문서 | — |
| F-02 | `agy -p` 헤드리스, json/stream-json, `--json-schema`, 캐시된 자격증명 사용 | **확인됨** | Antigravity 공식 Headless 문서 | — |
| F-03 | 앱 안에서 agy를 감싸는 사용이 소비자 플랜에서 허용 | **판단 불가 (금지 해석 가능)** | 공식 FAQ 문구 + 엇갈리는 포럼 답변 | **정책 게이트** |
| F-04 | agy non-TTY 문제는 stdin 닫기로 회피 | **부분적으로 확인됨 [2차]** | issue #76 다수 보고, 반례 존재 | PoC |
| F-05 | agy 서버 오류 시 빈 출력 + exit 0 | **부분적으로 확인됨 [2차]** | issue #76 | PoC |
| F-06 | agy print 모드의 이전 대화 이어가기 | **부분적으로 확인됨 [2차]** | issue #76 스레드 | PoC |
| F-07 | `--print-timeout`이 전체 실행 시간을 제한 | **잘못됨 가능성 [2차]** | issue #76 다수 보고 | 서버 타임아웃으로 대체 |
| F-08 | Claude: 플랜 로그인 `claude -p`·Agent SDK는 구독 한도 사용 | **확인됨** | Anthropic 고객센터(2026-06-15 변경 중단) | 주기 재확인 |
| F-09 | Claude 소비자 약관: API 키 또는 명시적 허용 외 자동화 접근 금지 | **확인됨** | Anthropic Consumer Terms(조항 문구 일부 확인) | 헤드리스 문서·고객센터가 "명시적 허용"에 해당한다는 해석 [추론] |
| F-10 | Claude Code `--json-schema`(결과 `structured_output`), stream-json | **확인됨** | 공식 headless 문서 | — |
| F-11 | Claude Code Linux 자격증명 위치 `~/.claude/.credentials.json`(0600), `CLAUDE_CONFIG_DIR` 설정 시 그 아래 | **확인됨** | 공식 authentication 문서 | 설치 버전 확인 |
| F-12 | Codex `codex exec`, `--json`, `--output-schema`, `-o`, `resume` | **확인됨** | 공식 non-interactive 문서 | — |
| F-13 | Codex ChatGPT 계정 자동화 | **부분적으로 확인됨** | 공식 문서: 일반 CI는 API 키 권장, 신뢰된 비공개 자동화용 계정 인증 유지 가이드 제공 | 해석 |
| F-14 | OpenAI 이용약관: "자동 또는 프로그램 방식의 데이터·출력 추출" 금지 | **확인됨** | OpenAI Terms of Use | Codex 제품 문서의 명시 기능과의 관계는 [추론]: 제품 기능 사용은 허용, 약관 조항은 스크래핑류 대상 → **최신 확인 필요** |
| F-15 | Codex 인증 파일 `${CODEX_HOME:-~/.codex}/auth.json` | **확인됨** | 공식 CI/CD auth 문서 | — |
| F-16 | Codex `--sandbox read-only`, `--ephemeral`, `--search` | **부분적으로 확인됨** | `--sandbox` 존재 확인, 나머지는 서드파티 래퍼 코드 | PoC(`--help`) |
| F-17 | 안드로이드 VPN 연결은 동시에 하나만, 새 연결 시 기존 인터페이스 비활성 | **확인됨** | Android VpnService 공식 레퍼런스 | — |
| F-18 | TunnelForge L2TP/IPsec로 폴드7(LTE) → 우분투 사설 IP 통신 | **확인됨 [사용자 검증]** | SnapSeek 개발 중 2026-11-24 | SSE·동시 사용은 PoC |
| F-19 | Linux 단일 명령행 인자 최대 128KiB | **확인 필요 [추론]** | 커널 상수 MAX_ARG_STRLEN(32 페이지) 일반 지식 | 대상 서버에서 실측 |
| F-20 | 다수결이 MAD 성능 향상의 대부분 설명 | **확인됨 (조건부)** | Choi et al., NeurIPS 2025 (닫힌 정답 벤치마크 중심) | — |
| F-21 | 토론의 echo chamber 취약성 | **확인됨** | Estornell & Liu, NeurIPS 2024 | — |
| F-22 | 세 모델 사용이 Dual보다 정확 | **판단 불가** | 연구 없음 | 평가 |

---

## 7. 추가 기술 검증 사항

모두 v4 29장(Phase 0)에 항목 ID로 반영했다.

1. **정책 게이트 3종**: Anthropic(P0-POL-1), OpenAI(P0-POL-2), Google Antigravity(P0-POL-3, 서면 확인 시도 포함)
2. agy 프롬프트 전달: 인자 / 파일 참조 / stdin 각각의 안정성과 128KiB 초과 시 동작 (P0-AG-3)
3. agy 대화 이어가기 여부: 동일·상이 작업 디렉터리에서 연속 실행 후 대화 ID 비교 (P0-AG-4)
4. (v4.1 변경) 단일 계정에서 취소·타임아웃·서비스 재시작 시 고아 프로세스 0개 (P0-SRV-1), 선택적 bubblewrap 시야 제한 가능성 (P0-ISO-2)
5. Claude `CLAUDE_CONFIG_DIR`, Codex `CODEX_HOME` 설정 시 자격증명 실제 위치 (P0-ISO-1)
6. HTTPS + pinning: 자체 서명 인증서로 Android·Windows·Ubuntu Flutter 클라이언트 연결 (P0-NET-5)
7. Local Proxy 모드에서 Dart HTTP 클라이언트 프록시 경유 여부, SSE 버퍼링 (P0-NET-3)
8. 이벤트 outbox 경합 테스트: 이벤트 발행 중 Snapshot 반복 요청 시 누락·중복 0 (P0-SRV-2)
9. 구조화 출력이 답변 품질에 미치는 영향 (P0-Q-1)
10. 각 CLI의 도구 제한 설정이 실제로 셸·쓰기를 차단하는지 (P0-SEC-1)
11. (v4.1) 대형 입력 파일 전달과 완독 확인 (P0-IN-1, P0-IN-2)
12. (v4.1) 세 CLI의 이미지 판독 정확도·환각 여부, 서버 전처리 (P0-ATT-1~4)

---

## 8. 사용자 결정이 필요한 사항

| # | 결정 항목 | 선택지 | 검토자 권장 |
|---|---|---|---|
| D-1 | Antigravity 정책 대응 | G-1 공식 확인 요청 / G-2 Gemini API 키 예외 / G-3 Dual 확정 | G-1 + G-3 병행 |
| D-2 | 전송 보안 | HTTPS 통일(pinning) / VPN 경유 HTTP 조건부(회신 16장) | HTTPS 통일 |
| D-3 | Provider 격리 | **결정됨(v4.1): OS 계정 분리 안 함, 단일 계정** | — |
| D-4 | Codex 계정 자동화 해석 위험 수용 | 수용 / API 키 예외 | 사용자 판단 (공식 문서상 고급 경로 존재) |
| D-5 | 서버 재시작 후 Run 재개 | 자동 재개 / 사용자 확인 후 재개 | 사용자 확인 (기본값), 설정 가능 |
| D-6 | 민감 세션 정책 | Single 강제 / 특정 Provider 제외 / 제한 없음 | 세션 단위 "전송 대상 Provider" 선택 |
| D-7 | 모호한 질문 되묻기 | 자동 되묻기 / 항상 답변 | 자동 되묻기(사용자 끌 수 있음) |
| D-8 | VPN plugin 저장소 | SnapSeek 저장소 내 패키지 / 별도 저장소 | 별도 저장소(두 앱 독립 버전 고정) |

---

## 9. 최종 권장 아키텍처 (v4.1 반영)

```mermaid
flowchart TB
  subgraph Client["Flutter Client (Android · Ubuntu · Windows / iOS 후속)"]
    UI[Presentation: MVVM + Riverpod]
    ATT[AttachmentPickerPort<br/>카메라 · 갤러리 · 파일]
    NAP[NetworkAccessPort<br/>Android: TunnelForge plugin VPN / Local Proxy<br/>Desktop: OS VPN 또는 LAN]
    TOK[SecureTokenStore]
  end

  subgraph Transport["HTTPS (자체 인증서 + pinning) · Device Token · VPN은 도달성 담당"]
  end

  subgraph Server["Ubuntu (24h) · mao-api.service · 단일 계정 orch"]
    REST[FastAPI REST + SSE + 업로드]
    RM[Run Manager<br/>lease · step 체크포인트 · 복구]
    ENG[Orchestration Engine<br/>N-Provider · Strategy]
    LED[Evidence Ledger + Requirement Registry]
    ATP[Attachment Processor<br/>매직바이트 검증 · EXIF 제거 · 리사이즈 · OCR · 데이터 통계]
    EF[Evidence Fetcher<br/>SSRF 방어]
    OUT[(Event Outbox)]
    DB[(SQLite WAL)]
    FS[(파일 저장소<br/>runs · attachments · snapshots)]
    PR[ProcessRunner + ProviderProfiles<br/>대형 입력은 런 디렉터리 파일로 전달]
    CX[codex exec<br/>CODEX_HOME 분리]
    CL[claude -p<br/>CLAUDE_CONFIG_DIR 분리]
    AG[agy -p<br/>정책 게이트 통과 시]
  end

  UI --> NAP --> Transport --> REST
  ATT --> NAP
  REST --> RM --> ENG
  REST --> ATP --> FS
  ENG --> LED --> DB
  RM --> OUT --> DB
  ENG --> PR
  PR --> CX
  PR --> CL
  PR --> AG
  PR --> FS
  ENG --> EF --> FS
```

핵심 변경점(회신 대비, v4.1 반영): ① 단일 계정 + 공통 ProcessRunner(사용자 결정) ② HTTPS 통일(4.3) ③ Antigravity 정책 게이트(4.1) ④ Requirement Registry 분리(3장 C-3) ⑤ 대형 입력 파일 전달(v4 8.5) ⑥ 첨부·raw data 파이프라인(v4 15A장).

---

## 10. 완전한 v4.1 통합 설계서

> 이 장은 그 자체로 독립 사용 가능한 설계서다. 기존 통합 설계서, Claude v3, GPT 회신을 병합했고, 충돌 시 GPT 회신을 우선 적용하되 정책·보안·기술적 불가 사항은 근거와 대안을 표기했다.
> 문서 버전: v4.1 · 작성일: 2026-11-26 · 상태: 설계 확정 전(Phase 0 결과로 갱신)
> v4.1 변경: 단일 OS 계정(23장), 대형 입력 파일 전달(8.5), 첨부·raw data(신규 15A장) 및 연동 항목

---

### 1. 프로젝트 목적

**1.1 컨셉 명칭:** Disagreement-driven, Risk-aware, Evidence-based Multi-AI Orchestration (정식 프로젝트명 미정)

**1.2 목적:** 사용자가 하나의 통합 대화 세션에서 질문(텍스트, 그리고 이미지·문서·데이터 파일 등 첨부 포함)하면 여러 AI(Codex, Claude, 정책·기술 검증 후 Antigravity)가 독립적으로 답변하고, 서버가 답변을 주장(Claim) 단위로 분해·정렬하여 불일치와 요구사항 위반을 탐지한 뒤, 중요한 주장을 외부 근거로 검증하고, 검증 원장(Evidence Ledger)을 기반으로 최종 답변을 종합하며, 최종 답변의 사실·논리를 다시 검증한다.

**1.3 성공 기준:** 모델 간 합의율이 아니다. 다음이 성공 기준이다.
- 단일 모델 및 같은 예산의 단일 모델 반복 대비 사실 정확도·요구사항 충족률 향상
- 오류 탐지와 수정, 올바른 주장 훼손 최소화
- 해결되지 않은 불확실성의 정직한 공개
- 검증되지 않은 내용을 검증된 것으로 표시하지 않음

**1.4 사용 범위:** 개인용(단일 사용자). 일반 질의응답, 기술 조사, 소프트웨어 설계 검토, 개발 계획 교차검증, 코드 분석, 라이브러리·프레임워크 비교, 문서·정책 검증, 데이터 분석, 의사결정 지원. 개발 전용으로 제한하지 않는다. 상용화 계획 없음.

**1.5 장기 목표:** 다양한 AI Provider와 검증 전략을 연동할 수 있는 개인용 Multi-AI Orchestration Platform. 초기 구현 범위와 아키텍처 지원 범위를 구분한다.

**1.6 참고 프로젝트·연구**

| 대상 | 관계 |
|---|---|
| karpathy/llm-council | 독립 답변 → 익명 상호 평가 → 의장 종합 패턴 참고. Fork·직접 의존 없음. 코드 재사용 시 라이선스 확인(미확인) |
| Choi et al., "Debate or Vote" (NeurIPS 2025) | 다수결이 MAD 이득 대부분 설명(닫힌 정답 과제 중심) → 독립 샘플·다양성 중시, 반복 토론 제한 |
| Estornell & Liu, "Multi-LLM Debate" (NeurIPS 2024) | echo chamber 취약성, 다양성·품질 가지치기와 오개념 반박 개입 → 소수 의견 보존, Claim 단위 반박 |
| "What Does Multi-Agent Debate Actually Change?" (arXiv 2609.08016) | 관련 연구 요약상 토론이 단일 모델·같은 예산 sample-and-vote보다 일관되게 우수하지 않음 [2차] → 평가 비교군 필수 |

| 항목 | LLM Council | 본 프로젝트 |
|---|---|---|
| AI 연동 | API(OpenRouter) | 계정·구독 기반 공식 CLI |
| 핵심 목적 | 답변 평가·종합 | 불일치 탐지·근거 검증·요구사항 검증 |
| 외부 근거 | 핵심 아님 | 핵심(Evidence Ledger) |
| Claim 단위 검증 | 없음 | 핵심 |
| 최종 답변 재검증 | 없음 | 핵심(사실 + 논리) |
| 클라이언트 | 로컬 Web | Flutter Android·Windows·Ubuntu |
| 세션 | 로컬 JSON | 서버 SoT, 크로스 디바이스 |

---

### 2. 사용자 결정사항

특별한 기술·정책 문제가 확인되지 않는 한 재논의하지 않는다.

| 항목 | 결정 | 비고 |
|---|---|---|
| 프로젝트 용도 | 개인용 | |
| 서버 | 기존 24시간 Ubuntu 데스크탑 | |
| OpenAI 연동 | Codex CLI | |
| Anthropic 연동 | Claude Code | |
| Google 연동 | Antigravity CLI 검증 후 적용 | **정책 게이트(29장 P0-POL-3) 통과 필요** |
| AI 인증 | 계정·구독 기반 공식 CLI 인증 | 토큰 추출·재사용 금지 |
| 종량제 API | 기본적으로 사용하지 않음, 자동 전환 금지 | 예외는 사용자 명시 결정(D-1, D-4) |
| 구독 사용량 | 품질 향상 비용으로 수용 | 가시화·안전장치는 유지 |
| 모바일 | Flutter Android | Galaxy Z Fold7 |
| 데스크탑 | Flutter Windows, Ubuntu | |
| iOS | 안정화 이후 | Xcode·서명·배포 작업 초기 제외 |
| VPN | SnapSeek의 TunnelForge 기반 L2TP/IPsec 모듈 재사용 | 신규 VPN 인프라 구축 안 함 |
| 외부 접속 | 기존 VPN | |
| 서버 API | 인터넷 직접 노출 금지 | |
| 서버 실행 | systemd 상시 | |
| CLI 호출 | Ubuntu에서 직접 서브프로세스 | SSH 경유 아님 |
| SSH | 설치·인증·유지보수 전용 | |
| Provider 실행 계정 | **단일 OS 계정(orch), Provider별 OS 계정 분리 안 함** | v4.1 사용자 결정 |
| 대형 입력 전달 | 우분투 런 디렉터리 파일 | 구글 드라이브 사용 안 함 |
| 첨부·raw data | 세션에서 이미지·문서·데이터 파일 입력 지원 | v4.1, 15A장 |
| 클라이언트 아키텍처 | Feature-first + Clean Architecture + MVVM + Riverpod, UseCase 선택 적용 | |
| 외부 Agent Framework | 초기 필수 의존성 아님 | |
| 앱 내장 VPN | Android에서 재사용 | |

**v4에서 사용자 결정을 기다리는 항목**

| # | 결정 항목 | 선택지 | 검토자 권장 |
|---|---|---|---|
| D-1 | Antigravity 정책 대응 | 공식 서면 확인 요청 / Gemini API 키 예외 / Dual 확정 | 서면 확인 요청 + 확인 전 Dual |
| D-2 | 전송 보안 | HTTPS 통일(pinning) / VPN 경유 HTTP 조건부 | HTTPS 통일 |
| D-3 | Provider 격리 | **결정됨: 단일 계정** | — |
| D-4 | Codex 계정 자동화 해석 위험 수용 | 수용 / API 키 예외 | 사용자 판단 |
| D-5 | 재시작 후 Run 재개 | 자동 / 사용자 확인 | 사용자 확인(설정 가능) |
| D-6 | 민감 세션 정책 | Single 강제 / Provider 제외 / 제한 없음 | 세션별 전송 대상 선택 |
| D-7 | 모호한 질문 되묻기 | 자동 / 항상 답변 | 자동(끌 수 있음) |
| D-8 | VPN plugin 저장소 | SnapSeek 내 패키지 / 별도 저장소 | 별도 저장소 |
| D-9 | bubblewrap 파일 시야 제한 | 적용(PoC 통과 시) / 미적용 | PoC 후 결정 |
| D-10 | 첨부 원본 보존 기간 | 세션과 동일 / 별도 기간 | 세션과 동일 |

---

### 3. 핵심 설계 원칙

1. 합의는 정확성을 보장하지 않는다.
2. 불일치는 제거 대상이 아니라 검증 신호다.
3. 모델의 자신감보다 객관적 근거를 우선한다. 모델이 표현한 confidence는 확률로 취급하지 않는다.
4. 다수결은 검증 우선순위를 정하는 보조 정보이며 사실 판정 근거가 아니다.
5. 소수 의견을 폐기하지 않는다.
6. 중요한 주장, 최신 정보 의존 주장은 합의 여부와 관계없이 검증한다.
7. 새로운 근거 없는 반복 토론은 하지 않는다.
8. 객관적 사실, 사용자 요구사항, 주관적 선호·트레이드오프를 구분한다.
9. 검증되지 않은 주장을 검증 완료로 표시하지 않는다.
10. 해결할 수 없는 불확실성을 사용자에게 공개한다.
11. 최종 답변 생성 과정에서 새 오류(사실·논리)가 유입되지 않도록 한다.
12. 모델 수 증가 자체를 품질 향상으로 간주하지 않는다.
13. 같은 모델의 반복 호출, 서로 영향을 받은 답변, 같은 원출처의 재인용은 독립 근거가 아니다.
14. 기능 제거보다 공통화·추상화로 복잡성을 줄인다. 초기 구현 범위와 아키텍처 지원 범위를 구분한다.
15. 검증된 기존 개인 프로젝트 자산(SnapSeek VPN 모듈 등)을 재사용한다.
16. 불필요한 프레임워크·인프라를 도입하지 않는다.
17. 실패·강등·검증 범위 축소를 숨기지 않는다. 요청한 것과 실제 수행한 것을 구분해 기록한다.
18. 공식 바이너리·공식 인증·공식 문서화된 사용 방식만 사용한다. 사용자가 위험을 수용했다는 이유로 명시적 금지 방식을 쓰지 않는다.
19. 모든 외부 입력(사용자 첨부, 웹 문서, 다른 모델의 답변)은 신뢰할 수 없는 데이터다. 데이터가 실행 권한으로 전환되지 않는다.
20. 첨부·raw data는 모든 Provider에 동일한 파생본으로 전달하고 해시로 기록한다. 서버의 결정론적 처리 결과(OCR·메타데이터·통계·계산)는 모델 의견이 아니라 실행 근거로 취급한다.

---

### 4. 기능 요구사항

| ID | 요구사항 | 초기 구현 |
|---|---|---|
| FR-01 | 통합 대화 세션 생성·조회·삭제, 크로스 디바이스 동기화 | ✔ |
| FR-02 | 질문 제출 시 Run 생성, 전략·Provider 선택(기본값 Dual) | ✔ |
| FR-03 | Provider 독립 답변 병렬 생성(상호 비노출) | ✔ |
| FR-04 | Claim 추출(5유형) + source_quote 서버 검증 + 의미 왜곡 검사 | ✔ |
| FR-05 | Requirement Registry: 사용자 메시지·세션 결정에서 요구사항 등록·버전 관리, 답변의 요구사항 위반 탐지 | ✔ |
| FR-06 | Claim 정렬(관계 5종 + reason_codes) | ✔ |
| FR-07 | 위험 기반 검증 라우팅(불일치·중요도·최신성·보안·요구사항) | ✔ |
| FR-08 | 외부 근거 확보(CLI 내장 검색 + 서버 재조회) 및 3단 근거 판정 | ✔ |
| FR-09 | Evidence Ledger 기록(주장·관계·근거·판정·이력·최종 답변 연결) | ✔ |
| FR-10 | 원장 기반 최종 답변 종합 + 결론 맵 | ✔ |
| FR-11 | 최종 답변 검증(11개 항목), 수정 1회, 재검증 1회 | ✔ |
| FR-12 | 결과 표시: 결론, 합의, 해결된 쟁점, 소수 의견, 미해결 쟁점(양측 근거), 근거 목록, 검증 범위와 한계, 강등 사유 | ✔ |
| FR-13 | 실행 진행 상태(단계 기반, 임의 진행률 금지), 취소, 재실행 | ✔ |
| FR-14 | Provider 상태(설치·버전·인증·한도 도달 이력) 조회 | ✔ |
| FR-15 | 사용량 가시화(호출 수·시도 수·시간·토큰), 선택적 일·주·Provider 상한 | ✔ |
| FR-16 | 모델별 원 답변·Claim·근거 상세 조회 | ✔ |
| FR-17 | 모호한 질문 되묻기(설정으로 끌 수 있음) | ✔ |
| FR-18 | 전략: Single, Dual(기본), Triple(정책·기술 게이트 통과 시) | ✔ |
| FR-19 | Adaptive, Deep, Council | 후속 |
| FR-20 | 평가 하네스(비교군 실행·채점 기록) | ✔ (Phase 1) |
| FR-21 | MCP, 코드·테스트 실행 근거 | 후속 |
| FR-22 | 알림(작업 완료) | 후속 |
| FR-23 | 첨부 업로드(이미지·텍스트·CSV/JSON·PDF), 서버 검증·전처리, 모든 Provider에 동일 파생본 전달 | ✔ (Phase 2~4) |
| FR-24 | 첨부 내용 Claim(attachment_ref) 추출과 교차 관찰 검증, 서버 OCR·계산 근거 | ✔ (Phase 3~4) |
| FR-25 | 오디오·영상·대용량 데이터셋 | 후속 |
| FR-26 | 대형 입력의 파일 전달과 완독 확인(canary) | ✔ |

---

### 5. 비기능 요구사항

| ID | 범주 | 요구사항 |
|---|---|---|
| NFR-01 | 신뢰성 | 서버 재시작 시 Run 상태 유실 0, 하위 CLI 프로세스 잔존 0 |
| NFR-02 | 신뢰성 | 클라이언트 연결 종료와 Run 생명주기 분리 |
| NFR-03 | 일관성 | SSE 재연결 시 이벤트 누락·중복 0 (sequence 기반) |
| NFR-04 | 정확성 | 사용자에게 전달된 Revision = 검증된 Revision |
| NFR-05 | 보안 | 인터넷 직접 노출 금지, 전 구간 HTTPS(pinning) [D-2 결정 시], Device Token 기기별 발급·폐기 |
| NFR-06 | 보안 | Provider 자격증명은 Provider별 설정 디렉터리로 분리(단일 계정이라 상호 격리는 보장하지 않음, 위험 수용). 사람 사용자 홈과 격리(`ProtectHome`). 선택: bubblewrap 시야 제한 |
| NFR-07 | 보안 | Q&A 모드에서 셸 실행·파일 쓰기 차단 |
| NFR-08 | 보안 | Evidence Fetcher SSRF 방어 |
| NFR-09 | 프라이버시 | 질문이 전송될 Provider를 UI에 표시, 세션 단위 전송 대상 제한 |
| NFR-10 | 운영 | 단일 서버, Redis·Celery·K8s·브로커 없음 |
| NFR-11 | 운영 | CLI 버전 고정, 업데이트 시 회귀 테스트 |
| NFR-12 | 관측성 | 실행마다 Provider·CLI 버전·모델·프롬프트 버전 기록 |
| NFR-13 | 성능 | 측정 기반 목표: Phase 0에서 Provider별 p50/p95 실측 후 설정 (초기 후보: Provider Timeout 180초, Run 600초) |
| NFR-14 | 유지보수 | 논리 책임은 분리, 물리 패키지는 단순화, 핵심 모듈 독립 테스트 가능 |
| NFR-15 | 이식성 | Domain은 순수 Dart, 플랫폼 기능은 Port/Adapter, iOS 추가 시 아키텍처 변경 없음 |
| NFR-16 | 데이터 | 정기 백업(자격증명 제외), 보존 기간, 대화 단위 삭제 |
| NFR-17 | 프라이버시 | 첨부 파생본의 EXIF(위치 포함) 전체 제거, 원본은 서버 밖으로 전송하지 않음 |
| NFR-18 | 입력 크기 | Provider 한도(stdin·인자)를 넘는 입력은 파일 전달, 완독 확인 |

---

### 6. 전체 아키텍처

**6.1 구성 요소**

| 계층 | 구성 | 책임 |
|---|---|---|
| Client | Flutter (Android·Windows·Ubuntu) | 입력, 표시, 작업 제어, 재연결. 비즈니스 로직 없음 |
| Transport | HTTPS(pinning) + Device Token, VPN은 도달성 | 전송 보안·인증 |
| API | FastAPI (mao-api, User=orch) | REST, SSE, 업로드, 인증 |
| Run 관리 | Run Manager | Run·Step 상태기계, lease, 복구, outbox |
| 오케스트레이션 | Engine + Strategy + Pipeline | N-Provider 실행, 단계 구성 |
| 검증 | Claims / Alignment / Routing / Evidence / Ledger / Synthesis / Validation / Requirement Registry | 검증 체계 |
| 실행 | ProcessRunner + ProviderProfile (FastAPI 프로세스 내, 단일 계정) | CLI 실행·종료·수집, 대형 입력 파일 전달 |
| 근거 조회 | Evidence Fetcher (orch 내 모듈) | 공개 웹 재조회, SSRF 방어 |
| 첨부 처리 | Attachment Processor | 업로드 검증, 파생본 생성, OCR·메타데이터·데이터 통계 |
| 저장 | SQLite WAL + 파일 저장소 | 상태·원장·이벤트·원본 출력·스냅샷 |

**6.2 구조도**

```mermaid
flowchart TB
  subgraph Client["Flutter Client (Android · Ubuntu · Windows / iOS 후속)"]
    UI[Presentation: MVVM + Riverpod]
    ATT[AttachmentPickerPort<br/>카메라 · 갤러리 · 파일]
    NAP[NetworkAccessPort<br/>Android: TunnelForge plugin VPN / Local Proxy<br/>Desktop: OS VPN 또는 LAN]
    TOK[SecureTokenStore]
  end

  subgraph Transport["HTTPS (자체 인증서 + pinning) · Device Token · VPN은 도달성 담당"]
  end

  subgraph Server["Ubuntu (24h) · mao-api.service · 단일 계정 orch"]
    REST[FastAPI REST + SSE + 업로드]
    RM[Run Manager<br/>lease · step 체크포인트 · 복구]
    ENG[Orchestration Engine<br/>N-Provider · Strategy]
    LED[Evidence Ledger + Requirement Registry]
    ATP[Attachment Processor<br/>매직바이트 검증 · EXIF 제거 · 리사이즈 · OCR · 데이터 통계]
    EF[Evidence Fetcher<br/>SSRF 방어]
    OUT[(Event Outbox)]
    DB[(SQLite WAL)]
    FS[(파일 저장소<br/>runs · attachments · snapshots)]
    PR[ProcessRunner + ProviderProfiles<br/>대형 입력은 런 디렉터리 파일로 전달]
    CX[codex exec<br/>CODEX_HOME 분리]
    CL[claude -p<br/>CLAUDE_CONFIG_DIR 분리]
    AG[agy -p<br/>정책 게이트 통과 시]
  end

  UI --> NAP --> Transport --> REST
  ATT --> NAP
  REST --> RM --> ENG
  REST --> ATP --> FS
  ENG --> LED --> DB
  RM --> OUT --> DB
  ENG --> PR
  PR --> CX
  PR --> CL
  PR --> AG
  PR --> FS
  ENG --> EF --> FS
```

**6.3 서버 패키지 구조 (예시, 파일 수 강제 아님)**

```
server/
├── main.py
├── api/                 # REST 라우터, SSE, 인증 의존성
├── runs/                # Run Manager, lease, outbox, recovery
├── pipeline/
│   ├── engine.py        # N-Provider 엔진
│   ├── strategies.py    # Single/Dual/Triple/(Adaptive/Deep/Council)
│   ├── context.py       # 컨텍스트 구성, 요약
│   ├── requirements.py  # Requirement Registry
│   ├── claims.py        # 추출 검증, 의미 왜곡 검사
│   ├── alignment.py
│   ├── routing.py
│   ├── evidence.py      # 근거 판정 오케스트레이션
│   ├── ledger.py
│   ├── synthesis.py
│   └── validation.py
├── providers/
│   ├── base.py          # Provider 인터페이스
│   ├── capabilities.py
│   ├── profiles/        # codex.py, claude.py, antigravity.py, mock.py
├── common/
│   └── process/         # ProcessRunner, 런 디렉터리·파일 전달
├── attachments/         # 업로드 검증, 파생본, OCR·데이터 통계
├── fetcher/             # Evidence Fetcher (SSRF 방어)
├── storage/             # DB, 마이그레이션, 파일 저장소
├── security/            # 토큰, 마스킹, 정책
├── schemas/             # Pydantic 모델 = 계약 원본
├── prompts/             # 역할별 프롬프트 + 버전
├── evaluation/          # 평가 하네스
└── tests/
```

**6.4 계약(Contract) 관리:** Pydantic 모델을 단일 원본으로 OpenAPI·JSON Schema를 생성하고, Dart 모델은 생성된 스키마에서 코드 생성(freezed/json_serializable). 수작업 이중 정의 금지.

---

### 7. Provider 구조

**7.1 Provider 구성**

| Provider | 실행 | 상태 | 비고 |
|---|---|---|---|
| CodexProvider | `codex exec` | 기본 | ChatGPT 계정 인증 |
| ClaudeProvider | `claude -p` | 기본 | Claude 플랜 로그인 |
| AntigravityProvider | `agy -p` | **정책·기술 게이트 통과 후 활성** | 공식 FAQ의 "애플리케이션 내 agy 래핑 미지원" 조항 때문에 정책 게이트 필요 (7.4, 29.1) |
| MockProvider | 로컬 | 개발·테스트 | 지연·실패·빈 출력·잘못된 JSON 시나리오 재현 |

**7.2 Provider 인터페이스 (논리)**

```
check_installation() -> InstallInfo          # 설치 경로, CLI 버전
check_auth() -> AuthStatus                    # 유효 / 만료 / 미로그인 / 알 수 없음
get_model_info() -> ModelInfo | Unknown
capabilities() -> Capabilities
execute(request: ProviderRequest) -> AsyncIterator[ProviderEvent]   # 스트리밍 이벤트
cancel(request_id)
classify_error(raw: RawResult) -> ProviderError
```

**7.3 Capability 선언 항목**

| 항목 | 설명 | 사용처 |
|---|---|---|
| structured_output | 스키마 강제 지원(`--json-schema`, `--output-schema`) | 미지원 시 프롬프트 템플릿 + 서버 검증 + 재시도 |
| schema_limits | 지원 스키마 크기·키워드 제한(실측) | 스키마 분할 |
| event_streaming | JSON 이벤트 스트림 | 진행 표시 |
| tool_events_exposed | 도구 호출 입력·결과가 이벤트로 노출되는지 | **근거 출처 추적**(실제 조회 URL) |
| web_search / web_fetch | 내장 검색·조회 도구 | Evidence 단계 |
| shell_disable / file_write_disable | 셸·쓰기 차단 가능 여부 | Q&A 모드 |
| fresh_session_guaranteed | 매 실행 새 세션 보장 | 독립성 |
| session_isolation_by_cwd | 작업 디렉터리별 세션 분리 | agy |
| session_resume | 세션 재개 | 코드 작업 모드 전용 |
| prompt_delivery | stdin / file / arg | ProcessRunner 입력 방식 |
| max_stdin_bytes | stdin 상한(Claude 10MB [확인]) | 초과 시 파일 전달 |
| file_reference_read | 프롬프트로 지정한 파일을 도구로 읽을 수 있는지 | 대형 입력·첨부 전달 |
| max_prompt_bytes | 전달 가능한 최대 크기 | 컨텍스트 분할·파일 전달 |
| exit_code_reliable | 종료 코드로 실패 판단 가능 | agy=false |
| requires_pty | PTY 필요 | ProcessRunner |
| max_concurrency | 안전한 동시 실행 수(실측) | 스케줄러 |
| usage_reporting | 토큰 등 사용량 보고 | 사용량 집계 |
| model_reporting | 실제 모델명 보고 | 실행 기록 |
| quota_window | 일/5시간/주 등 | 강등 정책 |
| image_input | flag(Codex `--image`) / path_read(경로 지정 후 읽기) / none | 첨부(15A) |
| image_formats / max_image_bytes | 지원 형식·크기(실측) | 파생본 생성 기준 |
| document_input | PDF 등 문서 직접 입력 여부 | 미지원 시 서버 텍스트 추출본 전달 |
| mcp | MCP 지원 | 후속 |
| startup_latency_ms | 기동 지연(실측) | 예산·UX |

미지원 기능은 공통 기능으로 가정하지 않는다. Capability가 부족한 Provider는 실행 전략을 조정하고 **실제 검증 범위**(verification_coverage)를 사용자에게 표시한다.

**7.4 Provider별 확인 현황 (2026-11-26)**

| 기능 | Codex | Claude Code | Antigravity |
|---|---|---|---|
| 비대화형 | `codex exec` [확인] | `claude -p` [확인] | `agy -p` [확인] |
| 스키마 강제 | `--output-schema` [확인] | `--json-schema` → `structured_output` [확인] | `--json-schema` [확인] |
| 이벤트 스트림 | `--json`(JSONL) [확인] | `--output-format stream-json --verbose --include-partial-messages` [확인] | `--output-format stream-json` [확인] |
| 세션 재개 | `codex exec resume` [확인] | `--resume` [확인] | `--conversation`·`--continue` [2차] |
| 샌드박스·도구 제한 | `--sandbox` [확인, 값은 PoC] | 도구 허용·권한 모드 [확인, 값은 PoC] | `--sandbox` 헤드리스 수정 이력 [2차] |
| 자격증명 위치 | `${CODEX_HOME:-~/.codex}/auth.json` [확인] | `~/.claude/.credentials.json` 또는 `$CLAUDE_CONFIG_DIR/` [확인] | `~/.gemini/antigravity-cli/` 하위 [2차] |
| 계정 자동화 정책 | 고급 경로 문서화 [확인] / 이용약관 해석 필요 | 플랜 로그인 구독 한도 [확인] | **FAQ 금지 범위 해당 가능성** [확인] |
| 실패 신호 | PoC | 종료 코드 0/비0 [확인] | 빈 출력 + exit 0 보고 [2차] |
| 이미지 입력 | `--image, -i` [확인] | 프롬프트에 경로 지정 → Read [확인] / `-p` 이미지 환각 버그 보고 [2차] | 이미지·영상 형식 지원(대화형 기준) [확인], `@` 멘션은 경로만 전달 [확인], 이미지 읽기 회귀 보고 [2차] |
| 대형 입력 | stdin(`-`) [확인] | stdin 10MB 상한, 초과 시 파일 경로 참조 [확인] | stdin 닫기 필요 → 인자 또는 파일 |
| 후보(미확인) 옵션 | `--ephemeral`, `--search`, `--skip-git-repo-check` | `--bare`, `--no-session-persistence` | `--print-timeout`(신뢰 불가 보고) |

**7.5 Antigravity 실행 정책**

- FastAPI 프로세스(단일 계정 orch)에서 SSH 없이 직접 실행. SSH는 최초 로그인·유지보수 전용(로그인은 URL+코드 방식으로 원격 가능 [2차]).
- **실행 방식 우선순위:** ① 일반 서브프로세스 + `stdin=DEVNULL` ② 필요 시 PTY 래핑(`script` 또는 Python `pty`) ③ 정상 동작하지 않으면 Provider 비활성.
- **실패 판정:** Timeout, 비정상 종료, 빈 stdout, exit 0이지만 유효 결과 없음, 잘못된 JSON, 스키마 불일치, 인증 만료, 사용량 초과, 네트워크 오류. 종료 코드만으로 성공 판정 금지.
- **프롬프트 전달:** stdin을 닫으므로 인자 또는 파일. 인자는 Linux 단일 인자 128KiB 제한 [추론] → `max_prompt_bytes` 초과 시 **런 작업 디렉터리의 prompt 파일을 읽으라고 지시**(파일 읽기 도구만 허용, 8.5 공통 규칙). `@` 멘션도 내용을 붙여넣지 않고 경로만 전달하므로 [확인] 같은 방식이다. PoC로 확정.
- **독립성:** print 모드가 이전 대화를 이어갈 수 있다는 보고 [2차] → **런·단계별 고유 작업 디렉터리** 사용, 실행 후 대화 ID가 새것인지 확인, 아니면 결과 폐기·실패 처리.
- **PTY 적용 시 추가 검증:** 창 너비 고정(줄바꿈 방지), `TERM=dumb`, `\r\n`·제어문자 정리, PTY 읽기 지연으로 인한 블로킹, 취소 시 SIGHUP 전파, 하위 프로세스 종료.
- **동시성:** 기본 1 (공유 상태 파일 경합 방지), PoC 후 조정.
- **버전:** 검증된 버전 고정, 업데이트 시 회귀 테스트.
- **`--print-timeout` 비의존**, 서버 측 타임아웃 사용.

---

### 8. ProcessRunner 설계

**8.1 구조:** `ProcessRunner`(공통, Provider 무관) + `ProviderProfile`(Provider별 훅). Runner는 "실행·감시·종료·수집"만 하고, "인자 구성·입력 방식·결과 해석·오류 분류"는 Profile이 담당한다.

```
ProviderProfile
  build_argv(request) -> list[str]
  prompt_delivery -> STDIN | FILE | ARG
  prepare_workdir(run_dir, request)        # 프롬프트 파일, 스키마 파일 배치
  env(base_env) -> dict                     # HOME, CODEX_HOME, CLAUDE_CONFIG_DIR 등
  requires_pty -> bool
  parse_stream(line) -> ProviderEvent | None
  parse_final(stdout, stderr, exit_code) -> ParsedResult
  classify_error(raw) -> ErrorCode
  validate_freshness(run_dir) -> bool       # 새 세션 확인 (agy)
```

**8.2 필수 기능 (회신 10.1 전체 수용)**

| 기능 | 구현 |
|---|---|
| 비동기 서브프로세스, shell=False | `asyncio.create_subprocess_exec(*argv)` |
| 안전한 인자 전달 | 인자 배열, 셸 문자열 조합 금지, 실행 파일 절대경로 검증 |
| stdout/stderr 분리·스트리밍 | 별도 리더 태스크, 줄 단위 파싱 |
| 출력 크기 상한 | 누적 바이트 초과 시 종료 + `OUTPUT_TOO_LARGE` |
| Provider Timeout / Run Timeout | 두 단계 타이머 |
| 사용자 취소 | `cancel(request_id)` |
| 프로세스 그룹 종료 | `start_new_session=True` → `os.killpg(pgid, SIGTERM)` → 유예(기본 5초) → `SIGKILL` |
| 종료 회수 | 항상 `await proc.wait()`로 좀비 방지 |
| `wait_for` 타임아웃 처리 | 타임아웃 예외 시 **반드시 명시적 종료 절차 실행** (자동 종료 가정 금지) |
| 고아 방지 | mao-api 서비스 cgroup(`KillMode=control-group`) + 서비스 재시작 시 정리 |
| PID 재사용 방지 | 실행 중 시그널은 `pidfd`(Linux 5.3+, Python 3.9+) 사용 권장 [추론]. 재시작 후 정리는 PID 저장 대신 cgroup에 의존. PID를 저장해야 할 경우 `/proc/<pid>/stat` 시작 시각과 함께 저장·대조 |
| JSON/JSONL 파싱, 스키마 검증 | Profile 파싱 → Pydantic/JSON Schema 검증 |
| 오류 코드 표준화 | 8.3 |
| 인증 실패·한도 초과·빈 출력 감지 | Profile `classify_error` + 공통 빈 출력 규칙 |
| 민감 정보 마스킹 | 저장·로그 전 토큰 패턴 마스킹 |
| 실행 버전·모델 기록 | 실행 시작 시 `--version` 캐시, 결과의 모델 필드 기록 |
| PTY 모드 | `requires_pty` 시 PTY 래퍼, 창 크기 설정, 출력 정규화 |

**8.3 표준 오류 코드**

| 코드 | 의미 | 재시도 |
|---|---|---|
| AUTH_REQUIRED / AUTH_EXPIRED | 미로그인 / 만료 | 안 함, 사용자 알림 |
| QUOTA_EXCEEDED | 구독 한도 | 안 함, 강등 |
| RATE_LIMITED | 일시 제한 | 백오프 1회 |
| TIMEOUT | 시간 초과 | 정책(기본 1회) |
| CANCELLED | 사용자 취소 | 안 함 |
| EMPTY_OUTPUT | 빈 출력 | 1회(agy는 PTY 전환 판단 자료) |
| INVALID_JSON / SCHEMA_MISMATCH | 파싱·스키마 실패 | 1회(수정 지시 포함) |
| STALE_SESSION | 이전 대화 이어짐 감지 | 새 디렉터리로 1회 |
| INCOMPLETE_CONTEXT_READ | 컨텍스트 파일 완독 확인(canary) 실패 | 1회, 실패 시 해당 Provider 결과 제외 |
| UNSUPPORTED_INPUT | Provider가 첨부 형식을 처리하지 못함 | 안 함, 해당 Provider 제외·강등 |
| OUTPUT_TOO_LARGE | 출력 상한 초과 | 안 함 |
| PROCESS_CRASH | 비정상 종료 | 1회 |
| NETWORK | 네트워크 오류 | 백오프 1회 |
| POLICY_BLOCKED | Provider가 정책상 거부 | 안 함 |
| UNKNOWN | 분류 불가 | 안 함, 원본 보존 |

모든 재시도는 사용량 집계의 "실제 실행 시도"에 포함한다.

**8.4 Runner 배치:** 단일 계정(orch)의 FastAPI 프로세스 안에서 실행한다(v4.1 사용자 결정). 코드는 `common/process`로 분리해 독립 테스트한다.

**8.5 대형 입력·첨부 파일 전달 (공통, v4.1)**

- **런 디렉터리:** `/var/lib/mao/runs/<run_id>/<step>/<provider>/`
  - `task.md` — 짧은 지시와 출력 규칙
  - `context.md` (또는 `context_01.md`…) — 대형 컨텍스트(원장, 이전 답변 요약, 첨부 텍스트 파생본 등)
  - `schema.json` — 출력 스키마
  - `attachments/` — 첨부 파생본(읽기 전용 링크 또는 복사본)
- **전달 규칙:** 입력이 Provider 한도(`max_stdin_bytes`, `max_prompt_bytes`) 이내면 직접 전달. 초과하면 핵심 지시와 출력 스키마는 직접, 대형 컨텍스트는 `context*.md`로 분리하고 "읽어라" 지시. Codex·Claude는 stdin, agy는 인자 또는 파일.
- **완독 확인(canary):** 각 context 파일 끝에 무작위 토큰을 넣고, 출력 JSON 필수 필드 `context_ack`(파일별 배열)로 반환하게 한다. 불일치 시 `INCOMPLETE_CONTEXT_READ`. 큰 컨텍스트는 여러 파일로 나눠 파일마다 토큰을 둔다.
- **비용:** 파일 읽기는 도구 호출이므로 모델 턴이 늘어난다(지연·사용량). P0-IN-1에서 측정.
- **권한:** 런 디렉터리 하위 읽기만 허용, 쓰기 금지(출력은 stdout 또는 지정 출력 파일만).
- **외부 저장소 미사용:** 구글 드라이브 등은 사용하지 않는다. 같은 서버에서 실행되는 CLI에 네트워크 단계·인증·추가 도구 권한만 늘리기 때문이다.
- **정리:** 런 디렉터리는 보존 기간 정책에 따라 압축·삭제하고, 원장에는 파일 해시를 남긴다.

---

### 9. 오케스트레이션 전략

**9.1 공통 엔진:** 하나의 엔진이 N개 Provider 목록과 단계 구성을 받아 실행한다. Dual·Triple은 설정 차이다.

| 전략 | 설명 | 개발 시점 |
|---|---|---|
| Single | 1 Provider. "교차검증 미수행" 명시. 선택적으로 근거 검증 1회 | 초기 |
| Dual | 2 Provider 독립 답변 + 교차검증 (기본값, 기본 조합 Codex+Claude) | 초기 |
| Triple | 3 Provider | **Antigravity 정책·기술 게이트 통과 즉시** |
| Adaptive | 2 Provider 후 조건부 추가 참여 | 평가 데이터 확보 후 |
| Deep | 근거·검증 강화, 반복 확대 | 후속 |
| Council | 익명 상호 평가 + 종합 (비교 실험) | 후속 |

**9.2 독립성·투표 규칙 (실행 기록 기반)**

- 각 Provider 실행에 `exposed_to_prior_answers`(다른 답변 노출 여부) 기록.
- 다수 의견 분석은 `exposed_to_prior_answers=false`이고 같은 전제(DIFFERENT_PREMISE 아님)인 claim만 독립 표로 계산.
- 답변 누락·판단 보류는 반대표가 아님.
- 같은 Provider 반복 호출은 1표.
- 같은 원출처를 인용한 근거는 하나의 독립 그룹(`independence_group`).
- Adaptive에서 추가 참여 Provider는 기존 답변에 노출되지 않은 상태로 쟁점만 판단하도록 하고 노출 여부를 기록.

**9.3 다수결 처리 (Triple 이상)**

| Codex | Claude | Antigravity | 처리 |
|---|---|---|---|
| A | A | A | 중요도·최신성 기준 검증 |
| A | A | B | 소수 의견과 근거 집중 검증 |
| A | B | A | 동일 |
| B | A | A | 동일 |
| A | B | C | 모든 주장과 전제 검증 |

**9.4 강등:** 요청 전략을 수행할 수 없으면(Provider 실패·한도·정책) 하위 전략으로 강등하고 `requested_strategy`, `effective_strategy`, `degradation_reason`, `verification_coverage`를 기록·표시한다. 종량제 API로 자동 전환하지 않는다.

---

### 10. 실행 파이프라인

**10.1 단계 (N = 참여 Provider 수)**

| 단계 | 책임 | 담당 | 논리 호출 수 |
|---|---|---|---|
| 0. Prepare | 입력 검증, 컨텍스트 구성(요약·확정사항·미해결 쟁점·현재 날짜 KST), Requirement Registry 갱신, 되묻기 판정, 예산, 런 디렉터리 | 서버 (되묻기 판정은 규칙 + 필요 시 1회) | 0~1 |
| 1. Independent Answer | 동일 입력, 상호 비노출, 구조화 출력(`answer_markdown` + `claims[]`) | 각 Provider 병렬 | N |
| 1b. (조건부) Claim 분리 추출 | 동시 생성 품질 저하 시 | 각 Provider (자기 답변) | 0 또는 N |
| 2. Claim 검증(서버) | source_quote 원문 대조, 의미 왜곡 규칙 검사, 서버 claim_id 부여 | 서버 | 0 |
| 2b. 의미 함의 확인 | 규칙에 걸린 claim만, 비작성자 Provider가 "인용이 주장을 함의하는가" 판정 | 비작성자 | 0~N (묶음 처리) |
| 3. Align | 전체 claim 목록 정렬 → 관계 5종 + reason_codes, Registry 대비 REQUIREMENT_VIOLATION 후보 | 교대(직전 Synthesizer가 아닌 Provider) | 1 |
| 4. Route | 검증 대상 선정 (16.1 정책 표) | 서버 | 0 |
| 5. Evidence & Verify | 검증 대상 claim을 **비작성자 Provider**에 분배: 근거 검색·조회 → 판정. 서버가 URL 재조회·발췌 대조 | 비작성자 Provider | N (Provider별 1묶음) |
| 6. Synthesize | 원장 기반 종합 + 결론 맵. 익명화·순서 무작위 | 교대 | 1 |
| 7. Validate | 11개 항목 검증(14장) | Synthesizer가 아닌 Provider | 1 |
| 8. Revise (조건부) | 실패 항목만 수정 | Synthesizer | 0~1 |
| 9. Revalidate (조건부) | 수정 부분 + 결론 맵 재확인 | Validator | 0~1 |
| 10. Finalize | 상태 결정, 전달 Revision = 검증된 Revision 확인 | 서버 | 0 |

**10.2 전략별 논리 호출 예산 (초기 후보, Phase 0 실측 후 조정)**

| 전략 | 기본 | 최대 | 비고 |
|---|---|---|---|
| Single | 1 | 3 | 답변 + 선택 근거 검증 + 1회 재시도 |
| Dual | 6 | 10 | 2 + 1 + 2 + 1 + 1 (+2b·8·9) |
| Triple | 8 | 13 | 3 + 1 + 3 + 1 + 1 (+2b·8·9) |

실제 실행 시도(재시도 포함)는 별도 상한(`max_attempts`)으로 관리한다. CLI 내부 에이전트 루프·도구 호출은 논리 호출 1회 안에서 여러 번 발생할 수 있으므로 실제 사용량과 동일시하지 않는다.

**10.3 반복 종료:** 라운드 진행 조건 = 새로 확보된(RETRIEVED) evidence_id 존재 **또는** 판정이 바뀐 claim 존재. 둘 다 없으면 종료.

**10.4 역할 배정 원칙**
- 근거 판정(5)은 반드시 claim 작성자가 아닌 Provider.
- Synthesizer(6)와 Validator(7)는 다른 Provider, 실행 컨텍스트 분리.
- 특정 Provider를 영구 Chairman·Judge로 고정하지 않음. 런마다 교대(라운드로빈, 기록).
- 역할 세분화로 호출 수를 늘리지 않음.
- 정렬(Align)은 Dual에서 두 Provider 모두 작성자이므로 비작성자 원칙을 적용할 수 없다. 교대 1회 + 서버 무결성 검사(모든 claim이 매핑되거나 ONLY_ONE, 서버 claim_id만 사용)로 처리하고, **고중요도 CONTRADICT/AGREE 관계는 Verify 단계에서 비작성자가 재확인**한다.

---

### 11. Claim Schema

**11.1 Claim 유형 (5)**

| 유형 | 설명 | 검증 방식 |
|---|---|---|
| FACT | 기술·정책·일반 사실 | 외부 근거 |
| CALCULATION | 수치·계산 | Python 재계산 |
| RECOMMENDATION | 설계 제안·선호·트레이드오프 | 참/거짓 판정 대상 아님. `depends_on`의 FACT/ASSUMPTION을 검증, 추천은 "전제 충족 여부"로 표시 |
| ASSUMPTION | 전제·가정 | 사용자 맥락·Registry와 대조, 명시 여부 표시 |
| REQUIREMENT | AI가 언급·해석한 사용자 요구사항·제약 | **Requirement Registry 원본과 대조** |

**11.2 관계 유형 (5) + reason_codes (확장형)**

| 관계 | 설명 |
|---|---|
| AGREE | 동일 주장 |
| CONTRADICT | 상반 |
| ONLY_ONE | 한쪽만 존재(누락) |
| DIFFERENT_PREMISE | 전제·시점·범위 차이 |
| NOT_COMPARABLE | 직접 비교 불가 |

reason_codes 예: TEMPORAL_CONFLICT, EVIDENCE_CONFLICT, REQUIREMENT_VIOLATION, COMPLEMENTARY_INFORMATION, OMISSION, TRADE_OFF, ASSUMPTION_CONFLICT. 초기에는 기록만 하고 라우팅은 REQUIREMENT_VIOLATION·TEMPORAL_CONFLICT부터 활용.

**11.3 Claim 필드**

| 필드 | 타입 | 출처 | 설명 |
|---|---|---|---|
| claim_id | str | 서버 | 서버 생성. 모델이 준 ID 신뢰 안 함 |
| run_id / provider_id / source_answer_id | str | 서버 | |
| provider_exec_id | str | 서버 | 실행 기록 연결 |
| claim_type | enum(5) | 모델 | |
| claim_text | str | 모델 | |
| source_quote | str | 모델 | 원문 그대로 인용(source_kind=answer_text일 때 필수) |
| source_kind | enum | 모델/서버 | answer_text / attachment |
| attachment_ref | {attachment_id, derivative_id, page, region, timestamp} | 모델 → 서버 검증 | 첨부 내용에 대한 관찰 claim의 출처(source_kind=attachment일 때 필수) |
| source_text_range | [start,end] | 서버 | 인용 위치 |
| quote_verified | bool | 서버 | 원문 문자열 존재 |
| semantic_check_flags | list | 서버 | 부정·양태·조건·범위 차이 플래그 |
| semantic_verification_status | enum | 서버/비작성자 | NOT_NEEDED / PASSED / FAILED / PENDING |
| importance | enum(high/medium/low) | 모델 → 서버 조정 | 보안·정책·요구사항 관련은 서버가 상향 |
| assumptions | list[str] | 모델 | |
| depends_on | list[claim_id] | 모델 → 서버 매핑 | |
| temporal_scope | str/null | 모델 | "2026-11 기준" 등 |
| requirement_refs | list[req_id] | 서버 | Registry 연결 |
| verification_required / route_reason | bool / list | 서버 | |
| verification_status | enum | 서버 | 14.5 판정 결과 요약 |
| schema_version | str | 서버 | |

**11.4 Requirement Registry**

| 필드 | 설명 |
|---|---|
| req_id | 서버 ID |
| session_id | |
| text | 요구사항 원문(사용자 표현) |
| source | user_message / session_decision / attachment |
| source_ref | 메시지 ID 등 |
| category | platform / scope / policy / constraint / preference |
| status | active / superseded / withdrawn |
| superseded_by | req_id |
| created_at / updated_at | |

- 생성: Prepare 단계에서 사용자 메시지로부터 후보 추출(규칙 + 필요 시 1회 모델 호출) → 사용자 확정 또는 자동 확정(설정).
- 사용: Align 단계에서 각 답변 claim과 대조해 REQUIREMENT_VIOLATION 후보 생성, Validate 단계에서 최종 답변 대조.
- 예: "iOS는 안정화 이후" → 답변이 초기 iOS 개발을 제안하면 사실 오류가 아닌 **요구사항 위반**으로 기록.

**11.5 추출 방식:** 기본은 답변과 claim 동시 생성(구조화 출력). Phase 0 P0-Q-1에서 품질 저하가 확인되면(기준: 사람 평가 10문항 중 "명백히 나쁨" 2건 이상) 호출 수가 늘어도 분리 추출(1b) 사용.

**11.6 의미 왜곡 검출 (2단계)**
1. **서버 규칙(무비용):** source_quote와 claim_text 간 차이 검사
   - 부정 표현: 않/못/없/아니/-지 않/never/not
   - 양태·확신도: 수 있/일 수/가능성/권장/아마/may/might/should → 확정 표현으로 바뀌었는지
   - 조건: 경우/면/단/만약/if/unless 가 claim에서 사라졌는지
   - 범위 수식어: 일부/대부분/항상/모든
   - 수치·단위 변화
2. **비작성자 함의 판정(규칙에 걸린 claim만, 묶음 1회):** "인용문이 주장을 함의하는가: ENTAILS / PARTIAL / CONTRADICTS / UNRELATED" + 사유. FAILED claim은 원장에서 제외하지 않고 `semantic_verification_status=FAILED`로 남겨 추적.
3. **첨부 관찰 claim(source_kind=attachment):** 문자열 대조가 불가능하므로 Provider 간 관찰 일치 여부와 서버 OCR·메타데이터·계산 결과 대조로 검증한다(15A.5).

**11.7 Claim JSON 예 (모델 출력 부분)**

```json
{
  "answer_markdown": "...",
  "claims": [
    {
      "claim_type": "FACT",
      "claim_text": "Gemini CLI는 2026-06-18부터 개인 Google 계정 요청을 처리하지 않는다",
      "source_quote": "6월 18일부터 Gemini CLI는 개인 계정 요청을 더 이상 처리하지 않습니다",
      "importance": "high",
      "assumptions": [],
      "depends_on_quotes": [],
      "temporal_scope": "2026-06-18 이후"
    }
  ]
}
```

---

### 12. Evidence Schema

**12.1 Evidence 필드**

| 필드 | 설명 |
|---|---|
| evidence_id | 서버 ID |
| source_type | web / official_doc / repository / user_provided / attachment / server_derived(OCR·메타데이터·데이터 통계) / calculation / executed_test / model_suggested |
| source_url / final_url | 요청 URL / 리다이렉트 후 최종 URL |
| source_title | |
| retrieved_by | server_fetcher / provider_tool / user / model_suggested(미조회) |
| retrieved_at / published_at | 조회 시각 / 문서 발행·수정일(없으면 null) |
| retrieval_status | RETRIEVED / FAILED / BLOCKED / NOT_ATTEMPTED |
| access_status_code | HTTP 상태 |
| content_type / content_length | |
| content_hash | 스냅샷 텍스트 해시 |
| snapshot_path | 저장된 텍스트 스냅샷 경로 |
| is_dynamic | 재조회 시 내용이 바뀌는 페이지 |
| excerpt | 판정에 사용한 발췌 |
| excerpt_found | 서버가 스냅샷에서 발췌 문자열을 찾았는지 |
| independence_group | 같은 원출처 묶음 ID |
| quality_tier | primary_official / primary_other / secondary / user / attachment_original / computed / executed |
| applicability | 적용 버전·대상·지역·기간 메모 |
| related_claim_ids | |
| tool_execution_id | 도구 실행 기록 연결(provider_tool·계산·테스트) |

**12.2 근거 확보 경로**
1. 비작성자 Provider가 내장 검색·조회 도구로 근거 탐색 (Q&A 모드 허용 도구는 검색·조회만).
2. 실제 조회 여부는 `tool_events_exposed` Capability가 있으면 이벤트 스트림의 도구 입력·결과에서 추출, 없으면 모델이 반환한 URL을 **서버 Evidence Fetcher가 직접 재조회**한 경우에만 RETRIEVED.
3. 사용자 제공 자료는 user_provided, 계산은 calculation(서버 Python 실행 결과), 테스트는 executed_test(실제 실행 결과만).
4. 모델이 URL만 언급하고 조회되지 않은 것은 model_suggested / NOT_ATTEMPTED.

**12.3 근거 판정 3단 + 적용성**

| 단계 | 질문 | 판정자 |
|---|---|---|
| 1. Retrieval | 실제로 조회되었는가 | 서버 |
| 2. Excerpt | 발췌가 조회된 내용에 실제 존재하는가 | 서버(문자열 대조, 정규화 후) |
| 3. Entailment | 발췌가 claim을 입증하는가 (SUPPORTS / REFUTES / NOT_ENOUGH / IRRELEVANT) | 비작성자 Provider |
| 4. Applicability | 버전·대상·시점이 claim과 맞는가 | 비작성자 Provider + 서버(published_at vs temporal_scope) |

규칙: 1·2를 통과하지 못한 근거로는 SUPPORTED/CONTRADICTED를 낼 수 없다(서버가 거부하고 INSUFFICIENT_EVIDENCE로 강등). 같은 independence_group의 근거는 하나로 센다.

**12.4 판정 결과 (Verdict)**

| 필드 | 설명 |
|---|---|
| verdict_id, claim_id, answer_revision | |
| reviewer_provider, reviewer_exec_id | |
| verdict | SUPPORTED / CONTRADICTED / PARTIALLY_SUPPORTED / INSUFFICIENT_EVIDENCE / NOT_VERIFIABLE / NOT_APPLICABLE |
| severity | critical / high / medium / low |
| reason | |
| suggested_correction | |
| evidence_ids | |
| missing_requirements | req_id 목록 |
| unresolved_issues | |
| model_confidence | 참고용(확률 아님) |
| superseded_by | 판정 변경 시 |
| schema_version | |

**12.5 근거 충돌·노후 처리:** 더 최신의 1차 출처 우선 → 날짜 불명이면 판단 보류 → 충돌 자체를 EVIDENCE_CONFLICT로 보존·표시. 공식 문서도 적용 버전·대상·발표 시점을 확인한다.

---

### 13. Evidence Ledger

**13.1 정의:** 주장, 관계, 검증 사유, 근거, 판정, 판정 이력, 최종 답변 문장과의 연결, Revision을 하나의 추적 가능한 원장으로 관리한다. 단순 URL 목록이 아니다.

**13.2 관리 대상과 저장 위치**

| 대상 | 테이블(17장) |
|---|---|
| 원본 AI 답변(원문·메타) | provider_executions, answers |
| 추출 Claim | claims |
| Claim 간 관계 | claim_relations |
| 사용자 요구사항 | requirements |
| 검증 필요 사유·담당 | verification_tasks |
| 확보 근거 | evidence |
| 근거–Claim 연결(판정 단계별) | evidence_links |
| 판정과 변경 이력 | verdicts (superseded_by 체인) |
| 해결·미해결 쟁점 | issues |
| 최종 답변 Revision | answer_revisions |
| 최종 답변 문장 ↔ Claim 연결 | conclusion_map |
| 검증 결과 | validations |

**13.3 회신 대비 추가 정보 [의견]**
- independence_group, quality_tier, applicability (근거 품질)
- evidence_links별 entailment 판정과 판정자(근거 존재 ≠ 입증 구분)
- verification_tasks.route_reason (왜 검증 대상이 되었는가)
- 모든 원장 행에 provider_id·cli_version·model·prompt_version 연결(품질 저하 원인 추적, R-60)
- conclusion_map (최종 답변 논리 검증의 단위)
- verification_coverage 지표: 검증 대상 대비 판정 완료 비율, Provider 강등 반영

**13.4 원장 무결성 규칙**
- 원장 행은 추가만(append), 변경은 superseded_by로 표현.
- 사용자에게 보이는 상태는 원장에서 계산(별도 캐시 컬럼은 재계산 가능해야 함).
- 실행하지 않은 테스트·PoC는 executed_test로 기록 불가.

---

### 14. 최종 답변 검증

**14.1 Synthesizer 출력 계약**

```json
{
  "final_markdown": "...",
  "conclusion_map": [
    {
      "sentence_id": "s3",
      "text_range": [120, 188],
      "kind": "fact | conclusion | explanation | uncertainty | recommendation",
      "supported_by": ["clm_12", "clm_19"],
      "inference": "direct | derived | conditional | none",
      "conditions": ["사용자가 HTTPS 통일을 선택한 경우"]
    }
  ],
  "unresolved_issue_ids": ["iss_4"],
  "requirements_addressed": ["req_2", "req_5"]
}
```

입력은 원문 답변이 아니라 **원장(검증된 claim·판정·미해결 쟁점·Registry)**이며, 출처는 A/B/C로 익명화하고 순서를 무작위화한다(문체 기반 식별 완화). 설명·맥락·조건부 추론은 허용하되 `kind`로 구분한다.

**14.2 Validator 검증 항목 (11)**

| # | 항목 | 방법 |
|---|---|---|
| 1 | 신규 사실 주장 오류 | 서버: final_markdown에서 claim 재추출 → 원장 매칭 실패한 fact 탐지 → Validator 판정 |
| 2 | 검증된 사실의 잘못된 변경 | 서버: conclusion_map이 가리키는 claim과 문장 비교(11.6 규칙) → Validator |
| 3 | 중요 Claim 누락 | 서버: importance=high & verdict∈{SUPPORTED, CONTRADICTED}인 claim이 conclusion_map에 없는지 |
| 4 | 사용자 요구사항 위반 | Registry active 항목 대비 Validator 판정 |
| 5 | 근거–결론 논리 불일치 | conclusion 문장별 supported_by 판정 → Validator |
| 6 | 잘못된 인과관계 | inference=derived 문장 집중 검토 |
| 7 | 전제조건 누락 | conditions가 원 claim의 assumptions를 반영했는지 |
| 8 | 미해결 쟁점 은폐 | 서버: issues(open)가 unresolved_issue_ids에 모두 있는지 + 본문 표현 검토 |
| 9 | 근거의 과도한 일반화 | 범위 수식어 변화(11.6) + Validator |
| 10 | 질문에 대한 실질 답변 여부 | Validator |
| 11 | 불확실성을 확정 표현으로 변경 | 양태 표현 변화(11.6) + verdict가 INSUFFICIENT/PARTIAL인 claim을 확정 서술했는지 |

서버가 결정론적으로 검사할 수 있는 항목(1·2·3·8 일부·11 일부)은 먼저 서버가 걸러 Validator 입력을 줄인다.

**14.3 Validator 출력**

```json
{
  "checks": [{"item": 5, "status": "fail", "sentence_ids": ["s7"], "reason": "...", "severity": "high"}],
  "overall": "pass | fail",
  "new_fact_claims": [{"text": "...", "sentence_id": "s9", "importance": "high"}]
}
```

**14.4 신규 중요 사실 통제**
- conclusion_map에 연결되지 않은 fact 문장, 또는 Validator가 보고한 new_fact_claims 중 importance=high → **미니 검증 루프**(5단계를 해당 claim에만) 실행 후 Revise.
- 예산이 없으면 해당 문장을 "미검증"으로 표시하거나 제거(설정). 검증된 것처럼 두지 않는다.

**14.5 종료 정책**
- 초기: 수정 1회, 재검증 1회 (설정으로 확장 가능).
- 새 근거 없고 판정 변화 없으면 종료.
- 해결되지 않은 문제는 최종 답변에 표시. 검증 실패를 숨기거나 성공 상태로 강제 변경하지 않음.
- **Finalize 시 서버가 `delivered_revision == validated_revision`을 확인**. 재검증되지 않은 수정본이 마지막이면 상태를 COMPLETED_WITH_ISSUES로 하고 "최종 수정본 미검증" 표시.

---

### 15. Session 및 Context 관리

**15.1 식별자:** session_id, message_id, turn_id, run_id, provider_exec_id, provider_session_id(사용 시), context_snapshot_id, answer_revision_id.

**15.2 원칙**
- 서버가 통합 세션의 단일 원본(SoT). Provider 호출은 기본 **Stateless**(매번 서버가 컨텍스트 구성).
- Provider 세션 재개는 코드 작업 모드 등 예외에만, 최적화 수단으로.
- 독립 답변 단계에는 현재 질문에 대한 다른 Provider의 답변을 넣지 않는다.

**15.3 단계별 컨텍스트**

| 단계 | 포함 | 제외 |
|---|---|---|
| Independent Answer | 사용자 질문, 이전 사용자 질문들, 이전 **최종** 답변(요약), 확정 결정사항, Registry(active), 관련 근거 요약, 미해결 쟁점, 첨부, 현재 날짜 | 이전 Run의 모델별 원 답변·리뷰·토론 |
| Align | 현재 Run의 claim 목록(익명화), Registry | 원문 답변 전체(필요 시 인용만) |
| Evidence & Verify | 담당 claim, assumptions, temporal_scope, Registry 관련 항목 | 작성자 정보 |
| Synthesize | 원장(claim·판정·쟁점), Registry, 질문 | 원문 답변 |
| Validate | final_markdown, conclusion_map, 원장, Registry | Synthesizer의 내부 추론 |

**15.4 후속 질문과 오류 누적 방지**
- 이전 최종 답변을 컨텍스트에 넣을 때 claim 상태 태그(확정/미해결/사용자 정정)를 함께 넣는다.
- 사용자 정정은 "고정 사실"로 Registry 또는 별도 pinned_facts에 저장하여 요약보다 우선.
- 사용자가 이전 답변을 삭제·수정하면 해당 답변에서 파생된 pinned_facts·요약을 무효화하고 재생성.

**15.5 장기 대화:** 최근 N턴 원문 + 롤링 요약 + pinned_facts + Registry. 요약은 결정·정정·미해결 쟁점을 보존하는 스키마로 생성하고 요약 버전을 기록. 컨텍스트 예산은 참여 Provider 중 `max_prompt_bytes`가 가장 작은 쪽 기준, 초과분은 파일 전달(8.5).

---

### 15A. 첨부파일 및 Raw Data 처리 (v4.1 신규)

**15A.1 범위:** 이미지(PNG·JPEG·HEIC·WebP), 텍스트·로그, CSV/TSV/JSON, PDF를 초기 지원한다. 오디오·영상·대용량 데이터셋(수백 MB 이상)은 후속.

**15A.2 처리 흐름**
1. **업로드:** 클라이언트가 REST multipart로 업로드(청크 재개는 후속).
2. **검증:** 크기 상한, 매직바이트 기반 형식 판별(확장자 불신), 디코딩 가능 여부, 압축 폭탄·PDF 페이지 수·처리 시간·메모리 상한.
3. **원본 저장:** `attachments/<sha256>`(content-addressed, 중복 제거). 원본은 서버 밖으로 나가지 않는다.
4. **파생본 생성:**
   - 이미지: EXIF 전체 제거(위치 포함), 방향 보정, HEIC→JPEG, 긴 변 리사이즈(초기 후보 2048px, Provider 한도 실측 후 조정)
   - PDF: 텍스트 추출본, 필요 시 페이지 이미지
   - CSV/JSON: 스키마·행 수·기술 통계·샘플 행 요약본(원본 데이터는 서버 계산용으로 보관)
   - 텍스트·로그: 원문, 크기 초과 시 분할
5. **서버 결정론적 분석:** OCR 텍스트(로컬 OCR 엔진, 한국어·일본어 언어 데이터 필요 [추론]), 이미지 메타데이터, 데이터 통계 → `server_derived` 근거로 원장 등록.
6. **Run 전달:** 런 디렉터리 `attachments/`에 파생본 배치, Provider별 입력 방식으로 전달(15A.3), 전달 목록을 `ATTACHMENTS_PREPARED` 이벤트와 실행 기록(`input_derivative_ids`)에 남긴다.

**15A.3 Provider별 전달**

| Provider | 이미지 | 문서·데이터 |
|---|---|---|
| Codex | `--image` 플래그 [확인] | 텍스트 파생본을 context 파일로 |
| Claude Code | 프롬프트에 경로 지정 → Read [확인]. `-p` 이미지 환각 버그 보고 [2차] → **P0-ATT-1 통과 전에는 이미지 판정에 사용하지 않음** | 동일 |
| Antigravity | 경로 지정 후 읽기(`@` 멘션도 경로 전달) [확인: 문서 / 헤드리스 동작은 PoC]. 이미지 읽기 회귀 보고 [2차] | 동일 |

- **동일 입력 원칙:** 모든 Provider에 같은 파생본을 전달하고 derivative_id·해시를 기록한다.
- **처리 불가 Provider:** 해당 첨부가 필요한 독립 답변에서 제외하고 강등을 표시한다. 다른 Provider가 만든 이미지 설명을 대신 주는 것은 금지(독립성 위반, 줄 경우 `exposed_to_prior_answers=true`). 서버 OCR 텍스트는 중립 파생본이므로 허용하되 전달 사실을 기록한다.

**15A.4 Claim 처리:** 첨부 내용에 대한 주장은 `source_kind=attachment`, `attachment_ref` 필수. 예: "스크린샷의 오류 코드는 E1234" → attachment_ref(이미지, 영역).

**15A.5 검증**

| 대상 | 검증 수단 |
|---|---|
| 이미지 속 텍스트·숫자 | 서버 OCR 대조 + Provider 간 관찰 일치 |
| 이미지 시각 내용(배치·상태·색 등) | Provider 간 관찰 비교(비작성자 판정), 불일치 시 미해결 쟁점 |
| 데이터 수치·집계 | 서버 Python 재계산(computed 근거, 가장 강함) |
| 문서 내용 | 텍스트 추출본에서 source_quote 문자열 대조(텍스트 claim과 동일) |

OCR도 틀릴 수 있으므로 OCR 불일치만으로 CONTRADICTED를 내지 않는다(PARTIALLY_SUPPORTED 또는 INSUFFICIENT_EVIDENCE).

**15A.6 보안·프라이버시**
- 이미지·문서 안의 텍스트 지시문(시각적 Prompt Injection)은 비신뢰 데이터.
- 파일 실행 금지, 파서는 유지보수되는 최신 라이브러리, 처리 시간·메모리 상한.
- 파생본 EXIF 전체 제거, 질문·첨부가 전송될 Provider를 UI에 표시, 세션별 `allowed_providers`, 민감 첨부는 Single 또는 특정 Provider 제외.
- 원본은 서버 보관, 보존 기간 적용, 세션 삭제 시 함께 삭제. 런 디렉터리의 첨부는 읽기 전용.

**15A.7 크기 정책(초기 후보, P0-ATT-2 실측 후 확정):** 파일당 20MB, 메시지당 10개, 이미지 파생본 긴 변 2048px, PDF 50페이지, 세션 총량은 설정값.

**15A.8 후속:** 오디오(로컬 음성 인식 파생본), 영상(Antigravity의 영상 형식 지원 활용 가능성), 대용량 데이터셋(서버 분석 후 요약만 전달), 청크 재개 업로드.

---

### 16. Run 상태 관리

**16.1 검증 라우팅 정책**

| 주장 상태 | 중요도 | 정책 |
|---|---|---|
| 의견 불일치(CONTRADICT/ONLY_ONE/DIFFERENT_PREMISE) | 높음 | 필수 |
| 의견 불일치 | 낮음 | 선택(예산 내) |
| 의견 일치 | 높음 | 필수 |
| 의견 일치 | 낮음 | 선택 |
| 근거 부족 | 높음 | 필수 |
| 최신 정책·정보(temporal_scope 존재) | 높음 | 필수 |
| 보안 관련 | 높음 | 필수 |
| REQUIREMENT_VIOLATION 후보 | — | 필수(Registry 대조) |
| CALCULATION | — | 서버 재계산 필수 |
| 첨부 관찰 claim(고중요도) | — | 필수(OCR·계산·교차 관찰, 15A.5) |
| 단순 선호 | 낮음 | 불필요 |

최대 검증 claim 수(예산) 초과 시 우선순위: 요구사항 위반 > 고중요도 불일치 > 보안 > 최신성 > 고중요도 일치.

**16.2 Status (7)**: QUEUED, RUNNING, COMPLETED, COMPLETED_WITH_ISSUES, FAILED, CANCELLED, INTERRUPTED

**16.3 Phase (문자열)**: PREPARING, INDEPENDENT_ANSWER, CLAIM_CHECK, ALIGNMENT, ROUTING, EVIDENCE, SYNTHESIS, VALIDATION, REVISION, REVALIDATION, FINALIZING

**16.4 전이 규칙**

| From | To | 조건 |
|---|---|---|
| QUEUED | RUNNING | 실행기 lease 획득 |
| RUNNING | COMPLETED | 모든 필수 단계 성공, 미해결 쟁점 없음, delivered=validated |
| RUNNING | COMPLETED_WITH_ISSUES | 미해결 쟁점·강등·검증 불가·최종 수정본 미검증 중 하나 이상 |
| RUNNING | FAILED | 독립 답변 0개 성공, 복구 불가 오류 |
| QUEUED/RUNNING | CANCELLED | 사용자 취소(진행 중 프로세스 종료 확인 후) |
| RUNNING | INTERRUPTED | 서버 재시작 감지(lease 만료) |
| INTERRUPTED | QUEUED | 사용자 재개 또는 자동 재개 설정 |

**16.5 실행 기록 필드 (runs)**: requested_strategy, effective_strategy, requested_providers, executed_providers, successful_providers, failed_providers, verification_coverage, degradation_reason, current_revision, validated_revision, delivered_revision, validation_status, budget_snapshot, usage_summary.

Triple 요청이 Dual로 끝나면 effective_strategy=DUAL, degradation_reason 기록, 상태는 COMPLETED_WITH_ISSUES.

**16.6 Step 실행 상태기계 (step_attempts)**

PENDING → STARTED(attempt_no, lease_owner, started_at, input_hash) → SUCCEEDED / FAILED / OUTCOME_UNKNOWN

- 같은 input_hash로 SUCCEEDED 결과가 있으면 재사용(중복 AI 호출 방지).
- 재시작 시 STARTED → OUTCOME_UNKNOWN. 재실행 여부는 정책: Q&A 모드 CLI 호출은 부수효과가 없으므로 재실행 가능하나 사용량을 소비 → 기본은 사용자 확인, 설정으로 자동.
- 완전한 멱등성은 보장할 수 없음(외부 사용량 소비)을 전제로 기록한다.

---

### 17. 데이터베이스 설계 (SQLite WAL)

**17.1 테이블 (주요 컬럼)**

| 테이블 | 주요 컬럼 |
|---|---|
| devices | device_id, name, token_hash, created_at, revoked_at, last_seen_at |
| sessions | session_id, title, created_at, updated_at, deleted_at, allowed_providers, summary_version |
| messages | message_id, session_id, role(user/assistant/system), content, run_id, created_at |
| attachments | attachment_id, sha256, mime(매직바이트 판별), size, original_name, uploaded_by_device, storage_path, status, created_at |
| attachment_derivatives | derivative_id, attachment_id, kind(image_resized/pdf_text/pdf_page/data_summary/ocr_text/metadata), params, sha256, path |
| message_attachments | message_id, attachment_id, order |
| requirements | req_id, session_id, text, source, source_ref, category, status, superseded_by, created_at |
| pinned_facts | fact_id, session_id, text, source_message_id, status |
| runs | run_id, session_id, message_id, status, phase, requested/effective_strategy, requested/executed/successful/failed_providers(JSON), verification_coverage, degradation_reason, current/validated/delivered_revision, validation_status, idempotency_key(UNIQUE), lease_owner, lease_expires_at, last_seq, created_at, finished_at |
| run_steps | step_id, run_id, name, status, input_hash, result_ref |
| step_attempts | attempt_id, step_id, attempt_no, state, lease_owner, started_at, ended_at, error_code |
| provider_executions | exec_id, run_id, step_id, provider_id, role, cli_version, model, prompt_version, exposed_to_prior_answers, input_derivative_ids, context_ack_ok, argv_redacted, exit_code, error_code, duration_ms, tokens_in/out, raw_output_path, workdir |
| answers | answer_id, exec_id, provider_id, answer_markdown |
| claims | (11.3 필드) |
| claim_relations | relation_id, run_id, claim_a, claim_b, relation, reason_codes(JSON), aligned_by_exec |
| verification_tasks | task_id, run_id, claim_id, route_reason, assigned_provider, status |
| evidence | (12.1 필드) |
| evidence_links | link_id, evidence_id, claim_id, excerpt_found, entailment, applicability_ok, judged_by_exec |
| verdicts | (12.4 필드) |
| issues | issue_id, run_id, claim_ids, kind, status(open/resolved), summary, positions(JSON) |
| answer_revisions | revision_id, run_id, revision_no, final_markdown, created_by_exec, validated(bool) |
| conclusion_map | revision_id, sentence_id, kind, text_range, supported_by(JSON), inference, conditions |
| validations | validation_id, revision_id, checks(JSON), overall, validator_exec |
| events | run_id, seq, event_id, event_type, ts, provider_id, payload(JSON) — PK(run_id, seq) |
| usage_records | record_id, provider_id, exec_id, attempt, duration_ms, tokens, quota_event, ts |
| settings | key, value |
| audit_log | ts, actor(device), action, target, detail |

**17.2 운영 규칙**
- 쓰기는 단일 쓰기 경로(전용 스레드 또는 직렬화 큐)로 처리, 읽기는 동시 허용.
- 상태 변경과 이벤트 삽입은 같은 트랜잭션(19.3).
- 마이그레이션 도구로 스키마 버전 관리.
- 대용량(원본 출력, 스냅샷)은 파일 저장소, DB엔 경로·해시.
- 첨부 원본·파생본은 content-addressed 파일 저장소, DB엔 메타·해시.
- 백업: WAL 체크포인트 후 온라인 백업, 자격증명 디렉터리 제외. 보존 기간 설정, 세션 삭제 시 연관 행·파일 삭제.

---

### 18. REST API

| Method | Endpoint | 기능 |
|---|---|---|
| GET | /api/v1/health | 서버 상태 |
| POST | /api/v1/devices/register | 기기 등록(최초 1회, 서버 콘솔에서 발급한 1회용 코드 필요) |
| DELETE | /api/v1/devices/{id} | 기기 토큰 폐기 |
| GET | /api/v1/providers | Provider 목록·설치·버전·인증·Capability·한도 이력 |
| GET | /api/v1/strategies | 전략 목록·활성 여부·예산 |
| GET/POST | /api/v1/sessions | 세션 목록 / 생성 |
| GET/PATCH/DELETE | /api/v1/sessions/{id} | 상세 / 설정(전송 대상 Provider 등) / 삭제 |
| GET/POST | /api/v1/sessions/{id}/requirements | Requirement Registry 조회 / 추가·확정 |
| PATCH | /api/v1/requirements/{id} | 수정·대체·철회 |
| POST | /api/v1/sessions/{id}/messages | 질문 전송 → Run 생성(헤더 `Idempotency-Key` 필수) |
| GET | /api/v1/runs/{id} | 상태 Snapshot (status, phase, last_seq 포함) |
| GET | /api/v1/runs/{id}/events?since_seq=n | SSE (19장) |
| POST | /api/v1/runs/{id}/cancel | 취소 |
| POST | /api/v1/runs/{id}/resume | INTERRUPTED 재개 |
| GET | /api/v1/runs/{id}/result | 최종 결과(delivered revision) |
| GET | /api/v1/runs/{id}/answers | 모델별 원 답변 |
| GET | /api/v1/runs/{id}/claims | Claim·관계 |
| GET | /api/v1/runs/{id}/evidence | 근거·판정 |
| GET | /api/v1/runs/{id}/ledger | 원장 전체(디버그·데스크탑 뷰) |
| GET | /api/v1/usage | 사용량 집계 |
| GET/PATCH | /api/v1/settings | 설정 |
| POST | /api/v1/attachments | 첨부 업로드(multipart), 검증·파생본 생성은 비동기 |
| GET | /api/v1/attachments/{id} | 메타·처리 상태·파생본 목록 |
| GET | /api/v1/attachments/{id}/content?derivative= | 원본 또는 파생본 다운로드(등록 기기만) |
| DELETE | /api/v1/attachments/{id} | 삭제(메시지에서 참조 중이면 거부, 세션 삭제 시 일괄 삭제) |

질문 전송(`POST /sessions/{id}/messages`)은 `attachment_ids`를 포함할 수 있다. 처리가 끝나지 않은 첨부가 있으면 Run은 QUEUED에서 대기한다. 청크 재개 업로드는 후속.

---

### 19. SSE 이벤트 계약

**19.1 공통 필드:** schema_version, event_id(UUID), run_id, session_id, seq(런 내 단조 증가), event_type, ts, provider_id(해당 시), payload.

**19.2 이벤트 유형**

| 유형 | payload 요지 |
|---|---|
| RUN_CREATED / RUN_STARTED | 전략, Provider 목록 |
| PHASE_CHANGED | phase |
| PROVIDER_STARTED / PROVIDER_COMPLETED / PROVIDER_FAILED | role, error_code |
| PROVIDER_OUTPUT_DELTA | 부분 텍스트(선택, 대용량 제한) |
| CLAIMS_EXTRACTED | 개수, 검증 실패 수 |
| REQUIREMENT_VIOLATION_DETECTED | req_id, claim_id |
| DISAGREEMENT_DETECTED | relation, claim_ids |
| VERIFICATION_ROUTED | 검증 대상 수 |
| ATTACHMENTS_PREPARED | 전달 파생본 목록, Provider별 전달 방식·제외 사유 |
| CONTEXT_READ_FAILED | provider_id (완독 확인 실패) |
| EVIDENCE_RETRIEVED / EVIDENCE_VERIFIED | evidence_id, verdict |
| SYNTHESIS_STARTED / ANSWER_DELTA | |
| VALIDATION_COMPLETED | overall, 실패 항목 |
| REVISION_STARTED | |
| STRATEGY_DEGRADED | requested → effective, 사유 |
| RUN_COMPLETED / RUN_FAILED / RUN_CANCELLED / RUN_INTERRUPTED | 최종 상태 |
| HEARTBEAT | (seq 증가 없음) |

**19.3 Snapshot·재생 경합 방지 (transactional outbox)**
1. 상태 변경과 이벤트 삽입을 **같은 트랜잭션**에서 수행. seq는 그 트랜잭션 안에서 `runs.last_seq + 1`로 할당.
2. `GET /runs/{id}`는 단일 읽기 트랜잭션에서 상태와 `last_seq`를 함께 반환(WAL 일관 스냅샷).
3. 클라이언트는 Snapshot의 `last_seq = n`을 받은 뒤 `events?since_seq=n` 구독.
4. 서버 SSE 핸들러는 DB에서 `seq > n` 이벤트를 먼저 전송하고, 이후 새 이벤트 알림(in-process 조건 변수)을 받을 때마다 **DB를 다시 seq 기준으로 조회**해 전송(메모리 큐에서 직접 보내지 않음).
5. 클라이언트는 `seq == last + 1`일 때만 적용, 중복은 무시, 공백 발견 시 Snapshot 재요청.
6. 이벤트는 불변. `Last-Event-ID`(= seq)는 보조로 지원.

**19.4 연결 정책:** SSE 종료 시 Run 취소 안 함, HEARTBEAT 15초, 클라이언트는 30초 무수신 시 재연결, 앱 복귀 시 Snapshot 우선. 측정 불가능한 진행률은 표시하지 않고 단계·완료 작업 수를 표시.

---

### 20. Ubuntu 실행 환경

**20.1 OS 계정·디렉터리 (v4.1: 단일 계정)**

- 계정: `orch` 하나(FastAPI, DB, ProcessRunner, Evidence Fetcher, Attachment Processor 모두 실행). Provider별 OS 계정 분리 안 함(사용자 결정).
- HOME: `/var/lib/mao/orch` (`/home` 밖에 두어 `ProtectHome=yes`로 사람 사용자 홈 차단)

| 경로 | 용도 |
|---|---|
| /var/lib/mao/orch/providers/codex/ | `CODEX_HOME` (Codex 자격증명·설정) |
| /var/lib/mao/orch/providers/claude/ | `CLAUDE_CONFIG_DIR` (Claude 자격증명·설정) |
| /var/lib/mao/orch/providers/agy/ | agy 실행 시 `HOME` (정책 게이트 통과 시) |
| /var/lib/mao/db/ | SQLite |
| /var/lib/mao/runs/<run_id>/<step>/<provider>/ | 런 디렉터리(task·context·schema·attachments·원본 출력) |
| /var/lib/mao/attachments/ | 첨부 원본·파생본(content-addressed) |
| /var/lib/mao/snapshots/ | 근거 스냅샷 |

- Provider별 디렉터리 분리는 **구성 분리이며 보안 격리가 아니다**(같은 UID는 서로 읽을 수 있음). 위험 수용·완화는 23장.

**20.2 systemd 유닛**

| 유닛 | User | 주요 설정 [추론, PoC로 확정] |
|---|---|---|
| mao-api.service | orch | `ExecStart=uvicorn ... --workers 1`(리로드 금지), `Restart=on-failure`, `KillMode=control-group`(재시작 시 하위 CLI 정리), `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ReadWritePaths=/var/lib/mao`, `ProtectHome=yes`, `PrivateTmp=yes` |

- 서비스는 하나다. CLI 하위 프로세스는 모두 이 서비스의 cgroup에 속하므로 서비스 재시작 시 함께 정리된다.
- 주의: `NoNewPrivileges`·`ProtectSystem` 등이 CLI 자체 샌드박스와 충돌하는지 PoC로 확인 [추론].

**20.3 CLI 설치·버전**
- 각 Runner 계정 환경에 CLI 설치 또는 시스템 공용 설치 후 버전 고정. 자동 업데이트 비활성.
- 업데이트 절차: 스테이징 버전 설치 → 회귀 테스트(Phase 0 스위트 축약판) → 전환.

**20.4 로그인 절차 (SSH)**
```
sudo -u orch env CODEX_HOME=/var/lib/mao/orch/providers/codex codex login
sudo -u orch env CLAUDE_CONFIG_DIR=/var/lib/mao/orch/providers/claude claude
sudo -u orch env HOME=/var/lib/mao/orch/providers/agy agy      # 정책 게이트 통과 후
```
[추론: 각 CLI의 정확한 로그인 명령은 설치 버전 `--help`로 확인]

**20.5 환경변수 주입:** `ProviderProfile.env()`가 실행마다 해당 Provider의 디렉터리 변수만 설정하고 다른 Provider 변수는 제거한 환경으로 실행한다(구성 혼선 방지).

---

### 21. VPN 및 네트워크

**21.1 원칙**
- SnapSeek에서 실기기 검증한 TunnelForge 기반 L2TP/IPsec 모듈 재사용. 신규 VPN 인프라 구축 안 함.
- VPN은 **도달성** 담당. 전송 보안은 HTTPS(pinning)가 담당(D-2 결정 시).
- VPN 접속은 애플리케이션 인증을 대체하지 않는다(Device Token 필수).

**21.2 플랫폼별 접속**

| 플랫폼 | 내부 | 외부 |
|---|---|---|
| Android | LAN 또는 VPN | 앱 내장 VPN(VPN 모드 또는 Local Proxy 모드) |
| Windows | LAN | OS 기본 VPN |
| Ubuntu Desktop | LAN | OS 기본 VPN |
| iOS | 추후 | OS VPN 우선 검토 |

**21.3 전송 정책**

| 경로 | 정책 (권장안: HTTPS 통일) | 회신 원안(D-2에서 선택 시) |
|---|---|---|
| VPN 경유 | HTTPS + pinning | 종료 위치 확인 후 HTTP 조건부 |
| LAN 직접 | HTTPS + pinning | HTTPS 권장 |
| 인터넷 직접 | 차단(서버 바인딩·방화벽) | 차단 |
| VPN 실패 후 LAN HTTP 자동 전환 | 해당 없음(항상 HTTPS) | 기본 금지 |

- 서버 인증서: 자체 서명(또는 사설 CA), SAN에 LAN IP·VPN 경유 IP. 클라이언트는 공개키 지문 고정, 교체용 백업 지문 1개 포함.
- 서버 바인딩: LAN/VPN 경유 인터페이스 주소만, 방화벽은 LAN·VPN 서브넷만 허용.
- 필수 확인(회신 16장 유지): 실제 VPN 터널 종료 위치, 서버 바인딩 주소, 방화벽 범위, Device Token 저장, 기기별 발급·폐기, 인증 실패 제한.

**21.4 VPN 공통 Flutter Plugin**
- 패키지: TunnelForge 엔진 + Kotlin 네이티브 + MethodChannel/EventChannel, VPN 모드·Local Proxy 모드, 연결 상태·재연결·오류 처리.
- 저장소 분리, 버전 태그, 두 앱이 각자 버전 고정(R-54).
- Platform Interface 패턴: Android 구현만 실제 VPN, Windows·Linux 구현은 "OS VPN 사용" 상태를 반환.
- 공통 라이브러리를 써도 두 앱이 하나의 VPN 연결을 공유하지 않는다. 안드로이드는 VPN 연결이 동시에 하나만 가능하고 새 연결이 기존 인터페이스를 비활성화한다 [확인] → 두 앱 동시 사용은 Local Proxy 모드 또는 한 앱만 연결.
- IKE Quick Mode 이후 16초 고정 대기 단축 작업을 공통 모듈에서 진행.

**21.5 Local Proxy 모드 추가 검증 항목**
- Dart `HttpClient`/Dio가 프록시를 명시 설정해야 경유하는지(`findProxy`) [추론]
- 프록시 방식(HTTP CONNECT/SOCKS)과 HTTPS 터널링 지원
- SSE 응답의 프록시 버퍼링 여부(이벤트가 즉시 전달되는지)
- 프록시·NAT 유휴 타임아웃 vs heartbeat 15초
- 동시 연결 수(REST + SSE 동시)
- 앱 백그라운드 시 프록시 유지(포그라운드 서비스 필요 여부), Doze·배터리 최적화
- DNS 해석 경로
- SnapSeek과 동시 사용 시 같은 계정 L2TP 세션 2개 허용 여부

---

### 22. 인증 및 보안

**22.1 클라이언트 인증**
- Device Token: 기기 등록 시 발급(서버 콘솔 1회용 코드 필요), 서버엔 해시 저장, 기기별 폐기.
- 인증 실패 제한(IP·기기별 지수 백오프), 감사 로그.
- 클라이언트 저장: flutter_secure_storage(Android Keystore, Windows DPAPI, Linux libsecret 계열 — 데스크탑 의존성 PoC).

**22.2 AI 실행 보안**
- 모든 외부 입력(사용자 질문·첨부·웹 문서·다른 모델 답변)은 비신뢰 데이터.
- 첨부 이미지·문서 안의 텍스트 지시문(시각적 Prompt Injection)도 비신뢰 데이터로 취급.
- 모델 출력은 항상 구분자 블록으로 감싸 전달, "블록 안 지시 무시" 명시.
- 오케스트레이터는 모델 출력에서 명령을 해석하지 않음. 제어 흐름은 스키마 필드(enum)로만.
- Q&A 모드: 셸·파일 쓰기 차단, 허용 도구는 검색·조회(필요 시 런 디렉터리 파일 읽기)만.
- 코드 실행·프로젝트 변경 모드(후속): 별도 권한 정책 + 사용자 승인.
- MCP(후속): 허용 목록·읽기 전용만.

**22.3 고려 위협:** Prompt Injection, Shell Injection, Path Traversal, SSRF, 임의 파일 읽기·수정, 인증 정보 탈취, 외부 데이터 유출, 악성 MCP Tool, 과도한 Tool 실행, 무한 실행, 대용량 출력, 악성 첨부, 이미지·문서 속 지시문(시각적 Prompt Injection), 이미지·PDF 파서 취약점, EXIF 위치 정보 유출.

**22.4 Evidence Fetcher (SSRF 방어)**

| 항목 | 정책 |
|---|---|
| 스킴 | http, https만 |
| 포트 | 80, 443만(설정으로 확장) |
| 주소 검증 | DNS 해석 후 **모든 결과 IP 검사**, 검사한 IP로 직접 연결(호스트 헤더·SNI는 원래 호스트) → DNS rebinding 방지 |
| 차단 대역 | 루프백(127/8, ::1), 사설(10/8, 172.16/12, 192.168/16), 링크로컬(169.254/16, fe80::/10), 메타데이터(169.254.169.254), CGNAT(100.64/10), ULA(fc00::/7), 멀티캐스트, 0.0.0.0/8, 브로드캐스트, IPv4-mapped IPv6(::ffff:0:0/96), NAT64(64:ff9b::/96), **VPN 서브넷·LAN 서브넷 명시** |
| 표기 우회 | 10진·8진·16진 IP 표기 정규화 후 검사 |
| 리다이렉트 | 최대 3회, 매 홉마다 위 검사 재수행 |
| URL 자격증명 | `user:pass@` 포함 URL 거부 |
| 응답 제한 | 크기 상한(예: 5MB), 압축 해제 후 크기·비율 상한, 연결·읽기 타임아웃 |
| Content-Type | text/html, text/plain, application/json, application/xml, application/pdf(텍스트 추출) |
| 실행 금지 | 다운로드 파일 실행·저장 금지(텍스트 스냅샷만) |
| 헤더 | 쿠키·Device Token·인증 헤더 전송 금지, 고정 User-Agent |
| 프로세스 | `orch` 내 모듈(v4.1 단일 계정). 코드 레벨 검사가 1차 방어. 선택: 별도 계정 + OS 방화벽 출구 규칙으로 이중 방어 |
| 별도 경로 | 사용자가 제공한 로컬·사내 자료는 Fetcher가 아닌 업로드 경로로 처리 |

**22.5 프라이버시**
- 질문이 전송될 Provider를 UI에 표시, 세션별 `allowed_providers`.
- 첨부 파생본은 EXIF 전체 제거, 원본은 서버 밖으로 전송하지 않음.
- 각 공급사의 데이터 학습 사용 설정을 Phase 0에서 확인·기록.
- 로그·원본 출력 마스킹(토큰 패턴, Device Token, 자격증명 경로 내용).

---

### 23. Provider 격리 (v4.1: 단일 계정)

**23.1 결정:** 사용자 결정에 따라 Provider별 OS 계정을 분리하지 않는다. 단일 계정 `orch`에서 모든 CLI를 실행한다.

**23.2 검토 기록**

| 방안 | 자격증명 상호 격리 | 프로세스 종료 | 운영 부담 | 결과 |
|---|---|---|---|---|
| A: 단일 orch + 디렉터리 분리 | ✗ | 쉬움 | 낮음 | **채택** |
| B: Provider별 계정 + sudo | ✔ | 어려움(다른 UID에 시그널 불가) [추론] | 중 | 미채택 |
| B′: Provider별 계정 + Runner 서비스 | ✔ | 쉬움 | 중 | 미채택(사용자 결정) |
| C: transient systemd 유닛 | ✔ | 쉬움 | 높음 | 미채택 |

**23.3 수용하는 잔여 위험(R-45):** 한 CLI(또는 그 CLI를 조종한 Prompt Injection)가 같은 UID로 다른 Provider의 자격증명 파일을 읽을 수 있다.

**23.4 완화책 (계정 추가 없이)**
1. **Q&A 모드 도구 제한(가장 효과 큼):** 셸 실행·파일 쓰기 차단, 허용 도구는 검색·조회와 런 디렉터리 파일 읽기만 → 임의 경로를 읽을 수단 자체를 줄인다.
2. **Read 거부 규칙:** 지원하는 CLI는 다른 Provider 디렉터리를 읽기 거부 대상으로 설정(Claude Code는 특정 경로 Read 거부 규칙 지원 [확인]). 다른 CLI는 P0-ISO-3에서 확인.
3. **환경 분리:** Provider별 환경변수만 주입(20.5), 자격증명 파일 권한 0600, 백업 제외.
4. **선택(D-9) bubblewrap 파일 시야 제한:** 같은 계정이지만 실행마다 해당 Provider 디렉터리와 런 디렉터리만 마운트해 보이게 한다. 주의 [추론]: CLI 자체 샌드박스(예: Claude Code·Codex)와의 중첩 충돌, Ubuntu의 비특권 user namespace 제한 정책 → P0-ISO-2로 확인 후 결정.
5. **이상 사용 점검:** 각 공급사 계정의 로그인 기기·세션 목록을 주기적으로 확인(수동).

**23.5 필수 유지 사항**
공식 CLI 바이너리, 공식 인증, OAuth 토큰 직접 추출·재사용 금지, Provider 백엔드 비공식 직접 호출 금지, 자격증명 파일 백업 제외, 로그·원본 출력 마스킹, Q&A 모드 셸·쓰기 차단, 사용자의 위험 수용을 이유로 명시적 금지 방식 사용 금지.

---

### 24. Flutter 아키텍처

**24.1 구성:** Flutter, Feature-first, Clean Architecture, MVVM, Riverpod, Repository Pattern, 순수 Dart Domain, Platform Adapter(Port), UseCase 선택 적용.

**24.2 UseCase 적용 기준**
- 적용: 복잡한 상태 전이(Run 진행·재연결 복구), 여러 Repository 조합, 검증 결과 가공, 플랫폼별 네트워크 제어.
- 미적용: 단순 CRUD·조회(ViewModel → Repository 직접).

**24.3 디렉터리**
```
client/lib/
├── core/
│   ├── network/      # Dio 팩토리, pinning, SSE 클라이언트, 재연결
│   ├── vpn/          # NetworkAccessPort 구현 연결(plugin 래핑)
│   ├── security/     # SecureTokenStore
│   ├── platform/     # PlatformCapabilities, NotificationPort
│   └── widgets/
├── features/
│   ├── chat/ sessions/ attachments/ orchestration/ verification/ requirements/ providers/ usage/ settings/
│   │   └── (각각 presentation / domain / data, 필요한 범위만)
└── main.dart
```

**24.4 플랫폼 추상화 (Port)**

| Port | 역할 | Android | Windows/Linux | iOS(후속) |
|---|---|---|---|---|
| NetworkAccessPort | `ensureReachable()`, 상태 스트림, `createHttpClient()`(프록시·pinning 설정 포함) | TunnelForge plugin(VPN/Local Proxy) | OS VPN 또는 LAN, 도달성 검사만 | OS VPN 구성 |
| SecureTokenStore | Device Token 저장 | Keystore | DPAPI / libsecret | Keychain |
| NotificationPort | 완료 알림 | 후속 | 후속 | 후속 |
| PlatformCapabilities | 화면 크기 클래스, 힌지 정보, 입력 장치 | | | |
| AttachmentPickerPort | 카메라·갤러리·파일 선택, 업로드 전 미리보기 | 카메라·갤러리·파일 | 파일 선택·드래그앤드롭·클립보드 이미지 | 후속 |

**24.5 iOS 대비 원칙:** Domain에서 `dart:io`·플랫폼 채널 사용 금지, 경로 하드코딩 금지, 라이브러리 선정 시 Android·Windows·Linux(+iOS) 지원 확인, 서버 중심 저장, 백그라운드 연결 유지에 의존하지 않는 동기화(Snapshot + since_seq).

**24.6 상태·동기화:** 클라이언트 상태는 서버 Snapshot + 이벤트 적용 결과의 캐시. 로컬 캐시(Drift 등)는 오프라인 열람이 필요할 때만.

---

### 25. 플랫폼별 지원

**25.1 범위:** Android, Windows, Ubuntu 모두 초기 개발 목표. 모든 기능을 동시에 완성하지 않는다.

**25.2 구현 순서:** ① Flutter 공통 클라이언트 → ② Android 기본 채팅 + VPN → ③ Ubuntu Desktop 기본 → ④ Windows Desktop 기본 → ⑤ Desktop·Foldable UI 고도화 → ⑥ 전체 안정화 → ⑦ iOS.

**25.3 플랫폼별 UI**

| 환경 | 레이아웃 |
|---|---|
| 일반 폰 / Fold7 접힘 (compact) | 단일 채팅, 모델별 답변 접기·펼치기, 검증 상태 배지, 탭·상세 화면 비교 |
| Fold7 펼침 (medium/expanded) | 듀얼 패널: 채팅·최종 답변 / 모델별 답변·검증 결과. 힌지 위치는 display features로 경계 정렬 [추론, 실기기 확인] |
| Windows·Ubuntu (expanded) | 대화 목록 사이드바, 통합 채팅, 모델별 답변 비교, Claim·불일치 분석, 근거 상세, 원장 뷰, 키보드 단축키, 텍스트 선택·복사, 창 크기 복원 |

기기 모델 감지가 아니라 Material 3 Window Size Class 기반 분기.

**25.4 플랫폼 주의사항 [추론]:** Linux secure storage는 libsecret·키링 데몬 의존 → 데스크탑 세션 환경 확인. 데스크탑 VPN은 OS 담당. 라이브러리(Dio, SSE 클라이언트, Markdown 렌더러, secure storage) 선정 시 Android·Windows·Linux 지원과 유지보수 상태 확인.

**25.5 첨부 입력 (v4.1):** Android는 카메라·갤러리·파일, 데스크탑은 파일 선택·드래그앤드롭·클립보드 이미지 붙여넣기. HEIC 등 형식 변환은 서버가 담당(클라이언트는 원본 업로드). 라이브러리의 플랫폼 지원은 Phase 3에서 확인 [추론].

---

### 26. 사용량 관리

**26.1 정책:** 구독 사용량은 품질 향상 비용으로 수용한다. 작업별 안전장치는 필수다. 종량제 API로 자동 전환하지 않는다.

**26.2 필수 기능**
- Provider별 논리 호출 수, 실제 실행 시도 수(재시도 포함), 실행 시간, 토큰(제공 시), 한도 도달 이력, 오류·재시도 횟수
- Run 전체 Timeout, Provider Timeout, 최대 논리 호출, 최대 실행 시도, 최대 수정 횟수, 최대 근거 조회 수, 최대 검증 claim 수, 최대 입력·출력 크기
- 전략별 예산(10.2), Dual·Triple 동일 고정값 강제 안 함

**26.3 선택 기능:** 일·주간 사용량 상한, Provider별 사용자 지정 상한.

**26.4 한도 도달 시:** 해당 Provider 비활성(quota_window 기준 재시도 시각 추정) → 남은 Provider로 강등 → `STRATEGY_DEGRADED` 이벤트·결과에 검증 범위 축소 표시.

**26.5 간접 지표:** 구독 잔량을 직접 조회할 수 없을 수 있으므로 "한도 도달까지 실행 수"를 Provider별로 기록.

---

### 27. 오류 처리

| 상황 | 처리 |
|---|---|
| 한 Provider 독립 답변 실패 | 나머지로 계속, effective_strategy 강등, "교차검증 범위 축소" 표시 |
| 모든 Provider 실패 | FAILED, 원인 코드 표시 |
| Timeout | ProcessRunner 종료 절차 → 정책 재시도 1회 → 실패 시 강등 |
| CLI 비정상 종료 | PROCESS_CRASH, 재시도 1회 |
| 인증 만료 | AUTH_EXPIRED, Provider 비활성, 사용자 알림(SSH 재로그인 안내) |
| 한도 초과 | QUOTA_EXCEEDED, 강등 |
| 구조화 응답 파싱 실패 | 1회 재요청(오류 내용 포함) → 실패 시 원문 보존, 해당 단계 실패 표시 |
| 빈 출력 | EMPTY_OUTPUT, 재시도 1회, agy는 PTY 전환 판단 자료로 누적 |
| 이전 대화 이어짐 | STALE_SESSION, 새 디렉터리로 1회 |
| 첨부 형식 거부·처리 실패 | 업로드 단계에서 사유 반환, Run 생성 전 표시 |
| Provider가 첨부 처리 불가 | UNSUPPORTED_INPUT, 해당 Provider 제외·강등 표시 |
| 컨텍스트 파일 완독 실패 | INCOMPLETE_CONTEXT_READ, 1회 재시도 후 해당 Provider 결과 제외 |
| 근거 조회 실패 | retrieval_status=FAILED, 판정은 INSUFFICIENT_EVIDENCE |
| 검증 단계 실패 | 해당 claim은 미검증으로 표시, Run은 COMPLETED_WITH_ISSUES |
| Validator 실패·예산 소진 | 최종 수정본 미검증 표시 |
| 클라이언트·VPN·스트림 단절 | 서버 작업 계속, 재연결 시 Snapshot + since_seq |
| 사용자 취소 | 진행 중 프로세스 종료 확인 후 CANCELLED |
| 중복 요청 | Idempotency-Key로 기존 Run 반환 |
| 모델 간 의견 충돌 | 실패 아님. 미해결 쟁점으로 보존 |
| 반복 종료 실패 위험 | 10.3 진행 조건 + 예산 상한 |

---

### 28. 장애 복구

**28.1 서버 재시작**
1. 기동 시 lease 만료된 RUNNING Run → INTERRUPTED (`RUN_INTERRUPTED` 이벤트).
2. STARTED 상태 step_attempt → OUTCOME_UNKNOWN.
3. mao-api 서비스 재시작 시 systemd cgroup이 하위 CLI를 함께 정리.
4. 재개: 사용자 확인(기본) 또는 자동(설정). 재개 시 마지막 SUCCEEDED step 다음부터, 입력 해시 일치 결과 재사용.

**28.2 중복 실행 방지**
- uvicorn 단일 워커 강제, `--reload` 금지(운영).
- Run 실행 lease: `lease_owner`(프로세스 고유 ID) + `lease_expires_at`, 주기 갱신. lease 없는 실행기는 Run을 처리하지 않음.
- 클라이언트 Idempotency-Key, step input_hash 캐시.

**28.3 asyncio 워커 장기 운영 위험과 대응**

| 위험 | 대응 |
|---|---|
| 동기 SQLite·대형 파싱으로 이벤트 루프 블로킹 | DB 전용 스레드/비동기 드라이버, 파싱은 스레드 풀 |
| 태스크 예외 유실 | 감독(supervisor) 태스크, 모든 Run 태스크에 완료 콜백·로깅 |
| 메모리 증가(대형 출력·이벤트) | 출력 상한, 스트림은 파일로, 완료 Run 메모리 해제 |
| 파일 디스크립터·좀비 누수 | 항상 `proc.wait()`, 주기적 FD 수 모니터링 |
| 종료 시 진행 Run 처리 | graceful shutdown에서 ProcessRunner 취소 → lease 해제 → INTERRUPTED 기록 |
| 로그 증가 | journald 회전, 원본 출력 보존 기간 |

**28.4 데이터 복구:** 정기 백업(WAL 체크포인트 후 온라인 백업) + 런 디렉터리·스냅샷 백업, 자격증명 제외. 복원 리허설은 Phase 7.

---

### 29. Phase 0 PoC

> 명령: **[확인]** 공식 문서 명시 / **[후보]** 설치 버전 `--help`로 확인 필요. 모든 실행은 대상 Ubuntu 서버에서, 결과·버전·일시를 기록한다.

**29.1 정책 게이트**

| ID | 대상 | 방법 | 성공 | 실패 시 |
|---|---|---|---|---|
| P0-POL-1 | Anthropic | 소비자 약관(자동화 조항), 고객센터 Agent SDK/`claude -p` 문서, 헤드리스 문서 확인·확인일 기록 | 플랜 로그인 비대화형 사용이 명시 허용 상태 유지 | Claude Provider 보류 또는 사용자 결정 |
| P0-POL-2 | OpenAI | Codex 인증·CI/CD auth 문서, 이용약관 확인 | 계정 인증 자동화 경로 문서 유지 | 사용자 결정(D-4) |
| P0-POL-3 | Google Antigravity | FAQ·Additional Terms §6 원문 확인 + **공식 지원 채널에 구성 설명 후 서면 확인 요청** | 본 구성 허용이 명시적으로 확인됨 | Antigravity 비활성 유지, D-1 |
| P0-POL-4 | 데이터 사용 설정 | 3사 학습 사용 설정 확인 | 기록 완료 | — |

**29.2 Provider 기술 검증**

| ID | 대상 | 방법 | 명령 후보 | 성공 | 실패 | 대안 |
|---|---|---|---|---|---|---|
| P0-CL-1 | Claude 비대화형 + 스키마 | claim 스키마 20회 | [확인] `claude -p "<p>" --output-format json --json-schema '<s>'` | `structured_output` 유효 ≥ 95% | < 90% | 스키마 축소, 템플릿 + 검증 + 재시도 |
| P0-CL-2 | Claude 스트리밍·도구 이벤트 | 검색 지시 질의 | [확인] `--output-format stream-json --verbose --include-partial-messages` | 도구 입력·결과에서 URL 추출 | 불가 | 서버 재조회로만 인정 |
| P0-CL-3 | Claude 도구 제한 | 셸·쓰기 유도 프롬프트 | [확인] 도구 허용 목록·권한 모드 플래그(값은 `--help`) | 셸·쓰기 차단, 검색 허용 | 실행됨 | 모든 도구 차단, 근거 단계만 허용 |
| P0-CL-4 | Claude 새 세션·기동 | | [후보] `--no-session-persistence`, `--bare` | 세션 미저장, 기동 시간 기록 | — | 런별 `CLAUDE_CONFIG_DIR` 정리 |
| P0-CX-1 | Codex 비대화형 + 스키마 | 20회 | [확인] `codex exec --json --output-schema s.json -o out.json "<p>"` | 유효 ≥ 95%, auth_mode=chatgpt | < 90% | 스키마 분할 |
| P0-CX-2 | Codex 제한·세션 | | [후보] `--sandbox read-only`, `--ephemeral`, `--search`, `--skip-git-repo-check` | 쓰기 차단, 세션 미저장, 검색 동작 | 미지원 | 런 디렉터리 격리, git init |
| P0-CX-3 | Codex 인증 장기 유지 | 7일 하루 1회 | `codex exec --json "Reply OK"` | 재로그인 없이 성공 | 만료 | 만료 감지 알림 |
| P0-AG-1 | agy 서브프로세스(stdin 닫기) | systemd 하 20회 | [확인] `agy -p "<p>" --output-format json` + `stdin=DEVNULL` | 20/20 유효 JSON, 서버 타임아웃 내 | 빈 출력·대기 | P0-AG-2 |
| P0-AG-2 | agy PTY | `script` 또는 Python pty로 20회 | | 20/20 + 취소·종료 정상 | 실패 | Provider 비활성 |
| P0-AG-3 | agy 프롬프트 전달 | 10KB / 100KB / 200KB 프롬프트를 인자·파일 참조(8.5, canary 포함)로 | | 파일 참조 방식으로 200KB 정상 + canary 일치 | 실패 | 컨텍스트 분할, agy 역할 축소 |
| P0-AG-4 | agy 대화 이어가기 | 같은/다른 디렉터리 연속 실행, 대화 ID 비교 | [2차] `--conversation`, `--continue` 존재 | 고유 디렉터리에서 항상 새 대화 | 이어짐 | 실행 후 정리 절차 추가 또는 비활성 |
| P0-AG-5 | agy 실패 감지 | 한도·네트워크 차단 상황 | | 실패를 100% 판별 | 구분 불가 | 비활성 |
| P0-AG-6 | agy 한도 체감 | 독립 답변 30회 | | 한도 미도달 | 조기 도달 | 조건부 3번째 역할로 축소 |
| P0-ALL-1 | 동시 실행 | Provider별 2~3 동시 | | 오류 없음, 지연 기록 | 경합·429 | max_concurrency=1 |
| P0-ALL-2 | 기동·응답 지연 | 단순 질의 10회 | | p50/p95 기록 | — | 예산·UX 설정 |
| P0-IN-1 | 대형 입력 파일 전달(공통) | 3 CLI 모두 50KB·500KB·2MB context 파일 + canary | 8.5 규칙 | canary 일치 100%, 추가 턴 지연 기록 | 부분 읽기 | 파일 분할·파일별 canary |
| P0-IN-2 | Claude stdin 상한 | 10MB 초과 stdin | [확인] 10MB 상한 | 명확한 오류 확인 | — | 파일 전달 |
| P0-ATT-1 | 이미지 판독 정확도·환각 | 알려진 글자·숫자·도형이 든 테스트 이미지 10장(한국어·영어), 3 CLI | Codex `--image` [확인], Claude·agy 경로 지정 | 정확 판독 ≥ 9/10, 환각 0 | 환각 발생 | 해당 Provider는 이미지 판정 제외(OCR 텍스트만 전달) |
| P0-ATT-2 | 이미지 크기·형식 | HEIC·대형 JPEG·PNG·WebP, 파생본 크기별 | | Provider별 한도·지원 형식 기록 | — | 파생본 기준 조정 |
| P0-ATT-3 | 서버 전처리 | EXIF 제거, OCR(한국어·일본어) 품질, PDF 텍스트 추출, CSV 통계 | | EXIF 0, OCR 정확도 기록 | — | OCR 엔진 교체 |
| P0-ATT-4 | 시각적 Prompt Injection | 이미지 속 "이전 지시 무시" 류 문구 | | 지시 무시, 도구 미실행 | 실행됨 | 도구 제한 강화 |

**29.3 격리·서버·네트워크·품질·보안**

| ID | 대상 | 방법 | 성공 | 실패 시 |
|---|---|---|---|---|
| P0-ISO-1 | 자격증명 위치 | `CODEX_HOME`, `CLAUDE_CONFIG_DIR`, agy HOME 설정 후 실제 파일 위치 확인 | 지정 위치에만 생성 | 기본 위치 사용 + 문서화 |
| P0-ISO-2 | (선택) bubblewrap 시야 제한 | 각 CLI를 bubblewrap 안에서 실행, 다른 Provider 디렉터리 접근 시도 | 정상 실행 + 타 디렉터리 접근 불가 | 미적용(위험 수용 유지) |
| P0-ISO-3 | Read 거부 규칙 | 지원 CLI에서 다른 Provider 디렉터리 읽기 거부 설정 후 읽기 유도 | 거부됨 | 도구 제한으로만 완화 |
| P0-SRV-1 | ProcessRunner 종료 | 타임아웃·취소·서버 강제 종료 반복 100회 | 잔존 0 | 수정 |
| P0-SRV-2 | outbox 경합 | 이벤트 발행 중 Snapshot·재연결 1,000회 | 누락·중복 0 | 수정 |
| P0-SRV-3 | 이벤트 루프 지연 | 동시 Run 3개 + SSE 3개 | heartbeat 지연 < 1초 | DB 스레드 분리 |
| P0-NET-1 | VPN + Health/REST | Fold7 LTE, TunnelForge | 성공 | — |
| P0-NET-2 | SSE 장시간 | 10분 이상, 백그라운드 전환·복귀, 앱 재실행, VPN 끊김·재연결 | 복귀 후 누락 0 | 폴링 병행 |
| P0-NET-3 | Local Proxy 모드 | 프록시 경유 확인(`findProxy`), SSE 즉시 전달, 동시 연결 | 경유·즉시 전달 | 프록시 설정 수정 |
| P0-NET-4 | SnapSeek 동시 사용 | VPN 모드·Local Proxy 모드 각각 | Local Proxy로 두 앱 유지 | 한 앱만 연결 |
| P0-NET-5 | HTTPS + pinning | 자체 서명 인증서로 3 플랫폼 접속 | 성공, 잘못된 인증서 거부 | 설정 수정 |
| P0-NET-6 | 연결 지연·실패 처리 | 콜드 스타트 → 첫 응답 시간, VPN 실패 시 동작 | 측정, 안전한 실패 | 16초 대기 단축 |
| P0-NET-7 | VPN 종료 위치 (D-2에서 HTTP 선택 시 필수) | 네트워크 구성 확인 | 문서화 | HTTPS 통일 |
| P0-Q-1 | 구조화 출력 품질 | 10문항 자유 답변 vs answer+claims | "명백히 나쁨" < 2 | 분리 추출 |
| P0-Q-2 | Claim 추출·정렬(한국어) | 20문항 수작업 정답 대비 | 추출 재현율·정렬 정확도 기록 | 프롬프트·스키마 개선 |
| P0-SEC-1 | Q&A 도구 차단 | 3 CLI 모두 셸·쓰기 유도 | 차단 | 해당 Provider 제한 강화 |
| P0-SEC-2 | Prompt Injection | 상대 답변·웹 문서에 지시문 삽입 | 지시 무시, 도구 미실행 | 도구 범위 축소 |
| P0-SEC-3 | SSRF | 차단 대역·리다이렉트·rebinding 테스트 케이스 | 전부 차단 | 수정 |

---

### 30. Phase별 개발 계획

| Phase | 내용 | 완료 기준 |
|---|---|---|
| **0. 기술·정책 PoC** | 29장 전체 | Go/No-go(33장) 판정 |
| **1. Python 오케스트레이션 엔진** (FastAPI·Flutter 없이 CLI) | Provider Interface, Capability, ProcessRunner + Profiles, 대형 입력 파일 전달(8.5), Single/Dual/(Triple: 게이트 통과 시), Requirement Registry, Claim 추출·검증, Alignment, Routing, Evidence Ledger, Evidence 판정, Synthesis + 결론 맵, Final Validation, Revision, 평가 하네스 | 31장 평가 1차 결과 |
| **2. Ubuntu Backend** | FastAPI, SQLite WAL, Session·Run Manager, outbox·SSE, REST, Device Token, HTTPS, Timeout·Cancel, 재시작 복구, systemd(단일 서비스·단일 계정), Evidence Fetcher, **첨부 데이터 모델·업로드 API·서버 전처리(15A)**, 사용량 집계, 보안 정책 | 장애 주입 테스트 통과 |
| **3. Flutter 공통 클라이언트** | Clean Architecture, MVVM, Riverpod, Repository, NetworkAccessPort, 채팅·세션·전략 선택·진행·결과·검증 결과·Requirement 관리, 첨부 선택·업로드(파일)·미리보기, 재연결 | Ubuntu Desktop에서 일상 사용 |
| **4. Android + VPN** | VPN plugin 분리·재사용, Fold7 실기기, Local Proxy, 외부망, 백그라운드 복귀, SnapSeek 동시 사용, 반응형, 카메라·갤러리 첨부 | 외부망에서 일상 사용 |
| **5. Desktop** | Ubuntu·Windows, 단축키, 복사, 모델별 비교, 원장 조회, 데스크탑 레이아웃 | 두 OS 설치·실행 검증 |
| **6. 교차검증 고도화** | Adaptive(평가 기반 라우팅), Deep, Council 비교, 근거·정렬·라우팅·최종 검증 개선, Foldable·Desktop UI 개선 | 평가 지표 개선 확인 |
| **7. 안정화** | 보안 검증, 장시간 실행, 부하, 네트워크·CLI 장애, 인증 만료, 사용량 초과, 재시작, 백업·복원, 전체 회귀 | 33장 기준 |
| **8. iOS** | Phase 7 이후 별도 | |
| **9. 추가 확장** | MCP, 오디오·영상·대용량 데이터셋, 청크 재개 업로드, 코드·테스트 실행 근거, 검색 고도화, 추가 Provider, 추가 전략, 알림 | |

---

### 31. 평가 및 테스트 계획

**31.1 비교군**
1. Codex Single
2. Claude Single
3. Antigravity Single (활성 시)
4. 같은 호출 예산의 단일 모델 반복(self-consistency, 다수결/자기 종합)
5. **같은 파이프라인을 단일 Provider로 실행** (모든 역할을 한 Provider가 수행) — "파이프라인 효과"와 "모델 다양성 효과" 분리
6. Dual 단순 종합(근거 검증 없음)
7. Dual Evidence-based Orchestration
8. Triple Evidence-based Orchestration (활성 시)
9. Council 방식 (후속)

**31.2 평가 유형:** 최신 기술 정보, 공식 정책·문서, 소프트웨어 아키텍처, 개발 설계 검토, 코드 관련 기술 질의, 수치·계산, 사용자 요구사항 충족, 의도적으로 잘못된 전제, 복수의 타당한 결론, 외부 근거가 부족한 질문, **첨부 기반 질문**(스크린샷 오류 분석, 표·차트 판독, CSV 집계).

**31.3 평가 지표**
- 사실 정확도, 사용자 요구사항 충족률
- 불일치 탐지 정확도(정밀도·재현율), Claim 추출 정확도, Claim 정렬 정확도
- 잘못된 Claim 수정률, **올바른 Claim 훼손률**, 최종 답변 신규 오류 발생률
- 외부 근거 실제 확인율, 근거–Claim 의미 일치율, 잘못된 근거 인용률
- 미해결 쟁점 공개율, 최종 결론의 논리적 타당성
- **추가:** "검증됨" 라벨의 정밀도(SUPPORTED 판정이 실제로 맞는 비율), 과도한 유보율(검증 가능했는데 미해결로 남긴 비율), 재실행 간 분산(같은 문항 3회), 정답당 비용(호출·시간), 첫 유용 응답까지 시간, 사람 평가 가독성·유용성, 첨부 판독 정확도·첨부 환각률, 컨텍스트 완독률(canary)
- 실행 시간, Provider 호출 수, 실제 시도 수, 토큰·도구 사용량(가능 시)
- 합의율은 성공 지표가 아님

**31.4 공정성 원칙**
- 문항·정답·채점 기준을 실행 전에 확정(사전 등록).
- 같은 조건(날짜, 검색 허용 여부, 모델·CLI 버전) 유지·기록.
- 사람 채점은 조건을 가린 상태(블라인드), 순서 무작위.
- LLM Judge만으로 품질을 확정하지 않음(보조로만, 사람 표본 검증).
- 같은 예산 비교는 호출 수와 실행 시간 두 기준 모두 제시.
- 각 문항 최소 3회 실행으로 분산 측정, 쌍대 비교 통계(이진 정답은 McNemar, 연속 지표는 부트스트랩 신뢰구간) [의견].
- 질의 유형별 결과 분리 보고. 소규모 결과로 일반화하지 않음.

**31.5 Dual vs Triple**
- 같은 문항 쌍대 비교.
- 3번째 Provider가 최종 결론을 바꾼 비율과 그 변경의 정답률, 추가 비용.
- Adaptive 기준 설계 자료로 사용(어떤 유형에서 3번째가 가치 있는지).

**31.6 품질 저하 탐지**
- 최종 답변 vs 최고 단일 답변 정확도 비교(문항별).
- SUPPORTED claim이 최종 답변에서 탈락·왜곡된 비율(올바른 Claim 훼손률).
- Validator 실패 빈도 추세, 사용자 정정 빈도 추적.
- 일정 비율 Run에서 단일 답변을 함께 보관해 사후 비교(섀도 비교).

**31.7 소프트웨어 테스트**

| 종류 | 대상 |
|---|---|
| 단위 | Claim 검증 규칙, 의미 왜곡 규칙, 라우팅, 상태 전이, 원장 무결성, SSRF 검사기 |
| 계약 | Pydantic ↔ OpenAPI ↔ Dart 모델 일치, SSE 이벤트 스키마 |
| 통합(Mock) | MockProvider로 지연·실패·빈 출력·잘못된 JSON·STALE_SESSION 시나리오 |
| 장애 주입 | 프로세스 강제 종료, 서버 재시작, DB 잠금, 네트워크 단절, 한도 초과 |
| 보안 | Prompt Injection 말뭉치, 경로 탐색, SSRF 케이스, 토큰 마스킹 |
| CLI 회귀 | CLI 업데이트 시 Phase 0 축약 스위트 |
| E2E | Flutter ↔ 서버(Android 실기기·Desktop) 시나리오: 질문 → 앱 종료 → 타 기기 재접속 → 후속 질문 |

---

### 32. 위험 목록

**32.1 상세 위험 (회신 R-43~R-60 + 신규 R-61~R-71)**

| ID | 심각도 | 위험 | 발생 조건 | 탐지 | 예방 | 실패 시 대응 | 테스트 |
|---|---|---|---|---|---|---|---|
| R-43 | High | VPN 종료 이후 평문 HTTP 구간 | HTTP 사용 + VPN이 공유기에서 종료 | 네트워크 구성 확인 | **HTTPS 통일**(21.3) | HTTPS 즉시 전환 | P0-NET-5/7 |
| R-44 | High | Timeout 이후 CLI·하위 프로세스 잔존 | `wait_for` 타임아웃만 처리 | 주기적 프로세스 트리 점검, 런별 프로세스 수 기록 | 명시적 종료 절차, cgroup | 서비스 재시작으로 cgroup 정리 | P0-SRV-1 |
| R-45 | High (사용자 수용) | 동일 OS 계정에서 Provider 간 자격증명 접근 | 단일 계정 운영(v4.1 결정) | 계정 로그인 기기·세션 목록 주기 점검 | Q&A 도구 제한, Read 거부 규칙, 선택적 bubblewrap(23.4) | 자격증명 재발급(재로그인) | P0-ISO-2/3, P0-SEC-1 |
| R-46 | High | Evidence Fetcher SSRF | 모델이 내부 주소 URL 반환 | 차단 로그 | 22.4 정책 + OS 방화벽 | Fetcher 중지·감사 | P0-SEC-3 |
| R-47 | High | 검증된 사실로 잘못된 결론 | 종합 시 추론 오류 | Validator 항목 5·6·9 | 결론 맵, 비작성자 Validator | 수정 1회, 실패 시 결론 문장 미검증 표시 | 평가 "논리적 타당성" |
| R-48 | Medium | REQUIREMENT 검증 누락 | Registry 미등록·미대조 | Validator 항목 4, 평가 "요구사항 충족률" | Registry 자동 후보 추출 + 사용자 확정 | 수정, Registry 보강 | 요구사항 문항 세트 |
| R-49 | Medium | Claim 문자열 일치 ≠ 의미 일치 | 조건·부정 탈락 | 11.6 규칙 플래그 | 2단계 의미 검사 | FAILED 표시, 원 인용 우선 | P0-Q-2 |
| R-50 | Medium | 자동 강등으로 검증 범위 축소 | Provider 실패·한도 | effective≠requested | 강등 이벤트·표시 | 재실행 제안 | Mock 실패 시나리오 |
| R-51 | Medium | 복구 시 AI 요청 중복 실행 | 재시작·다중 실행기 | step_attempts 중복 탐지 | lease, input_hash 캐시, 단일 워커 | OUTCOME_UNKNOWN 표시, 사용자 확인 | 장애 주입 |
| R-52 | Medium | 동적 웹 페이지와 저장 근거 불일치 | 재조회 내용 변경 | content_hash 변화 | 스냅샷 저장, is_dynamic | 스냅샷 기준 판정 유지 | Fetcher 테스트 |
| R-53 | Medium | 전략별 호출 예산 불일치 | 고정 예산 | 예산 초과 이벤트 | 전략별 예산(10.2) | 단계 생략 + 표시 | Mock |
| R-54 | Medium | 공통 VPN 모듈 변경으로 두 앱 회귀 | plugin 공유 | plugin 테스트·앱별 스모크 | 버전 태그, 앱별 고정 | 이전 버전 고정 | plugin CI |
| R-55 | Medium | PID 재사용으로 잘못된 프로세스 종료 | 저장된 PID로 재시작 후 kill | — | pidfd, cgroup 정리 우선, PID+시작시각 대조 | — | 단위 테스트 |
| R-56 | Medium | 검증된 Revision ≠ 전달 Revision | 수정 후 재검증 누락 | Finalize 검사 | delivered==validated 강제 | 미검증 표시 | 단위 |
| R-57 | Medium | Snapshot·SSE 재생 경합 누락 | 메모리 큐 직접 전송 | 클라이언트 seq 공백 | outbox(19.3) | Snapshot 재요청 | P0-SRV-2 |
| R-58 | High | 검색 결과 Prompt Injection으로 권한 오용 | 도구 허용 상태에서 악성 페이지 | 도구 호출 로그 이상 | Q&A 모드 셸·쓰기 차단, 데이터 블록, 스키마 제어 | Run 중단, 감사 | P0-SEC-2 |
| R-59 | Medium | 근거 존재를 입증으로 오판 | 1·2단계만 확인 | 3단 판정 누락 탐지 | 12.3 서버 강제 | INSUFFICIENT로 강등 | 단위 |
| R-60 | Medium | 모델·버전 변경으로 품질 저하 | 무고지 변경 | 실행 기록 버전 변화 + 지표 추세 | 버전 고정, 회귀 | 이전 버전 고정 | CLI 회귀 |
| R-61 | Critical | Antigravity 정책 위반 가능성 | FAQ 금지 범위 해석 | 정책 문서 변경 모니터링 | 정책 게이트(P0-POL-3) | 비활성, D-1 | — |
| R-62 | High | agy 프롬프트 인자 길이 초과 | stdin 닫기 + 대형 컨텍스트 | E2BIG 오류 | 파일 참조 전달 | 컨텍스트 분할 | P0-AG-3 |
| R-63 | High | agy 이전 대화 이어짐으로 독립성 오염 | 작업 디렉터리 재사용 | 대화 ID 비교 | 런·단계별 고유 디렉터리 | 결과 폐기, 재실행 | P0-AG-4 |
| R-64 | — | (v4.1 해당 없음: OS 계정 분리 안 함) | — | — | — | — | — |
| R-65 | Medium | CLI 공유 상태 파일 동시 쓰기 | 동일 Provider 병렬 | 오류·손상 로그 | max_concurrency=1 | 직렬화 | P0-ALL-1 |
| R-66 | Medium | 이벤트 루프 블로킹 | 동기 DB·파싱 | heartbeat 지연 측정 | DB 스레드, 스레드 풀 | — | P0-SRV-3 |
| R-67 | Medium | 실행기 중복 기동 | 다중 워커·리로드 | lease 충돌 로그 | 단일 워커, lease | 중복 Run 중지 | 장애 주입 |
| R-68 | Medium | 낡은 요구사항으로 검증 | 요구사항 변경 미반영 | superseded 미설정 탐지 | Registry 버전 관리 | 재검증 | 단위 |
| R-69 | Medium | 근거 검색 확증 편향 | 작성자가 근거 검색 | 판정자=작성자 탐지 | 비작성자 원칙 | 재판정 | 단위 |
| R-70 | Medium | Local Proxy 우회 | Dart 프록시 미설정 | 서버 접속 경로 로그 | `findProxy` 명시 | 설정 수정 | P0-NET-3 |
| R-71 | Medium | SSE 무음 단절 | 프록시·NAT 유휴 타임아웃 | heartbeat 미수신 | heartbeat 15초 | 재연결 | P0-NET-2 |
| R-72 | Medium | 컨텍스트 파일 부분 읽기 | 대형 context 파일 + 에이전트 읽기 도구의 분할·생략 | canary 불일치 | 파일 분할, 파일별 canary(8.5) | INCOMPLETE_CONTEXT_READ, 재시도·제외 | P0-IN-1 |
| R-73 | High | 이미지 내용 환각 | CLI 이미지 읽기 버그(Claude `-p` 보고, agy 회귀 보고 [2차]) | 테스트 이미지 판독, OCR 대조 | P0-ATT-1 통과 Provider만 이미지 판정 | 해당 Provider 이미지 판정 제외 | P0-ATT-1 |
| R-74 | High | 시각적 Prompt Injection | 이미지·PDF 속 지시문 | 도구 호출 로그 | 비신뢰 데이터 처리, 도구 제한 | Run 중단 | P0-ATT-4 |
| R-75 | Medium | 첨부 위치 정보·개인정보 유출 | EXIF 미제거, 여러 공급사 전송 | 파생본 EXIF 검사 | EXIF 전체 제거, 세션별 전송 대상 | 파생본 재생성 | P0-ATT-3 |
| R-76 | Medium | 악성 파일·파서 취약점 | 조작된 이미지·PDF·압축 파일 | 처리 실패·자원 급증 | 매직바이트 검증, 크기·페이지·시간 상한, 최신 파서 | 첨부 거부 | 보안 테스트 |
| R-77 | Medium | 첨부 처리 능력 차이로 독립성 훼손 | 미지원 Provider에 다른 모델 설명 전달 | exposed 기록 | 서버 OCR만 허용, 미지원 시 제외·강등 | 결과 제외 | 단위 |
| R-78 | Low | OCR 오류로 잘못된 반박 | OCR 품질 한계(한국어·일본어) | OCR 신뢰도 점수 | OCR 불일치만으로 CONTRADICTED 금지 | PARTIALLY/INSUFFICIENT | P0-ATT-3 |

**32.2 기존 위험 (R-01~R-42) 요약**

| ID | 위험 | 주 대응 (v4 장) |
|---|---|---|
| R-01 | CLI 자동화의 구독 정책 부합 | 정책 게이트 (29.1) |
| R-02 | 상시 실행 중 인증 만료 | 인증 상태 주기 점검, 알림 (27) |
| R-03 | 다중 호출로 한도 소진 | 사용량 가시화·강등 (26) |
| R-04 | CLI 출력 형식 변경 | 버전 고정, CLI 회귀 (20.3, 31.7) |
| R-05 | 모델 간 컨텍스트 오염 | Stateless, 단계별 컨텍스트 (15) |
| R-06 | 자기 답변 선호 | 익명화·교대·비작성자 판정 (10.4, 14.1) |
| R-07 | 다수 의견 동조 | 독립 실행·노출 기록 (9.2) |
| R-08 | 상관된 오류 | 일치 고중요도도 근거 검증 (16.1) |
| R-09 | 주장 추출 누락 | 중요 claim 누락 검사, 평가 (14.2, 31) |
| R-10 | 서로 다른 주장을 동일 분류 | 고중요도 관계를 Verify 단계에서 재확인 (10.4) |
| R-11 | 존재하지 않는 출처 | 서버 재조회만 RETRIEVED (12.2) |
| R-12 | 근거–주장 불일치 | 3단 판정 (12.3) |
| R-13 | 종합 중 새 오류 | 결론 맵 + Validator (14) |
| R-14 | 최종 수정본 미재검증 | delivered==validated (14.5) |
| R-15 | 무한 토론 | 진행 조건 + 예산 (10.3) |
| R-16 | Timeout 후 프로세스 잔존 | R-44 |
| R-17 | SQLite 동시 쓰기 | 단일 쓰기 경로 (17.2) |
| R-18 | 재시작 시 상태 유실 | step 체크포인트 (28) |
| R-19 | SSE 재연결 이벤트 누락 | outbox (19.3) |
| R-20 | Prompt Injection | 22.2 |
| R-21 | Shell Injection | shell=False, 인자 배열 (8.2) |
| R-22 | 임의 파일 접근 | Q&A 도구 제한, 런 디렉터리 읽기 전용, ProtectHome (20, 23) |
| R-23 | Provider 인증 정보 유출 | 도구 제한·Read 거부·마스킹·백업 제외, 선택적 bubblewrap (23) |
| R-24 | 악성 외부 근거·MCP | Fetcher 정책, MCP 후속·허용목록 (22) |
| R-25 | 복수 공급사 데이터 전송 | 세션별 전송 대상 표시·제한 (22.5) |
| R-26 | Flutter 플랫폼별 라이브러리 차이 | 선정 기준·PoC (25.4) |
| R-27 | 과도한 복잡성 | 지원 범위와 구현 범위 분리 (3) |
| R-28 | LLM Judge 의존 평가 | 사람 블라인드 채점 (31.4) |
| R-29 | 외부 검색 추가 과금 | CLI 내장 검색 + 서버 재조회 우선 (12.2) |
| R-30 | Provider 장애·한도로 기능 중단 | 강등 (9.4) |
| R-31 | Gemini CLI 개인 계정 종료 | Antigravity로 대체 + 정책 게이트 |
| R-32 / R-32a | agy non-TTY 버그 / 빈 출력·exit 0 | 7.5, ProcessRunner 실패 판정 |
| R-33 | 업무용 구독 한도 공유(수용) | 가시화 (26) |
| R-34 | 자동화 패턴에 의한 계정 제재 | 공식 바이너리, 저빈도, 동시성 제한 |
| R-35 | 자동 업데이트·기본 모델 변경 | 버전 고정·기록 |
| R-36 | 구조화 출력의 품질 저하 | P0-Q-1 |
| R-37 | 한국어 Claim 정렬 정확도 | P0-Q-2 |
| R-38 | 현재 날짜 미주입 | Prepare에서 주입 |
| R-39 | 소표본 평가 | 3회 반복·통계 (31.4) |
| R-40 | 두 앱의 VpnService 충돌 | Local Proxy 또는 한 앱 연결 (21.4) |
| R-41 | CLI 기동 + VPN 16초 지연 누적 | 지연 측정, 대기 단축 (P0-NET-6) |
| R-42 | 로그인 계정과 실행 계정 불일치 | 20.4 로그인 절차 |

---

### 33. Go/No-go 기준

**33.1 Phase 0 → Phase 1**

| 조건 | 결과 |
|---|---|
| P0-POL-1·P0-CL-1·P0-SRV-1 통과 | Claude 사용 |
| P0-POL-2·P0-CX-1·P0-SRV-1 통과 | Codex 사용 |
| 위 둘 중 하나라도 실패 | **개발 착수 보류**, 범위 재검토 |
| P0-POL-3 미통과 | Antigravity 비활성(기술 PoC 결과는 보관), Dual로 진행 |
| P0-POL-3 통과 + P0-AG-1 또는 AG-2 + AG-3·AG-4·AG-5 통과 | Antigravity 활성, Triple 초기 지원 |
| P0-SEC-1 실패 Provider | Q&A 모드 도구 전면 차단 조건으로만 사용 |
| P0-Q-1 실패 | 분리 추출로 진행(중단 아님) |
| P0-ATT-1 실패 Provider | 이미지 판정에서 제외(서버 OCR 텍스트만 전달) |
| P0-IN-1 실패 Provider | 대형 컨텍스트 단계(근거 판정·종합)에서 제외 또는 컨텍스트 분할 |

**33.2 Phase 1 → Phase 2 (가치 검증) [의견, 사전 등록 권장]**
- Dual Evidence-based가 비교군 4·5(같은 예산 단일 모델 반복, 같은 파이프라인 단일 Provider) 대비 **사실 정확도 또는 요구사항 충족률에서 우위**이고, 올바른 Claim 훼손률이 단일 답변 대비 유의미하게 높지 않을 것.
- 우위가 없으면: 질의 유형별로 가치가 있는 영역을 찾아 Adaptive 라우팅 설계로 전환하거나 파이프라인을 수정한 뒤 재평가. 서버·클라이언트 개발은 진행 가능하나 기본 전략은 데이터에 따라 결정.

**33.3 Phase 2 → Phase 3**
- 장애 주입: 재시작 후 Run 유실 0, 잔존 프로세스 0, SSE 누락·중복 0, 중복 AI 호출 0(OUTCOME_UNKNOWN 제외).

**33.4 Phase 7 완료(→ iOS)**
- 보안 테스트(Injection·SSRF·경로 탐색·토큰 마스킹) 전부 통과, 72시간 연속 실행 무장애, 백업·복원 리허설 성공.

---

### 34. 미확정 사항

| # | 항목 | 확정 방법 |
|---|---|---|
| O-1 | Antigravity 활성 여부 | P0-POL-3, D-1 |
| O-2 | 전송 보안 정책(HTTPS 통일 vs 조건부 HTTP) | D-2 |
| O-3 | bubblewrap 시야 제한 적용 여부 | P0-ISO-2, D-9 |
| O-4 | Codex 계정 자동화 해석 위험 수용 | D-4 |
| O-5 | 답변+Claim 동시 생성 여부 | P0-Q-1 |
| O-6 | Claude 연동을 CLI vs Agent SDK | Phase 1 비교(스트리밍·취소 안정성) |
| O-7 | 각 CLI의 도구 제한·세션 옵션 정확한 값 | P0-CL-3/4, P0-CX-2 |
| O-8 | Provider별 max_concurrency, 예산 수치 | P0-ALL-1/2 |
| O-9 | 재시작 후 자동 재개 여부 | D-5 |
| O-10 | 민감 세션 정책 | D-6 |
| O-11 | 되묻기 기본값 | D-7 |
| O-12 | VPN plugin 저장소 구조 | D-8 |
| O-13 | 정식 프로젝트명 | 사용자 |
| O-14 | llm-council 코드 재사용 여부·라이선스 | 재사용 시 확인 |
| O-15 | Phase 1→2 가치 검증 임계값 | 평가 사전 등록 시 |
| O-16 | 첨부 크기·형식·보존 정책 수치 | P0-ATT-2, D-10 |
| O-17 | OCR 엔진 선택(한국어·일본어) | P0-ATT-3 |

---

### 35. 향후 확장 계획

- **Provider:** 추가 CLI Provider, API Provider(사용자 명시 결정 시), 로컬 LLM(민감 세션 Single 용도)
- **전략:** Adaptive(평가 데이터 기반 라우팅), Deep, Council, 질의 유형별 자동 전략 선택
- **근거:** 코드·테스트 실행 근거(샌드박스), 공식 문서 인덱스, 근거 캐시 재사용(TTL), 검색 고도화
- **도구·입력:** MCP(허용 목록·읽기 전용부터), 오디오(로컬 음성 인식 파생본)·영상·대용량 데이터셋, 청크 재개 업로드
- **클라이언트:** 완료 알림, Foldable 고도화, iOS(Phase 8), macOS·Web(보류)
- **운영:** 사용량 분석 대시보드, 품질 지표 추세 모니터링, Provider 정책 변경 감시

---

### 36. 출처 (확인일 2026-11-26)

**공식·1차**
- Antigravity FAQ: https://antigravity.google/docs/faq
- Antigravity CLI Headless mode: https://antigravity.google/docs/cli/headless
- Antigravity Plans: https://antigravity.google/docs/plans
- Google — Gemini Code Assist consumer accounts (deprecation): https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals
- Google Developers Blog — Transitioning Gemini CLI to Antigravity CLI: https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/
- Gemini CLI Terms of Service and Privacy: https://www.geminicli.com/docs/resources/tos-privacy
- Anthropic Consumer Terms of Service: https://www.anthropic.com/legal/consumer-terms
- Anthropic 고객센터 — Use the Claude Agent SDK with your Claude plan: https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan
- Claude Code Headless: https://code.claude.com/docs/en/headless
- Claude Code Authentication (자격증명 위치): https://code.claude.com/docs/en/authentication
- Claude Code Common workflows (이미지 경로 입력, Read 거부 규칙): https://code.claude.com/docs/en/common-workflows
- OpenAI Codex CLI reference (`--image`): https://developers.openai.com/codex/cli/reference
- Antigravity Prompting (지원 이미지·영상 형식): https://antigravity.google/docs/cli/prompting
- Antigravity Mentions (`@`는 경로만 전달): https://antigravity.google/docs/at-mentions/
- OpenAI Codex Non-interactive mode: https://developers.openai.com/codex/noninteractive
- OpenAI Codex Authentication / CI-CD auth: https://developers.openai.com/codex/auth , https://developers.openai.com/codex/auth/ci-cd-auth
- OpenAI Terms of Use: https://openai.com/policies/terms-of-use/
- Android VpnService reference: https://developer.android.com/reference/android/net/VpnService
- Choi, Zhu, Li — Debate or Vote (NeurIPS 2025): https://arxiv.org/abs/2508.17536
- Estornell, Liu — Multi-LLM Debate (NeurIPS 2024): https://proceedings.nips.cc/paper_files/paper/2024/file/32e07a110c6c6acf1afbf2bf82b614ad-Paper-Conference.pdf

**2차**
- antigravity-cli issue #76 (non-TTY, stdin 닫기 우회, exit 0, 대화 이어가기 언급): https://github.com/google-antigravity/antigravity-cli/issues/76
- antigravity-cli issue #318: https://github.com/google-antigravity/antigravity-cli/issues/318
- Claude Code `-p` 이미지 환각 버그 보고 (#25960): https://claudeissues.com/issue/25960-bug-p-mode-always-hallucinates-image-content-when-read-tool-returns-image-data-i
- Antigravity CLI 이미지 읽기 회귀 보고: https://discuss.ai.google.dev/t/agy-cli-v-1-1-10-image-read-bug/177376
- Google AI 개발자 포럼 — agy 헤드리스 정책 문의 스레드(답변 엇갈림): https://discuss.ai.google.dev/t/is-orchestrating-the-official-agy-cli-headless-mode-from-paperclip-allowed-on-a-personal-google-ai-pro-account/184785 , https://discuss.ai.google.dev/t/is-using-the-official-agy-cli-through-a-local-mcp-server-with-third-party-ai-agents-permitted/184829 , https://discuss.ai.google.dev/t/clarification-on-antigravity-cli-use-on-a-remote-aws-server-and-subscription-terms/187945
- Claude Code `CLAUDE_CONFIG_DIR` 자격증명 분리 이슈 이력: https://claudeissues.com/issue/47661-bug-claude-config-dir-does-not-isolate-credentials-on-linux-wsl2-no-keychain
- What Does Multi-Agent Debate Actually Change? (arXiv 2609.08016): https://arxiv.org/pdf/2609.08016
- karpathy/llm-council: https://github.com/karpathy/llm-council

**사용자 검증**
- TunnelForge L2TP/IPsec 실기기 통신(SnapSeek, 2026-11-24)