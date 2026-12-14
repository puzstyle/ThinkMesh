# 클라이언트와 서버 사이의 결과 계약 초안

[통합 설계](client-design.md) · 2026-12-13 · [개발용 API](../../contracts/workspace.openapi.json)와 [완료 결과 계약](../../contracts/client-result.openapi.json)을 구분한다. 인증된 개발 서버에서 기존 엔진과 모의 제공자를 사용한다. [실행과 검증](../poc/client-2-4.md)

## 구현된 개발 API v0.2

- [FastAPI](../../server/thinkmesh/api/service.py)에서 경로를 읽고 [명세 생성기](../../tools/client/export_schema.py)가 완료 결과와 오류 스키마를 합친다. 일부 응답은 명세에 형태가 생략돼 있어 [Dart 저장소](../../client/lib/features/workspace/data/api.dart)와 통합 시험을 병행한다.
- 모든 경로는 `/api/v1` 아래에 있다. `POST /devices/register`가 단기 코드로 토큰을 발급한다. 이후 Bearer가 필요하다. `DELETE /devices/current`는 현재 기기를 폐기한다. `GET /capabilities`는 모의 실행·전략·첨부와 인계 차단을 표시한다.
- `GET/POST /sessions`, `GET /sessions/{sid}`로 목록, 생성과 상세를 처리한다. `POST /sessions/{sid}/decisions`는 최신 결정 버전과 일치할 때만 추가한다. 불일치 시 409를 반환하며 앱에서 다시 확인한다.
- `POST /sessions/{sid}/messages`는 기기별 Idempotency-Key, 결정 버전, 초안, 전략, 텍스트 또는 base64 XLSX를 받는다. [저장소](../../server/thinkmesh/api/store.py)가 접수 내용·결정 스냅샷·첫 이벤트를 함께 커밋한다. 같은 키와 내용은 같은 Run ID, 다른 내용은 409다. 클라이언트의 미확인 요청 키는 앱 메모리에만 있다.
- `GET /runs/{rid}`는 입력, 상태, last_seq와 완료 시 검토 기록·수정본 해시·근거를 포함한다. `GET /runs/{rid}/events?since_seq=N`은 이후 이벤트를 재생한다. `POST /runs/{rid}/cancel` 이후 최종 결과는 서버가 결정한다. 재시작 시 대기 작업을 유지하고 진행 및 취소 중이던 작업은 outcome_unknown으로 남긴다. SQLite WAL v1을 초기화하고 상위 스키마는 거부한다.
- 요청 본문 한도는 200,000바이트다. 텍스트는 32,000자까지다. [XLSX](../../server/thinkmesh/api/spreadsheet.py)는 원본 128,000바이트, 압축 해제 합계 2,000,000바이트, 시트 5개, 시트당 500행·64열, 정적 값 총 500개와 투영 문자열 32,000자 이내다. 수식·서식은 제외하고 원본, 해시와 시트별 셀 주소를 보관한다. 거부된 문서는 실행 대기열에 넣지 않는다.

## 구현한 경계

기존 `pipeline.run_case` 결과를 [run_result](../../server/thinkmesh/api/result.py)에 전달한다. 서버가 발급할 Run ID는 별도 인자로 받는다. Mock에서는 `mock-001`을 쓴다. UI는 엔진 원본 JSON과 서버 파일 경로를 알 필요가 없다.

| 엔진 또는 서버 입력 | 결과 DTO | 의미와 제한 |
| --- | --- | --- |
| 서버 발급 ID | `run_id` | 엔진의 평가용 case ID와 구분한다. 버전 번호는 Run 안에서만 유일하다. |
| `status` | `engine_status`, `lifecycle`, `validation` | 이 조회는 completed만 허용한다. VALIDATED와 VALIDATED_AFTER_REVISION은 passed, COMPLETED_WITH_ISSUES는 with_issues, UNCHECKED는 not_run으로 구분한다. FAILED·ABORTED·결과 불명은 실행 상태 조회에서 처리한다. |
| `plan.strategy`, `effective_strategy`, `responded` | `requested_strategy`, `effective_strategy`, `responded` | 요청 전략과 실제 참여자를 구분한다. 응답한 모델만으로 모든 검증 단계의 성공을 추론하지 않는다. |
| `delivered_revision`, `validated_revision` | 양수, 양수 또는 null | 통과한 경우에만 두 번호가 일치한다. 미검증 및 지적 잔존은 null이다. |
| `revisions[-1]`, `revision_hashes[-1]` | `delivered_sha256` | [기존 revision_hash](../../server/thinkmesh/engine/handoff.py)는 revision_notes를 제외하고 키를 정렬한 JSON의 UTF-8 해시다. 서버가 다시 계산해 두 기존 해시와 비교한다. |
| `handoff_md` | `handoff_md`, `markdown_sha256` | 출력한 문자열 그대로 UTF-8 바이트의 SHA-256을 추가한다. 공백·개행·유니코드 정규화나 경고 문구 삽입을 하지 않는다. |
| `record_md`, `server_findings`, `validations`, `degradations` | 현재 DTO에서 제외 | 별도 검토 화면용 계약에서 접근 범위, 누락 이유와 민감 정보 제거를 먼저 정의한다. |
| 운영 정책 미결 | `official_handoff = blocked` | 결과 조회로 인계 권한을 얻지 않는다. 허용되지 않은 정책 값은 앱에서 거부한다. |

앱은 사용자가 선택한 실행 ID·버전·구조화 해시와 응답을 대조하고 Markdown의 해시를 재계산한다. 선택 정보는 실행 스냅샷의 수정본 해시 목록에서 받고 결과는 별도 엔드포인트에서 읽는다. 오프라인 시험에서는 합성 fixture를 쓴다. 서버는 엔진에서 막 생성된 출력 문자열을 신뢰하는 경계에서 최초 해시를 만든다. 두 해시만으로 서버 신원이나 최초 렌더링의 진위를 보증할 수 없다. 저장 후에는 최초 해시를 유지하고, 조회 때 변경된 내용에 맞춰 다시 발급하지 않는다.

## 목표 계약과 남은 확장

경로 기준은 마스터 부록 §18의 `/api/v1`이다. 통합 지시서 §8의 후보와 차이를 아래와 같이 조정하는 안이다. 최종 계약은 서버 모델에서 생성한 OpenAPI와 Dart 모델로 대조한다.

| 영역 | 제안과 경합 처리 |
| --- | --- |
| 기기·연결 | health는 최소 정보만 제공한다. 신뢰된 단기 코드로 devices/register, 기기 폐기는 기존 DELETE 방식을 우선 검토한다. providers와 strategies에서 지원 기능만 노출한다. |
| 세션·메시지 | 세션 목록은 서버 수정 시각과 ID의 커서로 조회한다. `POST /sessions/{id}/messages`에서 메시지·첨부 참조·실행을 함께 접수한다. 별도 `POST .../runs`까지 연속 호출하지 않는다. |
| 스냅샷·이벤트 | `GET /runs/{id}`에서 같은 트랜잭션으로 상태·phase·last_seq를 읽는다. `events?since_seq=N`은 N 이후부터 재생한다. heartbeat는 순번을 소비하지 않는다. 중복은 무시하고 공백·보존 만료·미지원 필수 이벤트에는 새 스냅샷을 요청한다. |
| 취소·복구 | `POST /runs/{id}/cancel` 요청만으로 취소 완료를 표시하지 않는다. 완료와 경합하면 서버 최종 상태를 따른다. 외부 호출 결과가 불명인 시도는 자동 반복하지 않는다. |
| 첨부·검토 | attachments의 업로드 성공과 파서 준비를 분리한다. 세션 소속, 원본 해시, MIME·크기·압축 해제 한도 검증 후 출처별 페이지·행·셀을 제공한다. 부분 처리, 확인 불가와 접근 거부를 구별한다. |
| 결정·버전 | 세션별 decisions는 예상 버전을 받는다. 경합 시 409 또는 If-Match의 412로 최신 값을 돌려 재선택한다. 새 결정은 다음 실행에만 반영한다. 목록에 과거 버전의 해시와 최신 여부를 포함한다. |
| 인계 | 서버에서 현재 권한·요구 버전·검증 대상·선택한 두 해시를 다시 확인한다. 인계 이력과 클립보드 성공은 독립적이다. 보안 및 인계 정책 승인 전 엔드포인트를 열지 않는다. |

오류는 안전한 메시지와 `code`, `retryable`을 반환하는 안이다. 인증·폐기·권한, 첨부 한도·형식, 요청 충돌, 이벤트 복구, 버전 불일치와 인계 차단을 구별한다. 내부 경로·토큰·모델 원본은 오류에 넣지 않는다. 기기 토큰은 플랫폼 보안 저장소에 두고 서버에는 해시만 보관한다. 인증서 오류에서 HTTP로 전환하지 않는다.

## 운영 영속성과 마이그레이션 목표

1. SQLite WAL에서 스키마 버전을 기록하고 세션, 기기, 메시지, 첨부와 메시지별 참조를 외래 키로 연결한다. 원본은 서버 전용 저장소에 두고 DB에는 위치 식별자와 해시를 둔다. 보존 기간은 D-10 결정 후 적용한다.
2. 한 트랜잭션으로 `(device_id, operation, idempotency_key)`의 고유 접수 기록, 요청 해시, 메시지, Run, 입력 스냅샷, 첫 outbox 이벤트를 저장한다. 응답 유실 시 동일 키와 내용에는 기존 Run ID를 반환하고 내용이 다르면 충돌을 알린다. 외부 CLI 실행까지 정확히 한 번 수행된다고 보장하지 않는다.
3. Run의 상태 변경과 `(run_id, seq)` 이벤트를 함께 커밋한다. 시도별 lease와 fencing 값을 보관한다. 서버 재시작 시 실제 작업과 대조하고 외부 결과가 모호하면 OUTCOME_UNKNOWN으로 남긴다. 사용자 복구 절차는 D-5에서 결정한다.
4. 요구사항과 결정을 추가 이력으로 저장한다. 실행별 등록부 버전·해시, 지적·근거·문장 간 연결, 불변 결과물과 인계 기록을 구분한다. 엔진이 보존한 중간 구조와 실제 렌더링된 최종 Markdown을 혼동하지 않는다.
5. 버전별 마이그레이션은 빈 DB·이전 버전 사본에서 적용, 재실행, 실패 롤백과 백업 복원을 확인한다. 선행 검증은 응답 유실, 동시 결정 저장, 취소·완료 경합, 서버 재시작 및 이벤트 1,000회 재생이다. 운영 데이터에는 아직 적용하지 않는다.
