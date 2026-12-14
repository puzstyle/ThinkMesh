# 목표 아키텍처

**클라이언트 개발본 · 2026-12-13** · [Flutter 앱](../client/README.md)은 Riverpod 화면 모델에서 로컬 예시 또는 HTTPS REST/SSE 저장소를 사용한다. [FastAPI](../server/thinkmesh/api/service.py)는 SQLite WAL에 접수와 상태·이벤트를 함께 기록한다. 단일 worker가 기존 엔진과 모의 제공자를 실행한다. Dart 매퍼는 [결과 계약](../contracts/client-result.openapi.json)의 실행·버전·해시를 검사한다. 도메인은 Flutter·전송·JSON에 의존하지 않는다. [화면 설계](design/client-design.md) · [API와 저장](design/client-server-contract.md) · [검증](poc/client-2-4.md)

제품의 원본 데이터는 Ubuntu 서버에 둔다. 하나의 N-Provider 엔진에서 Single, 기본 Dual(Codex + Claude), 조건부 Triple을 설정으로 표현한다. 저장소에는 0A의 출력 검증 도구, 0B의 ProcessRunner, 0C의 최소 검증 파이프라인과 평가 자료, Phase 1의 엔진(`server/thinkmesh/engine/`)과 실행·평가 도구가 있다. 0A~0C는 Go로 종료했다. Phase 1은 평가 자료를 등록하고 실제 교차검토 시범을 실행했다. `load-100` 기록 대조에서 첫 시범은 5/6, 재시범은 6/6을 통과했다. 미결 질문과 시험 절차가 충돌해 인계본 검증에는 지적이 남았다. [재시범 기록](poc/phase-1.md#pilot-v2) 검증 단계에 검토 항목과 근거를 함께 전달하고, 서버가 인계 누락과 사용자 근거 없는 합격 조건을 검사한다. [시범 후 보강](poc/phase-1.md#pilot-fix) 이후 미결 질문과 연결된 작업·완료 조건·충돌 해소 내용을 대조하고, 지정된 표의 축약 행 참조를 전체 위치로 변환한다. [재시범 후 검증](poc/phase-1.md#pilot-v2-fix)

같은 내용을 그림으로 정리한 판은 [architecture.html](architecture.html)이다. 두 문서가 다르면 이 글과 [진행표](phase-status.md)를 따른다.

| 경계 | 책임과 제약 |
|---|---|
| ThinkMesh Client | Flutter Android(Fold7)·Ubuntu·Windows. Feature-first/Clean Architecture, MVVM, Riverpod, Repository, 순수 Dart Domain, 복합 동작에만 UseCase. 채팅·검증 결과·첨부·재접속을 처리한다. iOS는 안정화 이후다. |
| 연결 | Android는 SnapSeek의 TunnelForge L2TP/IPsec와 Local Proxy, Desktop은 LAN/OS VPN. NetworkAccessPort, AttachmentPickerPort, SecureTokenStore로 차이를 흡수한다. Device Token은 기기별 발급·폐기하고 서버에는 해시를 둔다. HTTPS+pinning 권고는 D-2가 열려 있다. |
| ThinkMesh Server | FastAPI/asyncio, SQLite WAL, REST/SSE, 단일 워커와 `thinkmesh.service`. Step·결과·outbox를 한 트랜잭션에 쓴다. snapshot과 마지막 seq를 같은 읽기 경계에서 얻고 replay·중복 제거·보존 기간 공백을 처리한다. 앱 종료와 Run 취소는 독립적이다. |
| Run 관리 | status와 phase, lease와 fencing, idempotency key, 입력 해시, 외부 호출 결과 불명(OUTCOME_UNKNOWN)을 추적한다. 외부 사용량을 쓴 시도가 불확실하면 자동 반복하지 않는다. |
| ThinkMesh Engine | 공통 ProcessRunner가 로컬 subprocess의 실행·제한 읽기·종료·회수를 맡고 ProviderProfile이 인자·입력·능력·오류를 해석한다. Q&A는 셸·쓰기 제한. 실행 계정은 `puzzle`이며 CLI별 설정 경로를 분리한다. 같은 UID가 가진 홈 접근 권한은 0B의 파일 접근 검증에 포함한다. Antigravity는 자체 정책·기술 게이트 이후, Mock은 개발용이다. |
| 계약 | 서버 Pydantic 모델에서 OpenAPI/JSON Schema를 내보내고 Dart 모델을 생성한다. 0A의 작은 claim 스키마는 CLI 검증 전용이다. |
| 저장·입력 | 대형 입력은 Ubuntu 런 디렉터리에 배치한다. Manifest가 원본·파생본·chunk 해시, 제공/보고/관측/누락 범위를 연결한다. 파일 읽기 이벤트와 canary는 관찰 범위만 나타낸다. |
| 첨부 | 원본은 서버에 보관한다. 형식·크기·디코딩 한도를 검사하고 EXIF를 제거한 동일 파생본을 보낸다. 직접 측정·계산·파서·OCR·모델 관찰·사용자 자료·외부 출처를 구분한다. 이미지 미지원 시 텍스트 보조와 실제 검증 범위를 표시한다. |

## Phase 1의 기획 검토와 개발 인계

Codex와 Claude는 동일한 기획 초안을 독립적으로 검토해 요구 누락, 모호한 조건, 실패 시 동작과 지시 충돌을 찾는다. 엔진은 각 지적을 원문·첨부·사용자 결정에 대조한다. 근거로 해소되는 쟁점은 변경 이유와 함께 반영하고, 제품 선택이 필요한 쟁점은 영향받는 작업과 함께 미결 질문으로 남긴다.

상위 세션에는 원문, 사용자 결정, 인계한 개발 프롬프트와 검토 기록의 버전을 남긴다. **인계 기준은 원래 대화를 보지 않은 새 에이전트가 구현 대상, 시험과 기대 결과, 남은 사용자 결정을 설명할 수 있는지다.** 결함을 심은 같은 초안으로 단일 검토와 교차검토의 결함 발견, 정상 요구 훼손, 근거 없이 확정한 요구를 비교한다. [Phase 1 개발 프롬프트](design/phase-1-prompt.md)

인계본을 바탕으로 하위 세션에 작업을 배분하고 모듈을 통합 실행하는 절차는 후속 구상이다. 역할 배정과 실행 권한은 그 단계에서 설계한다.

## 답변이 검증되는 경로

1. Prepare에서 예산과 사용자 요구사항 원본·상태·버전의 immutable snapshot을 고정한다. 독립 답변에는 다른 Provider의 현재 답변을 노출하지 않는다.
2. FACT, CALCULATION, RECOMMENDATION, ASSUMPTION, REQUIREMENT를 추출한다. 인용을 원문과 대조하고 부정·조건·범위·수치 변화를 검사한다. 요구사항 위반은 사용자 확정 Registry에 대해 판정한다.
3. Claim을 AGREE / CONTRADICT / ONLY_ONE / DIFFERENT_PREMISE / NOT_COMPARABLE로 정렬한다. 소수 의견, 보안·최신성·고위험 공통 주장도 검증 대상으로 삼는다. Dual 정렬 역할은 교대하고 근거 판정은 비작성자가 맡는다.
4. 공개 웹 근거는 SSRF 방어 Fetcher를 거쳐 조회·발췌·함의·시점 및 출처 독립성을 기록한다. ThinkMesh Evidence Ledger에 claim, 증거 ID, 판정 이력과 최종 문장의 의존 관계를 연결한다.
5. 원장 기반 종합과 Conclusion Map을 다른 Provider가 검증한다. 조건부 수정 1회·재검증 1회 후 검증한 revision을 전달한다. 검증 범위, 요청/실제 전략, 강등 사유, 미해결 쟁점과 사용량을 표시한다.

API·DB·SSE 필드, Validator의 11항목과 상세 역할표는 [마스터 부록 6~28장](design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md)에 있다.
