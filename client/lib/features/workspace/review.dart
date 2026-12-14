part of 'screen.dart';

String strategyLabel(String value) => switch (value) {
  'dual' => '교차 검토',
  'single' => '단일 검토',
  _ => '기타 검토 방식',
};

String reviewerLabel(String value) => switch (value) {
  'claude' => 'Claude',
  'codex' => 'Codex',
  _ => value,
};

String stateLabel(Run r) => switch (r.state) {
  'queued' => '대기 중',
  'running' => '검토 중',
  'cancelling' => '취소 요청 중',
  'cancelled' => '취소됨',
  'outcome_unknown' => '서버 중단 · 결과 미확인',
  'completed' => '실행 완료',
  _ => '실행 실패',
};
String validation(RunResult r) => switch (r.validation) {
  Validation.passed => '검증 통과',
  Validation.withIssues => '지적 있음',
  Validation.notRun => '검증 미실시',
};

Widget badge(String text, IconData icon, {bool warning = false}) {
  final color = warning ? const Color(0xff935400) : teal;
  return Container(
    decoration: BoxDecoration(
      color: warning ? const Color(0xfffff0d9) : const Color(0xffe0f4ef),
      borderRadius: BorderRadius.circular(7),
    ),
    padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 9),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 15, color: color),
        const SizedBox(width: 6),
        Flexible(
          child: Text(
            text,
            style: TextStyle(
              color: color,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    ),
  );
}

Widget panel(List<Widget> children) => Container(
  padding: const EdgeInsets.all(18),
  margin: const EdgeInsets.only(bottom: 14),
  decoration: BoxDecoration(
    color: Colors.white,
    borderRadius: BorderRadius.circular(14),
    border: Border.all(color: line),
  ),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: children,
  ),
);

extension _Review on _WorkspaceScreenState {
  List<Widget> content(bool detail) {
    final r = vm.run, result = r?.result;
    if (vm.tab == 2) {
      return [
        const Text('결정 이력', style: titleStyle),
        const SizedBox(height: 14),
        for (final d in vm.session!.decisions.reversed)
          panel([
            Text('v${d.version}   ·   ${d.question}', style: caption),
            const SizedBox(height: 8),
            SelectableText(d.choice),
            TextButton(
              onPressed: vm.busy ? null : () => decide(d.question, d.choice),
              child: const Text('결정 변경'),
            ),
          ]),
        if (vm.session!.version == 0)
          const Text('저장된 결정이 없습니다. 검토할 때 적용할 기준을 기록하세요.'),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: vm.busy ? null : () => decide(),
          icon: const Icon(Icons.add),
          label: const Text('결정 기록'),
        ),
        if (r != null)
          TextButton(
            onPressed: vm.busy ? null : () => reuse(r),
            child: const Text('이 요청으로 재검토 준비'),
          ),
      ];
    }
    if (r == null) {
      return [
        panel([
          const Icon(Icons.edit_note_rounded, size: 38, color: teal),
          const SizedBox(height: 16),
          const Text('첫 검토를 시작하세요', style: titleStyle),
          const SizedBox(height: 8),
          const Text(
            '목표와 제약 조건을 입력하고 필요한 자료를 첨부하세요. 전송 전에 검토 범위를 확인할 수 있습니다.',
            style: caption,
          ),
        ]),
      ];
    }
    final sample = vm.local && r.id == 'sample';
    return [
      if (vm.tab == 0)
        panel([
          const Text('내 요청', style: caption),
          const SizedBox(height: 8),
          SelectableText(
            r.input.draft,
            style: const TextStyle(
              fontSize: 17,
              height: 1.55,
              fontWeight: FontWeight.w500,
            ),
          ),
          if (r.input.attachment.isNotEmpty || r.input.workbook.isNotEmpty)
            TextButton.icon(
              onPressed: () => vm.selectTab(1),
              icon: const Icon(Icons.description_outlined, size: 18),
              label: Text(sample ? '부하 시험 요약.txt' : '첨부 원문 보기'),
            ),
        ]),
      if (result == null)
        panel([
          if (r.active) const LinearProgressIndicator(),
          const SizedBox(height: 12),
          Text(stateLabel(r), style: titleStyle),
          if (!r.active)
            const Text('결과물이 없습니다. 자동으로 다시 실행하지 않습니다.', style: caption),
        ])
      else if (vm.tab == 3)
        panel([
          Text('검토용 원문  ·  r${result.revision}', style: titleStyle),
          Text('${validation(result)}  ·  공식 인계 차단', style: caption),
          TextButton.icon(
            onPressed: () async {
              await Clipboard.setData(ClipboardData(text: result.markdown));
              if (mounted) notice('r${result.revision} 검토용 원문을 복사했습니다.');
            },
            icon: const Icon(Icons.copy_rounded, size: 17),
            label: const Text('원문 복사'),
          ),
          const Divider(),
          SelectableText(result.markdown),
        ])
      else ...[
        if (vm.tab == 0 || vm.tab == 1)
          panel([
            Wrap(
              spacing: 12,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Text(vm.tab == 0 ? '검토 결과' : '검토 기록', style: titleStyle),
                badge(
                  validation(result),
                  Icons.fact_check_outlined,
                  warning: result.validation != Validation.passed,
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (result.requestedStrategy != result.effectiveStrategy)
              Text(
                '요청 ${strategyLabel(result.requestedStrategy)} → 실제 ${strategyLabel(result.effectiveStrategy)} · 일부 모델 응답 누락',
                style: caption,
              ),
            Text(
              '${result.responded.map(reviewerLabel).join("  +  ")}  ·  r${result.revision}  ·  모의 응답',
              style: caption,
            ),
            const SizedBox(height: 16),
            if (sample)
              const Text(
                '동시 접속 기준을 명확히 해 주세요',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 19),
              ),
            const SizedBox(height: 8),
            SelectableText(
              r.report,
              style: const TextStyle(height: 1.65, fontSize: 15),
            ),
            if (vm.tab == 0)
              TextButton.icon(
                onPressed: () => vm.selectTab(1),
                icon: const Icon(Icons.arrow_forward, size: 18),
                label: const Text('근거 확인'),
              ),
          ]),
        if (vm.tab == 1)
          panel([
            const Text('입력 근거', style: titleStyle),
            const SizedBox(height: 10),
            const Text('요청 원문 · 전체', style: caption),
            SelectableText(r.input.draft),
            if (r.cells.isNotEmpty) ...[
              const Divider(),
              const Text('XLSX · 정적 값만 포함, 수식 및 서식 제외', style: caption),
              for (final entry in r.cells.entries)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(entry.key),
                  subtitle: Text(
                    entry.value,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  onTap: () => showDialog<void>(
                    context: context,
                    builder: (context) => AlertDialog(
                      title: Text(entry.key),
                      content: SingleChildScrollView(
                        child: SelectableText(entry.value),
                      ),
                      actions: [
                        TextButton(
                          onPressed: () => Navigator.pop(context),
                          child: const Text('닫기'),
                        ),
                      ],
                    ),
                  ),
                ),
            ],
            if (r.input.attachment.isNotEmpty) ...[
              const Divider(),
              const Text('첨부 텍스트 · 전체', style: caption),
              SelectableText(r.input.attachment),
            ],
          ]),
        if (!detail) panel(question()),
      ],
      if (!r.active && vm.tab == 0)
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            onPressed: vm.busy ? null : () => reuse(r),
            icon: const Icon(Icons.replay),
            label: const Text('이 요청으로 재검토 준비'),
          ),
        ),
    ];
  }

  Future<void> reuse(Run r) async {
    final draft = vm.draft;
    if (draft.text.isNotEmpty || draft.size > 0) {
      if (await form('작성 중인 초안 교체', [], '교체', note: '이전 요청과 첨부로 바꿉니다.') ==
              null ||
          !mounted) {
        return;
      }
    }
    draft.text = r.input.draft;
    draft.strategy = r.input.strategy;
    draft.attachment = r.input.attachment;
    draft.workbook = r.input.workbook;
    vm.selectTab(0);
  }

  List<Widget> question() {
    final q = vm.local && vm.session?.info.id == 'sample'
        ? '동시 사용자 100명의 합격 기준은 무엇인가요?'
        : '이번 요청의 합격 기준은 무엇인가요?';
    final latest = vm.session!.decisions.reversed
        .where((d) => d.question == q)
        .firstOrNull;
    return [
      const Text('검토 질문', style: titleStyle),
      const SizedBox(height: 12),
      Text(q, style: const TextStyle(fontWeight: FontWeight.w500, height: 1.6)),
      if (latest != null) ...[
        const SizedBox(height: 12),
        Text(
          latest.version > vm.run!.input.version
              ? 'v${latest.version} · 다음 검토에 반영'
              : 'v${latest.version} · 이 실행에 반영됨',
          style: caption,
        ),
        SelectableText(latest.choice),
      ],
      const SizedBox(height: 12),
      OutlinedButton.icon(
        onPressed: vm.busy ? null : () => decide(q, latest?.choice ?? ''),
        icon: const Icon(Icons.edit_outlined, size: 17),
        label: Text(latest == null ? '결정 기록' : '결정 변경'),
      ),
    ];
  }

  void showRunInfo() {
    FocusScope.of(context).unfocus();
    showModalBottomSheet<void>(
      context: context,
      useSafeArea: true,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (sheet) => Consumer(
        builder: (context, ref, _) {
          ref.watch(workspaceProvider);
          return SafeArea(
            top: false,
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(22, 0, 22, 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  ...inspector(includeQuestion: false),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: () => Navigator.pop(sheet),
                    child: const Text('닫기'),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  List<Widget> inspector({bool includeQuestion = true}) {
    final r = vm.run;
    return [
      const Text('실행 정보', style: titleStyle),
      const SizedBox(height: 20),
      if (r != null) ...[
        const Text('검토 방식', style: caption),
        Text('요청  ${strategyLabel(r.input.strategy)}'),
        if (r.result case final applied?)
          Text('실제  ${strategyLabel(applied.effectiveStrategy)}'),
        const SizedBox(height: 16),
        const Text('적용된 결정', style: caption),
        Text('v${r.input.version}  ·  현재 v${vm.session!.version}'),
        if (r.result case final res?) ...[
          const SizedBox(height: 16),
          const Text('검증한 버전', style: caption),
          Text(
            res.validatedRevision == null ? '없음' : 'r${res.validatedRevision}',
          ),
          const SizedBox(height: 16),
          const Text('결과물', style: caption),
          Text('r${res.revision}  ·  공식 인계 차단'),
          if (includeQuestion) ...[const Divider(height: 44), ...question()],
        ],
      ] else
        const Text('검토를 시작하면 세부 정보가 표시됩니다.', style: caption),
      const Divider(height: 44),
      const Text('연결 환경', style: caption),
      Text(vm.local ? '로컬 예시 · 저장 안 됨' : 'HTTPS · 모의 검토'),
      const SizedBox(height: 8),
      const Text('실제 모델을 호출하지 않습니다. 합성 자료만 사용하세요.', style: caption),
    ];
  }
}
