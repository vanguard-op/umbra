import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Loads the bundled brand fonts into the test binding.
///
/// The layout tests assert what a person sees on a device, so they measure the
/// real Inter and Newsreader metrics instead of the square test glyphs the font
/// fallback would use.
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

/// Height of a 393x852 first view, the mobile reference the focus criterion
/// names (Screen 5, Screen 18, apps/mobile AGENTS.md device classes).
const mobileFocusViewport = Size(393, 852);

/// The reference handset's safe insets (iPhone 15 Pro), so a first-view check
/// measures the area a thumb can actually reach.
const mobileFocusSafeArea = EdgeInsets.only(top: 59, bottom: 34);
