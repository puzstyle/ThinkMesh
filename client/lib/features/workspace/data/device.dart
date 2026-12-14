import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';

import '../domain/workspace.dart';
import 'api.dart';

const _device = MethodChannel('thinkmesh/device');
typedef AttachmentPickerPort =
    Future<({String text, String workbook})?> Function(String path);

Future<({String text, String workbook})?> pickAttachment(String path) async {
  final bytes = Platform.isAndroid
      ? await _device.invokeMethod<Uint8List>('pick')
      : await File(path)
            .openRead(0, 128001)
            .fold<List<int>>([], (a, b) => a..addAll(b));
  if (bytes == null) return null;
  if (bytes.length > 128000) throw const FormatException();
  if (bytes.length >= 4 &&
      bytes[0] == 80 &&
      bytes[1] == 75 &&
      bytes[2] == 3 &&
      bytes[3] == 4) {
    return (text: '', workbook: base64Encode(bytes));
  }
  final text = utf8.decode(bytes);
  if (text.trim().isEmpty || text.length > 32000 || text.contains('\x00')) {
    throw const FormatException();
  }
  return (text: text, workbook: '');
}

WorkspaceApi server(String address, String proxy) {
  const cert = String.fromEnvironment('THINKMESH_CA_BASE64');
  return WorkspaceApi(
    Uri.parse(address),
    certificate: cert.isEmpty ? null : base64Decode(cert),
    proxy: proxy.isEmpty ? null : int.tryParse(proxy) ?? 0,
    credentials: !Platform.isAndroid
        ? null
        : (action, origin, token) => _device.invokeMethod<String>(action, {
            'origin': origin,
            'value': token,
          }),
    checkRoute: () async {
      if (Platform.isAndroid &&
          proxy.isEmpty &&
          await _device.invokeMethod<bool>('vpn') != true) {
        throw const WorkspaceError('기기 VPN을 켜거나 로컬 프록시 포트를 입력하세요.');
      }
    },
  );
}
