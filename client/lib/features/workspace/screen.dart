import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../revisions/domain/run_result.dart';
import 'data/api.dart';
import 'data/device.dart';
import 'data/example.dart';
import 'domain/workspace.dart';
import 'workspace_model.dart';

part 'actions.dart';
part 'review.dart';

const teal = Color(0xff006f64),
    ink = Color(0xff18263b),
    muted = Color(0xff596b80),
    line = Color(0xffdfe5ec);
const titleStyle = TextStyle(
  fontSize: 17,
  fontWeight: FontWeight.w700,
  color: ink,
);
const caption = TextStyle(fontSize: 13, color: muted, height: 1.55);
const tabs = ['대화', '검토', '결정', '결과물'];

class WorkspaceScreen extends ConsumerStatefulWidget {
  const WorkspaceScreen({super.key});
  @override
  ConsumerState<WorkspaceScreen> createState() => _WorkspaceScreenState();
}

class _WorkspaceScreenState extends ConsumerState<WorkspaceScreen>
    with WidgetsBindingObserver {
  final scaffold = GlobalKey<ScaffoldState>();
  String filter = '';
  final editor = TextEditingController();
  final search = TextEditingController();
  WorkspaceModel get vm => ref.read(workspaceProvider);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    editor.dispose();
    search.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) vm.refresh();
  }

  @override
  Widget build(BuildContext context) {
    final model = ref.watch(workspaceProvider);
    final s = model.session;
    if (editor.text != model.draft.text) editor.text = model.draft.text;
    final media = MediaQuery.of(context);
    return LayoutBuilder(
      builder: (context, bounds) {
        final usable = bounds.maxWidth / media.textScaler.scale(1).clamp(1, 2);
        final short =
            bounds.maxHeight -
                media.viewInsets.bottom -
                media.padding.vertical <
            410;
        final wide = usable >= 1000 && !short, detail = usable >= 660 && !short;
        final editing =
            short && s != null && model.tab == 0 && media.viewInsets.bottom > 0;
        final sidebar = ColoredBox(
          color: const Color(0xff132238),
          child: SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      Image.asset(
                        'assets/app_icon.png',
                        width: 38,
                        height: 38,
                        excludeFromSemantics: true,
                      ),
                      const SizedBox(width: 8),
                      const Flexible(
                        child: Text(
                          'ThinkMesh',
                          style: TextStyle(
                            fontSize: 21,
                            letterSpacing: -.5,
                            fontWeight: FontWeight.w700,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 28),
                  FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: const Color(0xff60e0c4),
                      foregroundColor: ink,
                      minimumSize: const Size(0, 46),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    icon: const Icon(Icons.add),
                    label: const Text('새 세션'),
                    onPressed: model.busy ? null : newSession,
                  ),
                  const SizedBox(height: 18),
                  TextField(
                    controller: search,
                    onChanged: (v) => setState(() => filter = v),
                    style: const TextStyle(color: Colors.white),
                    decoration: const InputDecoration(
                      prefixIcon: Icon(Icons.search, color: Colors.white60),
                      hintText: '세션 검색',
                      hintStyle: TextStyle(color: Colors.white60),
                      border: InputBorder.none,
                    ),
                  ),
                  const Divider(color: Colors.white24),
                  const SizedBox(height: 14),
                  const Text(
                    '최근 세션',
                    style: TextStyle(color: Colors.white70, fontSize: 12),
                  ),
                  const SizedBox(height: 10),
                  Expanded(
                    child: ListView(
                      children: [
                        for (final item in model.sessions.where(
                          (i) => i.title.toLowerCase().contains(
                            filter.toLowerCase(),
                          ),
                        ))
                          Material(
                            color: s?.info.id == item.id
                                ? const Color(0xff293f55)
                                : Colors.transparent,
                            borderRadius: BorderRadius.circular(9),
                            child: ListTile(
                              contentPadding: const EdgeInsets.symmetric(
                                horizontal: 10,
                              ),
                              leading: const Icon(
                                Icons.forum_outlined,
                                color: Colors.white70,
                                size: 18,
                              ),
                              title: Text(
                                item.title,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 14,
                                ),
                              ),
                              onTap: model.busy
                                  ? null
                                  : () {
                                      scaffold.currentState?.closeDrawer();
                                      model.refresh(id: item.id);
                                    },
                            ),
                          ),
                      ],
                    ),
                  ),
                  const Divider(color: Colors.white24),
                  TextButton.icon(
                    onPressed: model.busy ? null : connection,
                    style: TextButton.styleFrom(foregroundColor: Colors.white),
                    icon: const Icon(Icons.tune),
                    label: const Text('연결 설정'),
                  ),
                ],
              ),
            ),
          ),
        );
        return Scaffold(
          key: scaffold,
          drawer: wide ? null : Drawer(child: sidebar),
          body: SafeArea(
            child: Row(
              children: [
                if (wide) SizedBox(width: 236, child: sidebar),
                Expanded(
                  child: Column(
                    children: [
                      if (!editing)
                        Material(
                          color: Colors.white,
                          child: Column(
                            children: [
                              Padding(
                                padding: const EdgeInsets.fromLTRB(6, 8, 6, 6),
                                child: Row(
                                  children: [
                                    if (!wide)
                                      IconButton(
                                        tooltip: '세션 목록',
                                        icon: const Icon(Icons.menu),
                                        onPressed: () =>
                                            scaffold.currentState?.openDrawer(),
                                      )
                                    else
                                      const SizedBox(width: 16),
                                    Expanded(
                                      child: Text(
                                        s?.info.title ?? 'ThinkMesh',
                                        overflow: TextOverflow.ellipsis,
                                        style: titleStyle,
                                      ),
                                    ),
                                    if (s != null && s.runs.isNotEmpty)
                                      PopupMenuButton<String>(
                                        tooltip: '실행 이력',
                                        enabled: !model.busy,
                                        onSelected: (id) =>
                                            model.refresh(selected: id),
                                        itemBuilder: (_) => [
                                          for (final id in s.runs)
                                            PopupMenuItem(
                                              value: id,
                                              child: Text(
                                                '실행 ${s.runs.length - s.runs.indexOf(id)}${id == s.runs.first ? ' · 최신' : ''}',
                                              ),
                                            ),
                                        ],
                                        child: Padding(
                                          padding: const EdgeInsets.all(10),
                                          child: Text(
                                            '#${s.runs.length - s.runs.indexOf(model.run!.id)} ▾',
                                            style: caption,
                                          ),
                                        ),
                                      ),
                                    IconButton(
                                      tooltip: '새로고침',
                                      onPressed: model.busy
                                          ? null
                                          : () => model.refresh(),
                                      icon: const Icon(Icons.refresh, size: 21),
                                    ),
                                  ],
                                ),
                              ),
                              if (s != null)
                                Row(
                                  children: [
                                    for (var i = 0; i < tabs.length; i++)
                                      Expanded(
                                        child: DecoratedBox(
                                          decoration: BoxDecoration(
                                            border: Border(
                                              bottom: BorderSide(
                                                width: 2,
                                                color: i == model.tab
                                                    ? teal
                                                    : Colors.transparent,
                                              ),
                                            ),
                                          ),
                                          child: TextButton(
                                            style: TextButton.styleFrom(
                                              padding:
                                                  const EdgeInsets.symmetric(
                                                    horizontal: 3,
                                                  ),
                                            ),
                                            onPressed: () => model.selectTab(i),
                                            child: Text(
                                              tabs[i],
                                              style: TextStyle(
                                                color: i == model.tab
                                                    ? teal
                                                    : muted,
                                                fontWeight: FontWeight.w600,
                                              ),
                                            ),
                                          ),
                                        ),
                                      ),
                                  ],
                                ),
                            ],
                          ),
                        ),
                      if (model.busy)
                        const LinearProgressIndicator(minHeight: 2),
                      if (model.error != null && !editing)
                        Material(
                          color: const Color(0xffffefdb),
                          child: ListTile(
                            title: Text(model.error!),
                            subtitle: Text(
                              '마지막 확인  ${model.lastSync?.toLocal().toString().split(".").first ?? "없음"}',
                            ),
                            trailing: TextButton(
                              onPressed: () => model.refresh(),
                              child: const Text('재시도'),
                            ),
                          ),
                        ),
                      Expanded(
                        child: Row(
                          children: [
                            if (detail)
                              Container(
                                width: wide ? 282 : 244,
                                decoration: const BoxDecoration(
                                  color: Colors.white,
                                  border: Border(
                                    right: BorderSide(color: line),
                                  ),
                                ),
                                child: ListView(
                                  padding: const EdgeInsets.all(18),
                                  children: inspector(),
                                ),
                              ),
                            Expanded(
                              child: Column(
                                children: [
                                  Expanded(
                                    child: ListView(
                                      key: PageStorageKey(
                                        '${s?.info.id}/${model.run?.id}/${model.tab}',
                                      ),
                                      padding: EdgeInsets.all(wide ? 26 : 14),
                                      children: [
                                        Wrap(
                                          spacing: detail ? 12 : 6,
                                          runSpacing: 8,
                                          crossAxisAlignment:
                                              WrapCrossAlignment.center,
                                          children: [
                                            badge(
                                              model.local
                                                  ? '로컬 예시'
                                                  : '서버 · 모의 검토',
                                              Icons.science_outlined,
                                            ),
                                            if (model.run case final r?)
                                              badge(
                                                stateLabel(r),
                                                r.active
                                                    ? Icons.timelapse
                                                    : Icons.history,
                                              ),
                                            if (!detail && model.run != null)
                                              IconButton(
                                                tooltip: '실행 정보 보기',
                                                onPressed: showRunInfo,
                                                icon: const Icon(
                                                  Icons.info_outline,
                                                  color: teal,
                                                  size: 21,
                                                ),
                                              ),
                                            if (s != null &&
                                                s.runs.isNotEmpty &&
                                                model.run?.id != s.runs.first)
                                              TextButton(
                                                onPressed: () => model.refresh(
                                                  selected: s.runs.first,
                                                ),
                                                child: const Text('최신 실행 보기'),
                                              ),
                                          ],
                                        ),
                                        const SizedBox(height: 16),
                                        if (s == null)
                                          FilledButton(
                                            onPressed: model.busy
                                                ? null
                                                : newSession,
                                            child: const Text('첫 세션 만들기'),
                                          )
                                        else
                                          ...content(detail),
                                      ],
                                    ),
                                  ),
                                  if (s != null && model.tab == 0)
                                    ConstrainedBox(
                                      constraints: BoxConstraints(
                                        maxHeight:
                                            (bounds.maxHeight -
                                                    media.viewInsets.bottom -
                                                    media.padding.vertical -
                                                    (editing
                                                        ? 4
                                                        : short
                                                        ? 175
                                                        : 218))
                                                .clamp(0, 230),
                                      ),
                                      child: SingleChildScrollView(
                                        child: composer(),
                                      ),
                                    ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}
