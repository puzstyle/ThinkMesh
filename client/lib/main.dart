import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'features/workspace/screen.dart';

void main() => runApp(const ProviderScope(child: ThinkMesh()));

class ThinkMesh extends StatelessWidget {
  const ThinkMesh({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'ThinkMesh',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(
        seedColor: teal,
        primary: teal,
        surface: Colors.white,
        onSurface: ink,
      ),
      scaffoldBackgroundColor: const Color(0xfff6f8fa),
      dividerColor: line,
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(),
        isDense: true,
      ),
    ),
    home: const WorkspaceScreen(),
  );
}
