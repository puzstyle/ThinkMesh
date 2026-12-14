import 'dart:convert';

import 'package:crypto/crypto.dart';

import '../../revisions/domain/run_result.dart';
import '../domain/workspace.dart';

class ExampleRepository implements WorkspaceRepository {
  ExampleRepository() {
    const input = (
      workbook: '',
      draft: '동시 사용자 100명을 지원하는 서비스의 성능 기준을 검토해 줘.',
      attachment:
          '부하 시험 요약 · 5분 평균\n응답 시간 1,450ms  /  오류율 2.8%\n부하 조건 100 requests/s',
      strategy: 'dual',
      version: 0,
    );
    _sessions['sample'] = const Session(
      (id: 'sample', title: '동시 사용자 100명 지원'),
      ['sample'],
      [],
    );
    _runs['sample'] = _complete('sample', input);
  }
  final _sessions = <String, Session>{};
  final _runs = <String, Run>{};
  final _keys = <String, String>{};

  Run _complete(String id, Input data) {
    final sample = id == 'sample';
    final decisions = _sessions.values
        .firstWhere((s) => s.runs.contains(id))
        .decisions;
    final report = sample
        ? '초당 요청 수와 동시 사용자 수는 다른 지표입니다. 5분 평균만으로는 순간 최대 부하와 장시간 사용 시 성능을 판단하기 어렵습니다.'
        : '예시 검토입니다. 입력한 요구사항에 측정 조건과 합격 기준이 있는지 확인하세요. 실제 모델 분석은 수행하지 않았습니다.';
    final md =
        '# 개발 요청\n\n${data.draft}\n\n## 검토 메모\n\n$report\n\n${decisions.map((d) => '- ${d.question} → ${d.choice}').join('\n')}';
    final hash = sha256.convert(utf8.encode(md)).toString();
    return Run(
      id,
      data,
      3,
      'completed',
      report: report,
      result: RunResult(
        runId: id,
        engineStatus: 'COMPLETED_WITH_ISSUES',
        validation: Validation.withIssues,
        requestedStrategy: data.strategy,
        effectiveStrategy: data.strategy,
        responded: ['claude', if (data.strategy == 'dual') 'codex'],
        revision: 1,
        validatedRevision: null,
        revisionDigest: hash,
        markdownDigest: hash,
        markdown: md,
        officialHandoff: OfficialHandoff.blocked,
      ),
    );
  }

  @override
  Future<List<Summary>> list() async =>
      _sessions.values.map((s) => s.info).toList().reversed.toList();
  @override
  Future<Session> open(String id) async => _sessions[id]!;
  @override
  Future<Session> create(String title) async {
    final id = 's${_sessions.length}';
    return _sessions[id] = Session((title: title, id: id), [], []);
  }

  @override
  Future<String> submit(String session, Input data, String key) async {
    if (_keys.containsKey(key)) return _keys[key]!;
    final s = _sessions[session]!;
    final id = 'r${_runs.length}';
    _sessions[session] = Session(s.info, [id, ...s.runs], s.decisions);
    _runs[id] = Run(id, data, 1, 'running');
    final done = _complete(id, data);
    Future.delayed(const Duration(seconds: 2), () {
      if (_runs[id]?.active == true) _runs[id] = done;
    });
    return _keys[key] = id;
  }

  @override
  Future<void> decide(
    String session,
    int version,
    String question,
    String choice,
  ) async {
    final s = _sessions[session]!;
    _sessions[session] = Session(s.info, s.runs, [
      ...s.decisions,
      (question: question, choice: choice, version: version + 1),
    ]);
  }

  @override
  Future<Run> snapshot(String session, String id) async => _runs[id]!;
  @override
  Stream<ProgressEvent> events(String id, int after) async* {
    while (_runs[id]!.active) {
      await Future<void>.delayed(const Duration(milliseconds: 100));
    }
    yield (run: id, seq: after + 1, state: _runs[id]!.state);
  }

  @override
  Future<void> cancel(String id) async {
    final r = _runs[id]!;
    if (r.active) _runs[id] = Run(id, r.input, r.seq + 1, 'cancelled');
  }

  @override
  Future<void> revoke() async {}
  @override
  void close() {}
}
