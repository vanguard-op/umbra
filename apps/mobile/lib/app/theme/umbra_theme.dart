import 'package:flutter/material.dart';

import '../../theme/generated/umbra_tokens.dart';

/// The resolved token set for one colour mode and device class.
///
/// Screens read colour, type, spacing, sizing, radii, shadow, and component
/// values from here; a call site never inlines a design value
/// (`apps/mobile/AGENTS.md` Discipline).
@immutable
class UmbraThemeTokens extends ThemeExtension<UmbraThemeTokens> {
  const UmbraThemeTokens({
    required this.colors,
    required this.typography,
    required this.spacing,
    required this.sizing,
    required this.shadows,
    required this.buttons,
    required this.inputs,
    required this.focus,
    required this.deviceClass,
    required this.mono,
  });

  final UmbraColorTokens colors;
  final UmbraTypography typography;
  final UmbraSpacing spacing;
  final UmbraSizing sizing;
  final UmbraShadows shadows;
  final UmbraButtonTokens buttons;
  final UmbraInputTokens inputs;
  final UmbraFocusTokens focus;
  final UmbraDeviceClass deviceClass;

  /// Metadata style for identifiers, timestamps, and machine values.
  ///
  /// The specification names JetBrains Mono but declares no mono type role;
  /// metadata uses the caption metrics with the declared mono family.
  final TextStyle mono;

  @override
  UmbraThemeTokens copyWith({
    UmbraColorTokens? colors,
    UmbraTypography? typography,
    UmbraSpacing? spacing,
    UmbraSizing? sizing,
    UmbraShadows? shadows,
    UmbraButtonTokens? buttons,
    UmbraInputTokens? inputs,
    UmbraFocusTokens? focus,
    UmbraDeviceClass? deviceClass,
    TextStyle? mono,
  }) {
    return UmbraThemeTokens(
      colors: colors ?? this.colors,
      typography: typography ?? this.typography,
      spacing: spacing ?? this.spacing,
      sizing: sizing ?? this.sizing,
      shadows: shadows ?? this.shadows,
      buttons: buttons ?? this.buttons,
      inputs: inputs ?? this.inputs,
      focus: focus ?? this.focus,
      deviceClass: deviceClass ?? this.deviceClass,
      mono: mono ?? this.mono,
    );
  }

  @override
  UmbraThemeTokens lerp(ThemeExtension<UmbraThemeTokens>? other, double t) {
    if (other is! UmbraThemeTokens) {
      return this;
    }
    return t < 0.5 ? this : other;
  }
}

/// Reads the token extension from the current theme.
extension UmbraThemeContext on BuildContext {
  UmbraThemeTokens get umbra => Theme.of(this).extension<UmbraThemeTokens>()!;

  UmbraColorTokens get umbraColors => umbra.colors;

  UmbraTypography get umbraType => umbra.typography;

  UmbraSpacing get umbraSpace => umbra.spacing;

  UmbraSizing get umbraSize => umbra.sizing;

  UmbraButtonTokens get umbraButtons => umbra.buttons;

  TextStyle get umbraMono => umbra.mono;
}

/// Assembles both app themes from the generated token layer.
abstract final class UmbraTheme {
  static ThemeData light(UmbraDeviceClass deviceClass) => _build(
    colors: UmbraColorTokens.light,
    shadows: UmbraShadows.light,
    buttons: UmbraButtonTokens.resolve(
      colors: UmbraColorTokens.light,
      sizing: UmbraSizing.forDevice(deviceClass),
      spacing: UmbraSpacing.forDevice(deviceClass),
    ),
    inputs: UmbraInputTokens.resolve(
      colors: UmbraColorTokens.light,
      sizing: UmbraSizing.forDevice(deviceClass),
    ),
    focus: UmbraFocusTokens.light,
    deviceClass: deviceClass,
    brightness: Brightness.light,
  );

  static ThemeData dark(UmbraDeviceClass deviceClass) => _build(
    colors: UmbraColorTokens.dark,
    shadows: UmbraShadows.dark,
    buttons: UmbraButtonTokens.resolve(
      colors: UmbraColorTokens.dark,
      sizing: UmbraSizing.forDevice(deviceClass),
      spacing: UmbraSpacing.forDevice(deviceClass),
    ),
    inputs: UmbraInputTokens.resolve(
      colors: UmbraColorTokens.dark,
      sizing: UmbraSizing.forDevice(deviceClass),
    ),
    focus: UmbraFocusTokens.dark,
    deviceClass: deviceClass,
    brightness: Brightness.dark,
  );

  static ThemeData _build({
    required UmbraColorTokens colors,
    required UmbraShadows shadows,
    required UmbraButtonTokens buttons,
    required UmbraInputTokens inputs,
    required UmbraFocusTokens focus,
    required UmbraDeviceClass deviceClass,
    required Brightness brightness,
  }) {
    final type = UmbraTypography.forDevice(deviceClass);
    final spacing = UmbraSpacing.forDevice(deviceClass);
    final sizing = UmbraSizing.forDevice(deviceClass);

    final textTheme = TextTheme(
      displayLarge: type.display1,
      displayMedium: type.display2,
      displaySmall: type.heading1,
      headlineLarge: type.heading1,
      headlineMedium: type.heading2,
      headlineSmall: type.heading2,
      titleLarge: type.heading2,
      titleMedium: type.bodyLg.copyWith(fontWeight: FontWeight.w600),
      titleSmall: type.label,
      bodyLarge: type.bodyLg,
      bodyMedium: type.body,
      bodySmall: type.caption,
      labelLarge: type.label,
      labelMedium: type.label,
      labelSmall: type.caption,
    ).apply(bodyColor: colors.textPrimary, displayColor: colors.textPrimary);

    final scheme = ColorScheme(
      brightness: brightness,
      primary: colors.dusk700,
      onPrimary: colors.ink100,
      primaryContainer: colors.dusk100,
      onPrimaryContainer: colors.dusk900,
      secondary: colors.ink700,
      onSecondary: colors.ink100,
      secondaryContainer: colors.ink200,
      onSecondaryContainer: colors.ink900,
      tertiary: colors.sage500,
      onTertiary: colors.ink900,
      tertiaryContainer: colors.sage100,
      onTertiaryContainer: colors.sage900,
      error: colors.crimson500,
      onError: colors.crimson100,
      errorContainer: colors.crimson100,
      onErrorContainer: colors.crimson900,
      surface: colors.surface,
      onSurface: colors.textPrimary,
      surfaceContainerHighest: colors.surfaceSecondary,
      onSurfaceVariant: colors.textSecondary,
      outline: colors.border,
      outlineVariant: colors.border,
      shadow: colors.ink900,
      scrim: colors.ink900,
      inverseSurface: colors.ink900,
      onInverseSurface: colors.ink100,
      inversePrimary: colors.dusk300,
    );

    final tokens = UmbraThemeTokens(
      colors: colors,
      typography: type,
      spacing: spacing,
      sizing: sizing,
      shadows: shadows,
      buttons: buttons,
      inputs: inputs,
      focus: focus,
      deviceClass: deviceClass,
      mono: type.caption.copyWith(
        fontFamily: 'JetBrains Mono',
        fontFamilyFallback: const ['ui-monospace', 'monospace'],
      ),
    );

    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: scheme,
      scaffoldBackgroundColor: colors.surface,
      canvasColor: colors.surface,
      textTheme: textTheme,
      splashFactory: InkSparkle.splashFactory,
      visualDensity: VisualDensity.standard,
      extensions: <ThemeExtension<dynamic>>[
        tokens,
        colors,
        buttons,
        inputs,
        focus,
      ],
      checkboxTheme: CheckboxThemeData(
        fillColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected) ? colors.dusk700 : null,
        ),
        checkColor: WidgetStatePropertyAll(colors.ink100),
        side: WidgetStateBorderSide.resolveWith(
          (states) => BorderSide(
            color: states.contains(WidgetState.disabled)
                ? colors.ink300
                : colors.textSecondary,
          ),
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.sm),
        ),
        materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
        visualDensity: VisualDensity.compact,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: colors.surface,
        foregroundColor: colors.textPrimary,
        surfaceTintColor: colors.surface,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: type.heading2.copyWith(color: colors.textPrimary),
        toolbarHeight: sizing.buttonHeight,
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: colors.surface,
        surfaceTintColor: colors.surface,
        indicatorColor: colors.dusk100,
        height: sizing.buttonHeight + spacing.space4,
        labelTextStyle: WidgetStatePropertyAll(
          type.caption.copyWith(color: colors.textSecondary),
        ),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(
            size: sizing.iconLg,
            color: selected ? colors.dusk700 : colors.textSecondary,
          );
        }),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: colors.surface,
        indicatorColor: colors.dusk100,
        selectedIconTheme: IconThemeData(
          color: colors.dusk700,
          size: sizing.iconLg,
        ),
        unselectedIconTheme: IconThemeData(
          color: colors.textSecondary,
          size: sizing.iconLg,
        ),
        selectedLabelTextStyle: type.label.copyWith(color: colors.dusk700),
        unselectedLabelTextStyle: type.label.copyWith(
          color: colors.textSecondary,
        ),
      ),
      cardTheme: CardThemeData(
        color: colors.surfaceSecondary,
        surfaceTintColor: colors.surfaceSecondary,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
        ),
      ),
      dividerTheme: DividerThemeData(
        color: colors.border,
        space: spacing.space4,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: _buttonStyle(buttons.primary, type.label),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: _buttonStyle(buttons.outline, type.label),
      ),
      textButtonTheme: TextButtonThemeData(
        style: _buttonStyle(buttons.ghost, type.label),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: _buttonStyle(buttons.secondary, type.label),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: inputs.defaultState.backgroundColor,
        constraints: BoxConstraints(minHeight: inputs.height),
        contentPadding: EdgeInsets.symmetric(
          horizontal: spacing.space4,
          vertical: spacing.space3,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          borderSide: BorderSide(color: inputs.defaultState.borderColor),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          borderSide: BorderSide(color: inputs.defaultState.borderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          borderSide: BorderSide(
            color: inputs.focus.borderColor,
            width: focus.width,
          ),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          borderSide: BorderSide(color: inputs.error.borderColor),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          borderSide: BorderSide(
            color: inputs.error.borderColor,
            width: focus.width,
          ),
        ),
        hintStyle: type.body.copyWith(color: colors.textSecondary),
        labelStyle: type.label.copyWith(color: colors.textSecondary),
        errorStyle: type.caption.copyWith(color: colors.crimson700),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(
        color: colors.dusk700,
        linearTrackColor: colors.ink300,
        circularTrackColor: colors.ink300,
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: colors.ink900,
        contentTextStyle: type.body.copyWith(color: colors.ink100),
        actionTextColor: colors.dusk300,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: colors.surface,
        surfaceTintColor: colors.surface,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(
            top: Radius.circular(UmbraRadii.lg),
          ),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: colors.surface,
        surfaceTintColor: colors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
        ),
        titleTextStyle: type.heading2.copyWith(color: colors.textPrimary),
        contentTextStyle: type.body.copyWith(color: colors.textSecondary),
      ),
      listTileTheme: ListTileThemeData(
        contentPadding: EdgeInsets.symmetric(
          horizontal: spacing.space4,
          vertical: spacing.space2,
        ),
        iconColor: colors.textSecondary,
        textColor: colors.textPrimary,
        titleTextStyle: type.bodyLg.copyWith(color: colors.textPrimary),
        subtitleTextStyle: type.caption.copyWith(color: colors.textSecondary),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
      ),
      tooltipTheme: TooltipThemeData(
        decoration: BoxDecoration(
          color: colors.ink900,
          borderRadius: BorderRadius.circular(UmbraRadii.sm),
        ),
        textStyle: type.caption.copyWith(color: colors.ink100),
      ),
      focusColor: focus.color,
    );
  }

  static ButtonStyle _buttonStyle(
    UmbraButtonVariantTokens variant,
    TextStyle label,
  ) {
    return ButtonStyle(
      backgroundColor: WidgetStateProperty.resolveWith((states) {
        if (states.contains(WidgetState.disabled)) {
          // Scale the existing alpha so a transparent ghost button stays
          // transparent instead of becoming a translucent black pill.
          return variant.background.withValues(
            alpha: variant.background.a * variant.disabledOpacity,
          );
        }
        if (states.contains(WidgetState.pressed)) {
          return variant.pressedBackground;
        }
        if (states.contains(WidgetState.hovered)) {
          return variant.hoverBackground;
        }
        return variant.background;
      }),
      foregroundColor: WidgetStateProperty.resolveWith((states) {
        if (states.contains(WidgetState.disabled)) {
          return variant.foreground.withValues(
            alpha: variant.foreground.a * variant.disabledOpacity,
          );
        }
        if (states.contains(WidgetState.pressed)) {
          return variant.pressedForeground;
        }
        if (states.contains(WidgetState.hovered)) {
          return variant.hoverForeground;
        }
        return variant.foreground;
      }),
      side: variant.borderWidth == 0
          ? null
          : WidgetStatePropertyAll(
              BorderSide(
                color: variant.borderColor,
                width: variant.borderWidth,
              ),
            ),
      minimumSize: WidgetStatePropertyAll(Size(0, variant.height)),
      padding: WidgetStatePropertyAll(
        EdgeInsets.symmetric(
          horizontal: variant.paddingInline,
          vertical: variant.paddingBlock,
        ),
      ),
      shape: WidgetStatePropertyAll(
        RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(variant.borderRadius),
        ),
      ),
      textStyle: WidgetStatePropertyAll(label),
      elevation: const WidgetStatePropertyAll(0),
      tapTargetSize: MaterialTapTargetSize.padded,
    );
  }
}
