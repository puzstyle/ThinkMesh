# Phase 2~4 개발용 검증 기록

## 실행 정보와 검토 질문 좌측 배치

2026-12-13 12:36 KST · [화면](../../client/lib/features/workspace/screen.dart)과 [배치도](../design/client-design.md)를 변경했다. Fold7의 펼친 화면에서 실행 정보와 검토 질문은 본문 왼쪽에 표시된다. 넓은 창의 세션 목록은 가장 왼쪽에 유지한다. 커버 화면은 기존 정보 버튼을 사용한다.

- PASS · Windows에서 `tools/client/check.py` 실행. Python 62/62, Flutter 18/18, 정적 분석 경고 0건. [추가 시험](../../client/test/workspace_test.dart)으로 660·750·1000·1280dp의 대화 및 검토 탭 배치를 확인했다. 증거는 `sessions/client-check-5v74yj8o/`에 있다.
- PASS · `flutter build apk --debug --no-pub` 후 사용자 승인으로 `adb install --user 0 -r -t --no-incremental` 실행. SM-F966N의 설치본과 APK의 SHA-256은 `3d4dce8c9254d9a3a4062adf6c5cac4a1e31897cf4b7590478cc73acc034aa35`로 일치했다. `sessions/left-panel-1797132765407/leftPanel.png`에서 1968×2184 실기기의 왼쪽 패널과 오른쪽 요청·검토 결과를 확인했다. 같은 폴더의 `layout-1280.png`는 Flutter 위젯 미리보기다.

## 앱 아이콘 적용

2026-12-13 12:25 KST · Windows, Flutter 3.50.0. [사용자 제공 원본](../resource/app_icon.png)의 SHA-256은 작업 전후 동일했다. [런처 설정](../../client/android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml)과 [공통 아이콘](../../client/assets/app_icon.png)을 적용했다. Linux 창 아이콘은 소스에 반영했고 Ubuntu 빌드와 화면 검증은 보류했다.

`sessions/icon-1797132214248/app/`에서 `flutter build apk --debug --no-pub` PASS. `aapt dump badging`과 `aapt dump xmltree`로 적응형 아이콘 연결을 확인했다. APK 안의 런처 PNG 6개는 생성한 리소스와 픽셀이 일치했고 Flutter 아이콘도 번들에 포함됐다. `tools/client/check.py`는 `sessions/client-check-ffi5ud0x/`에서 Python 62/62, Flutter 17/17, 분석 경고 0건이었다.

새 APK는 `sessions/icon-1797132214248/app/build/app/outputs/flutter-apk/app-debug.apk`이며 SHA-256은 `916b0107cffcd9752f8ab9896db31f0aa6dc244831bdcf558ce23d359781ecf9`다. 아래 Fold7 실측의 APK는 아이콘 적용 전 빌드다.

2026-12-13 12:30 KST · 사용자 승인 후 Fold7(SM-F966N)에 `adb install --user 0 -r -t --no-incremental`로 새 아이콘 APK 업데이트 PASS. `pm path`로 확인한 기기의 base.apk SHA-256이 위 빌드와 일치했고 MAIN/LAUNCHER가 `com.example.thinkmesh/.MainActivity`로 확인됐다. 홈 화면 아이콘 육안 확인은 NOT_RUN이다.

## Fold7 후속 실측

2026-12-13 12:06~12:19 KST · main ebb5364와 미커밋 작업본 · SM-F966N, Android 17, 420 dpi. 기기는 실제 Fold7이며 앱은 로컬 예시를 사용했다. 모델 호출과 서버 전송은 0회다. Ubuntu 데스크톱은 보류했고 LTE·VPN 장시간 연결과 SnapSeek 동시 사용은 사용자 지시로 제외했다.

기존 APK를 현재 사용자에 신규 설치해 확인한 뒤 수정본으로 업데이트했다. [화면](../../client/lib/features/workspace/screen.dart)에서 좁은 화면에도 실행 정보 버튼을 추가했다. [검토 화면](../../client/lib/features/workspace/review.dart)에 검토 방식과 최신 결정의 반영 시점을 표시한다. [입력 처리](../../client/lib/features/workspace/actions.dart)는 결정 변경 시 기존 값을 채우고 편집 중 세션 또는 결정 버전이 바뀌면 저장을 중단한다. [위젯 시험](../../client/test/workspace_test.dart)에 3건을 추가했다.

| 항목 | 판정과 실측 | 로컬 증거 |
| --- | --- | --- |
| 물리적인 화면 전환 | PASS · 펼침 1968×2184 → 접힘 1080×2520 → 펼침. 실행 #1과 한글 초안, 첨부가 유지됐다. 요청 84 B, 첨부 105 B를 전송 전 확인하고 닫았다. | ready.png, cover.png, unfolded.png, unsent.png |
| 실행 정보 | PASS · 커버 화면의 정보 버튼으로 검토 방식·결정·검증 버전을 조회했다. 펼친 화면에서는 오른쪽에 표시했다. | coverInfo.png, updated.png |
| 키보드와 첨부 | PASS · 양쪽 화면에서 키보드를 열었다. 펼친 화면의 별도 세션 이름 입력창에서 한글 ‘테스트’를 조합하고 저장 없이 닫았다. 문서 선택기 취소 후 이전 첨부가 유지됐다. | imeCover.png, imeKoreanOk.png, pickerReturn.png |
| 세션과 실행 | PASS · 기존 APK에서 새 세션 생성·전환, 예시 첨부 검토, 근거 확인, 복사 알림, 홈 이동 후 실행 #2 완료를 확인했다. 수정본에서 v1 저장 후 다음 검토에 반영됨을 확인했다. | newSession.png, previous.png, evidence.png, copied.png, afterResume.png, pending.png, applied.png |
| 재시작 | PASS · 수정본 강제 종료 후 재실행 866 ms 단일 관측. 로컬 예시가 초기화됐다. | relaunch.log, restart.png |
| 남은 범위 | NOT_RUN · 실제 한글 조합 도중 접힘, 회전·분할, 스크롤 위치, 개인 파일 선택·서버 업로드, 서버 접속 후 프로세스 종료 복구. 한글 조합 중 폭 변경과 정확한 복사 문자열은 위젯 시험에서 PASS다. | widget.log |

실행 폴더는 `sessions/fold7-1797131201729/`이며 캡처는 Git에 포함하지 않는다. `app/`에서 Flutter 3.50.0으로 `flutter pub get --offline --enforce-lockfile`, `flutter analyze --no-pub`, `flutter test --no-pub --reporter expanded`, `flutter build apk --debug --no-pub`를 실행했다. 결과는 `app/{analyze,widget,apk}.log`에 있다. `tools/client/check.py` 재검증은 `sessions/client-check-tg8p40b7/`에서 Python 62/62, Flutter 17/17, 분석 경고 0건이다.

ADB로 `adb install --user 0 -r -t --no-incremental app/build/app/outputs/flutter-apk/app-debug.apk`, `adb shell am start -S -W --user 0 -n com.example.thinkmesh/.MainActivity`, `adb shell cmd device_state state`, `adb shell wm size`를 사용했다. 수정 APK의 SHA-256은 `9edcc54201b6e2ae0d34c22c8599a13d39b64308bd5d9629dff93c509988b2d3`이다. **로컬 예시 사용 Go, 운영 배포 No-go**.

## 최초 개발용 빌드

2026-12-13 11:18 KST · 기준 main 65849d9와 미커밋 작업본 · Windows 및 Ubuntu · 실행 ID `client-234-1797126860601`

사용자가 지정한 순서로 서버, Flutter 공통 화면과 Ubuntu, Android 연결을 구현했다. 실제 모델 호출 0회. Ubuntu의 기존 서비스·저장소 작업 트리·SnapSeek·VPN 설정은 수정하지 않았다. 시험본은 `/home/puzzle/work/repo/ThinkMesh/sessions/client-234-1797126860601/repo`에 따로 복사했다. 시험 서버는 종료됐다.

## 변경과 판정

| 단계 | 변경 파일과 확인한 동작 | 판정과 남은 조건 |
| --- | --- | --- |
| 2 | [API](../../server/thinkmesh/api/), [도구](../../tools/client/), [계약](../../contracts/workspace.openapi.json), [시험](../../tests/phase2/test_workspace.py). SQLite WAL v1, 단일 worker, 접수·결정·취소, 이벤트와 복구, 텍스트와 제한된 XLSX, 기존 엔진과 모의 제공자 연결 | **개발용 Go**. D-2 운영 인증·전송 경계, 다중 worker 배제와 기존 DB 복원, 실제 CLI·장애 복구는 미검증. 운영 No-go |
| 3 | [Flutter](../../client/lib/), [시험](../../client/test/workspace_test.dart), [Linux](../../client/linux/). 세션·초안·검토 기록·결정·재검토·실행 이력, 원문 복사, 재접속, Ubuntu x64 앱 | **부분 통과**. Ubuntu GUI가 없는 SSH 환경이므로 실제 창 조작과 OS 클립보드는 NOT_RUN. 지적→요구사항→인계 문장 연결, 같은 실행의 중간 수정본별 원문 선택은 남음 |
| 4 | [Android](../../client/android/), [기기 어댑터](../../client/lib/features/workspace/data/device.dart). 문서 선택기, Keystore AES-GCM, 기기 VPN 확인, 로컬 HTTP CONNECT 프록시, APK | **실기기 판정 보류**. Fold7 접근과 승인된 VPN 경로가 없어 실제 기기 전환·키보드·종료 복구·Keystore·LTE에서 10분 이상 SSE·SnapSeek 동시 사용은 NOT_RUN. TunnelForge 직접 모듈 결합은 D-8 미결로 BLOCKED |

일반 인계는 차단한다. 화면의 검토용 복사는 공식 인계 이력에 포함하지 않는다. 요구사항과 인수 기준은 [지시서](../design/ThinkMesh_CLIENT_DEVELOPMENT_PROMPT.md)를 유지한다.

## 명령과 증거

Windows Python 3.11.9, Flutter 3.50.0, Dart 3.14.0. Ubuntu 계정 puzzle, Flutter 3.50.1, Python 3.14.10, FastAPI 0.162.2, Uvicorn 0.54.0, openpyxl 3.1.5. Ubuntu의 기존 가상환경을 읽기 전용으로 사용했다. 해당 가상환경은 배포 의존성이 아니다.

| 실행 및 기대 결과 | 실측 | 증거 위치 |
| --- | --- | --- |
| Windows `rtk proxy .venv\Scripts\python.exe -B -X utf8 tools/client/check.py`. 기존 엔진·도구·결과 계약 회귀, 잠금 파일과 Flutter 시험 | PASS Python 28+31+3, Flutter 14, 분석 경고 0 | `sessions/client-check-9haa_8_9/` |
| Ubuntu 격리본 sessions에서 `python -B -m unittest discover -s ../tests/phase2 -v` | PASS 10/10. 중복·내용 충돌, 결정 충돌, 재시작, 취소, 등록 폐기, 두 기기, 셀 주소·수식 제외, 신규 스키마 거부. 순번 경계 1,000건과 별도로 SQLite 커밋과 snapshot·outbox 읽기 경합 1,000회에서 누락·중복 0. 네트워크 경합 부하 시험은 NOT_RUN | `repo/sessions/api.log` |
| Ubuntu `python -B ../tools/client/probe.py`. loopback TLS 및 로컬 프록시, 실제 REST/SSE와 Dart 저장소 두 개, 모의 모델 | PASS 1/1. 신뢰하지 않는 인증서 거부, 첫 기기 제출·같은 키 재전송 후 종료, 둘째 기기 재생·결정·재검토, 이전 원문 불변과 등록 해제 | `repo/sessions/probe.log`. 임시 인증서·코드·DB는 종료 시 제거 |
| Ubuntu 격리본 client에서 `flutter pub get --offline --enforce-lockfile`, `flutter analyze --no-pub`, `flutter test --no-pub --reporter expanded`, `flutter build linux --debug --no-pub` | PASS Flutter 14/14, 분석 경고 0, x86-64 ELF 생성. 두 OS의 Flutter 시험은 동일한 14건 | `repo/sessions/{pub,analyze,widget,build}.log` |
| Windows 격리본 app에서 `flutter build apk --debug --no-pub` | PASS Gradle assembleDebug. 설치·배포 서명 미실행 | `sessions/client-234-1797126860601/app/apk.log` |

Flutter 시험에는 320·360·600·720·820·1280 논리 픽셀과 가로 화면의 모의 키보드, 전송 확인·취소·결정 재반영, 선택 실행과 초안 유지, 복사 문자열 일치가 포함된다. 초기 좁은 화면 넘침은 부모 제약 너비로 레이아웃을 결정해 해결했다. 중복된 결과물 선택자와 테스트 들여쓰기 오류, 정적 분석의 타입·중괄호 문제를 수정하고 재검증했다.

## 로컬 디버그 산출물

`sessions/client-234-1797126860601/` 아래에 있으며 Git에 포함하지 않는다. Ubuntu 압축 묶음은 원격과 로컬 해시가 일치했다.

| 경로 | SHA-256 |
| --- | --- |
| `thinkmesh-linux-x64-debug.tar.gz` | `d3734348881398a7b3381026ec1c411e64f6f8d957de308bd168a392033aeaad` |
| `app/build/app/outputs/flutter-apk/app-debug.apk` | `012190691e7b8fcf901e956705b7cf2cb9cc4b60c61ca8d462c4f0014315ffc2` |

[개발용 실행 안내](../../client/README.md) · [서버 저장 경계](../design/client-server-contract.md)
