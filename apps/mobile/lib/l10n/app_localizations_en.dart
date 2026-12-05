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

  @override
  String get continueLabel => 'Continue';

  @override
  String get backLabel => 'Back';

  @override
  String get supportLinkLabel => 'Contact support';

  @override
  String get supportEmail => 'support@umbra.app';

  @override
  String get onboardingGenericError =>
      'Something went wrong. Check your connection and try again.';

  @override
  String get onboardingOfflineNotice =>
      'Signing in, creating an account, and saving need a connection.';

  @override
  String get welcomeHeadline => 'Your shadow, in the room.';

  @override
  String get welcomeBody =>
      'A quiet agent that handles plans, keeps your voice, and asks before it acts.';

  @override
  String get welcomeCreateAccount => 'Create account';

  @override
  String get welcomeSignIn => 'Sign in';

  @override
  String get welcomePrivacyNote =>
      'Your shadow can\'t contact anyone until they agree to it.';

  @override
  String get welcomeBrandSemantics =>
      'The Umbra mark: a person and the shadow they cast.';

  @override
  String get welcomeErrorHeadline => 'That link didn\'t lead anywhere.';

  @override
  String get welcomeErrorBody =>
      'Start again from the beginning, or sign in to pick up where you left off.';

  @override
  String get welcomeErrorAction => 'Start again';

  @override
  String get ageAppBarTitle => 'Age confirmation';

  @override
  String get ageHeadline => 'A quick check before you start.';

  @override
  String get ageBody =>
      'Umbra is for adults. Your shadow can speak for you and act on your behalf, so we need you to confirm you\'re 18 or older.';

  @override
  String get ageConfirmLabel => 'I\'m 18 or older';

  @override
  String get ageContinue => 'Confirm and continue';

  @override
  String get ageUnderAgeLink => 'I\'m not 18 yet';

  @override
  String get ageFloorHeadline => 'Umbra is for adults.';

  @override
  String get ageFloorBody =>
      'We can\'t create an account for someone under 18. Thanks for understanding.';

  @override
  String get ageFloorAction => 'Back to Welcome';

  @override
  String get agePendingHeadline => 'Finish activating your account.';

  @override
  String get agePendingBody =>
      'Until you confirm your age, your shadow can\'t message friends, accept invites, or act for you.';

  @override
  String get agePendingAction => 'Confirm my age';

  @override
  String get ageSupportBody =>
      'If the check keeps failing, contact support and we\'ll help you finish.';

  @override
  String get signUpTitle => 'Sign up';

  @override
  String get createTitle => 'Create your account';

  @override
  String get signInTitle => 'Welcome back';

  @override
  String get createBody =>
      'Use a passkey to sign in without a password. Your email is only used for sign-in and recovery.';

  @override
  String get signInBody => 'Use your passkey to pick up where you left off.';

  @override
  String get emailLabel => 'Email address';

  @override
  String get emailHint => 'you@example.com';

  @override
  String get emailInvalid => 'Enter a valid email address.';

  @override
  String get createAccountAction => 'Create account';

  @override
  String get signInAction => 'Sign in';

  @override
  String get useEmailCodeAction => 'Use an email code instead';

  @override
  String get usePasskeyAction => 'Use a passkey instead';

  @override
  String get emailCodeHelper =>
      'We\'ll email you a one-time code to use instead of a passkey.';

  @override
  String get emailCodeLabel => 'One-time code';

  @override
  String get emailCodeHint => 'Paste the code from your email';

  @override
  String get emailCodeInvalid => 'Enter the code from your email.';

  @override
  String get sendEmailCodeAction => 'Email me a code';

  @override
  String get resendEmailCodeAction => 'Send a new code';

  @override
  String resendEmailCodeIn(int seconds) {
    return 'Send a new code in ${seconds}s';
  }

  @override
  String emailCodeSentNotice(String email) {
    return 'We sent a code to $email.';
  }

  @override
  String get verifyEmailCodeAction => 'Use this code';

  @override
  String get duplicateEmailAlert =>
      'That email already has an account. Sign in instead.';

  @override
  String get passkeyUnavailableNotice =>
      'Passkeys aren\'t available on this device. We\'ll use an email code instead.';

  @override
  String get attestationRequiredNotice =>
      'Confirm your age before creating an account.';

  @override
  String get attestationRequiredAction => 'Confirm my age';

  @override
  String get creatingAccountLabel => 'Creating your account…';

  @override
  String get signingInLabel => 'Signing you in…';

  @override
  String get sendingCodeLabel => 'Sending the code…';

  @override
  String get profileTitle => 'Your profile';

  @override
  String get profileHeadline => 'How friends will see you.';

  @override
  String get profileBody =>
      'Add the name friends will see and, if you like, a photo.';

  @override
  String get displayNameLabel => 'Display name';

  @override
  String get displayNameHint => 'The name friends will see';

  @override
  String displayNameCounter(int count) {
    return '$count/80';
  }

  @override
  String get displayNameTooLong => 'Keep your name to 80 characters or fewer.';

  @override
  String get photoLabel => 'Photo';

  @override
  String get photoAddAction => 'Add a photo';

  @override
  String get photoChangeAction => 'Change photo';

  @override
  String get photoRemoveAction => 'Remove photo';

  @override
  String get photoEmptyNote =>
      'JPEG, PNG, or WebP up to 5 MB. You can add one later.';

  @override
  String get photoUnsupported =>
      'That file type isn\'t supported. Use a JPEG, PNG, or WebP under 5 MB.';

  @override
  String get photoTooLarge =>
      'That photo is larger than 5 MB. Choose a smaller one.';

  @override
  String get photoPickerFailed => 'We couldn\'t open your photos. Try again.';

  @override
  String get photoUploadFailed =>
      'Your photo didn\'t upload. Try again, or save without it.';

  @override
  String get photoRetryAction => 'Try the photo again';

  @override
  String get saveWithoutPhotoAction => 'Save without a photo';

  @override
  String get localeLabel => 'Language';

  @override
  String get localeEnUs => 'English (United States)';

  @override
  String get localeEnGb => 'English (United Kingdom)';

  @override
  String get timeZoneLabel => 'Time zone';

  @override
  String get timeZoneUtcLabel => 'UTC';

  @override
  String get timeZoneHint => 'Used for quiet hours and your digest.';

  @override
  String get timeZonePickerTitle => 'Choose a time zone';

  @override
  String get timeZoneSearchHint => 'Search time zones';

  @override
  String get timeZoneNoResults => 'No time zones match that search.';

  @override
  String get timeZoneDefaulted =>
      'We couldn\'t read your device\'s time zone, so we chose UTC. You can change it.';

  @override
  String get profileContinue => 'Save and continue';

  @override
  String get profileSavingLabel => 'Saving…';

  @override
  String get profileSaveFailed =>
      'We couldn\'t save your profile. Your entries are safe. Try again.';

  @override
  String get profileNameRequired => 'Enter the name friends will see.';

  @override
  String get shadowTitle => 'Meet your shadow';

  @override
  String get shadowHeadline => 'Give it a name and a voice.';

  @override
  String get shadowBody =>
      'Your shadow speaks in your voice, but it always tells people it\'s an agent.';

  @override
  String get shadowCardSemantics => 'A blank name card, waiting for a name.';

  @override
  String get shadowNameLabel => 'Shadow name';

  @override
  String get shadowNameHint => 'e.g. Sable';

  @override
  String shadowNameCounter(int count) {
    return '$count/40';
  }

  @override
  String get shadowNameTooLong => 'Keep the name to 40 characters or fewer.';

  @override
  String get shadowNameRequired => 'Give your shadow a name.';

  @override
  String get toneLabel => 'Voice';

  @override
  String get tonePlain => 'Plain';

  @override
  String get tonePlainBody => 'Direct, clear, and brief.';

  @override
  String get toneWarm => 'Warm';

  @override
  String get toneWarmBody => 'Friendly and close, like a good neighbour.';

  @override
  String get toneFormal => 'Formal';

  @override
  String get toneFormalBody => 'Measured and precise.';

  @override
  String get previewLabel => 'Preview';

  @override
  String get previewAgentLabel => 'Shadow';

  @override
  String get previewLoadingLabel => 'Writing a preview…';

  @override
  String get previewNotGenerated =>
      'This is a fixed example, not generated by your shadow yet.';

  @override
  String get shadowDefaultRules =>
      'Under your default rules, your shadow can message and make plans, asks before spending, and won\'t share your data.';

  @override
  String get previewPlainFallback =>
      'I can make that work. I\'ll check the details with you first.';

  @override
  String get previewWarmFallback =>
      'That sounds lovely — I\'d be glad to help set it up. I\'ll check the details with you first.';

  @override
  String get previewFormalFallback =>
      'I am able to arrange this. I will confirm the details with you before proceeding.';

  @override
  String get shadowContinue => 'Finish setup';

  @override
  String get shadowSavingLabel => 'Saving your shadow…';

  @override
  String get shadowSaveFailed =>
      'We couldn\'t save your shadow. Your entries are safe. Try again.';

  @override
  String get shadowSettingsFailed =>
      'We couldn\'t load your shadow. Your defaults are ready. You can still continue.';

  @override
  String homeGreeting(String name) {
    return 'Welcome back, $name';
  }

  @override
  String get homeGreetingFallback => 'Welcome back';

  @override
  String get homeSubtitle => 'Here is what needs you now.';

  @override
  String get homeInviteAction => 'Invite a friend';

  @override
  String get homeDecisionLabel => 'Needs your decision';

  @override
  String get homeDecisionDetail =>
      'Open the conversation to review the details.';

  @override
  String homeDecisionExpires(String when) {
    return 'Expires $when';
  }

  @override
  String homeReviewApprovals(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Review approvals ($count)',
      one: 'Review approvals',
    );
    return '$_temp0';
  }

  @override
  String get homeThreadsHeading => 'Active threads';

  @override
  String get homeThreadsAll => 'All conversations';

  @override
  String get homeThreadsEmpty => 'No conversation in the last seven days.';

  @override
  String get homeThreadsFriends => 'See your friends';

  @override
  String get homeApprovalsError =>
      'Approvals could not load. Check your connection and try again.';

  @override
  String get homeThreadsError =>
      'Active threads could not load. Check your connection and try again.';

  @override
  String get homeGenericError =>
      'We couldn\'t load your home. Check your connection and try again.';

  @override
  String get conversationsTitle => 'Conversations';

  @override
  String get conversationsSubtitle =>
      'Every conversation your shadow is part of, in one place.';

  @override
  String get conversationsSearchLabel => 'Search conversations';

  @override
  String get conversationsSearchPlaceholder => 'Search by friend or message';

  @override
  String get conversationsClearSearch => 'Clear search';

  @override
  String get conversationsFiltersLabel => 'Filter conversations';

  @override
  String get conversationsTabActive => 'Active';

  @override
  String get conversationsTabWaiting => 'Waiting';

  @override
  String get conversationsTabClosed => 'Closed';

  @override
  String get conversationsEmptyIllustrationAlt =>
      'Two blank message cards with an empty gap between them';

  @override
  String get conversationsNoMatchTitle => 'No conversation matches.';

  @override
  String get conversationsNoMatchBody => 'Try a different search or filter.';

  @override
  String get conversationsNoMatchAction => 'Clear filters';

  @override
  String get conversationsError =>
      'Conversations could not load. Check your connection and try again.';

  @override
  String get conversationsGenericError =>
      'We couldn\'t load your conversations. Check your connection and try again.';

  @override
  String get conversationsLoading => 'Loading conversations';

  @override
  String get threadFallbackName => 'A friend';

  @override
  String get threadNoMessage => 'No messages yet.';

  @override
  String get threadStatusWaiting => 'Waiting on you';

  @override
  String get threadStatusActive => 'In progress';

  @override
  String get threadStatusPaused => 'Paused';

  @override
  String get threadStatusClosed => 'Closed';

  @override
  String timeInMinutes(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'in $count minutes',
      one: 'in 1 minute',
    );
    return '$_temp0';
  }

  @override
  String timeInHours(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'in $count hours',
      one: 'in 1 hour',
    );
    return '$_temp0';
  }

  @override
  String timeInDays(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'in $count days',
      one: 'in 1 day',
    );
    return '$_temp0';
  }

  @override
  String get timeJustNow => 'Just now';

  @override
  String timeMinutesAgo(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count minutes ago',
      one: '1 minute ago',
    );
    return '$_temp0';
  }

  @override
  String timeHoursAgo(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count hours ago',
      one: '1 hour ago',
    );
    return '$_temp0';
  }

  @override
  String timeDaysAgo(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count days ago',
      one: '1 day ago',
    );
    return '$_temp0';
  }
}
