import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Loads the bundled brand fonts into the test binding.
///
/// The header copy test measures what a person sees on a device, so it reads
/// the real Inter metrics instead of the square test glyphs the font fallback
/// would use.
Future<void> loadUmbraFonts() async {
  final inter = FontLoader('Inter')
    ..addFont(rootBundle.load('assets/fonts/Inter-Regular.ttf'))
    ..addFont(rootBundle.load('assets/fonts/Inter-Medium.ttf'))
    ..addFont(rootBundle.load('assets/fonts/Inter-SemiBold.ttf'));
  final newsreader = FontLoader('Newsreader')
    ..addFont(rootBundle.load('assets/fonts/Newsreader-Medium.ttf'))
    ..addFont(rootBundle.load('assets/fonts/Newsreader-SemiBold.ttf'));
  final mono = FontLoader('JetBrains Mono')
    ..addFont(rootBundle.load('assets/fonts/JetBrainsMono-Regular.ttf'))
    ..addFont(rootBundle.load('assets/fonts/JetBrainsMono-Medium.ttf'));
  await Future.wait([inter.load(), newsreader.load(), mono.load()]);
}
