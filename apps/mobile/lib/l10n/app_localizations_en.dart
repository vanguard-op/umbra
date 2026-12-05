// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appName => 'Umbra';

  @override
  String get homeTagline => 'Plans, handled quietly.';

  @override
  String get tabHome => 'Home';

  @override
  String get tabConversations => 'Conversations';

  @override
  String get tabFriends => 'Friends';

  @override
  String get tabActivity => 'Activity';

  @override
  String get activityEmptyHeadline => 'Nothing has been acted on yet.';

  @override
  String get activityEmptyBody =>
      'When your shadow proposes, completes, or reverses something, it will appear here.';

  @override
  String get activityEmptyAction => 'Back to Home';

  @override
  String get homeEmptyHeadline => 'Nothing needs you yet.';

  @override
  String get homeEmptyBody =>
      'When a friend connects or your shadow has a question, it will appear here.';

  @override
  String get conversationsEmptyHeadline => 'No conversations yet.';

  @override
  String get conversationsEmptyBody =>
      'Invite a friend and your shadows will take it from there.';

  @override
  String get conversationsEmptyAction => 'Find friends';

  @override
  String get friendsEmptyHeadline => 'No friends yet.';

  @override
  String get friendsEmptyBody =>
      'Invite someone you trust so your shadows can coordinate.';

  @override
  String get retryLabel => 'Try again';

  @override
  String get loadingLabel => 'Loading';

  @override
  String get offlineNotice => 'You\'re offline. Showing the last saved view.';

  @override
  String get pendingNotice => 'Waiting to send.';

  @override
  String get getStartedLabel => 'Get started';

  @override
  String get routeErrorHeadline => 'This page isn\'t available.';

  @override
  String get routeErrorBody =>
      'Check the link, or head back to where you were.';

  @override
  String get unavailableLabel => 'Unavailable';

  @override
  String get routeErrorAction => 'Go to Home';
}
