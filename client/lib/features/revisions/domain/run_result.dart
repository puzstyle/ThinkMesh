enum Validation { passed, withIssues, notRun }

enum OfficialHandoff { blocked }

/// A delivered result of a completed run. Its review may still have issues.
final class RunResult {
  RunResult({
    required this.runId,
    required this.engineStatus,
    required this.validation,
    required this.requestedStrategy,
    required this.effectiveStrategy,
    required List<String> responded,
    required this.revision,
    required this.validatedRevision,
    required this.revisionDigest,
    required this.markdownDigest,
    required this.markdown,
    required this.officialHandoff,
  }) : responded = List.unmodifiable(responded);

  final String runId;
  final String engineStatus;
  final Validation validation;
  final String requestedStrategy;
  final String effectiveStrategy;
  final List<String> responded;
  final int revision;
  final int? validatedRevision;
  final String revisionDigest;
  final String markdownDigest;
  final String markdown;
  final OfficialHandoff officialHandoff;
}
