import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:thinkmesh/main.dart';
import 'package:thinkmesh/features/workspace/data/device.dart';
import 'package:thinkmesh/features/workspace/data/example.dart';
import 'package:thinkmesh/features/workspace/domain/workspace.dart';
import 'package:thinkmesh/features/workspace/workspace_model.dart';

void main() {
  test(
    'No downgrade, injected credentials, non-loopback proxy or invalid port',
    () {
      for (final (address, proxy) in [
        ('http://localhost', ''),
        ('https://u:p@host', ''),
        ('https://host/path', ''),
        ('https://host', 'remote:1'),
        ('https://host', '65536'),
      ]) {
        expect(() => server(address, proxy), throwsA(isA<WorkspaceError>()));
      }
    },
  );
  testWidgets('Run and review panel stays between navigation and content', (
    t,
  ) async {
    addTearDown(() => t.binding.setSurfaceSize(null));
    await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
    await t.pumpAndSettle();
    for (final width in [660, 750, 1000, 1280]) {
      await t.binding.setSurfaceSize(Size(width.toDouble(), 832));
      await t.pumpAndSettle();
      final info = t.getRect(find.text('실행 정보'));
      final question = t.getRect(find.text('검토 질문'));
      final body = t.getRect(find.text('내 요청'));
      expect(info.right, lessThan(body.left));
      expect(question.right, lessThan(body.left));
      expect(question.left, info.left);
      if (width >= 1000) {
        expect(t.getRect(find.text('최근 세션')).right, lessThan(info.left));
      }
      await t.tap(find.text('검토'));
      await t.pumpAndSettle();
      expect(t.getRect(find.text('검토 기록')).left, greaterThan(info.right));
      await t.tap(find.text('대화'));
      await t.pumpAndSettle();
      expect(t.takeException(), isNull);
    }
  });

  testWidgets('Fold, unfold, desktop resize and exact revision copy', (
    t,
  ) async {
    await t.binding.setSurfaceSize(const Size(360, 780));
    addTearDown(() => t.binding.setSurfaceSize(null));
    await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
    await t.pumpAndSettle();
    const editor = Key('draft');
    await t.enterText(find.byKey(editor), '저장 전 초안');
    for (final width in [820, 1280, 320, 600, 720]) {
      await t.binding.setSurfaceSize(Size(width.toDouble(), 720));
      await t.pumpAndSettle();
      expect(find.text('저장 전 초안'), findsOneWidget);
      expect(find.text('실행 정보'), width >= 660 ? findsOneWidget : findsNothing);
      expect(t.takeException(), isNull);
    }
    await t.binding.setSurfaceSize(const Size(720, 360));
    t.view.viewInsets = FakeViewPadding(bottom: 180 * t.view.devicePixelRatio);
    addTearDown(t.view.resetViewInsets);
    await t.pumpAndSettle();
    expect(find.text('저장 전 초안'), findsOneWidget);
    expect(t.takeException(), isNull);
    t.view.resetViewInsets();
    await t.binding.setSurfaceSize(const Size(720, 720));
    await t.pumpAndSettle();
    String? copied;
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (call) async {
        if (call.method == 'Clipboard.setData') {
          copied = (call.arguments as Map<dynamic, dynamic>)['text'] as String;
        }
        return null;
      },
    );
    await t.tap(find.text('결과물').first);
    await t.pumpAndSettle();
    await t.tap(find.text('원문 복사'));
    await t.pump();
    final repo = ExampleRepository();
    expect(copied, (await repo.snapshot('sample', 'sample')).result!.markdown);
  });

  testWidgets(
    'Compact run info survives fold and preserves draft and attachment',
    (t) async {
      await t.binding.setSurfaceSize(const Size(750, 832));
      addTearDown(() => t.binding.setSurfaceSize(null));
      await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
      await t.pumpAndSettle();
      await t.tap(find.text('이 요청으로 재검토 준비'));
      await t.pumpAndSettle();
      final editor = find.byKey(const Key('draft'));
      final input = t.widget<TextField>(editor).controller!;
      final draft = input.text;
      expect(draft, contains('100명'));
      expect(find.text('첨부 · 105 B'), findsOneWidget);
      expect(find.text('실제  교차 검토'), findsOneWidget);
      for (final size in [
        const Size(360, 780),
        const Size(750, 832),
        const Size(320, 680),
      ]) {
        await t.binding.setSurfaceSize(size);
        await t.pumpAndSettle();
        if (size.width < 660) {
          await t.tap(find.byTooltip('실행 정보 보기'));
          await t.pumpAndSettle();
          expect(find.text('실제  교차 검토'), findsOneWidget);
          expect(find.text('r1  ·  공식 인계 차단'), findsOneWidget);
          await t.tap(find.text('닫기'));
          await t.pumpAndSettle();
        }
        expect(input.text, draft);
        expect(find.text('첨부 · 105 B'), findsOneWidget);
        expect(t.takeException(), isNull);
      }
    },
  );

  testWidgets('Keep Korean composition when keyboard and layout change', (
    t,
  ) async {
    await t.binding.setSurfaceSize(const Size(750, 832));
    addTearDown(() => t.binding.setSurfaceSize(null));
    addTearDown(t.view.resetViewInsets);
    await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
    await t.pumpAndSettle();
    final editor = find.byKey(const Key('draft'));
    await t.showKeyboard(editor);
    const composing = TextEditingValue(
      text: '한글',
      selection: TextSelection.collapsed(offset: 2),
      composing: TextRange(start: 1, end: 2),
    );
    t.testTextInput.updateEditingValue(composing);
    await t.pump();
    for (final size in [
      const Size(360, 780),
      const Size(780, 360),
      const Size(750, 832),
    ]) {
      t.view.viewInsets = FakeViewPadding(
        bottom: 170 * t.view.devicePixelRatio,
      );
      await t.binding.setSurfaceSize(size);
      await t.pumpAndSettle();
      expect(t.widget<TextField>(editor).controller!.value, composing);
      expect(t.testTextInput.hasAnyClients, isTrue);
      expect(t.takeException(), isNull);
    }
  });

  testWidgets(
    'Decision edit keeps the original answer and marks pending review',
    (t) async {
      await t.binding.setSurfaceSize(const Size(750, 832));
      addTearDown(() => t.binding.setSurfaceSize(null));
      await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
      await t.pumpAndSettle();
      await t.tap(find.text('결정 기록'));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextFormField).last, '100명 · 5분');
      await t.tap(find.text('저장'));
      await t.pumpAndSettle();
      expect(find.text('v1 · 다음 검토에 반영'), findsOneWidget);
      await t.tap(find.text('대화'));
      await t.pumpAndSettle();
      await t.tap(find.text('결정 변경'));
      await t.pumpAndSettle();
      expect(
        t.widget<TextFormField>(find.byType(TextFormField).last).initialValue,
        '100명 · 5분',
      );
      await t.enterText(find.byType(TextFormField).last, '100명 · 1시간');
      await t.tap(find.text('저장'));
      await t.pumpAndSettle();
      expect(find.text('v2 · 다음 검토에 반영'), findsOneWidget);
      expect(find.text('100명 · 5분'), findsOneWidget);
    },
  );

  testWidgets('New session, confirmation, cancel, decision and resubmit', (
    t,
  ) async {
    await t.binding.setSurfaceSize(const Size(1280, 800));
    addTearDown(() => t.binding.setSurfaceSize(null));
    await t.pumpWidget(const ProviderScope(child: ThinkMesh()));
    await t.pumpAndSettle();
    Future<void> press(String text) async {
      await t.tap(find.text(text).first);
      await t.pumpAndSettle();
    }

    await press('새 세션');
    await t.enterText(find.byType(TextFormField), '샘플 검토');
    await press('만들기');
    Future<void> submit() async {
      await t.enterText(find.byKey(const Key('draft')), '요청');
      await t.tap(find.byTooltip('검토 요청'));
      await t.pumpAndSettle();
      await t.tap(find.text('실행'));
      await t.pump();
      await t.pump(const Duration(milliseconds: 350));
    }

    await submit();
    await press('취소 요청');
    expect(find.text('취소됨'), findsWidgets);
    await press('결정');
    await press('결정 기록');
    await t.enterText(find.byType(TextFormField).first, '조건');
    await t.enterText(find.byType(TextFormField).last, '100명');
    await press('저장');
    expect(find.text('100명'), findsOneWidget);
    await press('대화');
    await submit();
    await t.pump(const Duration(seconds: 3));
    await t.pumpAndSettle();
    expect(find.text('검토 결과'), findsOneWidget);
    expect(find.text('v1  ·  현재 v1'), findsOneWidget);
  });

  testWidgets('One run survives navigation and session changes', (t) async {
    final vm = WorkspaceModel(ExampleRepository());
    addTearDown(vm.dispose);
    await vm.refresh();
    vm.draft.text = '재검토';
    vm.draft.attachment = '첨부';
    await vm.send();
    final rid = vm.run!.id;
    await vm.create('별도');
    expect(vm.draft.attachment, isEmpty);
    await t.pump(const Duration(seconds: 3));
    await vm.refresh(id: 'sample');
    expect(vm.run!.id, rid);
    expect(vm.run!.input.attachment, '첨부');
    expect(vm.run!.state, 'completed');
    await vm.refresh(selected: 'sample');
    await vm.refresh();
    expect(vm.run!.id, 'sample');
  });
}
