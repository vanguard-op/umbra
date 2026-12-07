# iOS device and screen sweep — issue #292

Status: **partial**. The simulator/device boot is blocked on this host; the
screen review ran headlessly through the Flutter engine with the iOS platform
target installed. Nothing here is a substitute for booting the build on an
Apple runtime.

## Environment

Evidence: [`sweep/environment.txt`](sweep/environment.txt).

- Host: Linux (Fedora 44), no Apple toolchain. `xcrun`, `xcodebuild`, `simctl`
  and `idevice_id` are absent, and `flutter build` offers no `ios`/`ipa`
  target. No paired machine is available to offload the build.
- Flutter 3.47.9 / Dart 3.13.7. `flutter devices` lists Linux and Chrome only;
  the Android emulator was not used (the issue says its sweep is complete).
- Therefore the criterion "boot the current mobile build on an iOS simulator
  or device" is **not met**. A macOS host, a paired Mac machine, or a macOS CI
  runner is required to close it.

## Method

[`apps/mobile/test/ios/ios_onboarding_sweep_test.dart`](../apps/mobile/test/ios/ios_onboarding_sweep_test.dart)
and [`ios_screens_sweep_test.dart`](../apps/mobile/test/ios/ios_screens_sweep_test.dart)
render the current screens through the Flutter engine with:

- `debugDefaultTargetPlatformOverride = TargetPlatform.iOS`, so adaptive
  Material/Cupertino widgets take their iOS branch;
- iPhone 15 Pro metrics (393x852 pt, 3x, 59 pt top / 34 pt bottom safe areas)
  for the mobile class and iPad Pro 11-inch metrics (834x1194 pt, 2x, 24 pt /
  20 pt safe areas) for the tablet class, both from the design targets;
- the bundled Newsreader, Inter, JetBrains Mono, and Material Icons fonts;
- the generated light and dark token themes at the matching device class;
- fixed clocks and provider fakes, so no network or platform channel runs.

Each test asserts the frame rendered without an exception (which also catches
`RenderFlex` overflows). An evidence run also writes one PNG per frame:

```
cd apps/mobile
UMBRA_SWEEP_CAPTURE=1 flutter test test/ios
```

The frames are written under `tests/mobile/sweep/<device>/<mode>/`. A plain
`flutter test` only renders the frames, so CI gains the render assertion
without writing into the worktree.
[`sweep/sheets/`](sweep/sheets/) holds the committed contact sheets (JPEG) for
review; the committed full-resolution frames were reduced to contact sheets to
keep the repository small.

## Coverage

44 states at both device classes in light and dark (176 frames). The
**default/data, empty, error, and Screen 16 Stripe** states were reviewed; the
loading, offline, submitting, validation, success, and overlay states of the
other screens were not captured and are therefore **unverified**.

| Screen | Captured |
|---|---|
| 1 Welcome | default, offline, error |
| 2 Age Attestation | default |
| 3 Create Account | default |
| 4 Profile Setup | default |
| 5 Shadow Introduction | default |
| 6 Home | default, empty, error |
| 7 Conversations | default, empty, error |
| 8 Thread | default, error, held self-harm with crisis resources |
| 9 Friends | default, empty, error |
| 10 Friend Requests | default |
| 11 Invite Friend | default |
| 12 Policy | default, empty, error |
| 13 Policy Rule Editor | default |
| 14 Connections | default (Google, Microsoft, Stripe), empty, error |
| 15 Action Log | default, empty, error |
| 16 Action Detail | default, authenticating, abandoned authentication, failed, edited, undo-failed, not reversible |
| 17 Shadow Memory | default, empty, error |
| 18 Settings | default, no device, error |

Screens 19-22 are web/admin surfaces and are not rendered by this client.

## Screen 16 action-detail extension (issue #371)

The sweep renders every Screen 16 state the gate finding named, not only
default and not reversible:

- **Authenticating** — a purchase in `authenticating`: the pending charge,
  the reason the bank needs confirmation, and **Continue authentication**.
- **Authentication abandoned** — a failed purchase whose reason names the
  abandoned or expired step, with no charge confirmation and no Undo.
- **Failed** — a declined purchase: the plain-language reason, the fresh
  purchase path, and no Undo.
- **Edited** — a purchase with proposed ($14.99) and approved ($12.99)
  snapshots. The capture scrolls to **Plan history**, because that card is the
  state; at the mobile class it sits below the first view.
- **Undo failed** — a refund the fake Stripe connector rejects. The action
  stays executed, the recovery note names the merchant and card issuer, and
  the refund control remains for a retry.

All five were captured for the mobile and tablet classes in light and dark. The
frames render without an exception and match the state table in
`docs/Umbra/screens/16-action-detail.md`; no new finding was opened. The
edited capture is intentionally scrolled, so its contact-sheet tile starts at
the supporting **Why it ran** card rather than the app bar.

## Findings

### Screen 5 Shadow Introduction, mobile, default

- **Expected** (`docs/Umbra/screens/05-shadow-introduction.md`): the shadow
  preview beside the tone choice is the visual focus and owns the first view.
- **Actual**: at 393x852 the first view holds the name field and the tone
  radios; the preview card is below the fold, so the declared focus is absent
  from the first view. The tablet class is correct (preview beside the tone
  choice).
- Evidence: `sweep/sheets/mobile-light.jpg`, tile `05-shadow-intro-default`.

### Screen 18 Settings, mobile, default

- **Expected** (`docs/Umbra/screens/18-settings.md`): the profile block and the
  notification choice own the screen.
- **Actual**: at 393x852 the notification section starts below the fold; only
  its heading is visible at the bottom edge, and none of the notification
  controls appear in the first view. The tablet class shows both blocks
  side by side.
- Evidence: `sweep/sheets/mobile-light.jpg`, tile `18-settings-default`.

### Screen 4 Profile Setup — iOS release readiness

- **Expected**: the photo control opens the system picker on iOS.
- **Actual**: `apps/mobile/ios/Runner/Info.plist` declares no
  `NSPhotoLibraryUsageDescription`. The `image_picker` package requires the key
  (and App Store policy requires the entry even when `requestFullMetadata` is
  false). This cannot be seen in a widget render; it is a device/submission
  blocker.
- Evidence: `apps/mobile/ios/Runner/Info.plist`, `apps/mobile/lib/features/onboarding/data/photo_picker.dart:53`.

### Screen 3 Create Account — iOS passkey readiness

- **Expected**: the passkey registration and sign-in flow runs on an iOS
  device or simulator.
- **Actual**: the iOS target has no Associated Domains entitlement
  (`apps/mobile/ios/Runner` has no `.entitlements` file and the Xcode project
  sets no `CODE_SIGN_ENTITLEMENTS`), and the web client serves no
  `/.well-known/apple-app-site-association`. The `passkeys` package needs the
  `webcredentials:` domain association for the relying party, so the flow
  cannot complete on iOS.
- Evidence: `apps/mobile/ios/Runner.xcodeproj/project.pbxproj`,
  `apps/mobile/ios/Runner/Info.plist`, `apps/web/public/`.

## Not verified

The following need a real iOS runtime and are outside what a headless render
can prove: app launch, status bar and home-indicator chrome, safe-area
behaviour under rotation, platform back swipe, native scroll physics and
keyboard insets, passkey and biometric prompts, the photo picker, the share
sheet and clipboard, the Circle/iCloud keychain, push delivery, the live API,
and every loading/offline/submitting/validation state and overlay not listed
above.

## Commands

| Run | Result |
|---|---|
| `flutter analyze` | No issues found |
| `flutter test test/ios` | 176 tests passed |
| `flutter test` | Full suite passed |

Specification: NFR-030, Screens 1-18, `apps/mobile/AGENTS.md` rendered review.

The evidence run for issue #371 used
`UMBRA_SWEEP_CAPTURE=1 flutter test test/ios` from `apps/mobile`; the
committed sheets in [`sweep/sheets/`](sweep/sheets/) were regenerated from its
frames. The macOS simulator run is the `iOS simulator sweep` workflow, which
boots the iPhone and iPad simulators and uploads the untouched captures; its
result is reported on the issue, not in this file.
