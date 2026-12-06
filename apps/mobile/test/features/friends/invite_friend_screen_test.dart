import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

void main() {
  AppLocalizations l10nFor(WidgetTester tester) =>
      AppLocalizations.of(tester.element(find.byType(InviteFriendScreen)));

  Future<void> pumpInvite(
    WidgetTester tester,
    FriendsTestRig rig, {
    Brightness brightness = Brightness.light,
    Size? size,
  }) async {
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/invite',
        brightness: brightness,
      ),
      size: size,
    );
    await tester.pumpAndSettle();
  }

  Finder linkText(String link) => find.byWidgetPredicate(
    (widget) => widget is EditableText && widget.controller.text == link,
  );

  testWidgets('empty invite offers create and a disabled copy', (tester) async {
    final rig = FriendsTestRig();
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    expect(find.text(l10n.inviteLinkHeading), findsOneWidget);
    expect(find.text(l10n.inviteLinkEmpty), findsOneWidget);
    expect(find.widgetWithText(UmbraButton, l10n.inviteCreate), findsOneWidget);
    final copy = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteCopy),
    );
    expect(copy.onPressed, isNull);
    expect(find.text(l10n.inviteRecentEmpty), findsOneWidget);
  });

  testWidgets('creating a link makes it copyable and lists it as waiting', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(createdInvite: inviteEntity('i1')),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCreate));
    await tester.pumpAndSettle();

    const link = 'https://test.umbra.app/invite/token-1';
    expect(linkText(link), findsOneWidget);
    expect(find.text(l10n.inviteLinkReady), findsOneWidget);
    final copy = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteCopy),
    );
    expect(copy.onPressed, isNotNull);
    expect(find.text(l10n.inviteRecentFallback), findsOneWidget);
    expect(find.text(l10n.inviteStatusPending), findsOneWidget);
  });

  testWidgets('copying a link confirms and records the text', (tester) async {
    final probe = ClipboardProbe()..install();
    final rig = FriendsTestRig(
      api: FakeFriendsApi(createdInvite: inviteEntity('i1')),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCreate));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCopy));
    await tester.pumpAndSettle();

    const link = 'https://test.umbra.app/invite/token-1';
    expect(probe.lastText, link);
    expect(find.text(l10n.inviteCopied), findsOneWidget);
  });

  testWidgets('a clipboard failure shows the manual-copy message', (
    tester,
  ) async {
    final probe = ClipboardProbe()..install();
    probe.fail = true;
    final rig = FriendsTestRig(
      api: FakeFriendsApi(createdInvite: inviteEntity('i1')),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCreate));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCopy));
    await tester.pumpAndSettle();

    expect(find.text(l10n.inviteCopyError), findsOneWidget);
  });

  testWidgets('an expired link shows expired and regenerate', (tester) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        createdInvite: inviteEntity('i1', expiresAt: DateTime.utc(2026, 12, 1)),
      ),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCreate));
    await tester.pumpAndSettle();

    expect(find.text(l10n.inviteExpiredNotice), findsOneWidget);
    expect(
      find.widgetWithText(UmbraButton, l10n.inviteRegenerate),
      findsOneWidget,
    );
    final copy = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteCopy),
    );
    expect(copy.onPressed, isNull);
  });

  testWidgets('email validation blocks the send until the address is valid', (
    tester,
  ) async {
    final rig = FriendsTestRig();
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    final emailField = find.byType(TextField).last;
    await tester.enterText(emailField, 'not-an-email');
    await tester.pumpAndSettle();

    expect(find.text(l10n.inviteEmailInvalid), findsOneWidget);
    final invalidAction = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteEmailAction),
    );
    expect(invalidAction.onPressed, isNull);
    expect(rig.api.invitedEmails, isEmpty);

    await tester.enterText(emailField, 'ravi@example.com');
    await tester.pump();
    expect(find.text(l10n.inviteEmailInvalid), findsNothing);
    final validAction = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteEmailAction),
    );
    expect(validAction.onPressed, isNotNull);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteEmailAction));
    await tester.pumpAndSettle();

    expect(rig.api.invitedEmails, contains('ravi@example.com'));
    expect(
      find.text(l10n.inviteEmailSuccess('ravi@example.com')),
      findsOneWidget,
    );
  });

  testWidgets('offline disables create and the email invitation', (
    tester,
  ) async {
    final rig = FriendsTestRig(online: false);
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    expect(find.text(l10n.inviteOfflineNotice), findsOneWidget);
    final create = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteCreate),
    );
    expect(create.onPressed, isNull);
    final email = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.inviteEmailAction),
    );
    expect(email.onPressed, isNull);
  });

  testWidgets('recent invitations show their lifecycle', (tester) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        invites: [
          inviteEntity('i1', email: 'ravi@example.com'),
          inviteEntity('i2', status: 'expired'),
          inviteEntity('i3', status: 'resolved'),
        ],
      ),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    expect(find.text('ravi@example.com'), findsOneWidget);
    expect(find.text(l10n.inviteRecentFallback), findsNWidgets(2));
    expect(find.text(l10n.inviteStatusPending), findsOneWidget);
    expect(find.text(l10n.inviteStatusExpired), findsOneWidget);
    expect(find.text(l10n.inviteStatusResolved), findsOneWidget);
  });

  testWidgets('a failed recent list keeps the link composer usable', (
    tester,
  ) async {
    final api = FakeFriendsApi(invitesError: true);
    final rig = FriendsTestRig(api: api);
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    expect(find.text(l10n.inviteRecentError), findsOneWidget);
    expect(find.text(l10n.inviteRecentEmpty), findsNothing);
    expect(find.widgetWithText(UmbraButton, l10n.inviteCreate), findsOneWidget);

    api.invitesError = false;
    api.invites = [inviteEntity('i1', email: 'ravi@example.com')];
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();

    expect(find.text('ravi@example.com'), findsOneWidget);
  });

  testWidgets('the share sheet reports a device with no share target', (
    tester,
  ) async {
    final probe = ShareProbe()..install();
    final rig = FriendsTestRig(
      api: FakeFriendsApi(createdInvite: inviteEntity('i1')),
    );
    await pumpInvite(tester, rig);

    final l10n = l10nFor(tester);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteCreate));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(UmbraButton, l10n.inviteShare));
    await tester.pumpAndSettle();

    expect(find.text(l10n.inviteShareSheetTitle), findsOneWidget);
    expect(find.text(l10n.inviteShareSheetBody), findsOneWidget);
    expect(
      find.widgetWithText(UmbraButton, l10n.inviteShareSheetAction),
      findsOneWidget,
    );

    await tester.tap(
      find.widgetWithText(UmbraButton, l10n.inviteShareSheetAction),
    );
    await tester.pumpAndSettle();

    expect(probe.lastText, 'https://test.umbra.app/invite/token-1');
    expect(find.text(l10n.inviteShareUnsupported), findsOneWidget);
  });

  testWidgets('shows the invite skeleton while loading', (tester) async {
    final hold = Completer<void>();
    final rig = FriendsTestRig(api: FakeFriendsApi(hold: hold.future));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/invite',
      ),
    );
    await tester.pump();

    expect(find.byType(UmbraSkeleton), findsWidgets);

    hold.complete();
    await tester.pumpAndSettle();
  });

  testWidgets('tablet dark layout renders both invite columns', (tester) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        invites: [inviteEntity('i1', email: 'ravi@example.com')],
      ),
    );
    await pumpInvite(
      tester,
      rig,
      brightness: Brightness.dark,
      size: friendsTabletSize,
    );

    expect(tester.takeException(), isNull);
    final l10n = l10nFor(tester);
    expect(find.text(l10n.inviteLinkHeading), findsOneWidget);
    expect(find.text(l10n.inviteEmailHeading), findsOneWidget);
    expect(find.text(l10n.inviteRecentHeading), findsOneWidget);
    expect(find.byType(ListView), findsNWidgets(2));
  });
}
