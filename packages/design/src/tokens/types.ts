/**
 * The single typed representation of the visual specification. Everything the
 * generators, the audit, and the contrast check consume is derived here from
 * docs/Umbra/branding.md; no emitter reads the document itself.
 */

export const DEVICES = ["mobile", "phablet", "tablet", "desktop"] as const;
export type Device = (typeof DEVICES)[number];

export type Mode = "light" | "dark";

export interface Breakpoint {
  readonly name: Device;
  readonly min: number;
  readonly max: number | null;
}

export interface ColorToken {
  readonly name: string;
  readonly family: string;
  readonly shade: number;
  readonly light: string;
  readonly dark: string;
  readonly role: string;
}

export interface ColorRole {
  readonly name: string;
  readonly token: string;
}

export interface FontFamilyToken {
  readonly key: string;
  readonly label: string;
  readonly family: string;
  readonly fallback: readonly string[];
  readonly stack: string;
}

export interface TypeValue {
  readonly size: number;
  readonly weight: number;
  readonly lineHeight: number;
}

export interface TypeToken {
  readonly name: string;
  readonly font: string;
  readonly values: Readonly<Record<Device, TypeValue>>;
  readonly usage: string;
}

export interface ScaleToken {
  readonly name: string;
  readonly values: Readonly<Record<Device, number>>;
  readonly usage: string;
}

export interface RadiusToken {
  readonly name: string;
  readonly value: number;
  readonly usage: string;
}

export interface ShadowToken {
  readonly name: string;
  readonly light: string;
  readonly dark: string;
  readonly usage: string;
}

export interface ColorBorder {
  readonly width: number;
  readonly color: string;
}

export interface ButtonState {
  readonly background: string | null;
  readonly foreground: string;
  readonly border: string | null;
  readonly backgroundDarken: number;
  readonly borderDarken: number;
}

export interface ButtonVariant {
  readonly name: string;
  readonly background: string | null;
  readonly foreground: string;
  readonly border: ColorBorder | null;
  readonly radius: string;
  readonly height: string;
  readonly paddingBlock: string;
  readonly paddingInline: string;
  readonly hover: ButtonState;
  readonly pressed: ButtonState;
  readonly disabled: {
    readonly background: string | null;
    readonly opacity: number;
  };
}

export interface InputState {
  readonly name: string;
  readonly border: string;
  readonly background: string;
  readonly text: string;
}

export interface ComponentTokens {
  readonly buttons: readonly ButtonVariant[];
  readonly inputs: readonly InputState[];
  readonly inputHeight: string;
  readonly inputRadius: string;
  readonly disabledOpacity: number;
}

export interface FocusTokens {
  readonly width: number;
  readonly offset: number;
  readonly color: string;
}

export interface DarkSurfaceBorder {
  readonly width: number;
  readonly color: string;
}

export interface ContrastTargets {
  readonly normal: number;
  readonly large: number;
  readonly nonText: number;
}

export interface ContrastPair {
  readonly name: string;
  readonly foreground: string;
  readonly background: string;
  readonly target: number;
  readonly exempt: boolean;
  readonly backgroundDarken?: number;
}

export interface ContrastResult extends ContrastPair {
  readonly mode: Mode;
  readonly ratio: number;
  readonly status: "pass" | "exempt" | "fail";
}

export interface TokenSet {
  readonly breakpoints: readonly Breakpoint[];
  readonly colors: readonly ColorToken[];
  readonly roles: readonly ColorRole[];
  readonly fonts: Readonly<Record<string, FontFamilyToken>>;
  readonly typography: readonly TypeToken[];
  readonly spacing: readonly ScaleToken[];
  readonly sizing: readonly ScaleToken[];
  readonly radii: readonly RadiusToken[];
  readonly shadows: readonly ShadowToken[];
  readonly focus: FocusTokens;
  readonly darkSurfaceBorder: DarkSurfaceBorder;
  readonly contrastTargets: ContrastTargets;
  readonly components: ComponentTokens;
  readonly contrast: readonly ContrastResult[];
}

export class TokenParseError extends Error {
  override readonly name = "TokenParseError";
}
