import 'dart:async';
import 'dart:convert';
import 'dart:io';

import '../../revisions/data/result_mapper.dart';
import '../domain/workspace.dart';

typedef Json = Map<String, dynamic>;
typedef NetworkAccessPort = Future<void> Function();
typedef SecureTokenStore = Future<String?> Function(
  String action,
  String origin,
  String? token,
);

class WorkspaceApi implements WorkspaceRepository {
  WorkspaceApi(
    this.origin, {
    required this.checkRoute,
    int? proxy,
    List<int>? certificate,
    this.credentials,
  }) {
    if (origin.scheme != 'https' ||
        origin.host.isEmpty ||
        origin.userInfo.isNotEmpty ||
        origin.hasQuery ||
        origin.hasFragment ||
        !{'', '/'}.contains(origin.path) ||
        (proxy != null && (proxy < 1 || proxy > 65535))) {
      throw const WorkspaceError('HTTPS 서버 주소와 프록시 포트를 확인하세요.');
    }
    final context = certificate == null
        ? null
        : (SecurityContext()..setTrustedCertificatesBytes(certificate));
    _client = HttpClient(context: context)
      ..connectionTimeout = const Duration(seconds: 8)
      ..findProxy = (_) => proxy == null ? 'DIRECT' : 'PROXY 127.0.0.1:$proxy';
  }

  final Uri origin;
  final NetworkAccessPort checkRoute;
  final SecureTokenStore? credentials;
  late final HttpClient _client;
  String? _token;
  static const timeout = Duration(seconds: 20);

  Future<HttpClientResponse> _send(
    String path, {
    Json? body,
    String? key,
    bool delete = false,
  }) async {
    await checkRoute();
    final req = await _client
        .openUrl(
          delete
              ? 'DELETE'
              : body == null
              ? 'GET'
              : 'POST',
          origin.resolve('/api/v1/$path'),
        )
        .timeout(timeout);
    req.followRedirects = false;
    if (_token != null) req.headers.set('Authorization', 'Bearer $_token');
    if (key != null) req.headers.set('Idempotency-Key', key);
    if (body != null) {
      final bytes = utf8.encode(jsonEncode(body));
      req.headers.contentType = ContentType.json;
      req.contentLength = bytes.length;
      req.add(bytes);
    }
    final response = await req.close().timeout(timeout);
    if (response.statusCode != 200) {
      await response.drain<void>().timeout(timeout);
      throw WorkspaceError(switch (response.statusCode) {
        401 => '등록 코드 또는 기기 인증을 확인하세요.',
        409 => '저장된 내용이 바뀌었습니다. 새로고침 후 다시 확인하세요.',
        413 || 422 => '입력 내용과 첨부 크기를 확인하세요.',
        _ => '서버 요청 실패 (${response.statusCode})',
      });
    }
    return response;
  }

  Future<dynamic> _get(
    String path, {
    Json? body,
    String? key,
    bool delete = false,
  }) async {
    final response = await _send(path, body: body, key: key, delete: delete);
    return jsonDecode(
      await response.transform(utf8.decoder).join().timeout(timeout),
    );
  }

  Future<void> pair(String code) async {
    _token = code.isEmpty
        ? await credentials?.call('read', origin.origin, null)
        : (await _get('devices/register', body: {'code': code}))['token']
              as String;
    if (_token == null) throw const WorkspaceError('처음 연결할 때 등록 코드를 입력하세요.');
    final caps = await _get('capabilities');
    if (caps['mock'] != true || caps['handoff'] != false) {
      throw const WorkspaceError('모의 검토 서버만 연결할 수 있습니다.');
    }
    if (code.isNotEmpty) await credentials?.call('save', origin.origin, _token);
  }

  Summary _summary(Json row) =>
      (id: row['id'] as String, title: row['title'] as String);
  Session _session(Json row) {
    final choices = <Decision>[
      for (final d in (row['decisions'] as List<dynamic>).cast<Json>())
        (
          question: d['question'] as String,
          choice: d['choice'] as String,
          version: d['version'] as int,
        ),
    ];
    final session = Session(_summary(row), [
      for (final r in (row['runs'] as List<dynamic>).cast<Json>())
        r['id'] as String,
    ], choices);
    if (session.version != row['version']) throw const FormatException();
    return session;
  }

  @override
  Future<List<Summary>> list() async => [
    for (final row in (await _get('sessions') as List<dynamic>).cast<Json>())
      _summary(row),
  ];
  @override
  Future<Session> create(String title) async =>
      _session(await _get('sessions', body: {'title': title}) as Json);
  @override
  Future<Session> open(String id) async =>
      _session(await _get('sessions/$id') as Json);
  @override
  Future<String> submit(String session, Input data, String key) async =>
      (await _get(
            'sessions/$session/messages',
            key: key,
            body: {
              'version': data.version,
              'draft': data.draft,
              'strategy': data.strategy,
              'attachment': data.attachment,
              'workbook': data.workbook,
            },
          ))['run_id']
          as String;
  @override
  Future<void> decide(
    String session,
    int version,
    String question,
    String choice,
  ) async {
    await _get(
      'sessions/$session/decisions',
      body: {'version': version, 'question': question, 'choice': choice},
    );
  }

  @override
  Future<Run> snapshot(String session, String id) async {
    final row = await _get('runs/$id');
    if (row['id'] != id || row['session'] != session) {
      throw const FormatException();
    }
    final data = row['input'];
    final complete = row['state'] == 'completed';
    final hashes = complete
        ? row['review']['hashes'] as List<dynamic>
        : <dynamic>[];
    return Run(
      id,
      (
        draft: data['draft'] as String,
        attachment: data['attachment'] as String,
        workbook: data['workbook'] as String? ?? '',
        strategy: data['strategy'] as String,
        version: data['version'] as int,
      ),
      cells: (row['review']?['cells'] as Json?)?.cast<String, String>() ?? {},
      row['last_seq'] as int,
      row['state'] as String,
      report: row['review']?['markdown'] as String? ?? '',
      result: complete
          ? mapResult(
              await _get('runs/$id/result') as Json,
              expectedRunId: id,
              expectedRevision: hashes.length,
              expectedRevisionDigest: hashes.last as String,
            )
          : null,
    );
  }

  @override
  Stream<ProgressEvent> events(String id, int after) async* {
    final response = await _send('runs/$id/events?since_seq=$after');
    await for (final line
        in response
            .timeout(timeout)
            .transform(utf8.decoder)
            .transform(const LineSplitter())) {
      if (!line.startsWith('data: ')) continue;
      final row = jsonDecode(line.substring(6));
      yield (
        run: row['run'] as String,
        seq: row['seq'] as int,
        state: row['state'] as String,
      );
    }
  }

  @override
  Future<void> cancel(String id) async {
    await _get('runs/$id/cancel', body: {});
  }

  @override
  Future<void> revoke() async {
    await _get('devices/current', delete: true);
    _token = null;
    await credentials?.call('clear', origin.origin, null);
  }

  @override
  void close() {
    _token = null;
    _client.close(force: true);
  }
}
