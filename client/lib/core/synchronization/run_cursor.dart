/// Classification only. The caller owns the subscription and snapshot request.
enum EventAction { apply, ignore, reload }

/// One cursor per run. Replace it from a fresh snapshot after a gap.
final class RunCursor {
  RunCursor({required this.runId, required int lastSeq}) : _lastSeq = lastSeq {
    if (runId.isEmpty || lastSeq < 0) {
      throw ArgumentError('Invalid snapshot cursor');
    }
  }

  final String runId;
  int _lastSeq;
  bool _stale = false;

  int get lastSeq => _lastSeq;
  bool get needsSnapshot => _stale;

  /// Commit the sequence only after the synchronous state reducer succeeds.
  /// The transport filters unnumbered heartbeats before invoking this method.
  EventAction receive({
    required String eventRunId,
    required int seq,
    required void Function() apply,
    bool supported = true,
  }) {
    if (eventRunId != runId || seq <= _lastSeq) return EventAction.ignore;
    if (_stale || !supported || seq != _lastSeq + 1) {
      _stale = true;
      return EventAction.reload;
    }
    try {
      apply();
      _lastSeq = seq;
      return EventAction.apply;
    } catch (_) {
      _stale = true;
      rethrow;
    }
  }
}
