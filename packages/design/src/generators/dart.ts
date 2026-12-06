import {
  DEVICES,
  type ButtonVariant,
  type ColorToken,
  type Device,
  type InputState,
  type ShadowToken,
  type TokenSet,
} from "../tokens/types.ts";
import { TokenParseError } from "../tokens/types.ts";
import { resolveColorToken } from "../tokens/resolve.ts";
import { dartName } from "./naming.ts";

function number(value: number): string {
  return String(value);
}

function hexToArgb(hex: string, alpha = "FF"): string {
  const match = /^#([0-9A-F]{6})$/u.exec(hex);
  if (!match?.[1]) {
    throw new TokenParseError(`Cannot convert "${hex}" to a Dart Color literal.`);
  }
  return `0x${alpha}${match[1]}`;
}

interface ShadowLayer {
  readonly offsetX: number;
  readonly offsetY: number;
  readonly blur: number;
  readonly spread: number;
  readonly color: string;
}

function parseShadowLayer(value: string, context: string): ShadowLayer {
  const match =
    /^(-?\d+(?:\.\d+)?)(?:px)?\s+(-?\d+(?:\.\d+)?)(?:px)?\s+(-?\d+(?:\.\d+)?)px(?:\s+(-?\d+(?:\.\d+)?)px)?\s+rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)$/u.exec(
      value.trim(),
    );
  if (!match?.[1] || !match[2] || !match[3] || !match[5] || !match[6] || !match[7]) {
    throw new TokenParseError(`Cannot parse ${context} shadow "${value}".`);
  }
  const alpha = Math.round(Number(match[8] ?? "1") * 255)
    .toString(16)
    .padStart(2, "0")
    .toUpperCase();
  const red = Number(match[5]).toString(16).padStart(2, "0").toUpperCase();
  const green = Number(match[6]).toString(16).padStart(2, "0").toUpperCase();
  const blue = Number(match[7]).toString(16).padStart(2, "0").toUpperCase();
  return {
    offsetX: Number(match[1]),
    offsetY: Number(match[2]),
    blur: Number(match[3]),
    spread: match[4] === undefined ? 0 : Number(match[4]),
    color: `0x${alpha}${red}${green}${blue}`,
  };
}

function boxShadowLiteral(layer: ShadowLayer): string {
  const parts = [
    `color: Color(${layer.color})`,
    `offset: Offset(${number(layer.offsetX)}, ${number(layer.offsetY)})`,
    `blurRadius: ${number(layer.blur)}`,
  ];
  if (layer.spread !== 0) {
    parts.push(`spreadRadius: ${number(layer.spread)}`);
  }
  return `BoxShadow(${parts.join(", ")})`;
}

function shadowLayers(tokenSet: TokenSet, token: ShadowToken, mode: "light" | "dark"): string[] {
  const layers = [boxShadowLiteral(parseShadowLayer(token[mode], `${token.name} ${mode}`))];
  if (mode === "dark") {
    const border = tokenSet.colors.find(
      (color) => color.name === tokenSet.darkSurfaceBorder.color,
    );
    if (!border) {
      throw new TokenParseError(
        `Dark-surface border references missing colour ${tokenSet.darkSurfaceBorder.color}.`,
      );
    }
    layers.push(
      boxShadowLiteral({
        offsetX: 0,
        offsetY: 0,
        blur: 0,
        spread: tokenSet.darkSurfaceBorder.width,
        color: hexToArgb(border.dark),
      }),
    );
  }
  return layers;
}

function colorValue(color: ColorToken, mode: "light" | "dark"): string {
  return `Color(${hexToArgb(color[mode])})`;
}

function colorClass(tokenSet: TokenSet): string[] {
  const fields = [
    ...tokenSet.colors.map((color) => ({
      name: dartName(color.name),
      light: colorValue(color, "light"),
      dark: colorValue(color, "dark"),
    })),
    ...tokenSet.roles.map((role) => {
      const primitive = resolveColorToken(tokenSet.colors, tokenSet.roles, role.name);
      return {
        name: dartName(role.name),
        light: colorValue(primitive, "light"),
        dark: colorValue(primitive, "dark"),
      };
    }),
  ].filter((field) => field.name.length > 0);

  const lines = [
    "@immutable",
    "class UmbraColorTokens extends ThemeExtension<UmbraColorTokens> {",
    "  const UmbraColorTokens({",
    ...fields.map((field) => `    required this.${field.name},`),
    "  });",
    "",
    "  static const UmbraColorTokens light = UmbraColorTokens(",
    ...fields.map((field) => `    ${field.name}: ${field.light},`),
    "  );",
    "",
    "  static const UmbraColorTokens dark = UmbraColorTokens(",
    ...fields.map((field) => `    ${field.name}: ${field.dark},`),
    "  );",
    "",
    ...fields.map((field) => `  final Color ${field.name};`),
    "",
    "  @override",
    "  UmbraColorTokens copyWith({",
    ...fields.map((field) => `    Color? ${field.name},`),
    "  }) {",
    "    return UmbraColorTokens(",
    ...fields.map((field) => `      ${field.name}: ${field.name} ?? this.${field.name},`),
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraColorTokens lerp(ThemeExtension<UmbraColorTokens>? other, double t) {",
    "    if (other is! UmbraColorTokens) {",
    "      return this;",
    "    }",
    "    return UmbraColorTokens(",
    ...fields.map(
      (field) =>
        `      ${field.name}: Color.lerp(${field.name}, other.${field.name}, t)!,`,
    ),
    "    );",
    "  }",
    "}",
  ];
  return lines;
}

function typographyValue(
  tokenSet: TokenSet,
  fontKey: string,
  size: number,
  weight: number,
  lineHeight: number,
): string {
  const font = tokenSet.fonts[fontKey];
  if (!font) {
    throw new TokenParseError(`Typography references missing font "${fontKey}".`);
  }
  const fallback = font.fallback.map((entry) => `'${entry}'`).join(", ");
  return `TextStyle(fontSize: ${number(size)}, fontWeight: FontWeight.w${weight}, height: ${number(
    lineHeight,
  )}, fontFamily: '${font.family}', fontFamilyFallback: <String>[${fallback}])`;
}

function typographyClass(tokenSet: TokenSet): string[] {
  const lines = [
    `enum UmbraDeviceClass { ${DEVICES.join(", ")} }`,
    "",
    "@immutable",
    "class UmbraTypography {",
    "  const UmbraTypography({",
    ...tokenSet.typography.map((token) => `    required this.${dartName(token.name)},`),
    "  });",
    "",
    ...tokenSet.typography.map((token) => `  final TextStyle ${dartName(token.name)};`),
    "",
    ...DEVICES.flatMap((device) => [
      `  static const UmbraTypography ${device} = UmbraTypography(`,
      ...tokenSet.typography.map((token) => {
        const value = token.values[device];
        return `    ${dartName(token.name)}: ${typographyValue(
          tokenSet,
          token.font,
          value.size,
          value.weight,
          value.lineHeight,
        )},`;
      }),
      "  );",
      "",
    ]),
    "  static UmbraTypography forDevice(UmbraDeviceClass device) {",
    "    switch (device) {",
    ...DEVICES.flatMap((device) => [
      `      case UmbraDeviceClass.${device}:`,
      `        return ${device};`,
    ]),
    "    }",
    "  }",
    "}",
  ];
  return lines;
}

function scaleClass(
  tokens: readonly { readonly name: string; readonly values: Readonly<Record<Device, number>> }[],
  className: string,
): string[] {
  const lines = [
    "@immutable",
    `class ${className} {`,
    `  const ${className}({`,
    ...tokens.map((token) => `    required this.${dartName(token.name)},`),
    "  });",
    "",
    ...tokens.map((token) => `  final double ${dartName(token.name)};`),
    "",
    ...DEVICES.flatMap((device) => [
      `  static const ${className} ${device} = ${className}(`,
      ...tokens.map(
        (token) => `    ${dartName(token.name)}: ${number(token.values[device])},`,
      ),
      "  );",
      "",
    ]),
    `  static ${className} forDevice(UmbraDeviceClass device) {`,
    "    switch (device) {",
    ...DEVICES.flatMap((device) => [
      `      case UmbraDeviceClass.${device}:`,
      `        return ${device};`,
    ]),
    "    }",
    "  }",
    "}",
  ];
  return lines;
}

function radiiClass(tokenSet: TokenSet): string[] {
  return [
    "abstract final class UmbraRadii {",
    ...tokenSet.radii.map(
      (token) =>
        `  static const double ${dartName(token.name.replace(/^radius-/u, ""))} = ${number(
          token.value,
        )};`,
    ),
    "}",
  ];
}

function shadowClass(tokenSet: TokenSet): string[] {
  const lines = [
    "@immutable",
    "class UmbraShadows {",
    "  const UmbraShadows({",
    ...tokenSet.shadows.map((token) => `    required this.${dartName(token.name)},`),
    "  });",
    "",
    ...tokenSet.shadows.map(
      (token) => `  final List<BoxShadow> ${dartName(token.name)};`,
    ),
    "",
    ...(["light", "dark"] as const).flatMap((mode) => [
      `  static const UmbraShadows ${mode} = UmbraShadows(`,
      ...tokenSet.shadows.map(
        (token) =>
          `    ${dartName(token.name)}: <BoxShadow>[${shadowLayers(tokenSet, token, mode).join(
            ", ",
          )}],`,
      ),
      "  );",
      "",
    ]),
    "}",
  ];
  return lines;
}

function focusClass(tokenSet: TokenSet): string[] {
  const focusColor = tokenSet.colors.find((color) => color.name === tokenSet.focus.color);
  if (!focusColor) {
    throw new TokenParseError(`Focus ring colour ${tokenSet.focus.color} is missing.`);
  }
  return [
    "@immutable",
    "class UmbraFocusTokens extends ThemeExtension<UmbraFocusTokens> {",
    "  const UmbraFocusTokens({",
    "    required this.width,",
    "    required this.offset,",
    "    required this.color,",
    "  });",
    "",
    `  static const UmbraFocusTokens light = UmbraFocusTokens(width: ${number(
      tokenSet.focus.width,
    )}, offset: ${number(tokenSet.focus.offset)}, color: ${colorValue(focusColor, "light")});`,
    "",
    `  static const UmbraFocusTokens dark = UmbraFocusTokens(width: ${number(
      tokenSet.focus.width,
    )}, offset: ${number(tokenSet.focus.offset)}, color: ${colorValue(focusColor, "dark")});`,
    "",
    "  final double width;",
    "  final double offset;",
    "  final Color color;",
    "",
    "  @override",
    "  UmbraFocusTokens copyWith({double? width, double? offset, Color? color}) {",
    "    return UmbraFocusTokens(",
    "      width: width ?? this.width,",
    "      offset: offset ?? this.offset,",
    "      color: color ?? this.color,",
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraFocusTokens lerp(ThemeExtension<UmbraFocusTokens>? other, double t) {",
    "    if (other is! UmbraFocusTokens) {",
    "      return this;",
    "    }",
    "    return UmbraFocusTokens(",
    "      width: lerpDouble(width, other.width, t)!,",
    "      offset: lerpDouble(offset, other.offset, t)!,",
    "      color: Color.lerp(color, other.color, t)!,",
    "    );",
    "  }",
    "}",
  ];
}

function colorExpression(
  tokenSet: TokenSet,
  name: string | null,
  darken = 0,
): string {
  if (name === null) {
    return "const Color(0x00000000)";
  }
  const role = tokenSet.roles.find((candidate) => candidate.name === name);
  const base = `colors.${dartName(role ? role.name : name)}`;
  if (darken === 0) {
    return base;
  }
  const target = darken > 0 ? "0xFF000000" : "0xFFFFFFFF";
  return `Color.lerp(${base}, const Color(${target}), ${number(Math.abs(darken))})!`;
}

function buttonVariantValue(tokenSet: TokenSet, variant: ButtonVariant): string[] {
  const border = variant.border;
  const lines = [
    `      background: ${colorExpression(tokenSet, variant.background)},`,
    `      foreground: ${colorExpression(tokenSet, variant.foreground)},`,
    `      borderColor: ${colorExpression(tokenSet, border?.color ?? null)},`,
    `      borderWidth: ${number(border?.width ?? 0)},`,
    `      borderRadius: UmbraRadii.${dartName(variant.radius.replace(/^radius-/u, ""))},`,
    `      height: sizing.${dartName(variant.height)},`,
    `      paddingBlock: spacing.${dartName(variant.paddingBlock)},`,
    `      paddingInline: spacing.${dartName(variant.paddingInline)},`,
    `      hoverBackground: ${colorExpression(
      tokenSet,
      variant.hover.background,
      variant.hover.backgroundDarken,
    )},`,
    `      hoverForeground: ${colorExpression(tokenSet, variant.hover.foreground)},`,
    `      hoverBorderColor: ${colorExpression(
      tokenSet,
      variant.hover.border,
      variant.hover.borderDarken,
    )},`,
    `      pressedBackground: ${colorExpression(
      tokenSet,
      variant.pressed.background,
      variant.pressed.backgroundDarken,
    )},`,
    `      pressedForeground: ${colorExpression(tokenSet, variant.pressed.foreground)},`,
    `      pressedBorderColor: ${colorExpression(
      tokenSet,
      variant.pressed.border,
      variant.pressed.borderDarken,
    )},`,
    `      disabledOpacity: ${number(variant.disabled.opacity)},`,
  ];
  return lines;
}

function buttonVariantClass(): string[] {
  return [
    "@immutable",
    "class UmbraButtonVariantTokens {",
    "  const UmbraButtonVariantTokens({",
    "    required this.background,",
    "    required this.foreground,",
    "    required this.borderColor,",
    "    required this.borderWidth,",
    "    required this.borderRadius,",
    "    required this.height,",
    "    required this.paddingBlock,",
    "    required this.paddingInline,",
    "    required this.hoverBackground,",
    "    required this.hoverForeground,",
    "    required this.hoverBorderColor,",
    "    required this.pressedBackground,",
    "    required this.pressedForeground,",
    "    required this.pressedBorderColor,",
    "    required this.disabledOpacity,",
    "  });",
    "",
    "  final Color background;",
    "  final Color foreground;",
    "  final Color borderColor;",
    "  final double borderWidth;",
    "  final double borderRadius;",
    "  final double height;",
    "  final double paddingBlock;",
    "  final double paddingInline;",
    "  final Color hoverBackground;",
    "  final Color hoverForeground;",
    "  final Color hoverBorderColor;",
    "  final Color pressedBackground;",
    "  final Color pressedForeground;",
    "  final Color pressedBorderColor;",
    "  final double disabledOpacity;",
    "",
    "  UmbraButtonVariantTokens copyWith({",
    "    Color? background,",
    "    Color? foreground,",
    "    Color? borderColor,",
    "    double? borderWidth,",
    "    double? borderRadius,",
    "    double? height,",
    "    double? paddingBlock,",
    "    double? paddingInline,",
    "    Color? hoverBackground,",
    "    Color? hoverForeground,",
    "    Color? hoverBorderColor,",
    "    Color? pressedBackground,",
    "    Color? pressedForeground,",
    "    Color? pressedBorderColor,",
    "    double? disabledOpacity,",
    "  }) {",
    "    return UmbraButtonVariantTokens(",
    "      background: background ?? this.background,",
    "      foreground: foreground ?? this.foreground,",
    "      borderColor: borderColor ?? this.borderColor,",
    "      borderWidth: borderWidth ?? this.borderWidth,",
    "      borderRadius: borderRadius ?? this.borderRadius,",
    "      height: height ?? this.height,",
    "      paddingBlock: paddingBlock ?? this.paddingBlock,",
    "      paddingInline: paddingInline ?? this.paddingInline,",
    "      hoverBackground: hoverBackground ?? this.hoverBackground,",
    "      hoverForeground: hoverForeground ?? this.hoverForeground,",
    "      hoverBorderColor: hoverBorderColor ?? this.hoverBorderColor,",
    "      pressedBackground: pressedBackground ?? this.pressedBackground,",
    "      pressedForeground: pressedForeground ?? this.pressedForeground,",
    "      pressedBorderColor: pressedBorderColor ?? this.pressedBorderColor,",
    "      disabledOpacity: disabledOpacity ?? this.disabledOpacity,",
    "    );",
    "  }",
    "",
    "  UmbraButtonVariantTokens lerp(UmbraButtonVariantTokens other, double t) {",
    "    return UmbraButtonVariantTokens(",
    "      background: Color.lerp(background, other.background, t)!,",
    "      foreground: Color.lerp(foreground, other.foreground, t)!,",
    "      borderColor: Color.lerp(borderColor, other.borderColor, t)!,",
    "      borderWidth: lerpDouble(borderWidth, other.borderWidth, t)!,",
    "      borderRadius: lerpDouble(borderRadius, other.borderRadius, t)!,",
    "      height: lerpDouble(height, other.height, t)!,",
    "      paddingBlock: lerpDouble(paddingBlock, other.paddingBlock, t)!,",
    "      paddingInline: lerpDouble(paddingInline, other.paddingInline, t)!,",
    "      hoverBackground: Color.lerp(hoverBackground, other.hoverBackground, t)!,",
    "      hoverForeground: Color.lerp(hoverForeground, other.hoverForeground, t)!,",
    "      hoverBorderColor: Color.lerp(hoverBorderColor, other.hoverBorderColor, t)!,",
    "      pressedBackground: Color.lerp(pressedBackground, other.pressedBackground, t)!,",
    "      pressedForeground: Color.lerp(pressedForeground, other.pressedForeground, t)!,",
    "      pressedBorderColor: Color.lerp(pressedBorderColor, other.pressedBorderColor, t)!,",
    "      disabledOpacity: lerpDouble(disabledOpacity, other.disabledOpacity, t)!,",
    "    );",
    "  }",
    "}",
  ];
}

const BUTTON_FIELDS = [
  "primary",
  "secondary",
  "outline",
  "ghost",
  "destructive",
] as const;

function buttonTokensClass(tokenSet: TokenSet): string[] {
  const lines = [
    "/// Component tokens resolved for one colour mode and one device class.",
    "@immutable",
    "class UmbraButtonTokens extends ThemeExtension<UmbraButtonTokens> {",
    "  const UmbraButtonTokens({",
    ...BUTTON_FIELDS.map((field) => `    required this.${field},`),
    "  });",
    "",
    ...BUTTON_FIELDS.map(
      (field) => `  final UmbraButtonVariantTokens ${field};`,
    ),
    "",
    "  /// Bind the declared button values to a colour mode and device class.",
    "  static UmbraButtonTokens resolve({",
    "    required UmbraColorTokens colors,",
    "    required UmbraSizing sizing,",
    "    required UmbraSpacing spacing,",
    "  }) {",
    "    return UmbraButtonTokens(",
    ...BUTTON_FIELDS.map((field) => {
      const variant = tokenSet.components.buttons.find(
        (candidate) => candidate.name.toLowerCase() === field,
      );
      if (!variant) {
        throw new TokenParseError(`Missing button variant ${field}.`);
      }
      return [
        `      ${field}: UmbraButtonVariantTokens(`,
        ...buttonVariantValue(tokenSet, variant),
        "      ),",
      ].join("\n");
    }),
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraButtonTokens copyWith({",
    ...BUTTON_FIELDS.map((field) => `    UmbraButtonVariantTokens? ${field},`),
    "  }) {",
    "    return UmbraButtonTokens(",
    ...BUTTON_FIELDS.map(
      (field) => `      ${field}: ${field} ?? this.${field},`,
    ),
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraButtonTokens lerp(ThemeExtension<UmbraButtonTokens>? other, double t) {",
    "    if (other is! UmbraButtonTokens) {",
    "      return this;",
    "    }",
    "    return UmbraButtonTokens(",
    ...BUTTON_FIELDS.map(
      (field) => `      ${field}: ${field}.lerp(other.${field}, t),`,
    ),
    "    );",
    "  }",
    "}",
  ];
  return lines;
}

function inputStateName(name: string): string {
  const mapped: Readonly<Record<string, string>> = {
    Default: "defaultState",
    Focus: "focus",
    Error: "error",
    Disabled: "disabled",
  };
  const value = mapped[name];
  if (!value) {
    throw new TokenParseError(`Unknown input state "${name}".`);
  }
  return value;
}

function inputStateValue(tokenSet: TokenSet, state: InputState): string[] {
  return [
    `      borderColor: ${colorExpression(tokenSet, state.border)},`,
    `      backgroundColor: ${colorExpression(tokenSet, state.background)},`,
    `      textColor: ${colorExpression(tokenSet, state.text)},`,
  ];
}

function inputTokensClass(tokenSet: TokenSet): string[] {
  const states = tokenSet.components.inputs.map((state) => ({
    field: inputStateName(state.name),
    state,
  }));
  return [
    "@immutable",
    "class UmbraInputStateTokens {",
    "  const UmbraInputStateTokens({",
    "    required this.borderColor,",
    "    required this.backgroundColor,",
    "    required this.textColor,",
    "  });",
    "",
    "  final Color borderColor;",
    "  final Color backgroundColor;",
    "  final Color textColor;",
    "",
    "  UmbraInputStateTokens copyWith({",
    "    Color? borderColor,",
    "    Color? backgroundColor,",
    "    Color? textColor,",
    "  }) {",
    "    return UmbraInputStateTokens(",
    "      borderColor: borderColor ?? this.borderColor,",
    "      backgroundColor: backgroundColor ?? this.backgroundColor,",
    "      textColor: textColor ?? this.textColor,",
    "    );",
    "  }",
    "",
    "  UmbraInputStateTokens lerp(UmbraInputStateTokens other, double t) {",
    "    return UmbraInputStateTokens(",
    "      borderColor: Color.lerp(borderColor, other.borderColor, t)!,",
    "      backgroundColor: Color.lerp(backgroundColor, other.backgroundColor, t)!,",
    "      textColor: Color.lerp(textColor, other.textColor, t)!,",
    "    );",
    "  }",
    "}",
    "",
    "/// Component tokens resolved for one colour mode and one device class.",
    "@immutable",
    "class UmbraInputTokens extends ThemeExtension<UmbraInputTokens> {",
    "  const UmbraInputTokens({",
    ...states.map(({ field }) => `    required this.${field},`),
    "    required this.height,",
    "    required this.borderRadius,",
    "  });",
    "",
    ...states.map(({ field }) => `  final UmbraInputStateTokens ${field};`),
    "  final double height;",
    "  final double borderRadius;",
    "",
    "  static UmbraInputTokens resolve({",
    "    required UmbraColorTokens colors,",
    "    required UmbraSizing sizing,",
    "  }) {",
    "    return UmbraInputTokens(",
    ...states.map(({ field, state }) =>
      [
        `      ${field}: UmbraInputStateTokens(`,
        ...inputStateValue(tokenSet, state),
        "      ),",
      ].join("\n"),
    ),
    `      height: sizing.${dartName(tokenSet.components.inputHeight)},`,
    `      borderRadius: UmbraRadii.${dartName(
      tokenSet.components.inputRadius.replace(/^radius-/u, ""),
    )},`,
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraInputTokens copyWith({",
    ...states.map(({ field }) => `    UmbraInputStateTokens? ${field},`),
    "    double? height,",
    "    double? borderRadius,",
    "  }) {",
    "    return UmbraInputTokens(",
    ...states.map(
      ({ field }) => `      ${field}: ${field} ?? this.${field},`,
    ),
    "      height: height ?? this.height,",
    "      borderRadius: borderRadius ?? this.borderRadius,",
    "    );",
    "  }",
    "",
    "  @override",
    "  UmbraInputTokens lerp(ThemeExtension<UmbraInputTokens>? other, double t) {",
    "    if (other is! UmbraInputTokens) {",
    "      return this;",
    "    }",
    "    return UmbraInputTokens(",
    ...states.map(
      ({ field }) => `      ${field}: ${field}.lerp(other.${field}, t),`,
    ),
    "      height: lerpDouble(height, other.height, t)!,",
    "      borderRadius: lerpDouble(borderRadius, other.borderRadius, t)!,",
    "    );",
    "  }",
    "}",
  ];
}

function breakpointClass(tokenSet: TokenSet): string[] {
  return [
    "abstract final class UmbraBreakpoints {",
    ...tokenSet.breakpoints.map(
      (breakpoint) =>
        `  static const double ${dartName(breakpoint.name)}Min = ${number(
          breakpoint.min,
        )};`,
    ),
    ...tokenSet.breakpoints
      .filter((breakpoint) => breakpoint.max !== null)
      .map(
        (breakpoint) =>
          `  static const double ${dartName(breakpoint.name)}Max = ${number(
            breakpoint.max ?? 0,
          )};`,
      ),
    "}",
    "",
    "UmbraDeviceClass umbraDeviceClassForWidth(double width) {",
    ...DEVICES.slice(1)
      .reverse()
      .flatMap((device) => [
        `  if (width >= UmbraBreakpoints.${device}Min) {`,
        `    return UmbraDeviceClass.${device};`,
        "  }",
      ]),
    "  return UmbraDeviceClass.mobile;",
    "}",
  ];
}

/**
 * Emit the Dart token layer consumed by the Flutter client. Every declared
 * value is a const literal or a reference to another emitted const; the file
 * never computes a design value at runtime.
 */
export function renderDart(tokenSet: TokenSet): string {
  const lines = [
    "// GENERATED FILE - DO NOT EDIT.",
    "// Source: docs/Umbra/branding.md through packages/design.",
    "// ignore_for_file: prefer_const_constructors",
    "",
    "import 'dart:ui' show lerpDouble;",
    "",
    "import 'package:flutter/material.dart';",
    "",
    ...colorClass(tokenSet),
    "",
    ...typographyClass(tokenSet),
    "",
    ...scaleClass(tokenSet.spacing, "UmbraSpacing"),
    "",
    ...scaleClass(tokenSet.sizing, "UmbraSizing"),
    "",
    ...radiiClass(tokenSet),
    "",
    ...shadowClass(tokenSet),
    "",
    ...breakpointClass(tokenSet),
    "",
    ...focusClass(tokenSet),
    "",
    ...buttonVariantClass(),
    "",
    ...buttonTokensClass(tokenSet),
    "",
    ...inputTokensClass(tokenSet),
    "",
    "abstract final class UmbraComponentTokens {",
    `  static const double disabledOpacity = ${number(
      tokenSet.components.disabledOpacity,
    )};`,
    "}",
  ];
  return `${lines.join("\n")}\n`;
}
