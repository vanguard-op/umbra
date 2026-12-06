// GENERATED FILE - DO NOT EDIT.
// Source: docs/Umbra/branding.md through packages/design.
// ignore_for_file: prefer_const_constructors

import 'dart:ui' show lerpDouble;

import 'package:flutter/material.dart';

@immutable
class UmbraColorTokens extends ThemeExtension<UmbraColorTokens> {
  const UmbraColorTokens({
    required this.ink100,
    required this.ink200,
    required this.ink300,
    required this.ink700,
    required this.ink900,
    required this.dusk100,
    required this.dusk300,
    required this.dusk500,
    required this.dusk700,
    required this.dusk900,
    required this.sage100,
    required this.sage300,
    required this.sage500,
    required this.sage700,
    required this.sage900,
    required this.clay100,
    required this.clay300,
    required this.clay500,
    required this.clay700,
    required this.clay900,
    required this.crimson100,
    required this.crimson300,
    required this.crimson500,
    required this.crimson700,
    required this.crimson900,
    required this.surface,
    required this.surfaceSecondary,
    required this.textPrimary,
    required this.textSecondary,
    required this.border,
    required this.statusBar,
    required this.systemNavBar,
    required this.themeColor,
  });

  static const UmbraColorTokens light = UmbraColorTokens(
    ink100: Color(0xFFF5F3F1),
    ink200: Color(0xFFEBE7E3),
    ink300: Color(0xFFD9D4CF),
    ink700: Color(0xFF4C4844),
    ink900: Color(0xFF211F1D),
    dusk100: Color(0xFFE8F3FB),
    dusk300: Color(0xFF8CC8EE),
    dusk500: Color(0xFF1F6FAE),
    dusk700: Color(0xFF0B3A6E),
    dusk900: Color(0xFF06213F),
    sage100: Color(0xFFE6F2EA),
    sage300: Color(0xFFB7DCC4),
    sage500: Color(0xFF4E9E68),
    sage700: Color(0xFF2F6E45),
    sage900: Color(0xFF163A24),
    clay100: Color(0xFFFBEAE3),
    clay300: Color(0xFFF0C4B2),
    clay500: Color(0xFFC96A45),
    clay700: Color(0xFF96482B),
    clay900: Color(0xFF4F2616),
    crimson100: Color(0xFFFBE7E9),
    crimson300: Color(0xFFF2B8BF),
    crimson500: Color(0xFFC43D4E),
    crimson700: Color(0xFF8E2432),
    crimson900: Color(0xFF4A1019),
    surface: Color(0xFFF5F3F1),
    surfaceSecondary: Color(0xFFEBE7E3),
    textPrimary: Color(0xFF211F1D),
    textSecondary: Color(0xFF4C4844),
    border: Color(0xFFD9D4CF),
    statusBar: Color(0xFFF5F3F1),
    systemNavBar: Color(0xFFF5F3F1),
    themeColor: Color(0xFF0B3A6E),
  );

  static const UmbraColorTokens dark = UmbraColorTokens(
    ink100: Color(0xFF1C1B1F),
    ink200: Color(0xFF242228),
    ink300: Color(0xFF343139),
    ink700: Color(0xFFA9A4AC),
    ink900: Color(0xFFEDEAE8),
    dusk100: Color(0xFF0E2233),
    dusk300: Color(0xFF2E6A9E),
    dusk500: Color(0xFF6FB8E8),
    dusk700: Color(0xFF8CC8EE),
    dusk900: Color(0xFFC9E6F7),
    sage100: Color(0xFF13291C),
    sage300: Color(0xFF2E5439),
    sage500: Color(0xFF5FB97C),
    sage700: Color(0xFF4E9E68),
    sage900: Color(0xFFB7DCC4),
    clay100: Color(0xFF331A12),
    clay300: Color(0xFF6B3524),
    clay500: Color(0xFFDE7E58),
    clay700: Color(0xFFC96A45),
    clay900: Color(0xFFF0C4B2),
    crimson100: Color(0xFF341318),
    crimson300: Color(0xFF6E2630),
    crimson500: Color(0xFFDE5A6B),
    crimson700: Color(0xFFDE5A6B),
    crimson900: Color(0xFFF2B8BF),
    surface: Color(0xFF1C1B1F),
    surfaceSecondary: Color(0xFF242228),
    textPrimary: Color(0xFFEDEAE8),
    textSecondary: Color(0xFFA9A4AC),
    border: Color(0xFF343139),
    statusBar: Color(0xFF1C1B1F),
    systemNavBar: Color(0xFF1C1B1F),
    themeColor: Color(0xFF8CC8EE),
  );

  final Color ink100;
  final Color ink200;
  final Color ink300;
  final Color ink700;
  final Color ink900;
  final Color dusk100;
  final Color dusk300;
  final Color dusk500;
  final Color dusk700;
  final Color dusk900;
  final Color sage100;
  final Color sage300;
  final Color sage500;
  final Color sage700;
  final Color sage900;
  final Color clay100;
  final Color clay300;
  final Color clay500;
  final Color clay700;
  final Color clay900;
  final Color crimson100;
  final Color crimson300;
  final Color crimson500;
  final Color crimson700;
  final Color crimson900;
  final Color surface;
  final Color surfaceSecondary;
  final Color textPrimary;
  final Color textSecondary;
  final Color border;
  final Color statusBar;
  final Color systemNavBar;
  final Color themeColor;

  @override
  UmbraColorTokens copyWith({
    Color? ink100,
    Color? ink200,
    Color? ink300,
    Color? ink700,
    Color? ink900,
    Color? dusk100,
    Color? dusk300,
    Color? dusk500,
    Color? dusk700,
    Color? dusk900,
    Color? sage100,
    Color? sage300,
    Color? sage500,
    Color? sage700,
    Color? sage900,
    Color? clay100,
    Color? clay300,
    Color? clay500,
    Color? clay700,
    Color? clay900,
    Color? crimson100,
    Color? crimson300,
    Color? crimson500,
    Color? crimson700,
    Color? crimson900,
    Color? surface,
    Color? surfaceSecondary,
    Color? textPrimary,
    Color? textSecondary,
    Color? border,
    Color? statusBar,
    Color? systemNavBar,
    Color? themeColor,
  }) {
    return UmbraColorTokens(
      ink100: ink100 ?? this.ink100,
      ink200: ink200 ?? this.ink200,
      ink300: ink300 ?? this.ink300,
      ink700: ink700 ?? this.ink700,
      ink900: ink900 ?? this.ink900,
      dusk100: dusk100 ?? this.dusk100,
      dusk300: dusk300 ?? this.dusk300,
      dusk500: dusk500 ?? this.dusk500,
      dusk700: dusk700 ?? this.dusk700,
      dusk900: dusk900 ?? this.dusk900,
      sage100: sage100 ?? this.sage100,
      sage300: sage300 ?? this.sage300,
      sage500: sage500 ?? this.sage500,
      sage700: sage700 ?? this.sage700,
      sage900: sage900 ?? this.sage900,
      clay100: clay100 ?? this.clay100,
      clay300: clay300 ?? this.clay300,
      clay500: clay500 ?? this.clay500,
      clay700: clay700 ?? this.clay700,
      clay900: clay900 ?? this.clay900,
      crimson100: crimson100 ?? this.crimson100,
      crimson300: crimson300 ?? this.crimson300,
      crimson500: crimson500 ?? this.crimson500,
      crimson700: crimson700 ?? this.crimson700,
      crimson900: crimson900 ?? this.crimson900,
      surface: surface ?? this.surface,
      surfaceSecondary: surfaceSecondary ?? this.surfaceSecondary,
      textPrimary: textPrimary ?? this.textPrimary,
      textSecondary: textSecondary ?? this.textSecondary,
      border: border ?? this.border,
      statusBar: statusBar ?? this.statusBar,
      systemNavBar: systemNavBar ?? this.systemNavBar,
      themeColor: themeColor ?? this.themeColor,
    );
  }

  @override
  UmbraColorTokens lerp(ThemeExtension<UmbraColorTokens>? other, double t) {
    if (other is! UmbraColorTokens) {
      return this;
    }
    return UmbraColorTokens(
      ink100: Color.lerp(ink100, other.ink100, t)!,
      ink200: Color.lerp(ink200, other.ink200, t)!,
      ink300: Color.lerp(ink300, other.ink300, t)!,
      ink700: Color.lerp(ink700, other.ink700, t)!,
      ink900: Color.lerp(ink900, other.ink900, t)!,
      dusk100: Color.lerp(dusk100, other.dusk100, t)!,
      dusk300: Color.lerp(dusk300, other.dusk300, t)!,
      dusk500: Color.lerp(dusk500, other.dusk500, t)!,
      dusk700: Color.lerp(dusk700, other.dusk700, t)!,
      dusk900: Color.lerp(dusk900, other.dusk900, t)!,
      sage100: Color.lerp(sage100, other.sage100, t)!,
      sage300: Color.lerp(sage300, other.sage300, t)!,
      sage500: Color.lerp(sage500, other.sage500, t)!,
      sage700: Color.lerp(sage700, other.sage700, t)!,
      sage900: Color.lerp(sage900, other.sage900, t)!,
      clay100: Color.lerp(clay100, other.clay100, t)!,
      clay300: Color.lerp(clay300, other.clay300, t)!,
      clay500: Color.lerp(clay500, other.clay500, t)!,
      clay700: Color.lerp(clay700, other.clay700, t)!,
      clay900: Color.lerp(clay900, other.clay900, t)!,
      crimson100: Color.lerp(crimson100, other.crimson100, t)!,
      crimson300: Color.lerp(crimson300, other.crimson300, t)!,
      crimson500: Color.lerp(crimson500, other.crimson500, t)!,
      crimson700: Color.lerp(crimson700, other.crimson700, t)!,
      crimson900: Color.lerp(crimson900, other.crimson900, t)!,
      surface: Color.lerp(surface, other.surface, t)!,
      surfaceSecondary: Color.lerp(surfaceSecondary, other.surfaceSecondary, t)!,
      textPrimary: Color.lerp(textPrimary, other.textPrimary, t)!,
      textSecondary: Color.lerp(textSecondary, other.textSecondary, t)!,
      border: Color.lerp(border, other.border, t)!,
      statusBar: Color.lerp(statusBar, other.statusBar, t)!,
      systemNavBar: Color.lerp(systemNavBar, other.systemNavBar, t)!,
      themeColor: Color.lerp(themeColor, other.themeColor, t)!,
    );
  }
}

enum UmbraDeviceClass { mobile, phablet, tablet, desktop }

@immutable
class UmbraTypography {
  const UmbraTypography({
    required this.display1,
    required this.display2,
    required this.heading1,
    required this.heading2,
    required this.bodyLg,
    required this.body,
    required this.label,
    required this.caption,
  });

  final TextStyle display1;
  final TextStyle display2;
  final TextStyle heading1;
  final TextStyle heading2;
  final TextStyle bodyLg;
  final TextStyle body;
  final TextStyle label;
  final TextStyle caption;

  static const UmbraTypography mobile = UmbraTypography(
    display1: TextStyle(fontSize: 36, fontWeight: FontWeight.w500, height: 1.1, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    display2: TextStyle(fontSize: 28, fontWeight: FontWeight.w500, height: 1.15, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading1: TextStyle(fontSize: 24, fontWeight: FontWeight.w600, height: 1.2, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading2: TextStyle(fontSize: 20, fontWeight: FontWeight.w600, height: 1.3, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    bodyLg: TextStyle(fontSize: 17, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    body: TextStyle(fontSize: 15, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    label: TextStyle(fontSize: 13, fontWeight: FontWeight.w500, height: 1.3, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    caption: TextStyle(fontSize: 12, fontWeight: FontWeight.w400, height: 1.4, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
  );

  static const UmbraTypography phablet = UmbraTypography(
    display1: TextStyle(fontSize: 36, fontWeight: FontWeight.w500, height: 1.1, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    display2: TextStyle(fontSize: 28, fontWeight: FontWeight.w500, height: 1.15, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading1: TextStyle(fontSize: 24, fontWeight: FontWeight.w600, height: 1.2, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading2: TextStyle(fontSize: 20, fontWeight: FontWeight.w600, height: 1.3, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    bodyLg: TextStyle(fontSize: 17, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    body: TextStyle(fontSize: 15, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    label: TextStyle(fontSize: 13, fontWeight: FontWeight.w500, height: 1.3, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    caption: TextStyle(fontSize: 12, fontWeight: FontWeight.w400, height: 1.4, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
  );

  static const UmbraTypography tablet = UmbraTypography(
    display1: TextStyle(fontSize: 48, fontWeight: FontWeight.w500, height: 1.1, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    display2: TextStyle(fontSize: 36, fontWeight: FontWeight.w500, height: 1.15, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading1: TextStyle(fontSize: 28, fontWeight: FontWeight.w600, height: 1.2, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading2: TextStyle(fontSize: 22, fontWeight: FontWeight.w600, height: 1.3, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    bodyLg: TextStyle(fontSize: 17, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    body: TextStyle(fontSize: 15, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    label: TextStyle(fontSize: 13, fontWeight: FontWeight.w500, height: 1.3, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    caption: TextStyle(fontSize: 12, fontWeight: FontWeight.w400, height: 1.4, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
  );

  static const UmbraTypography desktop = UmbraTypography(
    display1: TextStyle(fontSize: 64, fontWeight: FontWeight.w500, height: 1.1, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    display2: TextStyle(fontSize: 44, fontWeight: FontWeight.w500, height: 1.15, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading1: TextStyle(fontSize: 32, fontWeight: FontWeight.w600, height: 1.2, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    heading2: TextStyle(fontSize: 24, fontWeight: FontWeight.w600, height: 1.3, fontFamily: 'Newsreader', fontFamilyFallback: <String>['Georgia', 'serif']),
    bodyLg: TextStyle(fontSize: 18, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    body: TextStyle(fontSize: 16, fontWeight: FontWeight.w400, height: 1.5, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    label: TextStyle(fontSize: 14, fontWeight: FontWeight.w500, height: 1.3, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
    caption: TextStyle(fontSize: 12, fontWeight: FontWeight.w400, height: 1.4, fontFamily: 'Inter', fontFamilyFallback: <String>['system-ui', 'sans-serif']),
  );

  static UmbraTypography forDevice(UmbraDeviceClass device) {
    switch (device) {
      case UmbraDeviceClass.mobile:
        return mobile;
      case UmbraDeviceClass.phablet:
        return phablet;
      case UmbraDeviceClass.tablet:
        return tablet;
      case UmbraDeviceClass.desktop:
        return desktop;
    }
  }
}

@immutable
class UmbraSpacing {
  const UmbraSpacing({
    required this.space1,
    required this.space2,
    required this.space3,
    required this.space4,
    required this.space5,
    required this.space6,
    required this.space7,
    required this.space8,
  });

  final double space1;
  final double space2;
  final double space3;
  final double space4;
  final double space5;
  final double space6;
  final double space7;
  final double space8;

  static const UmbraSpacing mobile = UmbraSpacing(
    space1: 4,
    space2: 8,
    space3: 12,
    space4: 16,
    space5: 24,
    space6: 32,
    space7: 48,
    space8: 64,
  );

  static const UmbraSpacing phablet = UmbraSpacing(
    space1: 4,
    space2: 8,
    space3: 12,
    space4: 16,
    space5: 24,
    space6: 32,
    space7: 48,
    space8: 64,
  );

  static const UmbraSpacing tablet = UmbraSpacing(
    space1: 4,
    space2: 8,
    space3: 12,
    space4: 16,
    space5: 24,
    space6: 32,
    space7: 48,
    space8: 64,
  );

  static const UmbraSpacing desktop = UmbraSpacing(
    space1: 4,
    space2: 8,
    space3: 12,
    space4: 16,
    space5: 24,
    space6: 32,
    space7: 48,
    space8: 64,
  );

  static UmbraSpacing forDevice(UmbraDeviceClass device) {
    switch (device) {
      case UmbraDeviceClass.mobile:
        return mobile;
      case UmbraDeviceClass.phablet:
        return phablet;
      case UmbraDeviceClass.tablet:
        return tablet;
      case UmbraDeviceClass.desktop:
        return desktop;
    }
  }
}

@immutable
class UmbraSizing {
  const UmbraSizing({
    required this.buttonHeight,
    required this.inputHeight,
    required this.iconSm,
    required this.iconMd,
    required this.iconLg,
  });

  final double buttonHeight;
  final double inputHeight;
  final double iconSm;
  final double iconMd;
  final double iconLg;

  static const UmbraSizing mobile = UmbraSizing(
    buttonHeight: 48,
    inputHeight: 52,
    iconSm: 16,
    iconMd: 20,
    iconLg: 24,
  );

  static const UmbraSizing phablet = UmbraSizing(
    buttonHeight: 48,
    inputHeight: 52,
    iconSm: 16,
    iconMd: 20,
    iconLg: 24,
  );

  static const UmbraSizing tablet = UmbraSizing(
    buttonHeight: 48,
    inputHeight: 52,
    iconSm: 16,
    iconMd: 20,
    iconLg: 24,
  );

  static const UmbraSizing desktop = UmbraSizing(
    buttonHeight: 44,
    inputHeight: 48,
    iconSm: 16,
    iconMd: 20,
    iconLg: 24,
  );

  static UmbraSizing forDevice(UmbraDeviceClass device) {
    switch (device) {
      case UmbraDeviceClass.mobile:
        return mobile;
      case UmbraDeviceClass.phablet:
        return phablet;
      case UmbraDeviceClass.tablet:
        return tablet;
      case UmbraDeviceClass.desktop:
        return desktop;
    }
  }
}

abstract final class UmbraRadii {
  static const double sm = 6;
  static const double md = 12;
  static const double lg = 20;
  static const double full = 999;
}

@immutable
class UmbraShadows {
  const UmbraShadows({
    required this.shadow1,
    required this.shadow2,
    required this.shadow3,
    required this.shadow4,
  });

  final List<BoxShadow> shadow1;
  final List<BoxShadow> shadow2;
  final List<BoxShadow> shadow3;
  final List<BoxShadow> shadow4;

  static const UmbraShadows light = UmbraShadows(
    shadow1: <BoxShadow>[BoxShadow(color: Color(0x14211F1D), offset: Offset(0, 1), blurRadius: 2)],
    shadow2: <BoxShadow>[BoxShadow(color: Color(0x1A211F1D), offset: Offset(0, 4), blurRadius: 12)],
    shadow3: <BoxShadow>[BoxShadow(color: Color(0x24211F1D), offset: Offset(0, 12), blurRadius: 32)],
    shadow4: <BoxShadow>[BoxShadow(color: Color(0x2E211F1D), offset: Offset(0, 24), blurRadius: 64)],
  );

  static const UmbraShadows dark = UmbraShadows(
    shadow1: <BoxShadow>[BoxShadow(color: Color(0x66000000), offset: Offset(0, 1), blurRadius: 2), BoxShadow(color: Color(0xFF343139), offset: Offset(0, 0), blurRadius: 0, spreadRadius: 1)],
    shadow2: <BoxShadow>[BoxShadow(color: Color(0x80000000), offset: Offset(0, 4), blurRadius: 12), BoxShadow(color: Color(0xFF343139), offset: Offset(0, 0), blurRadius: 0, spreadRadius: 1)],
    shadow3: <BoxShadow>[BoxShadow(color: Color(0x99000000), offset: Offset(0, 12), blurRadius: 32), BoxShadow(color: Color(0xFF343139), offset: Offset(0, 0), blurRadius: 0, spreadRadius: 1)],
    shadow4: <BoxShadow>[BoxShadow(color: Color(0xB3000000), offset: Offset(0, 24), blurRadius: 64), BoxShadow(color: Color(0xFF343139), offset: Offset(0, 0), blurRadius: 0, spreadRadius: 1)],
  );

}

abstract final class UmbraBreakpoints {
  static const double mobileMin = 0;
  static const double phabletMin = 440;
  static const double tabletMin = 768;
  static const double desktopMin = 1024;
  static const double mobileMax = 439;
  static const double phabletMax = 767;
  static const double tabletMax = 1023;
}

UmbraDeviceClass umbraDeviceClassForWidth(double width) {
  if (width >= UmbraBreakpoints.desktopMin) {
    return UmbraDeviceClass.desktop;
  }
  if (width >= UmbraBreakpoints.tabletMin) {
    return UmbraDeviceClass.tablet;
  }
  if (width >= UmbraBreakpoints.phabletMin) {
    return UmbraDeviceClass.phablet;
  }
  return UmbraDeviceClass.mobile;
}

@immutable
class UmbraFocusTokens extends ThemeExtension<UmbraFocusTokens> {
  const UmbraFocusTokens({
    required this.width,
    required this.offset,
    required this.color,
  });

  static const UmbraFocusTokens light = UmbraFocusTokens(width: 2, offset: 2, color: Color(0xFF1F6FAE));

  static const UmbraFocusTokens dark = UmbraFocusTokens(width: 2, offset: 2, color: Color(0xFF6FB8E8));

  final double width;
  final double offset;
  final Color color;

  @override
  UmbraFocusTokens copyWith({double? width, double? offset, Color? color}) {
    return UmbraFocusTokens(
      width: width ?? this.width,
      offset: offset ?? this.offset,
      color: color ?? this.color,
    );
  }

  @override
  UmbraFocusTokens lerp(ThemeExtension<UmbraFocusTokens>? other, double t) {
    if (other is! UmbraFocusTokens) {
      return this;
    }
    return UmbraFocusTokens(
      width: lerpDouble(width, other.width, t)!,
      offset: lerpDouble(offset, other.offset, t)!,
      color: Color.lerp(color, other.color, t)!,
    );
  }
}

@immutable
class UmbraButtonVariantTokens {
  const UmbraButtonVariantTokens({
    required this.background,
    required this.foreground,
    required this.borderColor,
    required this.borderWidth,
    required this.borderRadius,
    required this.height,
    required this.paddingBlock,
    required this.paddingInline,
    required this.hoverBackground,
    required this.hoverForeground,
    required this.hoverBorderColor,
    required this.pressedBackground,
    required this.pressedForeground,
    required this.pressedBorderColor,
    required this.disabledOpacity,
  });

  final Color background;
  final Color foreground;
  final Color borderColor;
  final double borderWidth;
  final double borderRadius;
  final double height;
  final double paddingBlock;
  final double paddingInline;
  final Color hoverBackground;
  final Color hoverForeground;
  final Color hoverBorderColor;
  final Color pressedBackground;
  final Color pressedForeground;
  final Color pressedBorderColor;
  final double disabledOpacity;

  UmbraButtonVariantTokens copyWith({
    Color? background,
    Color? foreground,
    Color? borderColor,
    double? borderWidth,
    double? borderRadius,
    double? height,
    double? paddingBlock,
    double? paddingInline,
    Color? hoverBackground,
    Color? hoverForeground,
    Color? hoverBorderColor,
    Color? pressedBackground,
    Color? pressedForeground,
    Color? pressedBorderColor,
    double? disabledOpacity,
  }) {
    return UmbraButtonVariantTokens(
      background: background ?? this.background,
      foreground: foreground ?? this.foreground,
      borderColor: borderColor ?? this.borderColor,
      borderWidth: borderWidth ?? this.borderWidth,
      borderRadius: borderRadius ?? this.borderRadius,
      height: height ?? this.height,
      paddingBlock: paddingBlock ?? this.paddingBlock,
      paddingInline: paddingInline ?? this.paddingInline,
      hoverBackground: hoverBackground ?? this.hoverBackground,
      hoverForeground: hoverForeground ?? this.hoverForeground,
      hoverBorderColor: hoverBorderColor ?? this.hoverBorderColor,
      pressedBackground: pressedBackground ?? this.pressedBackground,
      pressedForeground: pressedForeground ?? this.pressedForeground,
      pressedBorderColor: pressedBorderColor ?? this.pressedBorderColor,
      disabledOpacity: disabledOpacity ?? this.disabledOpacity,
    );
  }

  UmbraButtonVariantTokens lerp(UmbraButtonVariantTokens other, double t) {
    return UmbraButtonVariantTokens(
      background: Color.lerp(background, other.background, t)!,
      foreground: Color.lerp(foreground, other.foreground, t)!,
      borderColor: Color.lerp(borderColor, other.borderColor, t)!,
      borderWidth: lerpDouble(borderWidth, other.borderWidth, t)!,
      borderRadius: lerpDouble(borderRadius, other.borderRadius, t)!,
      height: lerpDouble(height, other.height, t)!,
      paddingBlock: lerpDouble(paddingBlock, other.paddingBlock, t)!,
      paddingInline: lerpDouble(paddingInline, other.paddingInline, t)!,
      hoverBackground: Color.lerp(hoverBackground, other.hoverBackground, t)!,
      hoverForeground: Color.lerp(hoverForeground, other.hoverForeground, t)!,
      hoverBorderColor: Color.lerp(hoverBorderColor, other.hoverBorderColor, t)!,
      pressedBackground: Color.lerp(pressedBackground, other.pressedBackground, t)!,
      pressedForeground: Color.lerp(pressedForeground, other.pressedForeground, t)!,
      pressedBorderColor: Color.lerp(pressedBorderColor, other.pressedBorderColor, t)!,
      disabledOpacity: lerpDouble(disabledOpacity, other.disabledOpacity, t)!,
    );
  }
}

/// Component tokens resolved for one colour mode and one device class.
@immutable
class UmbraButtonTokens extends ThemeExtension<UmbraButtonTokens> {
  const UmbraButtonTokens({
    required this.primary,
    required this.secondary,
    required this.outline,
    required this.ghost,
    required this.destructive,
  });

  final UmbraButtonVariantTokens primary;
  final UmbraButtonVariantTokens secondary;
  final UmbraButtonVariantTokens outline;
  final UmbraButtonVariantTokens ghost;
  final UmbraButtonVariantTokens destructive;

  /// Bind the declared button values to a colour mode and device class.
  static UmbraButtonTokens resolve({
    required UmbraColorTokens colors,
    required UmbraSizing sizing,
    required UmbraSpacing spacing,
  }) {
    return UmbraButtonTokens(
      primary: UmbraButtonVariantTokens(
      background: colors.dusk700,
      foreground: colors.dusk100,
      borderColor: const Color(0x00000000),
      borderWidth: 0,
      borderRadius: UmbraRadii.md,
      height: sizing.buttonHeight,
      paddingBlock: spacing.space3,
      paddingInline: spacing.space5,
      hoverBackground: Color.lerp(colors.dusk700, const Color(0xFF000000), 0.06)!,
      hoverForeground: colors.dusk100,
      hoverBorderColor: const Color(0x00000000),
      pressedBackground: Color.lerp(colors.dusk700, const Color(0xFF000000), 0.1)!,
      pressedForeground: colors.dusk100,
      pressedBorderColor: const Color(0x00000000),
      disabledOpacity: 0.6,
      ),
      secondary: UmbraButtonVariantTokens(
      background: colors.dusk100,
      foreground: colors.dusk700,
      borderColor: const Color(0x00000000),
      borderWidth: 0,
      borderRadius: UmbraRadii.md,
      height: sizing.buttonHeight,
      paddingBlock: spacing.space3,
      paddingInline: spacing.space5,
      hoverBackground: Color.lerp(colors.dusk100, const Color(0xFF000000), 0.06)!,
      hoverForeground: colors.dusk700,
      hoverBorderColor: const Color(0x00000000),
      pressedBackground: Color.lerp(colors.dusk100, const Color(0xFF000000), 0.1)!,
      pressedForeground: colors.dusk700,
      pressedBorderColor: const Color(0x00000000),
      disabledOpacity: 0.6,
      ),
      outline: UmbraButtonVariantTokens(
      background: const Color(0x00000000),
      foreground: colors.dusk700,
      borderColor: colors.dusk700,
      borderWidth: 1.5,
      borderRadius: UmbraRadii.md,
      height: sizing.buttonHeight,
      paddingBlock: spacing.space3,
      paddingInline: spacing.space5,
      hoverBackground: Color.lerp(colors.surface, const Color(0xFF000000), 0.04)!,
      hoverForeground: colors.dusk700,
      hoverBorderColor: Color.lerp(colors.dusk700, const Color(0xFF000000), 0.08)!,
      pressedBackground: Color.lerp(colors.surface, const Color(0xFF000000), 0.07)!,
      pressedForeground: colors.dusk700,
      pressedBorderColor: Color.lerp(colors.dusk700, const Color(0xFF000000), 0.12)!,
      disabledOpacity: 0.6,
      ),
      ghost: UmbraButtonVariantTokens(
      background: const Color(0x00000000),
      foreground: colors.textSecondary,
      borderColor: const Color(0x00000000),
      borderWidth: 0,
      borderRadius: UmbraRadii.md,
      height: sizing.buttonHeight,
      paddingBlock: spacing.space3,
      paddingInline: spacing.space5,
      hoverBackground: Color.lerp(colors.surface, const Color(0xFF000000), 0.04)!,
      hoverForeground: colors.textSecondary,
      hoverBorderColor: const Color(0x00000000),
      pressedBackground: Color.lerp(colors.surface, const Color(0xFF000000), 0.07)!,
      pressedForeground: colors.textSecondary,
      pressedBorderColor: const Color(0x00000000),
      disabledOpacity: 0.6,
      ),
      destructive: UmbraButtonVariantTokens(
      background: colors.crimson700,
      foreground: colors.crimson100,
      borderColor: const Color(0x00000000),
      borderWidth: 0,
      borderRadius: UmbraRadii.md,
      height: sizing.buttonHeight,
      paddingBlock: spacing.space3,
      paddingInline: spacing.space5,
      hoverBackground: Color.lerp(colors.crimson700, const Color(0xFFFFFFFF), 0.06)!,
      hoverForeground: colors.crimson100,
      hoverBorderColor: const Color(0x00000000),
      pressedBackground: Color.lerp(colors.crimson700, const Color(0xFFFFFFFF), 0.1)!,
      pressedForeground: colors.crimson100,
      pressedBorderColor: const Color(0x00000000),
      disabledOpacity: 0.6,
      ),
    );
  }

  @override
  UmbraButtonTokens copyWith({
    UmbraButtonVariantTokens? primary,
    UmbraButtonVariantTokens? secondary,
    UmbraButtonVariantTokens? outline,
    UmbraButtonVariantTokens? ghost,
    UmbraButtonVariantTokens? destructive,
  }) {
    return UmbraButtonTokens(
      primary: primary ?? this.primary,
      secondary: secondary ?? this.secondary,
      outline: outline ?? this.outline,
      ghost: ghost ?? this.ghost,
      destructive: destructive ?? this.destructive,
    );
  }

  @override
  UmbraButtonTokens lerp(ThemeExtension<UmbraButtonTokens>? other, double t) {
    if (other is! UmbraButtonTokens) {
      return this;
    }
    return UmbraButtonTokens(
      primary: primary.lerp(other.primary, t),
      secondary: secondary.lerp(other.secondary, t),
      outline: outline.lerp(other.outline, t),
      ghost: ghost.lerp(other.ghost, t),
      destructive: destructive.lerp(other.destructive, t),
    );
  }
}

@immutable
class UmbraInputStateTokens {
  const UmbraInputStateTokens({
    required this.borderColor,
    required this.backgroundColor,
    required this.textColor,
  });

  final Color borderColor;
  final Color backgroundColor;
  final Color textColor;

  UmbraInputStateTokens copyWith({
    Color? borderColor,
    Color? backgroundColor,
    Color? textColor,
  }) {
    return UmbraInputStateTokens(
      borderColor: borderColor ?? this.borderColor,
      backgroundColor: backgroundColor ?? this.backgroundColor,
      textColor: textColor ?? this.textColor,
    );
  }

  UmbraInputStateTokens lerp(UmbraInputStateTokens other, double t) {
    return UmbraInputStateTokens(
      borderColor: Color.lerp(borderColor, other.borderColor, t)!,
      backgroundColor: Color.lerp(backgroundColor, other.backgroundColor, t)!,
      textColor: Color.lerp(textColor, other.textColor, t)!,
    );
  }
}

/// Component tokens resolved for one colour mode and one device class.
@immutable
class UmbraInputTokens extends ThemeExtension<UmbraInputTokens> {
  const UmbraInputTokens({
    required this.defaultState,
    required this.focus,
    required this.error,
    required this.disabled,
    required this.height,
    required this.borderRadius,
  });

  final UmbraInputStateTokens defaultState;
  final UmbraInputStateTokens focus;
  final UmbraInputStateTokens error;
  final UmbraInputStateTokens disabled;
  final double height;
  final double borderRadius;

  static UmbraInputTokens resolve({
    required UmbraColorTokens colors,
    required UmbraSizing sizing,
  }) {
    return UmbraInputTokens(
      defaultState: UmbraInputStateTokens(
      borderColor: colors.border,
      backgroundColor: colors.surface,
      textColor: colors.textPrimary,
      ),
      focus: UmbraInputStateTokens(
      borderColor: colors.dusk500,
      backgroundColor: colors.surface,
      textColor: colors.textPrimary,
      ),
      error: UmbraInputStateTokens(
      borderColor: colors.crimson500,
      backgroundColor: colors.crimson100,
      textColor: colors.textPrimary,
      ),
      disabled: UmbraInputStateTokens(
      borderColor: colors.ink300,
      backgroundColor: colors.surfaceSecondary,
      textColor: colors.ink300,
      ),
      height: sizing.inputHeight,
      borderRadius: UmbraRadii.md,
    );
  }

  @override
  UmbraInputTokens copyWith({
    UmbraInputStateTokens? defaultState,
    UmbraInputStateTokens? focus,
    UmbraInputStateTokens? error,
    UmbraInputStateTokens? disabled,
    double? height,
    double? borderRadius,
  }) {
    return UmbraInputTokens(
      defaultState: defaultState ?? this.defaultState,
      focus: focus ?? this.focus,
      error: error ?? this.error,
      disabled: disabled ?? this.disabled,
      height: height ?? this.height,
      borderRadius: borderRadius ?? this.borderRadius,
    );
  }

  @override
  UmbraInputTokens lerp(ThemeExtension<UmbraInputTokens>? other, double t) {
    if (other is! UmbraInputTokens) {
      return this;
    }
    return UmbraInputTokens(
      defaultState: defaultState.lerp(other.defaultState, t),
      focus: focus.lerp(other.focus, t),
      error: error.lerp(other.error, t),
      disabled: disabled.lerp(other.disabled, t),
      height: lerpDouble(height, other.height, t)!,
      borderRadius: lerpDouble(borderRadius, other.borderRadius, t)!,
    );
  }
}

abstract final class UmbraComponentTokens {
  static const double disabledOpacity = 0.6;
}
