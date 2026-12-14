import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:thinkmesh/features/revisions/data/result_mapper.dart';
import 'package:thinkmesh/features/revisions/domain/run_result.dart';

void main() {
  final sample = jsonDecode(
    File('test/fixtures/run_with_issues.json').readAsStringSync(),
  ) as Map<String, Object?>;
  RunResult read(Map<String, Object?> fields) => mapResult(
    {...sample, ...fields},
    expectedRunId: 'mock-001',
    expectedRevision: 2,
    expectedRevisionDigest: sample['delivered_sha256']! as String,
  );

  test('UX-12 completed with issues stays unvalidated and blocked', () {
    final result = read({});
    expect(result.validation, Validation.withIssues);
    expect(result.validatedRevision, isNull);
    expect(result.officialHandoff, OfficialHandoff.blocked);
    expect(result.markdown, sample['handoff_md']);
    expect(result.markdown, endsWith('\n'));
    expect(result.markdownDigest, isNot(result.revisionDigest));
  });

  test('UX-13 reject late results from another run or revision', () {
    expect(() => read({'run_id': 'another'}), throwsFormatException);
    expect(() => read({'delivered_revision': 3}), throwsFormatException);
    expect(() => read({'delivered_sha256': '0' * 64}), throwsFormatException);
  });

  test('UX-14 preserve exact UTF-8 including newline style', () {
    final original = sample['handoff_md']! as String;
    for (final changed in [
      original.trim(),
      original.replaceAll('\n', '\r\n'),
    ]) {
      expect(() => read({'handoff_md': changed}), throwsFormatException);
    }
    expect(
      () => read({'markdown_sha256': sample['delivered_sha256']}),
      throwsFormatException,
    );
  });

  test('passing validation alone never authorizes official handoff', () {
    const passed = {
      'engine_status': 'VALIDATED_AFTER_REVISION',
      'validation': 'passed',
      'validated_revision': 2,
    };
    expect(read(passed).officialHandoff, OfficialHandoff.blocked);
    expect(
      () => read({...passed, 'validated_revision': 1}),
      throwsFormatException,
    );
    expect(
      () => read({...passed, 'official_handoff': 'eligible'}),
      throwsFormatException,
    );
  });

  test(
    'preserve both requested and actual strategies when one reviewer fails',
    () {
      final result = read({
        'effective_strategy': 'single',
        'responded': ['codex'],
      });
      expect(result.requestedStrategy, 'dual');
      expect(result.effectiveStrategy, 'single');
      expect(result.responded, ['codex']);
    },
  );

  test('missing, unknown or contradictory states never imply success', () {
    for (final field in sample.keys) {
      final incomplete = {...sample}..remove(field);
      expect(
        () => mapResult(
          incomplete,
          expectedRunId: 'mock-001',
          expectedRevision: 2,
          expectedRevisionDigest: sample['delivered_sha256']! as String,
        ),
        throwsFormatException,
        reason: field,
      );
    }
    expect(() => read({'lifecycle': 'outcome_unknown'}), throwsFormatException);
    expect(() => read({'validation': 'passed'}), throwsFormatException);
    expect(
      () => read({
        'responded': [true],
      }),
      throwsFormatException,
    );
  });
}
