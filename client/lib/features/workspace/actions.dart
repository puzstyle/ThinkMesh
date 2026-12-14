part of 'screen.dart';

extension _Actions on _WorkspaceScreenState {
  void notice(String message) {
    if (mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(message)));
    }
  }

  Future<List<String>?> form(
    String heading,
    List<String> labels,
    String action, {
    String note = '',
    List<String> initial = const [],
    int? secret,
  }) async {
    final values = List.generate(
      labels.length,
      (i) => i < initial.length ? initial[i] : '',
    );
    return showDialog<List<String>>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: Text(heading),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (note.isNotEmpty) Text(note, style: caption),
              for (var i = 0; i < labels.length; i++)
                Padding(
                  padding: const EdgeInsets.only(top: 16),
                  child: TextFormField(
                    initialValue: values[i],
                    obscureText: secret == i,
                    enableSuggestions: secret != i,
                    autocorrect: secret != i,
                    decoration: InputDecoration(labelText: labels[i]),
                    onChanged: (v) => values[i] = v.trim(),
                  ),
                ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog),
            child: const Text('닫기'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialog, values),
            child: Text(action),
          ),
        ],
      ),
    );
  }

  Future<void> newSession() async {
    scaffold.currentState?.closeDrawer();
    final fields = await form('새 세션', ['세션 이름'], '만들기');
    if (!mounted || fields == null) return;
    if (fields.first.isEmpty || fields.first.length > 100) {
      notice('이름을 1~100자로 입력하세요.');
      return;
    }
    search.clear();
    filter = '';
    await vm.create(fields.first);
  }

  Future<void> connection() async {
    scaffold.currentState?.closeDrawer();
    if (!vm.local) {
      final ok = await form(
        '기기 등록 해제',
        [],
        '등록 해제',
        note:
            '${(vm.repository as WorkspaceApi).origin.origin}\n서버의 이 기기 인증을 폐기하고 예시 화면으로 돌아갑니다. 전송 전 초안은 사라집니다.',
      );
      if (mounted && ok != null) await vm.connect(ExampleRepository());
      return;
    }
    final values = await form(
      '모의 서버 연결',
      ['HTTPS 서버 주소', '일회용 등록 코드', '로컬 HTTP 프록시 포트 (선택)'],
      '연결',
      initial: [Platform.isAndroid ? 'https://' : 'https://127.0.0.1:18788'],
      secret: 1,
      note:
          '예시 세션과 초안은 사라집니다. 합성 자료만 사용하세요.\n${Platform.isAndroid ? "기기 VPN 또는 TunnelForge 로컬 프록시가 필요합니다. 저장된 인증으로 다시 연결할 때는 코드를 비워 두세요." : "등록 정보는 앱이 종료될 때까지 메모리에만 유지합니다."}',
    );
    if (!mounted || values == null) return;
    WorkspaceApi? api;
    try {
      api = server(values[0], values[2]);
      await api.pair(values[1]);
      if (!mounted) {
        api.close();
        return;
      }
      await vm.connect(api);
    } catch (e) {
      api?.close();
      if (mounted) notice(describeError(e));
    }
  }

  Future<void> attach() async {
    final target = vm.draft;
    final path = Platform.isAndroid
        ? ['']
        : await form(
            '파일 첨부',
            ['파일 경로'],
            '읽기',
            note: 'UTF-8 텍스트 32,000자 또는 XLSX 한 개 · 최대 128,000 B',
          );
    if (path == null) return;
    try {
      final contents = await pickAttachment(path.first);
      if (!mounted || target != vm.draft || contents == null) return;
      if (vm.local && contents.workbook.isNotEmpty) {
        notice('XLSX는 모의 서버를 연결한 후 사용할 수 있습니다.');
        return;
      }
      target.attachment = contents.text;
      target.workbook = contents.workbook;
      vm.selectTab(0);
    } catch (_) {
      if (mounted) notice('파일 형식과 크기를 확인하세요.');
    }
  }

  Future<void> send() async {
    final d = vm.draft;
    if (d.text.trim().isEmpty) {
      notice('검토할 요청을 입력하세요.');
      return;
    }
    final ok = await form(
      '검토 요청 확인',
      [],
      '실행',
      note:
          '${vm.local ? "기기 내 예시" : "모의 서버"} · ${d.strategy == "dual" ? "Claude + Codex" : "Claude"}\n실제 모델 호출 없음\n\n요청 ${utf8.encode(d.text.trim()).length} B  ·  첨부 ${d.size} B\n${d.workbook.isEmpty ? "텍스트 입력" : "XLSX 정적 값만 · 수식 및 서식 제외\n최대 5시트, 시트당 500행 × 64열, 총 500개 값"}과 결정 v${vm.session!.version} 사용\n\n${d.text}${d.attachment.isEmpty ? "" : "\n\n첨부 미리보기\n${d.attachment}"}',
    );
    if (mounted && ok != null && d == vm.draft) await vm.send();
  }

  Future<void> decide([String question = '', String choice = '']) async {
    final session = vm.session!;
    final data = await form(
      choice.isEmpty ? '결정 기록' : '결정 변경',
      ['질문', '결정 내용'],
      '저장',
      initial: [question, choice],
      note: '같은 질문은 최신 결정을 다음 검토에 반영합니다. 이전 실행은 그대로 유지됩니다.',
    );
    if (!mounted || data == null) return;
    if (session.info.id != vm.session?.info.id ||
        session.version != vm.session?.version) {
      notice('결정 이력이 변경됐습니다. 최신 내용을 확인해 주세요.');
      return;
    }
    if (data.any((v) => v.isEmpty || v.length > 4000)) {
      notice('질문과 결정 내용을 각각 1~4,000자로 입력하세요.');
      return;
    }
    await vm.decide(data.first, data.last);
  }

  Widget composer() {
    final d = vm.draft;
    return Material(
      color: Colors.white,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (d.size > 0)
              InputChip(
                label: Text('첨부 · ${d.size} B'),
                onDeleted: vm.busy
                    ? null
                    : () {
                        d.attachment = '';
                        d.workbook = '';
                        vm.selectTab(0);
                      },
              ),
            TextField(
              key: const Key('draft'),
              controller: editor,
              enabled: !vm.busy,
              minLines: 1,
              maxLines: 3,
              maxLength: 4000,
              onChanged: (v) => d.text = v,
              decoration: const InputDecoration(
                hintText: '검토할 요청을 입력하세요',
                counterText: '',
                border: InputBorder.none,
              ),
            ),
            Row(
              children: [
                IconButton(
                  tooltip: '파일 첨부',
                  onPressed: vm.busy ? null : attach,
                  icon: const Icon(Icons.attach_file),
                ),
                Expanded(
                  child: PopupMenuButton<String>(
                    enabled: !vm.busy,
                    onSelected: (v) {
                      d.strategy = v;
                      vm.selectTab(0);
                    },
                    itemBuilder: (_) => const [
                      PopupMenuItem(value: 'dual', child: Text('교차 검토')),
                      PopupMenuItem(value: 'single', child: Text('단일 검토')),
                    ],
                    tooltip: '검토 방식 선택',
                    child: Container(
                      constraints: const BoxConstraints(minHeight: 48),
                      alignment: Alignment.centerLeft,
                      child: Text(
                        '${strategyLabel(d.strategy)} ▾',
                        style: caption,
                      ),
                    ),
                  ),
                ),
                if (vm.run?.active == true)
                  TextButton(
                    onPressed: vm.busy || vm.run?.state == 'cancelling'
                        ? null
                        : vm.cancel,
                    child: const Text('취소 요청'),
                  )
                else
                  IconButton.filled(
                    tooltip: '검토 요청',
                    onPressed: vm.busy ? null : send,
                    icon: const Icon(Icons.arrow_upward),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
