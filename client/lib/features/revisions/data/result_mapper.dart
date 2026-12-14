import 'dart:convert';

import 'package:crypto/crypto.dart';

import '../domain/run_result.dart';

/// Decode the proposed result endpoint. Reject stale responses before display.
RunResult mapResult(
  Map<String, Object?> json, {
  required String expectedRunId,
  required int expectedRevision,
  required String expectedRevisionDigest,
}) {
  String text(String field) {
    final value = json[field];
    if (value is! String || value.trim().isEmpty) {
      throw const FormatException('Invalid result field');
    }
    return value;
  }

  if (text('run_id') != expectedRunId ||
      json['delivered_revision'] is! int ||
      json['delivered_revision'] != expectedRevision ||
      expectedRevision < 1 ||
      json['lifecycle'] != 'completed' ||
      json['official_handoff'] != 'blocked') {
    throw const FormatException('Unexpected result or handoff policy');
  }
  final status = text('engine_status');
  final validation = switch ((status, json['validation'])) {
    ('VALIDATED' || 'VALIDATED_AFTER_REVISION', 'passed') => Validation.passed,
    ('COMPLETED_WITH_ISSUES', 'with_issues') => Validation.withIssues,
    ('UNCHECKED', 'not_run') => Validation.notRun,
    _ => throw const FormatException('Inconsistent validation status'),
  };
  final validated = json['validated_revision'];
  if (!json.containsKey('validated_revision') ||
      (validation == Validation.passed
          ? validated is! int || validated != expectedRevision
          : validated != null)) {
    throw const FormatException('Inconsistent validation revision');
  }
  final revisionDigest = text('delivered_sha256');
  final markdownDigest = text('markdown_sha256');
  final markdown = text('handoff_md');
  if (!RegExp(r'^[a-f0-9]{64}$').hasMatch(revisionDigest) ||
      revisionDigest != expectedRevisionDigest ||
      sha256.convert(utf8.encode(markdown)).toString() != markdownDigest) {
    throw const FormatException('Invalid result digest');
  }
  final responded = json['responded'];
  if (responded is! List ||
      responded.any((name) => name is! String || name.trim().isEmpty)) {
    throw const FormatException('Invalid reviewer list');
  }
  return RunResult(
    runId: expectedRunId,
    engineStatus: status,
    validation: validation,
    requestedStrategy: text('requested_strategy'),
    effectiveStrategy: text('effective_strategy'),
    responded: responded.cast<String>(),
    revision: expectedRevision,
    validatedRevision: validated as int?,
    revisionDigest: revisionDigest,
    markdownDigest: markdownDigest,
    markdown: markdown,
    officialHandoff: OfficialHandoff.blocked,
  );
}
