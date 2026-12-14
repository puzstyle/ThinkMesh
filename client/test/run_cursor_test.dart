import 'package:flutter_test/flutter_test.dart';
import 'package:thinkmesh/core/synchronization/run_cursor.dart';

void main() {
  late RunCursor cursor;
  late List<int> applied;
  setUp(() {
    cursor = RunCursor(runId: 'A', lastSeq: 5);
    applied = [];
  });

  EventAction receive(int seq, {String run = 'A', bool supported = true}) =>
      cursor.receive(
        eventRunId: run,
        seq: seq,
        supported: supported,
        apply: () => applied.add(seq),
      );

  test('UX-05 replay applies only the next event of the selected run', () {
    expect(receive(6, run: 'B'), EventAction.ignore);
    expect(receive(5), EventAction.ignore);
    expect(receive(6), EventAction.apply);
    expect(receive(6), EventAction.ignore);
    expect(applied, [6]);
    expect(cursor.lastSeq, 6);
  });

  test('a gap freezes updates until a fresh snapshot replaces the cursor', () {
    expect(receive(7), EventAction.reload);
    expect(receive(6), EventAction.reload);
    expect(cursor.lastSeq, 5);
    cursor = RunCursor(runId: 'A', lastSeq: 7);
    expect(receive(8), EventAction.apply);
    expect(applied, [8]);
  });

  test('unknown mandatory event triggers recovery', () {
    expect(receive(6, supported: false), EventAction.reload);
    expect(cursor.needsSnapshot, isTrue);
    expect(applied, isEmpty);
  });

  test('a failed reducer cannot advance the resume position', () {
    expect(
      () => cursor.receive(
        eventRunId: 'A',
        seq: 6,
        apply: () => throw StateError('Mock failure'),
      ),
      throwsStateError,
    );
    expect(cursor.lastSeq, 5);
    expect(cursor.needsSnapshot, isTrue);
  });
}
