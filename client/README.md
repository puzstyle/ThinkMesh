# ThinkMesh Client

Flutter로 만든 Ubuntu·Android 개발용 앱이다. 실행하면 **로컬 예시**가 열린다. 새 세션에서 요청을 입력하고 전송을 확인한 뒤 검토, 결정, 검토용 결과물 복사를 시험할 수 있다. 로컬 예시와 제출 전 초안은 앱을 종료하면 사라진다. Windows 네이티브 실행기는 Phase 5 범위다.

[화면 설계](../docs/design/client-design.md) · [서버 계약](../docs/design/client-server-contract.md) · [빌드·시험 결과와 미검증 범위](../docs/poc/client-2-4.md)

## 앱 아이콘

[원본 PNG](../docs/resource/app_icon.png)를 기준으로 Android 런처는 48·72·96·144·192px 아이콘과 Android 8 이상용 적응형 아이콘을 사용한다. 적응형 아이콘은 384px 전경에 12% 여백을 두고 남색 배경을 사용한다. Flutter 세션 메뉴와 Linux 창은 [256px 아이콘](assets/app_icon.png)을 공유한다.

## 실행과 점검

Ubuntu에서는 디버그 묶음을 풀고 `bundle/thinkmesh`를 실행한다. 같은 폴더의 lib, data가 필요하다. Android는 개발용 APK이며 임시 식별자 `com.example.thinkmesh`를 사용한다. 실제 서명·배포나 운영 서버 연결용이 아니다.

소스 검증은 저장소 루트에서 다음 명령으로 시작한다. SDK와 잠금 파일에 맞는 패키지 캐시가 필요하다. 기존 Python 회귀, Flutter 정적 분석과 widget test가 `sessions/client-check-*/`에서 실행된다.

```powershell
rtk proxy .venv\Scripts\python.exe -B -X utf8 tools/client/check.py
```

Ubuntu에서 서버와 클라이언트의 실제 HTTPS 통신까지 확인하려면 Flutter, OpenSSL, [개발용 Python 의존성](../tools/client/requirements.txt)이 있는 환경에서 다음을 실행한다. 저장소 루트에서 시작하며 복사본에 개인 파일을 포함하지 않는다.

```bash
work=$(mktemp -d "$PWD/sessions/client-XXXXXX")
mkdir "$work/repo"
git ls-files -z --cached --others --exclude-standard -- client contracts server/thinkmesh tests/phase1 tests/phase2 tools/client tools/session_workspace.py | tar --null -T - -cf - | tar -xf - -C "$work/repo"
cd "$work/repo/client"
flutter pub get --offline --enforce-lockfile
flutter build linux --debug --no-pub
python -B -m unittest discover -s ../tests/phase2 -v
python -B ../tools/client/probe.py
```

`probe.py`는 일회성 인증서와 페어링 코드로 로컬 서버를 구동한다. 프록시와 직접 연결을 사용하는 두 Dart 클라이언트가 동일 세션의 제출·복구·재검토를 확인한다. 검사 후 종료하며 VPN 설정을 건드리지 않는다.

## 직접 모의 서버 연결

개인용 단일 작업 공간이다. **합성 자료만 사용**한다. 모든 등록 기기가 같은 세션에 접근한다. 실제 모델 호출은 없고 서버의 모의 제공자는 시험 사례에 맞춘 고정 응답을 돌려준다. 입력의 타당성을 검증하는 서비스로 사용할 수 없다.

1. 격리 저장소의 `sessions/` 바로 아래에 전용 디렉터리를 만든다. 이 디렉터리에 루프백 호스트가 일치하는 개발 인증서 `server.crt`와 비공개 키 `server.key`를 둔다. 키는 앱에 포함하지 않는다.
2. 격리 저장소 루트에서 `python -B tools/client/demo.py --workspace <전용_절대경로>`로 한 프로세스만 실행한다. 기본 주소는 `https://127.0.0.1:18788`이다. 같은 명령에 `--pair-only`를 붙여 별도 대화형 터미널에서 5분 일회용 코드를 발급한다.
3. 앱의 **세션 목록 → 연결 설정**에 신뢰되는 HTTPS 주소와 코드를 입력한다. 시스템에 없는 시험용 CA는 공개 PEM만 base64로 변환하여 소스 빌드 시 `--dart-define=THINKMESH_CA_BASE64=<값>`으로 지정한다. 인증서 오류를 우회하지 않는다.
4. Ubuntu 앱은 등록 정보를 메모리에 유지한다. Android는 서버 주소별로 Keystore 키로 암호화해 저장한다. 같은 주소와 빈 코드로 재연결한다. 연결 설정에서 현재 기기를 폐기할 수 있다.
5. Android는 기기 VPN이 켜져 있거나 로컬 HTTP 프록시 포트를 명시해야 한다. 프록시의 주소는 `127.0.0.1`로 고정된다. 앱은 VPN을 시작하지 않는다. 휴대폰에서 루프백은 휴대폰 자체를 가리킨다. 실제 Ubuntu로 연결할 승인된 경로는 아직 설정하지 않았다.

전송 전 텍스트 또는 XLSX 한 개를 선택한다. 데스크톱은 파일 경로, Android는 시스템 문서 선택기를 사용한다. 새 결정은 명시적으로 재검토할 때 반영된다. [결과 매퍼](lib/features/revisions/data/result_mapper.dart)는 실행·수정본과 원문 해시를 확인한다. 공식 인계는 차단한다.
