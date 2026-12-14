import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/foundation.dart' show ChangeNotifier;
import 'package:flutter_riverpod/legacy.dart';

import '../../core/synchronization/run_cursor.dart';
import 'data/example.dart';
import 'domain/workspace.dart';

final workspaceProvider = ChangeNotifierProvider(
  (ref) => WorkspaceModel(ExampleRepository())..refresh(),
);

String describeError(Object e) => switch (e) {
  WorkspaceError() => e.message,
  HandshakeException() || TlsException() => '서버 인증서를 검증할 수 없습니다.',
  FormatException() => '서버 응답의 형식 또는 버전을 확인하세요.',
  _ => '서버 연결을 확인한 뒤 다시 시도하세요.',
};

class Draft {
  String text = '', attachment = '', workbook = '', strategy = 'dual';
  int get size => workbook.isNotEmpty
      ? base64Decode(workbook).length
      : utf8.encode(attachment).length;
  (Input, String)? pending;
}

class WorkspaceModel extends ChangeNotifier {
  WorkspaceModel(this.repository);
  WorkspaceRepository repository;
  final _drafts = <String?, Draft>{};
  Draft get draft => _drafts.putIfAbsent(session?.info.id, Draft.new);
  bool get local => repository is ExampleRepository;
  List<Summary> sessions = [];
  Session? session;
  Run? run;
  int tab = 0;
  bool busy = false, _disposed = false;
  String? error;
  DateTime? lastSync;
  StreamSubscription<ProgressEvent>? _stream;
  Timer? _retry;
  int _generation = 0;
  bool _refreshPending = false;

  void selectTab(int index) {
    tab = index;
    notifyListeners();
  }

  void _stop() {
    _generation++;
    _stream?.cancel();
    _retry?.cancel();
  }

  Future<void> _work(Future<void> Function() task) async {
    if (busy || _disposed) return;
    busy = true;
    error = null;
    notifyListeners();
    try {
      await task();
      lastSync = DateTime.now();
    } catch (e) {
      error = describeError(e);
    } finally {
      busy = false;
      if (!_disposed) {
        notifyListeners();
        if (_refreshPending) {
          _refreshPending = false;
          unawaited(refresh());
        }
      }
    }
  }

  Future<void> connect(WorkspaceRepository next) => _work(() async {
    if (next is ExampleRepository) await repository.revoke();
    _stop();
    repository.close();
    repository = next;
    session = null;
    run = null;
    sessions = [];
    tab = 0;
    _drafts.clear();
    lastSync = null;
    await _load();
  });
  Future<void> create(String title) => _work(() async {
    final next = await repository.create(title);
    await _load(id: next.info.id);
  });
  Future<void> refresh({String? id, String? selected}) async {
    if (busy) {
      _refreshPending = true;
      return;
    }
    await _work(() => _load(id: id, selected: selected));
  }

  Future<void> _load({String? id, String? selected}) async {
    final all = await repository.list();
    final sid = id ?? session?.info.id ?? all.firstOrNull?.id;
    final s = sid == null ? null : await repository.open(sid);
    final rid =
        selected ??
        (s?.runs.contains(run?.id) == true ? run?.id : s?.runs.firstOrNull);
    final r = rid == null ? null : await repository.snapshot(sid!, rid);
    if (_disposed) return;
    _stop();
    if (session?.info.id != sid) tab = 0;
    sessions = all;
    session = s;
    run = r;
    if (r == null || !r.active) return;
    final gen = _generation;
    final cursor = RunCursor(runId: r.id, lastSeq: r.seq);
    void reconnect() {
      if (gen != _generation) return;
      _retry?.cancel();
      _retry = Timer(const Duration(seconds: 2), () {
        if (gen == _generation) unawaited(refresh());
      });
    }

    _stream = repository
        .events(r.id, r.seq)
        .listen(
          (e) {
            if (gen != _generation) return;
            final action = cursor.receive(
              eventRunId: e.run,
              seq: e.seq,
              apply: () {
                run = Run(r.id, r.input, e.seq, e.state);
              },
            );
            if (action == EventAction.reload || !run!.active) {
              unawaited(refresh());
            } else if (action == EventAction.apply) {
              notifyListeners();
            }
          },
          onDone: reconnect,
          onError: (Object e) {
            if (gen != _generation) return;
            error = describeError(e);
            notifyListeners();
            reconnect();
          },
          cancelOnError: true,
        );
  }

  Future<void> send() => _work(() async {
    final d = draft, s = session!;
    final input = (
      draft: d.text.trim(),
      attachment: d.attachment,
      workbook: d.workbook,
      strategy: d.strategy,
      version: s.version,
    );
    if (input.draft.isEmpty) return;
    if (d.pending?.$1 != input) {
      final random = Random.secure();
      d.pending = (
        input,
        List.generate(
          16,
          (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
        ).join(),
      );
    }
    final rid = await repository.submit(s.info.id, input, d.pending!.$2);
    d.pending = null;
    d.text = '';
    d.attachment = '';
    d.workbook = '';
    tab = 0;
    await _load(selected: rid);
  });
  Future<void> decide(String question, String choice) => _work(() async {
    final s = session!;
    await repository.decide(s.info.id, s.version, question, choice);
    tab = 2;
    await _load();
  });
  Future<void> cancel() => _work(() async {
    await repository.cancel(run!.id);
    await _load();
  });
  @override
  void dispose() {
    _disposed = true;
    _stop();
    repository.close();
    super.dispose();
  }
}
