import '../../revisions/domain/run_result.dart';

typedef Summary = ({String id, String title});
typedef Decision = ({String question, String choice, int version});
typedef ProgressEvent = ({String run, int seq, String state});
typedef Input = ({
  String draft,
  String attachment,
  String workbook,
  String strategy,
  int version,
});

class Session {
  const Session(this.info, this.runs, this.decisions);
  final Summary info;
  final List<String> runs;
  final List<Decision> decisions;
  int get version => decisions.isEmpty ? 0 : decisions.last.version;
}

class Run {
  const Run(
    this.id,
    this.input,
    this.seq,
    this.state, {
    this.report = '',
    this.result,
    this.cells = const {},
  });
  final Map<String, String> cells;
  final String id, state, report;
  final Input input;
  final int seq;
  final RunResult? result;
  bool get active => const {'queued', 'running', 'cancelling'}.contains(state);
}

abstract interface class WorkspaceRepository {
  Future<List<Summary>> list();
  Future<Session> create(String title);
  Future<Session> open(String id);
  Future<String> submit(String session, Input data, String key);
  Future<void> decide(
    String session,
    int version,
    String question,
    String choice,
  );
  Future<Run> snapshot(String session, String id);
  Stream<ProgressEvent> events(String id, int after);
  Future<void> cancel(String id);
  Future<void> revoke();
  void close();
}

class WorkspaceError implements Exception {
  const WorkspaceError(this.message);
  final String message;
}
