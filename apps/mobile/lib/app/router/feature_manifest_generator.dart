import 'dart:io';

/// Composes the feature route contributions into a committed manifest.
///
/// Run from `apps/mobile` after adding or removing a feature module:
///
/// ```sh
/// dart run lib/app/router/feature_manifest_generator.dart
/// ```
///
/// Each `lib/features/<name>/feature.dart` must export a top-level
/// `featureModule`. The generated file is the only place the core router
/// learns about feature routes, so feature tasks register in their own folder
/// and never edit `app_router.dart`. The list is `final` rather than `const`
/// because a `GoRoute` carries a builder closure.
void main() {
  final featuresDirectory = Directory('lib/features');
  if (!featuresDirectory.existsSync()) {
    _write(const []);
    return;
  }

  final folders = featuresDirectory.listSync().whereType<Directory>().where((
    directory,
  ) {
    return File('${directory.path}/feature.dart').existsSync();
  }).toList()..sort((first, second) => first.path.compareTo(second.path));

  final entries = <_ManifestEntry>[];
  for (final folder in folders) {
    final name = folder.uri.pathSegments
        .where((segment) => segment.isNotEmpty)
        .last;
    final source = File('${folder.path}/feature.dart').readAsStringSync();
    if (!RegExp(r'\bfeatureModule\b').hasMatch(source)) {
      stderr.writeln(
        'feature_manifest: ${folder.path}/feature.dart has no top-level '
        '`featureModule`; skipped.',
      );
      continue;
    }
    entries.add(
      _ManifestEntry(
        alias: name,
        importPath: '../../features/$name/feature.dart',
      ),
    );
  }

  _write(entries);
}

void _write(List<_ManifestEntry> entries) {
  final buffer = StringBuffer()
    ..writeln('// GENERATED FILE - DO NOT EDIT.')
    ..writeln(
      '// Source: lib/features/*/feature.dart through feature_manifest_generator.dart.',
    )
    ..writeln('// ignore_for_file: prefer_const_constructors')
    ..writeln()
    ..writeln("import 'feature_module.dart';");
  for (final entry in entries) {
    buffer.writeln("import '${entry.importPath}' as ${entry.alias};");
  }
  buffer
    ..writeln()
    ..writeln(
      '/// Every feature module the core router composes, in folder order.',
    )
    ..writeln('final appFeatureModules = <FeatureModule>[');
  for (final entry in entries) {
    buffer.writeln('  ${entry.alias}.featureModule,');
  }
  buffer.writeln('];');

  File('lib/app/router/feature_manifest.g.dart')
      .writeAsStringSync(buffer.toString());
  stdout.writeln('feature_manifest: wrote ${entries.length} module(s).');
}

class _ManifestEntry {
  const _ManifestEntry({required this.alias, required this.importPath});

  final String alias;
  final String importPath;
}
