// Run through tools/client/probe.py on the isolated Ubuntu workspace only.
import 'dart:io';

import 'package:thinkmesh/features/workspace/data/api.dart';
import 'package:thinkmesh/features/revisions/domain/run_result.dart';

void verify(bool ok) {
  if (!ok) throw StateError('Unexpected workspace state');
}

Future<void> main() async {
  final env = Platform.environment;
  final origin = Uri.parse(env['DEMO_ORIGIN']!);
  final certificate = await File(env['DEMO_CA']!).readAsBytes();
  final untrusted = WorkspaceApi(origin, checkRoute: () async {});
  try {
    await untrusted.list();
    throw StateError('Untrusted certificate accepted');
  } on HandshakeException {
    stdout.writeln('PASS untrusted certificate rejected');
  } finally {
    untrusted.close();
  }
  final mobile = WorkspaceApi(
    origin,
    certificate: certificate,
    proxy: int.parse(env['DEMO_PROXY']!),
    checkRoute: () async {},
  );
  final desktop = WorkspaceApi(
    origin,
    certificate: certificate,
    checkRoute: () async {},
  );
  try {
    await mobile.pair(env['DEMO_PAIR_ONE']!);
    await desktop.pair(env['DEMO_PAIR_TWO']!);
    final sid = (await mobile.create('공유 시험')).info.id;
    const data = (
      workbook: '',
      draft: '동시 사용자 100명 지원',
      strategy: 'dual',
      version: 0,
      attachment: '5분 평균',
    );
    final id = await mobile.submit(sid, data, 'first-message');
    verify(await mobile.submit(sid, data, 'first-message') == id);
    final first = await mobile.events(id, 0).first;
    verify(first.seq == 1);
    mobile.close();
    verify((await desktop.list()).single.id == sid);
    verify((await desktop.open(sid)).runs.single == id);
    final replay = await desktop.events(id, first.seq).toList();
    verify(replay.last.state == 'completed');
    final before = await desktop.snapshot(sid, id);
    verify(
      before.input == data &&
          before.result?.validation == Validation.withIssues,
    );
    await desktop.decide(sid, 0, '부하 조건', '동시 사용자 100명');
    final next = await desktop.submit(sid, (
      workbook: '',
      draft: data.draft,
      strategy: 'dual',
      version: 1,
      attachment: data.attachment,
    ), 'second-message');
    await desktop.events(next, 0).drain<void>();
    final after = await desktop.snapshot(sid, next);
    verify(after.result?.validation == Validation.passed);
    verify(
      (await desktop.snapshot(sid, id)).result?.markdown ==
          before.result?.markdown,
    );
    await desktop.revoke();
    stdout.writeln(
      'PASS HTTPS pairing, submission, SSE replay, second device, revision, revocation',
    );
  } finally {
    mobile.close();
    desktop.close();
  }
}
