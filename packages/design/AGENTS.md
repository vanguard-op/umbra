# packages/design

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

This directory and its subdirectories. The issue's `Own` paths are binding; everything outside `Own` is
read-only.

## Structure

```
packages/design/
  package.json                 @umbra/design manifest: scripts, exports, devDependencies
  tsconfig.json                TypeScript project config
  src/tokens/                  parser for docs/Umbra/branding.md into one typed TokenSet,
                               plus completeness and contrast invariants
  src/generators/              CSS/Tailwind emitter and Dart emitter; both read TokenSet only
  src/audit/                   token audit CLI that scans app sources for inlined values
  src/index.ts                 exports the TokenSet loader and the audit entry point
  test/                        Vitest suites, fixtures, and byte goldens
  dist/css/tokens.css          generated: @theme block, mode-scoped variables, roles
  dist/tokens.json             generated: canonical machine-readable token export
  dist/dart/umbra_tokens.dart  generated: Dart token layer for the Flutter client
```

`dist/` is build output and is not committed. The Dart destination contract is the committed mirror at
`apps/mobile/lib/theme/generated/umbra_tokens.dart`, byte-identical to `dist/dart/umbra_tokens.dart`;
the package's drift test compares the two.

## Task rules

- Work only inside the issue's `Own` paths; everything outside `Own` is read-only.
- Code tasks never write under `docs/`. A doc gap becomes a `doc-gap` issue.
- Commit only your owned paths. Conventional Commits linking spec and issue: cite the anchor the specification map defines, and `Fixes #<n>`. Never `git add -A`.
- Branch from `main` with `<class>/<issue-number>-<slug>` (e.g. `implement/12-feat-001-auth`), open a PR, never push to `main`.
- In code and tests, cite the durable anchors the specification map defines (`FEAT-###, NFR-###, EVT-###, R-###, Flow #, Screen #, schema entity names`), or `C-###`. Commits and PRs link the spec and the GitHub issue.
- Implement all states, schemas, and events assigned to your area; never leave stubbed states or skip declared non-happy paths.
- Never log or commit secrets, tokens, or unmasked identity; credentials live in the secret store.
- Document code inline with docstrings and comments on non-obvious logic; skip trivial comments. Never create ad-hoc markdown documentation files.
- Write lean unit tests for the behavior your issue names.
- If a contract is wrong or incomplete, report a change request; never deviate.
- Execute strictly against the assigned issue contract. Never modify files outside your owned paths. If feedback or findings uncover defects outside your scope, report back to the coordinator for triage rather than performing out-of-scope edits.
- Do not reinvent the wheel: prefer established, battle-tested ecosystem packages over bespoke implementations. Research standard libraries and agree with the user before adding or changing external dependencies.
- Check the harness for capabilities that fit the task — installed skills, MCP servers, and tools — and use the ones that apply. They add capability and never replace these rules; when none applies, proceed from them.
- Packages and dependencies belong strictly in this area's manifest (package.json), never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

### Single source

- `docs/Umbra/branding.md` is the only value input. `src/tokens/` parses exactly these sections into one
  `TokenSet`: Responsive & Device Targets (breakpoints), Color Palette with its structural role
  mappings, Typography, Spacing & Sizing, Shadows & Elevation, and Component Tokens.
- The build fails when `branding.md`, a required section, or a table row is missing or unreadable. It
  never falls back to a committed copy of the values, and an unparsed row is never skipped to get a
  build.
- Both emitters in `src/generators/` consume the `TokenSet` and nothing else: an emitter never opens
  `branding.md` and never re-derives a value the parser produces.
- Sections outside the token surface stay out of the output: brand-mark geometry, iconography stroke and
  radius, illustration direction, tone of voice, internationalization, and locale formats belong to
  assets and app code. Emitting any of them as a runtime token is a scope error.
- The specification states a motion character but no duration or easing values. Do not emit motion
  tokens; a consumer that needs one reports a `doc-gap`.
- The package emits font family names and their declared fallbacks. Loading font files belongs to the
  consuming app and its asset ledger.
- `src/` imports Node built-ins and the manifest's devDependencies only: no React, Next.js, Flutter, or
  app code, and no network access during a build.

### Completeness

- Every declared colour family emits every declared shade in both modes, including shades whose light
  and dark values coincide. Never deduplicate, alias, or let a mode inherit by omission.
- The type scale emits every role for all three device classes, each with family, weight, and line
  height. Values that match across classes stay separate entries so a specification edit lands once.
- Spacing, sizing, radii, shadows, component variants, and input states emit in full. A variant's height
  and padding carry references to the size and spacing tokens, never copied literals.
- Hover, pressed, and disabled are declared as rules, not values. The generator resolves them from the
  shade ladder and the declared disabled tint opacity, and fails when the family lacks the shade the
  rule needs; the implementer does not invent the missing step.
- Focus ring width, offset, and colour come from the Accessibility section and emit once; components
  reference them instead of restating a ring.

### Contrast

- The parser collects every foreground/background pair that the component and structural role tables
  declare, and evaluates each in both modes against the WCAG 2.2 AA targets branding states.
- Classify a pair as large only when its text role renders at 24px or more, or at 18.66px with bold
  weight, in the device class under test; every other pair takes the normal-text target.
- Pairs branding marks disabled or inactive are WCAG-exempt; list them as exempt in the check output
  rather than dropping them.
- A pair below its target fails the build with both token names, the mode, the computed ratio, and the
  target. The remedy is a `doc-gap` against branding; never change a declared value and never lower a
  threshold.
- Test the ratio function against hand-computed pairs on both sides of each threshold.

### Determinism

- Output is a pure function of the `TokenSet`: identical input produces byte-identical output. No
  timestamps, package versions, absolute paths, machine state, or random ordering in a generated file.
- Emit in specification order — family table order, role table order, scale order — so a specification
  change produces a minimal diff.
- Format numbers by one shared rule: px as integers where declared so, opacity at the declared
  precision. Never route a value through locale-dependent or `Intl` formatting.
- Files use LF and end with one trailing newline.
- One test generates twice and compares hashes; another compares each committed golden under
  `test/golden/` byte for byte. A specification edit updates the goldens in the same PR, so the value
  change is visible in review.

### Web output

- `dist/css/tokens.css` carries one `@theme` block mapping every token into Tailwind's namespaces —
  `--color-*`, `--font-*`, `--text-*`, `--spacing-*`, `--radius-*`, `--shadow-*` — with values as `var()`
  references to mode-scoped variables, so switching mode re-themes without regenerating the stylesheet.
  Breakpoints are the exception: `--breakpoint-*` carries static `px` lengths, because Tailwind resolves
  them inside `@media` parameters where `var()` is invalid. Mobile is the unprefixed base and emits no
  breakpoint entry.
- Mode scoping emits light under `:root`, dark under `[data-theme="dark"]`, and dark under
  `prefers-color-scheme` when no attribute is set. These are the only dark-mode switches; `apps/web` and
  `apps/admin` do not add another.
- `dist/tokens.json` is the canonical machine-readable export and the only input to the token audit and
  the drift check.
- `apps/web` and `apps/admin` import through the package `exports` (`@umbra/design/tokens.css`). They
  never copy the stylesheet, import `dist/` by path, or restate a variable.
- Dark-mode shadow tokens compose the required 1px surface border as an extra shadow layer, so a
  component applies the shadow alone and adds no border of its own.

### Dart output

- `dist/dart/umbra_tokens.dart` is generated from the same `TokenSet`: colour primitives, mode-scoped
  semantic colours, text styles per device class, spacing, sizing, radii, shadows, breakpoints, and the
  component and focus tokens as `ThemeExtension` classes with `copyWith` and `lerp`.
- Emit `const` wherever the value allows. No `Colors.*`, no runtime computation of a declared value, no
  mutable global.
- Font families carry the declared fallbacks through `fontFamilyFallback`, line height through
  `TextStyle.height`, weight through `FontWeight`. A property branding does not declare, letter spacing
  for example, stays unset rather than guessed.
- Device class resolution is one function driven by the emitted breakpoints, so Flutter and Tailwind
  change class at the same width.
- One shared name-mapping function turns a specification token name into a CSS custom property and a
  Dart identifier; a cross-output test asserts both outputs expose the same token set. A name that
  cannot map mechanically is a `doc-gap`, never a per-token exception.
- The emitted file is the theme's token layer. `apps/mobile` assembles `ThemeData` from it and adds no
  visual value of its own.
- The mirror carries a generated header. Only an issue whose `Own` includes
  `apps/mobile/lib/theme/generated/` writes it, and the drift test fails when it diverges from `dist/`.

### Consumers and audit

- No consumer inlines a raw value: no hex, `rgb()`, `hsl()`, px or rem literal in a style property, no
  arbitrary Tailwind value such as a bracketed colour or size, no `Color(0x…)`, literal `fontSize`,
  `EdgeInsets`, `SizedBox` height, or `BorderRadius` in Dart. A missing token is a `doc-gap` or a new
  source token, never a literal at the call site.
- `src/audit/` scans `apps/web`, `apps/admin`, and `apps/mobile`, resolves each offending literal back to
  the token carrying that value, reports file, line, literal, and token, and exits non-zero on a finding.
- Exclusions are narrow and named: `dist/`, the generated Dart mirror, `docs/`, and test fixtures. There
  is no wildcard allowlist; an exception names one file and one line with a reason comment.
- The audit runs against one clean fixture and one offending fixture per literal class, asserting the
  token reported for each.
- Each app's lint script invokes the same audit binary; a second copy of the scanning rules in an app is
  a defect.

### Change flow

- Generated files are never edited by hand. An edit to `dist/` or the Dart mirror is overwritten on the
  next build: fix the parser, the invariant, or an emitter instead.
- A token change lands in order: branding through an isolated `spec` subagent, then the generator and its
  goldens here, then the mobile mirror in the PR that owns that path. Never ship a code-side value that
  branding does not declare.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `pnpm install` |
| Build the package and emit outputs | `pnpm --filter @umbra/design build` |
| Test parser, invariants, emitters, audit, and drift | `pnpm --filter @umbra/design test` |
| Lint the package | `pnpm --filter @umbra/design lint` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.

## Report

- Report the issue number, the files changed, and the commands run with their results.
