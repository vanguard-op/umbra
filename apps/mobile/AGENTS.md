# apps/mobile

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

The Umbra owner and recipient client for iOS and Android, covering `apps/mobile` and its
subdirectories: the Flutter app, its bundled assets, widget tests, and integration tests. The issue's
`Own` paths are binding; everything outside `Own` is read-only. The web client and the admin console
are other areas; this client never renders or navigates to an admin destination.

## Structure

Run every command from `apps/mobile`. The app is a Riverpod and go_router Flutter client. The
generated Dart token set from `packages/design` is its only visual source and is bound in `lib/app/theme/`;
generated token files are read-only and regenerate from `packages/design`, never edited here.

- `lib/main.dart` — entrypoint: initialize telemetry and error reporting, wrap the app in
  `ProviderScope`, run the root widget.
- `lib/app/app.dart` — root widget; binds `MaterialApp.router` to the router and the generated theme.
- `lib/app/router/` — the go_router route table, route names, and redirect guards for the auth and
  onboarding gates.
- `lib/app/shell/` — the signed-in shell and its bottom navigation; one destination per declared tab.
- `lib/app/theme/` — the generated token sets bound to `ThemeData` and theme extensions for both modes.
- `lib/features/` — one folder per domain the feature anchors declare, for example
  `lib/features/threads/`: `presentation/` holds screen widgets and screen-local widgets,
  `controllers/` holds `Notifier` and `AsyncNotifier` classes, `data/` holds repositories, DTOs, and
  mappers.
- `lib/core/` — `api/` client and typed failures, `telemetry/` event and error dispatch, `storage/`
  cache, secure credential storage, and the offline outbox, `connectivity/` reachability and replay
  triggers, `widgets/` shared widgets used by two or more features.
- `lib/l10n/` — ARB files and generated localizations for the launch locales.
- `assets/` — icons, splash, and images copied from the slot paths `.assets/ASSETS.md` records.
- `test/` — mirrors `lib/`; widget tests sit beside the feature they cover and override providers.
- `integration_test/` — flow tests that boot the app through the router.

A new screen sits in its domain's `presentation/` folder, named for its destination rather than its
inventory number, for example `lib/features/threads/presentation/thread_screen.dart`; its controller
goes in the same domain's `controllers/` and its repository in `data/`. A widget moves to
`lib/core/widgets/` only when a second feature uses it. Its widget test mirrors the path under `test/`,
for example `test/features/threads/thread_screen_test.dart`, and a flow test in `integration_test/` is
named for the flow it drives.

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
- Packages and dependencies belong strictly in this area's manifest (pubspec.yaml), never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

Read the screen document and design direction the issue's `Criteria` names before composing; these
rules govern how the code renders them.

### Visual and interaction

- **Tokens are the only visual values.** Read colour, type, spacing, sizing, radius, shadow, and motion
  from `Theme.of(context)` or the generated theme extensions. Never inline a raw design value: no
  `Color(0x...)`, `TextStyle(fontSize: ...)`, numeric `EdgeInsets`, `BorderRadius.circular(...)`,
  `BoxShadow(...)`, or `Duration(milliseconds: ...)` at a call site. Both themes render from the token
  set; no widget branches on brightness to pick a literal. A token the design document declares but the
  theme lacks is a reported gap, never an inline substitute.
- **Compose around the screen's `Visual Focus`.** The screen document states requirements, not a
  layout; the Components table is a requirements list and never a layout order. Compose the
  arrangement, hierarchy, type, and colour so the declared focus owns the first view and every other
  component is quieter in size, weight, and contrast. Take the layout posture `branding.md` declares
  for the device class from its responsive table; a screen does not invent breakpoints.
- **Read the design direction before composing.** Take the qualities `branding.md` → Design Character
  names and refuse the readings it rules out. Its motion character governs every transition and
  feedback animation, including reverse. Keep one dominant element, take space and type from the token
  scales, separate surfaces with shade and elevation tokens before borders, and never stretch an
  element to fill a track.
- **Compose every declared state.** Implement every state in the screen's States table, every state of
  each overlay it declares, and the global flows: loading, empty, error, offline, validation,
  submitting, success. Loading uses skeletons shaped like the final layout; empty carries the declared
  illustration and its action; error is inline with retry and leaves healthy sections usable; offline
  shows cached content with the queued notice; validation marks the field and disables submit;
  submitting disables the control and shows progress. A bare message or a blank container is a failed
  state.
- **Use the platform kit and meet accessibility.** Prefer adaptive Material and Cupertino widgets,
  each platform's back gesture and permission prompt, and safe-area and keyboard insets before custom
  drawing. Every tappable target is at least 44x44 logical pixels with spacing between adjacent
  targets. Label icon-only actions through `Semantics` or `Tooltip`, and set `liveRegion` on incoming
  shadow messages and approval results. Contrast comes from the token pairs; colour never carries
  meaning alone, so pair status with an icon or label. Honour `MediaQuery.disableAnimationsOf(context)`
  by removing non-essential motion. Layout survives the declared text expansion and the largest system
  text scale without clipping or overlap.
- **go_router owns navigation.** Declare every destination, route name, and redirect guard in
  `lib/app/router/`; push for drill-down, select on a tab switch, reset to the landing destination on
  return, and dismiss a sheet or dialog from the scope that opened it. No `Navigator.push` at a call
  site. A deep link while signed out redirects to the signed-out entry screen and resumes the requested
  destination after sign-in; an expired session re-authenticates without dropping screen state. Dispose
  controllers, listeners, stream subscriptions, and timers with their scope, and pause polling when the
  app leaves the foreground.
- **Look at the rendered result.** Run the app and view every declared state at the mobile and tablet
  device classes this client ships, in both themes. Fix what reads weak — hierarchy, spacing, contrast,
  overflow, clipped text, a broken layout — and look again. A green build and passing tests are the
  floor, not the bar.

### Client invariants

- **Riverpod is the only state boundary.** Widgets read with `ref.watch` and send intent through
  controller methods; business state never lives in a `StatefulWidget`, a global mutable singleton, or
  a static field. Controllers are `Notifier` or `AsyncNotifier`; `setState` is limited to ephemeral
  presentation such as field focus. Tests override providers with fakes.
- **Every network call goes through `lib/core/api/`.** Decode responses into freezed models that match
  `.contracts/schemas/`, and return typed failures to controllers; widgets never receive a raw
  exception or an unparsed JSON map. A rejected request surfaces its typed failure on the owning
  screen, and a 401 re-authenticates and replays the request once.
- **Offline writes queue, then replay.** Cache the reads each screen's Offline state names, place owner
  messages, approvals, reports, and consent changes in the outbox, mark them pending in the UI, and
  replay them in order on reconnect with their idempotency keys. A queued write is never dropped
  silently, and a rejected replay surfaces its failure on the screen that owns it.
- **Configuration is injected.** Read the API base URL, environment, and public telemetry key from
  build-time configuration or a flavor; never hardcode an environment URL or key in `lib/`. Only
  public configuration is compiled into the bundle; provider client secrets and private keys stay
  server-side.
- **Secrets never enter the bundle or telemetry.** Authenticate with the platform passkey flow; store
  access and refresh tokens in platform secure storage (Keychain or Keystore), never in preferences,
  logs, crash reports, or analytics. Redact message bodies, memory content, email, and names from logs
  and telemetry.
- **Telemetry goes through the shared client.** Emit the product events (`EVT-###`) each flow declares
  and the error, crash, and performance signals the analytics document declares, through
  `lib/core/telemetry/`, with the common properties that document defines. Suppress product events
  until the privacy notice is accepted and from the age gate and invite page. Client errors carry the
  `correlation_id`; crash reports carry the release, device-class, and OS fields the analytics document
  names. Payloads never carry message text.
- **Strings come from `lib/l10n/`.** No user-facing literal in a widget and no concatenated sentence. A
  missing key falls back to en-US and logs the key, and layout allows the declared text expansion.
- **Assets come from the ledger.** Bundle the file `.assets/ASSETS.md` records for the slot; never
  invent, redraw, or recolour an asset in this area.
- **Tests are deterministic.** Widget tests inject fakes through `ProviderScope` overrides, use a fixed
  clock, and make no network call; `integration_test` drives the declared flow through the router.

## Checks

Run from `apps/mobile`:

| Purpose | Command |
|---|---|
| Install dependencies | `flutter pub get` |
| Run on a device or simulator | `flutter run` |
| Widget and unit tests | `flutter test` |
| Static analysis | `flutter analyze` |
| Android release build | `flutter build apk --release` |
| iOS release build | `flutter build ipa` |

Run `flutter analyze` and `flutter test` before reporting. Do not suppress a lint or skip a test to
reach a green result.

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.
- Every declared state was rendered and viewed at each declared device class; the screen's declared focus owns the first view; the result reads the design direction the map names.

## Report

- Report the issue number, the files changed, and the commands run with their results.
