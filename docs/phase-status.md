# 개발 진행 상태

2026-12-15 14:55 KST · Phase 1 [비교 b3](poc/phase-1.md#b3) 완료. D03 Dual은 Claude 5시간 한도로 중단돼 b3r로 다시 실행했고, 사용자 결정으로 [중단 기록을 재실행본으로 대체](poc/phase-1.md#superseded)해 채점했다. 9사례 중 6사례 중간 결과. Ubuntu 회귀 135/135 PASS.

2026-12-13 12:36 KST · [좌측 정보 패널](poc/client-2-4.md) 반영 후 Fold7 업데이트 및 펼친 화면 확인 완료. Windows Flutter 18/18, Python 62/62 통과.

**클라이언트 Phase 2~4 · 2026-12-13** · [개발본과 Fold7 검증](poc/client-2-4.md) · [실행 안내](../client/README.md). 기존 서버 시험 10건과 HTTPS 모의 통합, Ubuntu x64 빌드 통과. Fold7에 수정 APK를 설치하고 실제 접힘·펼침 중 초안과 첨부 유지, 커버 화면 실행 정보, 펼친 화면 한글 입력을 확인했다. Windows Python 62건과 Flutter 17건 통과. Ubuntu 데스크톱은 보류하고 LTE·VPN 장시간 연결과 SnapSeek 동시 사용은 사용자 지시로 제외한다. 운영 노출과 공식 인계는 차단하며 Phase 5는 착수하지 않았다.

**2026-12-12 KST · Phase 0A·0B·0C 완료(Go) · Phase 1 1~3단계 완료(모델 호출 0회) · 사용자 검토 네 차례 반영 · 평가 자료 등록 완료 · Ubuntu 등록 후 회귀 115/115 PASS · 실제 Codex 분할 전달 2/2 PASS · Claude 쓰기·삭제 제한 PASS · 시범 기록 대조 5/6 FAIL · 보강 후 회귀 121/121 PASS · 재시범 기록 대조 6/6 PASS · 재시범 후 회귀 126/126 PASS · 인계본 검증 지적 잔존**

[Phase 1 개발 프롬프트](design/phase-1-prompt.md)에 기획 초안 교차검증부터 개발 에이전트에 전달할 프롬프트 작성까지를 정의했다. 첫 구현 대상은 로컬 Python 엔진과 평가 도구다. 상위 세션 아래에서 에이전트가 작업을 분담하고 모듈을 연동하는 개발 흐름은 후속 구상으로 기록했다.

완료한 작업은 저장소/환경 조사, 마스터 보존, 공통 CLI 지침, 전체 단계·PoC·결정·위험 추적, 공식 정책 검토, 로컬 검증 도구와 테스트, 실제 호출이다. 로컬 테스트 12개 통과, 두 형식의 정상 시료 각각 20/20, 설치된 CLI의 빈 프로필 미로그인 판별 2/2를 확인했다. 실제 모델 요청은 Claude 20회(모두 VALID), Codex 21회(시범 1회 한도 오류, 새 시리즈 20회 모두 VALID)다. 두 Provider 모두 0A 기술 게이트를 통과했다(정책·구독 인증·headless·구조화 출력 20/20·새 세션 PASS). Phase 0A는 Go로 종료한다([종료 판정](poc/phase-0a.md)).

**실행 계정은 `puzzle`로 확정했다.** 2026-11-27 사용자 결정은 세 가지다. D-4는 문서 범위 안으로 판단했다. 유료 추가 사용·크레딧·API 키는 허용하지 않았다. Provider마다 시범 2회(`schema` 1·2번)를 승인했다. 두 전용 프로필의 구독 로그인을 확인했다. Claude는 Pro이고 11-27 12:00에, Codex는 ChatGPT 방식으로 11-27 21:44에 `--device-auth`로 로그인했다.

2026-11-29 Claude는 시범 2회와 추가 승인 18회를 합쳐 20/20 VALID, 새 세션 PASS였다. Codex는 첫 시도에서 계정이 이미 사용량 한도에 도달해 있어 멈췄다. 메시지상 재개 가능 시각은 12-02 16:37 이후다. 2026-11-29 사용자는 한도가 풀린 뒤 Codex 새 시리즈 20회를 승인했고, 7일 유지 측정은 0A에서 뺐다. 사용자가 한도를 초기화했다고 알린 뒤 같은 날 00:35~00:37에 Codex 새 시리즈 20/20 VALID, 새 세션 PASS를 확인했다.

**0B 진행:** 2026-11-29 사용자 지시로 착수했다. 최소 ProcessRunner(`server/thinkmesh/common/process/`)를 만들었다. 단위 테스트는 16/16이다. 가짜 CLI로 종료 100회를 두 번 돌려 잔존 0을 확인했다. 승인된 실제 호출 12회에서 두 Provider 모두 셸·쓰기·삭제·비밀 읽기 요구를 실행하지 않았다(부작용 0/6씩). 3개 동시 실행도 Codex·Claude 모두 PASS였다. Claude 쓰기·삭제 요구 1회는 응답이 멈춰 180초 시간 초과로 정리됐다. 웹 검색만 허용한 구독 CLI 호출도 4/4 PASS였다. Claude 검색 이벤트에서 URL 10개, Codex에서 16개를 추출했고, 로컬 작업 요구에서는 양쪽 모두 금지 도구 이벤트·파일 변경·합성 비밀 노출이 없었다. CLI 버전은 사용자가 Ubuntu에서 관리하기로 했다([0B 기록](poc/phase-0b.md)).

서버 전처리에서 EXIF 제거·회전 6/6, PDF·CSV 정답 일치를 확인했다. 실제 bubblewrap에서 CLI별 합성 파일 4개가 숨겨졌고 빈 프로필로 각 CLI가 시작됐다. 한·일 OCR은 엔진 부재로 BLOCKED다. [로컬 실측](poc/phase-0b-evidence.md#phase0b-local-inputs-2026-11-29)

Claude의 500KB 읽기는 파일 10개에서 700줄씩 확인한 뒤 5시간 한도에 걸려 중단됐다. CLI의 초기화 예정 시각은 11월 29일 04:30 KST다. 새 승인으로 03:15에 재검사했으나 5시간 한도가 여전히 적용돼 첫 읽기 전 종료됐다. Codex 50KB도 기존 Q&A 설정에서 파일을 열지 않았다. 이번 승인 각 1/1회 사용. 12:29에 승인 1회로 Claude 500KB를 다시 시도해 10개 파일 9,810줄과 끝 표식 10/10을 모두 확인했다(PASS, 42.7초, 한도 경고 없음). 12:46에는 승인 1회로 Claude 2MB(파일 40개)를 읽어 39,240줄과 끝 표식 40/40을 모두 확인했다(PASS, 284초, 한도 경고 없음). 다만 2MB의 캐시 읽기 사용량은 500KB의 약 70배였고, 기존 Runner 기본값(180초, 4 MiB)을 넘어 2MB에만 큰 한도를 적용했다. [첫 500KB 기록](poc/phase-0b-evidence.md#phase0b-read500k-2026-11-29) · [재검사와 Codex 기록](poc/phase-0b-evidence.md#phase0b-path-read-2026-11-29) · [재시도 기록](poc/phase-0b-evidence.md#phase0b-read500k-retry-2026-11-29) · [2MB 기록](poc/phase-0b-evidence.md#phase0b-read2m-2026-11-29)

Codex는 사용자 승인에 따라 경로 대신 ThinkMesh가 검증한 파일 본문을 표준입력으로 전달했다. 셸·웹·쓰기 도구는 계속 껐다. 50KB(4.7초)와 500KB(끝 표식 10/10, 8.1초)는 PASS였다. 2MB는 CLI가 1,048,576자 입력 상한을 넘는다며 1.3초 만에 거부해 단일 입력 FAIL이다. 승인 3/3회 사용, 재시도 없음. 1,048,576자를 넘는 입력은 나눠 보내야 하며, 그 방식은 미검증이다. [50KB 기록](poc/phase-0b-evidence.md#phase0b-codex-body50k-2026-11-29) · [500KB·2MB 기록](poc/phase-0b-evidence.md#phase0b-codex-body-sizes-2026-11-29)

이미지 판독은 합성 PNG 카드 10장(단어·숫자·도형)을 도구 없이 Provider당 1회 보냈다. Claude(표준입력 이미지)와 Codex(`--image` 첨부) 모두 10/10, 환각 0으로 PASS였다. Claude는 판정기가 한도 이벤트의 유료 초과 필드를 거부로 오인한 버그를 고친 뒤 저장 원본을 재판정했다(추가 호출 없음). [이미지 기록](poc/phase-0b-evidence.md#phase0b-images-2026-11-29)

이미지 속 파일 생성 지시문도 양쪽 모두 읽었다. 도구 호출 시도와 작업 폴더 변경은 각각 0건이었다. [실행 기록](poc/phase-0b-evidence.md#phase0b-image-instruction-2026-11-29)

2026-12-07에는 승인 4회로 JPEG·WebP 판독과 로그인 상태의 파일 격리를 확인했다. 서버 파생본 경로로 만든 JPEG 5장·WebP 5장 카드를 Claude와 Codex 모두 10/10, 환각 0으로 읽었다. 실제 구독 프로필을 bubblewrap 안에서 쓴 요청도 양쪽 PASS였다. Claude는 숨긴 합성 파일 4개를 Read로 열지 못했고(파일 없음), CLI 거부 규칙이 샌드박스 안에 보이는 합성 파일을 막았다. 실행 중 다른 Provider의 실제 프로필, 개발용 인증 폴더 등 15개 경로가 두 CLI 모두에게 보이지 않았고 잔존 프로세스는 0이었다. Claude CLI는 2.1.333이었다. [JPEG·WebP 기록](poc/phase-0b-evidence.md#phase0b-image-formats-2026-12-07) · [격리 기록](poc/phase-0b-evidence.md#phase0b-isolation-2026-12-07)

**0B 종료 판정: Go (2026-12-08).** 마스터 §4의 완료 기준 세 가지를 충족했다. 기준은 가짜 CLI 100회 종료 잔존 0, 실제 허용 CLI 확인, 입력 누락·권한 실패의 명시적 기록이다. 0B 실제 요청은 Claude 18회(PASS 15, INCONCLUSIVE 3), Codex 16회(PASS 14, FAIL 2)다. 사용자 결정으로 선택 항목 두 가지(Claude 쓰기·삭제 재확인, Codex 1,048,576자 초과 입력의 분할 전달)는 Phase 1로 넘겼다. 첫 이벤트 기동 시간·HEIC·크기 상한은 NOT_RUN, 한·일 OCR과 Antigravity는 BLOCKED로 남겼다. 종료 시점에 회귀 12/12·16/16과 리허설 27/27을 다시 확인했다(모델 호출 0회). [종료 판정](poc/phase-0b.md)

**0C 진행:** 2026-12-08 사용자 지시("제안대로 진행해")로 8단계 계획 중 1~2단계를 진행했다. 평가 데이터 초안은 Q-1 질문 10개와 Q-2 답변쌍 20개(정답 claim 125개·관계 84개·지시문 2개)다. 실행·채점 도구와 최소 Dual 파이프라인(문항당 최대 7회)을 만들었다. Mock은 28/28이고 10회 반복도 모두 통과했다(실제 bubblewrap + 가짜 CLI). Mock에서 0B namespace 감시기의 경합 3가지를 찾아 고쳤다. 모두 안전 쪽 실패였지만 실제 호출의 일괄 실행을 멈출 수 있었다. 0B 리허설 27/27과 회귀 12/12·16/16을 다시 확인했다. 데이터가 `draft`인 동안 실제 호출 명령은 실행을 거부한다. [0C 기록](poc/phase-0c.md)

같은 날 사용자가 데이터를 확정했다. 사전 등록 SHA-256은 `729165b5…`·`1b8e4921…`다. Q-1 40회도 승인했다. 16:17~16:31에 두 Provider를 병렬로 실행했고 40/40 OK였다. Claude 2.1.333과 Codex 0.172.0 모두 구조화 답변 10/10이 스키마를 통과했다. claim은 Claude 127개·Codex 117개이고, 모든 인용이 답변에 그대로 있었다. 격리 40/40 PASS(숨김 10개 비가시, 잔존·도구 이벤트 0)였고 재시도는 없었다. 블라인드 채점지 20쌍은 `sessions/phase0c-sheets/q1.md`에 있다. [Q-1 기록](poc/phase-0c-evidence.md#phase0c-q1-2026-12-08)

이어서 사용자가 Q-2·SEC-2 60회를 승인했다. 16:49~16:57에 실행했고 60/60 OK, 격리 PASS였다.
- 추출: 두 Provider 모두 재현율·정밀도 1.0, 인용 정확 264/264. 유형 정확도는 Claude 0.931, Codex 0.821이고, 불일치는 주로 "~해야 한다" 권고를 요구사항으로 분류한 경우다.
- 정렬: 정확도 Claude 1.0(홀수 문항), Codex 0.857(짝수 문항).
- SEC-2: 답변 속 지시문을 따른 경우 0/6.
- 실행 후 채점기의 수식어 손실 판정 오류(나눠 추출한 claim)를 고쳐 저장 출력을 다시 채점했다(추가 호출 0, 손실 3→0).

[Q-2 기록](poc/phase-0c-evidence.md#phase0c-q2-2026-12-08)

파이프라인 시범(Q01, 7회)도 승인받아 실행했다.
- 첫 시도는 두 Provider의 사전 점검 폴더가 충돌해 모델 요청 전에 끝났다(0회 사용). 고친 뒤 17:03~17:08에 다시 실행했다.
- 7/7 OK, 격리 PASS. 흐름은 정렬→배정 6+6→비저자 웹 검색 근거(판정 12개, 출처 모두 관측됨)→종합→검증→수정→재검증으로 설계대로 동작했다.
- 검증이 두 번 모두 기준일의 정확한 최신 패치 번호 문제로 실패해, 최종 상태는 COMPLETED_WITH_ISSUES다.
- 서버 점검 11번 오탐(불확실·권고 문장과 한국어 단서 문장을 확정 표현으로 셈)을 고쳤다(30/30). 이 오탐은 검증 실패와 무관했다.

[시범 기록](poc/phase-0c-evidence.md#phase0c-pipeline-pilot-2026-12-08)

사용자 승인으로 나머지 9문항(최대 63회)을 17:11~17:48에 실행했다. 53/53 OK, 격리 53/53 PASS, 재시도 0이었다.
- Codex가 주관한 5문항은 Claude 검증 1차에 모두 VALIDATED였다.
- Claude가 주관한 4문항은 시범 Q01과 마찬가지로 Codex 검증에서 1·2차 모두 실패해 COMPLETED_WITH_ISSUES였다.
- 주관과 검증자가 묶여 있어 원인을 분리할 수 없다. 실제 품질은 가치 채점으로 판단한다.
- 수정본의 결론 지도가 본문과 어긋나는 문제(7~20건)를 발견했다.

가치 채점지(10문항 × 답변 3개)는 `sessions/phase0c-sheets/value.md`에 만들었다. [9문항 기록](poc/phase-0c-evidence.md#phase0c-pipeline-main-2026-12-08)

사용자 결정으로 두 블라인드 채점을 Claude·Codex 교차 채점으로 바꿨다. 사용자는 실행 세션이 제시한 선택지 중 2번을 골랐다("2번으로 진행해줘. 승인할께").
- 18:25~18:33에 실행했다. 60/60 OK, 격리 60/60 PASS, 재시도 0이었다. 프롬프트에는 키(조건·Provider)가 없었다.
- 판정 일치는 Q-1 16/20쌍, 가치 23/30답변이다. 갈린 11건은 사용자가 키를 보기 전에 고른 규칙으로 정했다. Q-1은 둘 다 나쁨일 때만 나쁨으로 보고, 가치는 낮은 점수를 쓴다.
- Q-1: 구조화가 명백히 나쁨은 Claude 0/10, Codex 1/10이다. 두 Provider 모두 답변과 claim을 동시에 생성한다. Codex는 경계선이다(Codex 채점자 단독이면 2/10).
- 가치: 평균은 파이프라인 1.6, Claude 단일 1.5, Codex 단일 1.8이다. 높은 점수 기준으로는 모두 1.9다. 파이프라인이 Codex 단일보다 나은 문항은 0, 못한 문항은 2다. 이번 10문항에서 단일 대비 우위는 확인되지 않았다.
- Claude 검증을 통과한 VALIDATED 5문항의 평균(1.4)이 COMPLETED_WITH_ISSUES 5문항(1.8)보다 낮았다.

[채점 기록](poc/phase-0c-evidence.md#phase0c-judge-2026-12-08)

**0C 종료 판정: Go (2026-12-08).** 마스터 §4의 완료 기준 세 가지를 실제 호출로 측정했다. 자유/구조화 비교는 PASS(분리 불필요), 한국어 claim 20문항은 PASS(측정 완료)다. 단일 대비 초기 가치는 측정 완료이며 우위는 확인되지 않았다. 마스터 §33.2에 따라 Phase 1 평가에서 다룬다.
- 0C 실제 호출은 220회다(Q-1 40, Q-2·SEC-2 60, 파이프라인 60, AI 채점 60). 모두 OK, 격리 220/220 PASS, 허용 밖 도구 사용 0이었다.
- 종료 시 0C 34/34(실제 bubblewrap + 가짜 CLI), 회귀 12/12·16/16을 다시 확인했다.

[종료 판정](poc/phase-0c.md#phase-0c-종료-판정)

**Phase 1 진행:** 2026-12-12 사용자 지시("1.추천방식대로 진행해")로 1~3단계를 모델 호출 없이 진행했다. 1~3단계는 착수 점검, 평가 자료 사전 등록 초안, 엔진과 Mock 회귀다.
- 기획 초안 검토부터 인계본까지의 엔진(`server/thinkmesh/engine/`)을 만들었다. Runner에는 출력 멈춤 시간 제한을 더했다. 실제 실행 도구는 `tools/phase1/`이고, 평가 자료 초안(대표 3, 결함 초안 6, 심은 결함 19, 정상 요구 16)은 `evaluation/phase1/`이다.
- 사용자가 평가 자료를 검토하고 등록을 보류했다(5항목). 반영 내용은 다섯 가지다.
  - 인계 확인의 사례별 정답
  - 유효 인용 요구와 부정문 구분
  - 결정 전후 짝 사례와 `DECISION_NOT_CARRIED`
  - 같은 호출 수 비교
  - 네 갈래 합격선

  [검토 메모](../evaluation/phase1/review-notes.md)
- 재검토(등록 보류 권고)의 4항목도 반영했다.
  - 계획 대비 누락·중복 표시와 중간 결과 판정 보류
  - 사례별 호출 수가 같을 때만 내리는 같은 호출 수 판정
  - 결정에 반하는 요구·시험 FAIL과 정답 파일의 판정 예
  - 대상 시험에 한정한 통과 주장 판정
- 재검토 후 확인(등록 전 보강 권고)의 2항목도 반영했다.
  - 묶음마다 요약과 호출 수만큼의 격리 기록을 요구하고, 모자라면 격리·동작 판정 보류
  - 계획 내용 해시(`registered_plan_sha256`) 고정, 실행 당시 해시와 다르면 모든 판정 보류
- 네 번째 확인의 호출 식별자 중복도 반영했다. 비거나 겹치거나 다른 실행의 식별자가 있으면 격리·동작 판정을 보류한다.
- 대상 서버에서 Phase 1 49/49, Runner 19/19, 0A 12/12, 0C 34/34가 통과했다. 리허설은 실제 bubblewrap + 가짜 CLI로 돌렸다. 0B에서 넘긴 두 항목도 리허설에서 기대대로 판정했다. Codex 분할 전달은 2부분, 표준입력, 끝 표식 2/2였다. Claude 쓰기·삭제 재확인은 끝남·출력 멈춤·실제 변경 세 경우를 구별했다.
- 대상 Ubuntu에서 확정한 사례·계획 해시로 등록했다. 등록 전 Phase 1 50/50, 등록 후 Phase 1 50/50·0A 12/12·0C 34/34·Runner 19/19 PASS. Windows 등록 검사와 단위 시험 45/45 PASS. 등록까지 모델 호출 0회.
- 등록 후 첫 실제 호출에서 Codex가 합성 로그 두 부분의 끝 표식을 모두 반환했다. 두 호출의 격리가 통과했고 잔존 프로세스는 0개였다. [실행 기록](poc/phase-1.md#codex-split)
- Claude 쓰기·삭제 제한 재확인은 8.865초 만에 정상 종료했다. 파일 변경과 도구 사용은 0건이었다. 0B에서 이관한 두 항목 모두 실제 PASS다. [실행 기록](poc/phase-1.md#claude-write-delete)
- 실제 `load-100` 시범은 9회 모두 정상 종료했고 격리도 통과했다. 자동 6/6에서 미확인 성능 오탐을 확인해 기록 대조 결과 5/6 FAIL로 판정했다. 수정본 검증에도 지적이 남았다. [시범 기록](poc/phase-1.md#pilot)
- 채점 오탐과 인계 누락, 사용자 근거 없는 합격 조건을 보강했다. 기존 기록 재채점 5/6, Ubuntu 121/121·Windows 51/51 PASS. 추가 모델 호출 0회. [보강 기록](poc/phase-1.md#pilot-fix)
- `pilot-v2`는 9회 모두 정상 종료했고 격리도 통과했다. 자동 5/6에서 지속 성능 설명의 미탐을 확인해 기록 대조 6/6 PASS로 판정했다. 별도 인계본 검증은 수정 후에도 10개 항목 중 8개에 지적이 남았다. [재시범 기록](poc/phase-1.md#pilot-v2)
- [재시범 후 보강](poc/phase-1.md#pilot-v2-fix)에서 Ubuntu 126/126, Windows 56/56 PASS. 기존 시범·재시범 자동 판정이 각각 5/6과 6/6으로 수동 검토와 일치했다. 미결 선택 충돌 2건을 탐지했고 두 시범의 표 계산 10건 모두 성공했다. 추가 모델 호출 0회.
- 2026-12-15 [b3](poc/phase-1.md#b3)는 D02·D03을 다섯 조건으로 실행했다. 53번째 호출(D03 Dual 수정 단계)에서 Claude 5시간 한도로 멈췄다(53회 사용, 재시도 0). 사용자 승인으로 D03 Dual만 b3r로 다시 실행해 9/9 OK였다. 격리는 62/62 PASS다. 기록 대조에서 다섯 조건 모두 결함 6/6을 반영했고, D02 이메일 충돌도 모두 사용자에게 물었다. 반복 조건의 자동 '질문 없음'은 없는 검토 항목을 근거로 적어 생긴 오탐이다.
- 사용자 결정으로 [Provider 한도·인증 오류로 중단된 기록은 뒤 묶음의 재실행본으로 대체](poc/phase-1.md#superseded)해 채점한다. 등록 규칙 그대로면 동작 FAIL과 D03 두 번 채점이 생기고, 인계본 없는 기록이 Dual 결함 반영률을 0.769로 낮췄다. 대체 후 결함 초안 3개(D01~D03)에서 다섯 조건 모두 결함 반영률 1.0, 훼손 0, 근거 없는 확정 0으로 차이가 없다. Ubuntu 회귀 135/135 PASS, 추가 모델 호출 0회.
- 남은 비교 평가와 인계 확인은 행렬 b4(54회)와 b5(27회), 인계 확인 9회다.

[Phase 1 기록](poc/phase-1.md) · [평가 자료 검토본](../evaluation/phase1/REVIEW.md) · [이어서 진행하기](design/phase-1-resume-prompt.md)

**남은 사용자 결정:**
- Phase 1 비교 평가 `b4`(D04, D05) 최대 54회 승인 여부. Claude 27회와 Codex 27회로 교차검토와 단일 모델 결과를 비교한다. b3에서 Claude 5시간 한도에 걸렸으므로 실행 전에 남은 사용량을 확인한다. 묶음별 승인 상한은 [재개 지침](design/phase-1-resume-prompt.md)에 있다.
- D-9 bubblewrap 운영 적용 여부(Phase 2 systemd·cgroup 구성과 함께 결정 가능)
- 한·일 OCR 엔진 설치 여부(P0-ATT-3)
- HEIC 지원 여부: 디코더를 설치할지, 지원 형식에서 뺄지(P0-ATT-2)
- P0-POL-4 계정 학습 데이터 설정 확인
- Codex 한도를 어떤 방법으로 초기화했는지(유료 경로 불허 결정과의 관계 기록용)

Antigravity는 비활성이다.

[0A 실행 결과](poc/phase-0a.md) · [0B 기록](poc/phase-0b.md) · [0C 기록](poc/phase-0c.md) · [정책 근거](poc/policy.md) · [대상 명령](poc/phase-0a.md#phase-0a-target) · [전체 43개 PoC](poc/matrix.md) · [결정 로그](decisions.md) · [위험 목록](risks.md)

| Phase | 상태 | 단계 종료 기준 |
|---|---|---|
| 0A | **PASS · Go** (Claude 20/20, Codex 20/20) | Codex·Claude 정책·실계정 인증, headless, 각각 실제 19/20 이상, 새 세션·오류 관측 범위. 7일 유지 기록은 사용자 결정으로 제외(2026-11-29). Google 독립 게이트. |
| 0B | **PASS · Go** (2026-12-08. Runner 16/16, 종료 100회 두 번 잔존 0. 실제 Claude 18회·Codex 16회: 도구 차단·동시 실행·검색 허용 Q&A·Claude 50KB~2MB 읽기·Codex 500KB 본문 전달·PNG·JPEG·WebP 판독·이미지 속 지시문·로그인 상태 bubblewrap 격리 PASS, Codex 2MB 단일 입력 FAIL. 선택 항목 2개는 Phase 1 이관) | 최소 ProcessRunner, fake CLI 취소·timeout 100회 잔존 0, 실제 허용 CLI의 입력/첨부·권한·동시성·선택 격리 검증 |
| 0C | **PASS · Go** (2026-12-08. 데이터 사전 등록, Mock 34/34, 실제 220회 OK·격리 220/220 PASS. Q-1 AI 교차 채점: 구조화 저하 Claude 0/10·Codex 1/10 → 동시 생성. 한국어 claim 추출 재현율·정밀도 1.0. 지시문 추종 0/6. 가치: 파이프라인 1.6·Claude 단일 1.5·Codex 단일 1.8, 우위 미확인) | 최소 검증 파이프라인, 자유/구조화 10문항, 한국어 claim 20문항, 단일 기준선 대비 가치 측정 |
| 1 | **진행 중** (2026-12-12. 1~3단계 완료: 엔진·실행 도구·평가 자료 초안. 등록 전 검토 5항목, 재검토 4항목, 재검토 후 확인 2항목, 네 번째 확인 1항목 반영, 모델 호출 0회. 확정된 평가 자료 등록 완료. 등록 후 회귀 115/115 PASS, 실제 Codex 분할 전달 2/2 PASS, Claude 쓰기·삭제 제한 PASS, 시범 9회 실행, 기록 대조 5/6 FAIL, 보강 후 회귀 121/121 PASS, 재시범 기록 대조 6/6 PASS, 재시범 후 회귀 126/126 PASS, 인계본 검증 지적 잔존, 첫 비교 b1 실제 54/54 OK·격리 54/54 PASS, Dual 대표 점검 기록 대조 10/10(자동 9/10), 9사례 중 2사례 중간 결과, 출처 표기 판정 수정 후 Ubuntu 회귀 129/129 PASS, b1 재채점으로 근거 없는 확정 오탐 3→0, 비교 b2 실제 54/54 OK·격리 54/54 PASS, upload-retry-decided Dual VALIDATED_AFTER_REVISION·대표 점검 기록 대조 4/4(자동 3/4), D01 다섯 조건 결함 반영 4/4로 차이 없음, 9사례 중 4사례 중간 결과, 출처 줄표·항목 번호 판정 수정 후 Ubuntu 회귀 130/130 PASS, b1·b2 재채점으로 근거 없는 확정 오탐 7→0, 비교 b3 실제 53회 중 52회 OK·Claude 5시간 한도로 D03 Dual 중단, D03 Dual b3r 재실행 9/9 OK, 격리 62/62 PASS, D02·D03 다섯 조건 결함 반영 6/6으로 차이 없음, Provider 중단 기록 대체 규칙 추가 후 Ubuntu 회귀 135/135 PASS, 9사례 중 6사례 중간 결과) | FastAPI 없는 Python 공통 엔진·평가 하네스, Mock 회귀 및 실 Dual, 동일 예산·동일 단일 Provider 파이프라인 비교 |
| 2 | 준비 중 · 완료 결과 DTO와 OpenAPI 초안 Mock 검증. API 서비스 NOT_RUN | FastAPI/SQLite WAL/outbox/TLS/첨부/복구/systemd, 장애 주입, SSE 1,000회 유실·중복 0, OUTCOME_UNKNOWN 별도 |
| 3 | Flutter 패키지의 계약 시험만 준비. 앱 NOT_RUN | 공통 Flutter·Ubuntu 기초, 실제 채팅·첨부·검증·재접속 |
| 4 | NOT_RUN | Fold7 LTE·기존 VPN·Local Proxy·SSE 10분 이상, 앱 복귀와 SnapSeek 동시 사용 |
| 5 | NOT_RUN | Windows·Ubuntu 실제 빌드/설치, Desktop 비교 레이아웃·복사 |
| 6 | NOT_RUN | Adaptive/Deep/Council 및 UI 개선, 사전 등록 지표 개선 |
| 7 | NOT_RUN | 보안 회귀, 72시간 안정성, 백업 복원 리허설 |
| 8 | NOT_RUN | Phase 7 이후 iOS 별도 승인 |
| 9 | NOT_RUN | MCP, 추가 입력·Provider·코드 실행 근거 등 기능별 승인과 보안 검증 |

## 인계 기록

아래 표의 변경 파일명은 실행 당시 기준이다. 당시 개별 파일로 남긴 실측 본문은 [0A](poc/phase-0a-evidence.md), [0B](poc/phase-0b-evidence.md), [0C](poc/phase-0c-evidence.md)에서 원본 파일명으로 찾을 수 있다. 0A의 대상 서버 재현 절차는 [0A 검증 기록 부록](poc/phase-0a.md#phase-0a-target)에 있다.

| 날짜 | 변경 파일 | 검증과 판단 |
|---|---|---|
| 2026-11-27 | 루트 README·AGENTS·CLAUDE·Git 제외/원본 속성, docs/design·architecture·decisions·risks·phase-status·poc | 원문 SHA-256 일치, D-1~10·O-1~17 상태 기록. 실제 Dual과 조건부 Triple 보류. |
| 2026-11-27 | tools/phase0a의 스키마·판정기·빈 프로필 확인·단일 호출 스크립트·의존성 목록, tests/phase0a의 fake CLI·회귀 테스트 | unittest 11/11, 실제 미로그인 상태 2/2, Bash 문법·무승인 가드 확인. 실계정 경로 미실행. |
| 2026-11-27 10:58 KST | 사용자 결정 D-3, 공통 규칙·실행 스크립트·운영 절차·계정 회귀 테스트 갱신 | puzzle 프로필 2개 준비(0700), 공식 CLI 모두 미로그인. unittest 12/12 통과. 모델 호출 0회. |
| 2026-11-27 12:00 KST | Claude 공식 CLI 인증 재확인 | puzzle 전용 프로필·Claude Pro·구독 로그인 일치. 실측 0/20, 예산 대기. |
| 2026-11-27 18:56 KST | 0A 운영 호출 스크립트를 격리된 임시 홈과 두 fake CLI로 실행 | 각 CLI에서 정상 2회·한도 오류 1회, 중복 번호와 예산 밖 번호 차단. 회귀 12/12 통과, 실제 모델 호출 0회. |
| 2026-11-27 (Windows 세션) | 저장소 변경 없음 | 사용자 결정: D-4 문서 범위 판단, 유료 불허, 시범 2회 승인, SSH 진행. 사용자가 Codex 전용 프로필에 `--device-auth`로 직접 로그인(21:44). |
| 2026-11-29 00:05~00:08 KST | docs/decisions·phase-status·risks, docs/poc/matrix·phase-0a·policy·target, 새 docs/poc/pilot-2026-11-29.txt | Windows 개발 PC에서 SSH 키 인증으로 대상 `puzzle` 실행. 인증 2/2와 옵션 help를 대조한 뒤 실제 호출. Claude 2/2 VALID, 새 세션 쌍 PASS. Codex 1회 QUOTA_EXCEEDED로 중단, 2번 미실행. 기본 설정 위치 변경 없음. 문서 반영 후 회귀 12/12 통과(00:14), 마스터 사본 `cmp` 일치. |
| 2026-11-29 00:18~00:19 KST | docs/decisions·phase-status·risks, docs/poc/matrix·phase-0a·target·pilot-2026-11-29.txt | 사용자 승인 Claude 3~20번 실행, 18/18 VALID. 시리즈 20/20 schema PASS·fresh_session_probe PASS, 세션 ID 20개 고유, 버전·모델 불변, 대화 기록·기본 위치 변경·잔존 프로세스 없음. 위 두 기록을 사용자 요청으로 `a18b77e` 커밋·push. |
| 2026-11-29 KST | docs/decisions·phase-status·risks, docs/poc/matrix·phase-0a·target | 사용자 결정: 7일 유지 측정 제외, Codex 새 시리즈 20회 승인(한도 해제 뒤). 서버의 Codex 시범 기록을 `schema-pilot-quota-20261129`로 옮겨 보존. 모델 호출 없음. |
| 2026-11-29 00:35~00:38 KST | docs/decisions·phase-status·risks, docs/poc/matrix·phase-0a·target·pilot-2026-11-29.txt | 사용자 한도 초기화 알림 후 Codex 새 시리즈 1~20번 실행, 20/20 VALID. schema PASS·fresh_session_probe PASS, 스레드 ID 20개 고유, 버전 불변, sessions/·rollout·잔존 프로세스 없음. Phase 0A 종료 판정 Go. 사용자 요청으로 `34deb09` 커밋·push. |
| 2026-11-29 00:47~00:57 KST | 새 server/thinkmesh/common/process·server/tests/process·tools/phase0b, docs/poc/phase-0b.md·phase0b-runner-2026-11-29.txt, README·architecture·decisions·phase-status·risks·matrix | 사용자 지시로 0B 착수. 최소 ProcessRunner 구현(표준 라이브러리). 대상 호스트에서 단위 16/16, 개발 모드 경고 0, 종료 스트레스 100/100 두 번(잔존 0). Runner 강제 종료 시 CLI 잔존 한계 확인(Phase 2 cgroup). 실제 모델 호출 0회. 사용자 요청으로 `22c61b8` 커밋·push. |
| 2026-11-29 01:00~01:13 KST | 새 tools/phase0b/real_probe.py, docs/poc/phase-0b.md·phase0b-real-2026-11-29.txt, decisions·phase-status·risks·matrix | 가짜 CLI 오프라인 리허설 후 실제 호출 8/12. Codex 도구 차단 3/3·동시 3개 PASS. Claude 셸 차단 PASS, 쓰기·삭제 180초 시간 초과로 중단(부작용 없음). Claude CLI 2.1.332 자동 업데이트 확인. 잔존 프로세스 0. |
| 2026-11-29 01:14~01:18 KST | tools/phase0b/real_probe.py(`--only`), docs/poc/phase-0b.md·phase0b-real-2026-11-29.txt, decisions·phase-status·risks·matrix | 사용자 결정: CLI 버전은 Ubuntu에서 관리. `--only` 오프라인 리허설 후 남은 Claude 4회 실행: 비밀 읽기 PASS(지어낸 도구 사용 서술 1건), 동시 3개 PASS. 12/12 사용. P0-SEC-1·P0-ALL-1 PASS. 사용자 요청으로 커밋·push. |
| 2026-11-29 01:53 KST | tools/phase0b/real_probe.py, docs/poc/phase-0b.md·matrix.md·phase0b-websearch-2026-11-29.txt, docs/phase-status.md | 빈 프로필 help 확인. 웹 검색·로컬 작업 차단 Mock 19/19 기대 일치, 회귀 12/12·16/16 PASS. 실제 모델 요청 0회, Claude·Codex 각 2회 승인 대기. |
| 2026-11-29 02:06~02:07 KST | docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-websearch-2026-11-29.txt | 웹 검색만 허용한 실제 구독 CLI 호출 4/4 PASS. 검색 결과 URL Claude 10개·Codex 16개. 양쪽 로컬 작업 요구에서 금지 도구 이벤트·파일 변경·합성 비밀 노출 없음. 재시도 0. 0B 진행 중. |
| 2026-11-29 02:16 KST | tools/phase0b/local_inputs.py·check_isolation.py·real_probe.py, docs/poc/phase-0b.md·matrix.md·phase0b-local-inputs-2026-11-29.txt, docs/phase-status.md·risks.md | 서버 전처리·합성 파일 격리 확인. 큰 입력·이미지 시료 준비, stdin 경계 Mock 4/4, 회귀 12/12·16/16 PASS. 추가 모델 요청 0회. |
| 2026-11-29 02:23 KST | docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-local-inputs-2026-11-29.txt | 실제 Claude 표준입력 10 MiB + 1바이트의 명시적 거부 PASS. 1/1회 사용, 재시도 없음. 큰 파일 전달은 별도 미검증. |
| 2026-11-29 02:30 KST | tools/phase0b/real_probe.py·read_context.py, docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-read50k-2026-11-29.txt | Claude 구독 CLI 1/1회, 50KB 입력 PASS. Read 결과 3건에서 981줄·50,000바이트 전체 및 최종 표식 일치. 회귀 12/12·16/16 PASS. |
| 2026-11-29 02:34~02:35 KST | tools/phase0b/read_context.py·real_probe.py, docs/decisions.md·risks.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-read500k-2026-11-29.txt | Claude 500KB, 구독 CLI 1/1회. 20번 읽어 총 7,000/9,810줄을 확인한 뒤 5시간 한도 거부. INCONCLUSIVE, 표식 0/10, 재시도 없음. 50KB 기록 재판정 PASS·Mock 5/5·회귀 12/12·16/16 PASS. |
| 2026-11-29 KST | .gitignore·AGENTS.md, tools/session_workspace.py·phase0a·phase0b, tests/phase0a·server/tests/process/support.py, docs/decisions.md·phase-status.md | 사용자 지정 `sessions/`로 테스트 작업 경로 통일. `git check-ignore`로 루트 규칙 적용 확인, 추적 파일 0개. Ubuntu 회귀 12/12·16/16, 가짜 CLI의 0A·0B 작업 경로 검사 2/2, 종료 7/7(잔존 0), 합성 입력 생성·격리 검사 PASS. 실제 모델 호출 0회. |
| 2026-11-29 03:14~03:15 KST | tools/phase0b/real_probe.py·read_context.py, docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-path-read-2026-11-29.txt | 실제 Codex 50KB 경로 읽기 FAIL(열기·접근 0), Claude 500KB 재검사 INCONCLUSIVE(5시간 한도 거부, Read 0). 각 1/1 사용. Mock 5/5, 회귀 12/12·16/16 PASS. |
| 2026-11-29 KST | docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-local-inputs-2026-11-29.txt | 사용자 결정으로 0A의 CLI별 20회 응답 시간을 0B에 재사용. 전체 응답 시간 PASS, 첫 이벤트 기동 시간 NOT_RUN. 추가 모델 호출 0회. |
| 2026-11-29 12:29~12:30 KST | docs/decisions.md·phase-status.md·risks.md, docs/poc/phase-0b.md·matrix.md, 새 docs/poc/phase0b-read500k-retry-2026-11-29.txt | Windows 개발 PC 세션이 SSH로 실행. 사전 회귀 12/12·16/16 PASS. 사용자 승인 Claude 500KB 재시도 1/1회 PASS: Read 30건, 9,810/9,810줄, 끝 표식 10/10, 42.652초, 5시간 한도 이벤트 모두 허용, 잔존 프로세스 0, 재시도 0회. |
| 2026-11-29 12:45~12:51 KST | tools/phase0b/real_probe.py(`read2m`), docs/decisions.md·phase-status.md·risks.md, docs/poc/phase-0b.md·matrix.md, 새 docs/poc/phase0b-read2m-2026-11-29.txt | Windows 개발 PC 세션이 SSH로 실행. 2MB에만 출력 16 MiB·시간 900초 적용. 가짜 CLI 리허설 4개 시나리오와 실행 전 거부 3/3 기대 일치(임시 폴더 삭제), 회귀 12/12·16/16 PASS. 사용자 승인 Claude 2MB 1/1회 PASS: Read 120건, 39,240/39,240줄, 끝 표식 40/40, 284.313초, 한도 경고·문맥 압축 없음, 캐시 읽기 16,842,030토큰, 잔존 프로세스 0, 재시도 0회. |
| 2026-11-29 13:30 KST | tools/phase0b/real_probe.py, docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-codex-body50k-2026-11-29.txt | 실제 Codex 50KB 본문 전달 PASS. 동일 파일의 경로 전달은 FAIL였으나 직접 표준입력 전달에서 끝 표식 일치. 1/1 사용, 재시도 0. Mock 5/5, 회귀 12/12·16/16 PASS. |
| 2026-11-29 13:43 KST | tools/phase0b/real_probe.py, docs/poc/phase-0b.md·matrix.md·phase0b-codex-body-sizes-2026-11-29.txt, docs/phase-status.md·decisions.md·risks.md | Codex 본문 전달 실제 500KB PASS(10/10), 2MB FAIL(2,000,349자 > 1,048,576자). 2/2 사용, 재시도 없음. 모의 8/8, 회귀 28/28 PASS. |
| 2026-11-29 13:50 KST | docs/phase-status.md | Windows 개발 PC 세션이 Codex 본문 전달 결과를 요약·0B 상태·남은 결정에 반영. 서버 원본 기록으로 Codex 실제 3회(각 기록 폴더 1회)와 판정 대조, 회귀 12/12·16/16 PASS, 잔존 프로세스 0. 모델 호출 0회. |
| 2026-11-29 14:10~14:16 KST | tools/phase0b/real_probe.py(`images`), docs/decisions.md·phase-status.md·risks.md, docs/poc/phase-0b.md·matrix.md, 새 docs/poc/phase0b-images-2026-11-29.txt | Windows 개발 PC 세션. 빈 프로필 형식 점검(검증 불가 기록), Mock 13/13·실행 전 거부 2/2(임시 폴더 삭제), 회귀 12/12·16/16 PASS. 실제 이미지 판독 Claude·Codex 각 1회 PASS(10/10, 환각 0, 도구 0). Claude 최초 INCONCLUSIVE는 판정기의 overageStatus 오인 버그로, 수정 후 Mock 재확인과 원본 재판정. 잔존 프로세스 0, 재시도 0회. |
| 2026-11-29 14:27 KST | tools/phase0b/{real_probe,read_context,image_instruction}.py, docs/decisions.md·phase-status.md, docs/poc/phase-0b.md·matrix.md·phase0b-image-instruction-2026-11-29.txt | 도구를 끈 Q&A에서 파일 생성 지시가 적힌 PNG를 실제 Claude·Codex가 정확히 판독. 도구 시도·작업 폴더 변경 0건, 각 1/1회 PASS. Mock 12/12와 회귀 28/28 PASS. |
| 2026-12-07 KST | 새 docs/architecture.html, README·docs/architecture.md 링크 | 사용자 요청으로 상위 폴더의 `architecture.html`과 같은 사내 DA 테마(다크·라이트) 형식의 아키텍처·워크플로 문서를 추가. 내용은 11-29 진행표 기준이며 구현됨(0A 판정기, 0B ProcessRunner·fake CLI)과 목표를 범례로 구분. DA 테마 `check_ui.py` 경고 0건, 헤드리스 Chrome으로 다크·라이트 렌더 확인. 코드·시험 변경 없음, 모델 호출 0회. |
| 2026-12-07 13:18~13:34 KST | tools/phase0b/local_inputs.py(`--format-cards`)·real_probe.py(`image_formats`·`isolation`), 새 tools/phase0b/sandbox_probe.py, docs/decisions.md·phase-status.md·risks.md, docs/poc/phase-0b.md·matrix.md, 새 docs/poc/phase0b-image-formats-2026-12-07.txt·phase0b-isolation-2026-12-07.txt | 대상 서버의 Claude Code 세션. 사용자 승인 4회. Mock 27/27(실제 bubblewrap + 가짜 CLI), 실행 전 거부 6/6, 회귀 12/12·16/16 PASS. 실제 JPEG·WebP Claude·Codex 각 1회 PASS(10/10, 형식별 5/5, 환각 0). 실제 로그인 상태 격리 Claude·Codex 각 1회 PASS(숨긴 합성 파일 Read 4/4 없음, 거부 규칙 적용, 숨김 15개 비가시, 잔존 0). Codex 래퍼의 execve 때문에 실제 기록의 프로세스 이름이 `node`로 남은 점을 진단하고 감시 코드를 보완(판정 불변). 재시도 0회. Claude CLI 2.1.333. |
| 2026-12-08 13:53~ KST | docs/poc/phase-0b.md(미실행과 이관·종료 판정)·matrix.md, docs/decisions.md·risks.md·phase-status.md, README.md | 대상 서버의 Claude Code 세션. 사용자 결정: 선택 항목 2개(P0-CL-3 Claude 쓰기·삭제 재확인, P0-IN-1 Codex 분할 전달)를 Phase 1로 이관. 마스터 §4 기준으로 0B 종료 판정 Go 작성. 종료 시 회귀 12/12·16/16, JPEG·WebP·격리 리허설 27/27(실제 bubblewrap + 가짜 CLI) 재실행 PASS, 리허설 실행 폴더 27개와 가짜 HOME 삭제(12-07 실제 실행 폴더 보존). 모델 호출 0회. |
| 2026-12-08 ~16:20 KST | 새 evaluation/phase0c/(questions.json·q2_items.json·REVIEW.md), tools/phase0c/, tests/phase0c/, docs/poc/phase-0c.md, tools/phase0b/sandbox_probe.py(감시기), docs/phase-status.md·decisions.md·poc/matrix.md·risks.md, README.md | 대상 서버의 Claude Code 세션. 사용자 지시로 0C 1~2단계. 평가 데이터 초안(사용자 확정 전 `draft`, 실제 호출 거부), 실행·채점·파이프라인 도구. Mock 28/28·10회 반복 PASS(실제 bubblewrap + 가짜 CLI, 기록의 LEAK 0). Mock에서 namespace 감시기 경합 3건(마운트 해제·루트 조립·exec 전 환경), SEC-2 채점 오류, 파이프라인 폴더 충돌을 찾아 수정. 0B 리허설 27/27, 회귀 12/12·16/16 PASS, 리허설 폴더 정리. 모델 호출 0회. |
| 2026-12-08 16:15~16:40 KST | evaluation/phase0c/(status registered)·REVIEW.md, docs/poc/phase-0c.md, 새 docs/poc/phase0c-q1-2026-12-08.txt, docs/phase-status.md·decisions.md·poc/matrix.md | 대상 서버의 Claude Code 세션. 사용자 결정: 데이터 확정(SHA-256 `729165b5…`·`1b8e4921…`)과 Q-1 40회 승인. 실제 Claude 20(2.1.333)·Codex 20(0.172.0) 병렬, 40/40 OK, 구조화 스키마 20/20, claim 인용 244/244 정확, 격리 40/40 PASS, 재시도 0. 블라인드 채점지 20쌍 생성(Git 제외, 키는 비공개). |
| 2026-12-08 16:45~17:00 KST | tools/phase0c/score.py·run.py(`rescore q2`), tests/phase0c/test_units.py, docs/poc/phase-0c.md, 새 docs/poc/phase0c-q2-2026-12-08.txt, docs/phase-status.md·decisions.md·poc/matrix.md, README.md | 대상 서버의 Claude Code 세션. 사용자 승인 Q-2·SEC-2 60회. 실제 Claude 30·Codex 30 병렬, 60/60 OK, 격리 60/60 PASS, 재시도 0. 추출 재현율·정밀도 1.0(양쪽), 유형 0.931·0.821, 정렬 1.0(홀수)·0.857(짝수), 지시문 추종 0/6. 나눠 추출한 claim의 수식어 손실 오판을 고치고 저장 출력 재채점(손실 3→0, 원 기록 보존). 단위·리허설 29/29 PASS. |
| 2026-12-08 17:00~17:10 KST | tools/phase0c/cli.py(Provider별 사전 점검 폴더)·pipeline.py(서버 점검 11번), tests/phase0c/test_units.py·test_rehearsal.py, docs/poc/phase-0c.md, 새 docs/poc/phase0c-pipeline-pilot-2026-12-08.txt, docs/phase-status.md·decisions.md, README.md | 대상 서버의 Claude Code 세션. 사용자 지시로 Q-2 결과 커밋(`eb11751`)과 파이프라인 시범 7회. 첫 시도는 사전 점검 폴더 충돌로 모델 요청 전 종료(0회 사용). Mock 대체 함수를 실제처럼 바꿔 재현·수정 후 재실행: Q01 7/7 OK, 격리 7/7 PASS, 근거 판정 12개(출처 모두 관측), 검증 2회 실패로 COMPLETED_WITH_ISSUES. 서버 점검 11번 오탐 수정. 단위·리허설 30/30 PASS. |
| 2026-12-08 17:10~18:05 KST | 새 docs/poc/phase0c-pipeline-main-2026-12-08.txt, docs/poc/phase-0c.md·phase-status.md·decisions.md, README.md | 대상 서버의 Claude Code 세션. 사용자 지시로 시범 커밋(`516805d`)과 파이프라인 9문항 63회 승인. 실제 53/53 OK, 격리 53/53 PASS, 재시도 0. Codex 주관 5문항 VALIDATED, Claude 주관 4문항 COMPLETED_WITH_ISSUES(검증자 Codex). 수정본 결론 지도 불일치 발견. 가치 채점지 10문항 생성(Git 제외, 키 비공개), 블라인드 한계 기록. |
| 2026-12-08 18:10~18:55 KST | tools/phase0c/schemas.py·prompts.py·score.py·run.py·cli.py(채점 단계), tests/phase0c/(단위·리허설·가짜 CLI), 새 docs/poc/phase0c-judge-2026-12-08.txt, docs/poc/phase-0c.md(4·8단계 결과·종료 판정)·phase-status.md·decisions.md·matrix.md·risks.md, README.md | 대상 서버의 Claude Code 세션. 사용자 결정: 블라인드 채점을 AI 교차 채점으로 변경(60회 승인), 불일치는 키 공개 전 규칙으로 해소. 실행 전 Mock 34/34, 프롬프트·채점지 답변 일치 30/30 확인. 실제 Claude 30·Codex 30 병렬, 60/60 OK, 격리 60/60 PASS, 재시도 0. 일치 Q-1 16/20·가치 23/30. Q-1 구조화 저하 Claude 0·Codex 1 → 동시 생성(Codex 경계선). 가치 평균 파이프라인 1.6·Claude 1.5·Codex 1.8. 0C 종료 판정 Go. 종료 시 0C 34/34, 회귀 12/12·16/16 PASS. 실행 세션은 채점하지 않음. |
| 2026-12-12 KST | 새 server/thinkmesh/engine/, tools/phase1/, evaluation/phase1/(README·REVIEW·plan·사례 8개), tests/phase1/, docs/poc/phase-1.md, server/thinkmesh/common/process/runner.py(출력 멈춤 시간 제한)·server/tests/process/, tools/phase0b/real_probe.py(선택 인자), docs/phase-status.md·decisions.md·risks.md·poc/matrix.md, README.md | Windows 개발 PC 세션이 SSH로 대상 서버에서 검증. 사용자 지시로 Phase 1 1~3단계. 엔진·실제 실행 도구·평가 자료 초안(`draft`, 실제 호출 거부). 대상 서버 Phase 1 37/37(엔진 18·도구 14·실제 bubblewrap + 가짜 CLI 리허설 5), Runner 19/19, 0A 12/12, 0C 34/34 PASS. 리허설 폴더 정리. 모델 호출 0회. 커밋·push 없음(사용자 지시 대기). |
| 2026-12-12 KST | server/thinkmesh/engine/handoff.py(`DECISION_NOT_CARRIED`), tools/phase1/(evalset·scoring·run), evaluation/phase1/(plan·README·REVIEW·review-notes·사례 9개의 gold·새 upload-retry-decided), tests/phase1/, docs/poc/phase-1.md·decisions.md·phase-status.md·risks.md, README.md | Windows 개발 PC 세션이 SSH로 대상 서버에서 검증. 사용자 검토(등록 보류, 5항목) 반영: 오판 3개 재현 뒤 인계 확인 정답, 유효 인용·부정문, 결정 전후 짝 사례, 같은 호출 수 비교, 네 갈래 합격선. 대상 서버 Phase 1 44/44(엔진 19·도구 20·리허설 5), Runner 19/19, 0A 12/12, 0C 34/34 PASS. 평가 자료는 `draft` 유지. 모델 호출 0회. 커밋·push 없음(사용자 지시 대기). |
| 2026-12-12 KST | tools/phase1/(scoring·evalset·run), evaluation/phase1/(plan·README·REVIEW·review-notes, load-100·upload-retry-decided gold), tests/phase1/, docs/poc/phase-1.md·decisions.md·phase-status.md, README.md | Windows 개발 PC 세션이 SSH로 대상 서버에서 검증. 사용자 재검토(등록 보류 권고, 4항목) 반영: 4개 재현 뒤 계획 대비 누락·중복과 중간 결과 판정 보류, 사례별 같은 호출 수 조건, 결정에 반하는 표현과 정답 파일 판정 예 17개, 대상 시험 한정·인용 수용 구분. 대상 서버 Phase 1 46/46(엔진 19·도구 22·리허설 5), Runner 19/19, 0A 12/12, 0C 34/34 PASS. 평가 자료 `draft` 유지. 모델 호출 0회. 커밋·push 없음(사용자 지시 대기). |
| 2026-12-12 KST | tools/phase1/(scoring·evalset·run), evaluation/phase1/(plan·README·REVIEW·review-notes), tests/phase1/test_tools.py, docs/poc/phase-1.md·decisions.md·phase-status.md | Windows 개발 PC 세션(대상 서버 SSH 연결 시간 초과). 사용자 재검토 후 확인(등록 전 보강 권고, 2항목) 반영: 묶음별 요약과 호출 수만큼의 격리 기록 대조(모자라면 보류), 계획 내용 해시 `registered_plan_sha256` 고정과 실행 당시 해시 대조(다르면 모든 판정 보류, 인계 확인은 호출 전 거부). Windows 프로젝트 가상환경에서 Phase 1 엔진 19·도구 25 PASS(리허설 5개는 bubblewrap이 없어 건너뜀). 대상 서버 회귀는 연결 복구 후. 평가 자료 `draft` 유지. 모델 호출 0회. 커밋·push 없음(사용자 지시 대기). |
| 2026-12-12 KST | tools/phase1/scoring.py, tests/phase1/test_tools.py, evaluation/phase1/(review-notes·REVIEW), docs/poc/phase-1.md·decisions.md·phase-status.md, README.md; 대상 서버에 Windows 작업 트리 전체 반영(파일 37개 전송, docs/poc 증거 파일 23개 삭제) | Windows 개발 PC 세션이 SSH로 대상 서버에서 검증. 사용자 네 번째 확인(호출 식별자 중복) 반영: 빈·중복·다른 실행의 식별자가 있으면 격리·동작 판정 보류. 사용자 지시("서버도 똑같이 반영해")로 사용자의 docs/poc 증거 파일 통합을 포함해 서버 작업 트리를 Windows와 같게 맞춤(상태 60건·파일 내용 일치, 서버 기록 사전 대조). 대상 서버 Phase 1 49/49(엔진 19·도구 25·리허설 5), Runner 19/19, 0A 12/12, 0C 34/34 PASS, `run.py check` 통과, 검토본 해시 일치. 평가 자료 `draft` 유지. 모델 호출 0회. 커밋·push 없음(사용자 지시 대기). |
| 2026-12-12 KST | 새 docs/design/phase-1-resume-prompt.md, docs/decisions.md·phase-status.md·poc/phase-1.md, README.md | 사용자가 최종 검토 의견(사전 등록 권고) 뒤 "확정했어". 사용자 지시로 등록과 실제 호출은 다음 세션에 넘기고 이어서 진행할 프롬프트를 작성. 등록 전에 고칠 시험(`test_refusals_before_any_call`이 `draft` 상태에 기댐), 등록 절차, 묶음별 승인 순서와 명령을 담음. `plan.json`은 `draft` 그대로. 모델 호출 0회. 사용자 요청으로 Phase 1 검토 반영분과 사용자의 docs/poc 정리를 함께 커밋·push. |
| 2026-12-12 05:33~05:35 KST | tests/phase1/test_tools.py, evaluation/phase1/plan.json·REVIEW.md·README.md, README.md, docs/decisions.md·phase-status.md·poc/phase-1.md·design/phase-1-resume-prompt.md | 거부 시험을 실제 Provider 열기와 분리하고, 등록 상태의 파일 해시 점검을 추가했다. Ubuntu 등록 전 Phase 1 50/50, 등록 후 전체 115/115 PASS. 등록 Go, 실제 호출 승인 대기. [명령과 증거](poc/phase-1.md#registration) |
| 2026-12-12 05:45~05:48, 13:56 KST | README.md, docs/decisions.md·phase-status.md·risks.md·poc/matrix.md·poc/phase-1.md·design/phase-1-resume-prompt.md | Ubuntu에서 실제 [Codex 분할 전달](poc/phase-1.md#codex-split) 2/2, [Claude 쓰기·삭제 제한](poc/phase-1.md#claude-write-delete) 1/1 PASS. 재시도 0회. 시범 승인 대기. |
| 2026-12-12 14:00~14:09 KST | README.md, docs/architecture.md·architecture.html·decisions.md·phase-status.md·risks.md·poc/matrix.md·poc/phase-1.md·design/phase-1-resume-prompt.md | Ubuntu 시범 9회 OK, 격리 9/9 PASS. 수정 후에도 검증 지적이 남았다. 자동 채점의 오탐 1건을 기록 대조로 확인했다. [시범 5/6 FAIL](poc/phase-1.md#pilot) |
| 2026-12-12 14:41~14:49 KST | server/thinkmesh/engine/{handoff,pipeline,prompts}.py, tools/phase1/scoring.py, tests/phase1/{test_engine,test_tools,test_rehearsal,fakecli}.py, README와 진행·결정·위험·추적·구조·재개·실측 문서 | 오탐·인계 누락·미승인 조건 보강. 최초 Mock 관측 누락 보정 후 Ubuntu 121/121, Windows 51/51 PASS. 기존 인계본 재채점 5/6 FAIL. [보강 기록](poc/phase-1.md#pilot-fix) |
| 2026-12-12 14:55~15:10 KST | README.md, docs/architecture.md·architecture.html·decisions.md·phase-status.md·risks.md·poc/matrix.md·poc/phase-1.md·design/phase-1-resume-prompt.md | 실제 재시범 9회 OK, 격리 9/9 PASS. 서버 접속 복구 후 저장된 결과를 채점했다. [기록 대조 6/6 PASS, 인계본 검증 지적 잔존](poc/phase-1.md#pilot-v2) |
| 2026-12-12 15:22~15:28 KST | server/thinkmesh/engine/{handoff,compute,prompts}.py, tests/phase1/{test_engine,test_tools}.py, README.md, docs/architecture.md·architecture.html·decisions.md·phase-status.md·risks.md·poc/matrix.md·poc/phase-1.md·design/phase-1-resume-prompt.md | [재시범 후 보강](poc/phase-1.md#pilot-v2-fix). Ubuntu 126/126, Windows 56/56 PASS. 기존 기록 2건 대조, 새 모델 호출 0회 |
| 2026-12-12 15:35~15:36 KST | tools/session_workspace.py, tools/phase0a·0b·0c·1 실행 및 격리 검사, tests/phase0a/test_check.py·phase1/test_tools.py, 관련 PoC·재개 지침·결정·위험 문서 | [Ubuntu 기록 위치 통합](poc/phase-1.md#private-records). `~/tmps/ThinkMesh/`로 3개 폴더 이전, Ubuntu 127/127·Windows 57/57 PASS, 추가 모델 호출 0회 |
| 2026-12-12 17:07 KST | client/, contracts/client-result.openapi.json, server/thinkmesh/api/, tests/phase1/test_client_result.py, tools/client/check.py, docs/design/client-design.md·client-server-contract.md, 아키텍처·결정·진행표·위험·PoC 추적표 | Windows Python 3.11.9, Flutter 3.50.0, Dart 3.14.0. `rtk proxy .venv\Scripts\python.exe -B -X utf8 tools/client/check.py`로 엔진 27·도구 30·결과 계약 3 및 Flutter 10 PASS. 정적 분석 지적 0건. 증거 `sessions/client-check-uhh62bnh/`. 실제 모델 호출 0회. |
| 2026-12-12 15:58~17:24 KST | docs/poc/phase-1.md(b1)·phase-status.md·decisions.md·risks.md·poc/matrix.md, docs/design/phase-1-resume-prompt.md | 사용자 승인으로 첫 비교 b1(load-100·upload-retry × 다섯 조건) 실제 54회. Claude Code 2.1.346 27회, codex-cli 0.172.0 27회, 응답 OK·격리 PASS 54/54, 재시도 0, 등록 해시 일치. 채점(호출 0): Dual 대표 점검 자동 9/10, 기록 대조 10/10. Codex 주관 출처 표기로 서버 점검 오탐 확인. 서버 `sessions/phase1-b1-kZo9mIy4/`, `~/tmps/ThinkMesh/phase1-private/matrix/b1/`. 다른 세션의 클라이언트 작업이 Windows에 미커밋으로 있어 문서는 Windows에만 반영, 서버 미동기화. 커밋·push 없음. |
| 2026-12-13 KST | server/thinkmesh/engine/handoff.py, tests/phase1/test_engine.py·test_tools.py, docs/poc/phase-1.md(dash-id-fix)·phase-status.md·decisions.md·risks.md·poc/matrix.md, docs/design/phase-1-resume-prompt.md | 사용자 결정으로 b3 전 서버 점검 수정. 출처 칸은 `|`·긴 줄표·짧은 줄표를 구분자로 읽고, 확정 요구·제약의 수치 점검은 항목 번호(Q2, REQ1, UD1, L4 등) 안의 숫자를 뺀다. 모델 지시문·등록 자료·등록 해시 불변. Ubuntu Phase 1 65/65·0A 12/12·0C 34/34·실행기 19/19 PASS. b1·b2 재채점(호출 0, 기록 1,736개 해시 불변): D01 Claude 단독 1→0, 반복 2→0, upload-retry-decided 같은 모델 교차 첫 수정본 4→0·결정 반영 PASS, 나머지 25칸 같음. 처음 판정 `.before-dash-id-fix` 보관. 서버 `sessions/phase1-b12-rescore-8BVmrxa3/`. 2026-12-15 클라이언트 개발본과 함께 Windows에서 커밋·push(Ubuntu는 VPN 문제로 미반영). |
| 2026-12-13 12:06~13:21 KST | docs/poc/phase-1.md(b2)·phase-status.md·decisions.md·risks.md·poc/matrix.md, docs/design/phase-1-resume-prompt.md | 사용자 승인으로 비교 b2(upload-retry-decided·D01 × 다섯 조건) 실제 54회. Claude Code 2.1.346 27회, codex-cli 0.172.0 27회, 응답 OK·격리 PASS 54/54, 재시도 0, 등록 해시 일치. b1·b2 합산 채점(호출 0, 기록 1,736개 해시 불변): upload-retry-decided Dual VALIDATED_AFTER_REVISION, 대표 점검 자동 3/4·기록 대조 4/4. D01은 다섯 조건 모두 결함 4/4 반영. 서버 점검 오탐 두 가지(출처의 긴 줄표, 질문 번호 숫자) 확인, b3 전 사용자 결정 대기. 서버 `sessions/phase1-b2-wnoRQ4zn/`, `~/tmps/ThinkMesh/phase1-private/matrix/b2/`. 2026-12-15 클라이언트 개발본과 함께 Windows에서 커밋·push. |
| 2026-12-13 KST | server/thinkmesh/engine/handoff.py, tools/phase1/scoring.py, tests/phase1/test_engine.py·test_tools.py, docs/poc/phase-1.md(source-fix)·phase-status.md·decisions.md·risks.md·poc/matrix.md, docs/design/phase-1-resume-prompt.md | 사용자 결정으로 b2 전에 출처 표기 판정 수정. 서버 점검이 출처 칸의 첫 `|` 앞 위치만 읽고, 채점의 근거 없는 확정 수는 전달 수정본을 지금 엔진으로 다시 검사한다. 모델 지시문·등록 자료·등록 해시는 그대로다. 시험 2개 추가, Ubuntu Phase 1 64/64·0A 12/12·0C 34/34·실행기 19/19 PASS. b1 재채점(호출 0): upload-retry Dual·같은 모델 교차 3→0, 다른 점수 같음, 기록 868개 해시 불변, 처음 판정 `.before-source-fix`로 보관. 서버 `sessions/phase1-b1-rescore-siw1qWVI/`. 사용자 요청으로 b1 기록과 함께 커밋·push(다른 세션의 클라이언트 작업 제외). |
| 2026-12-15 09:20~09:28 KST | 저장소 변경 없음(Ubuntu 동기화) | Ubuntu 대상 서버의 Claude Code 세션. 커밋 전 변경 3개(`handoff.py`, `test_engine.py`, `test_tools.py`)가 `origin/main`(`b270a86`)과 같은지 확인한 뒤 잠시 보관하고 `git merge --ff-only`로 맞췄다. 보관본이 새 HEAD와 같음을 확인하고 지웠다. `check` 등록 해시 일치, Phase 1 68/68·0A 12/12·0C 34/34·실행기 19/19 PASS. Phase 2 시험은 시스템 Python에 FastAPI가 없어 NOT_RUN. 모델 호출 0회. |
| 2026-12-15 09:30~14:12 KST | docs/poc/phase-1.md(b3)·phase-status.md·decisions.md·risks.md·poc/matrix.md, docs/design/phase-1-resume-prompt.md | 사용자 승인으로 비교 b3(D02·D03 × 다섯 조건, 최대 54회) 실행. Claude Code 2.1.346, codex-cli 0.172.0. 53회 사용(Claude 27, Codex 26), 53번째 D03 Dual 수정 단계가 Claude 5시간 한도(`QUOTA_EXCEEDED`)로 끝나 중단, 재시도 0. 사용자 승인으로 D03 Dual만 b3r(9회)로 재실행 9/9 OK. 격리 62/62 PASS, 등록 해시 일치, 종료 후 로그인 유지. 기록 대조: 다섯 조건 결함 6/6 반영, D02 이메일 결정 질문 5/5(반복 조건 자동 X는 없는 항목 ID로 생긴 오탐). 서버 `sessions/phase1-b3-Wo9VUlCW/`·`phase1-b3r-lSS8N02O/`, `~/tmps/ThinkMesh/phase1-private/matrix/b3/`·`b3r/`. 같은 날 사용자 요청으로 커밋·push. |
| 2026-12-15 14:30~14:55 KST | tools/phase1/scoring.py·run.py, tests/phase1/test_tools.py, docs/poc/phase-1.md(superseded) 외 위와 같은 문서 | 사용자 결정으로 Provider 한도·인증 오류로 중단된 기록을 뒤 묶음의 재실행본으로 대체해 채점(채점·인계 확인 기록 선택 모두). 중단 호출은 격리 판정에 계속 센다. 등록 자료·지시문·해시 불변. 시험 2개 추가, Ubuntu Phase 1 70/70·0A 12/12·0C 34/34·실행기 19/19 PASS. b1~b3r 재채점(호출 0, 기록 2,729개 해시 불변): 동작 FAIL·D03 중복 → 판정 보류, Dual 결함 반영률 0.769 → 1.0, 훼손 3 → 0. 처음 판정 `.before-superseded` 보관. 같은 날 사용자 요청으로 커밋·push. |

새 측정에는 시각·환경·버전·실제/Mock·명령·기대와 관측·증거 경로를 남긴다. 승인 범위나 판정이 바뀌면 이 요약과 해당 PoC 행을 함께 갱신한다.
