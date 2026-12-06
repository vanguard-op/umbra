// Receives every screenshot the iOS sweep takes in
// integration_test/ios_sweep_test.dart and writes it to disk for the workflow
// to upload (issue #325, NFR-030).
import 'dart:io';

import 'package:integration_test/integration_test_driver_extended.dart';

Future<void> main() async {
  final configured = Platform.environment['UMBRA_SWEEP_OUTPUT'];
  final output = Directory(
    configured == null || configured.isEmpty ? 'build/ios-sweep' : configured,
  )..createSync(recursive: true);

  await integrationDriver(
    onScreenshot:
        (String name, List<int> bytes, [Map<String, Object?>? args]) async {
          final file = File('${output.path}/$name.png');
          await file.parent.create(recursive: true);
          await file.writeAsBytes(bytes);
          // ignore: avoid_print
          print('Captured ${file.path} (${bytes.length} bytes)');
          return true;
        },
  );
}