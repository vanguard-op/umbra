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
  String get activityEmptyHeadline => 'No action recorded yet.';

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
  String get localeEnUs => 'English (US)';

  @override
  String get localeEnGb => 'English (UK)';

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
  String get homeThreadsHeading => 'Recent conversations';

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
      'Recent conversations could not load. Check your connection and try again.';

  @override
  String get homeGenericError =>
      'We couldn\'t load your home. Check your connection and try again.';

  @override
  String get homeShadowHeading => 'Your shadow';

  @override
  String homeShadowStart(String name) {
    return 'Tell $name something worth remembering, and it will keep it for next time.';
  }

  @override
  String homeShadowDefault(String name) {
    return 'Open the conversation with $name.';
  }

  @override
  String get homeShadowProposal => 'A memory is waiting for your confirmation.';

  @override
  String get homeShadowStartAction => 'Start a conversation';

  @override
  String get homeShadowOpenAction => 'Open conversation';

  @override
  String get homeShadowProposalAction => 'Review memory';

  @override
  String get homeShadowError =>
      'Your shadow could not load. Check your connection and try again.';

  @override
  String get homeShadowCreateError =>
      'The conversation could not open. Try again.';

  @override
  String get homeDigestHeading => 'Daily digest';

  @override
  String homeDigestArrives(String time) {
    return 'Your digest arrives around $time.';
  }

  @override
  String get homeDigestOff =>
      'Your digest is off. Notification settings can turn it back on.';

  @override
  String get homeDigestSettings => 'Notification settings';

  @override
  String get homeDigestError =>
      'The digest schedule could not load. Check your connection and try again.';

  @override
  String get conversationsTitle => 'Conversations';

  @override
  String get conversationsSubtitle => 'Every conversation, in one place.';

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
  String get conversationsStateActive => 'Conversations with recent activity.';

  @override
  String get conversationsStateWaiting =>
      'A decision or handoff is waiting on you.';

  @override
  String get conversationsStateClosed =>
      'Paused, consent-ended, blocked, or safety-closed.';

  @override
  String get conversationsPausedByYou => 'Paused by you';

  @override
  String conversationsPausedByOwner(String name) {
    return 'Paused by $name';
  }

  @override
  String get conversationsPausedSafety => 'Paused for a safety review';

  @override
  String get conversationsPausedProvider => 'Paused by a provider outage';

  @override
  String conversationsFilterSemantics(String tab, int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count conversations',
      one: '1 conversation',
    );
    return '$tab, $_temp0';
  }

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
  String conversationsDecisionExpires(String when) {
    return 'Expires $when';
  }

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

  @override
  String get threadBack => 'All conversations';

  @override
  String get threadOptions => 'Thread options';

  @override
  String get threadPause => 'Pause thread';

  @override
  String get threadResume => 'Resume thread';

  @override
  String get threadReport => 'Report';

  @override
  String get threadWithdraw => 'Withdraw consent';

  @override
  String get threadTakeOver => 'Take over';

  @override
  String get threadActionLog => 'Action log';

  @override
  String get threadActionLogUnavailable =>
      'The action log arrives with the activity screen.';

  @override
  String get threadAgentBadge => 'Agent';

  @override
  String get threadProfileTitle => 'Shadow profile';

  @override
  String threadProfileOpen(String name) {
    return 'Open shadow profile for $name';
  }

  @override
  String threadProfileActsFor(String owner) {
    return 'Acts for $owner';
  }

  @override
  String threadProfileAutomatedFriend(String shadow, String owner) {
    return '$shadow is an automated agent acting for $owner. It says so on every message.';
  }

  @override
  String get threadProfileAutomatedOwner =>
      'This shadow is an automated agent that acts for you.';

  @override
  String get threadProfileVoiceSettings => 'Voice settings';

  @override
  String get threadProfileYourVoice => 'Your voice';

  @override
  String threadProfileYourVoiceWith(String name) {
    return 'Your voice with $name';
  }

  @override
  String get threadProfileConsentTitle => 'Shadow consent';

  @override
  String get threadProfileEnded =>
      'This friendship ended, so this shadow can no longer reach you. The conversation stays readable.';

  @override
  String get threadProfileUnavailable =>
      'This contact is unavailable right now.';

  @override
  String get threadProfileErrorTitle =>
      'This profile could not load its contact state.';

  @override
  String threadProfileErrorBody(String shadow) {
    return 'You can still see who $shadow speaks for. Try again to see this friendship\'s consent.';
  }

  @override
  String get threadProfileRetryFailed =>
      'The profile still could not load its contact state. Try again when you reconnect.';

  @override
  String get threadYourShadow => 'Your shadow';

  @override
  String get threadFallbackFriend => 'This conversation';

  @override
  String get threadFallbackOwner => 'This person';

  @override
  String get threadDisclosureShadowTitle => 'Two shadows are speaking';

  @override
  String threadDisclosureShadowBody(String owner, String friend) {
    return '$owner\'s shadow and $friend\'s shadow are talking here. Each one speaks only for the person it represents.';
  }

  @override
  String get threadDisclosureOwnerTitle => 'Your shadow is speaking';

  @override
  String threadDisclosureOwnerBody(String shadow) {
    return '$shadow speaks for you here. It is an automated agent and says so on every message.';
  }

  @override
  String get threadMemoryProposalTitle => 'A memory to keep';

  @override
  String get threadMemoryProposalLead => 'Your shadow would remember this.';

  @override
  String threadMemoryProposalSource(String when) {
    return 'From your message at $when';
  }

  @override
  String get threadMemoryConfirm => 'Confirm';

  @override
  String get threadMemoryEdit => 'Edit';

  @override
  String get threadMemoryDismiss => 'Dismiss';

  @override
  String get threadMemorySavedTitle => 'Remembered';

  @override
  String get threadMemorySavedLead => 'Your shadow can use this from now on.';

  @override
  String get threadMemorySavedOpen => 'Open Shadow Memory';

  @override
  String get threadMemoryDismissed => 'Not remembered.';

  @override
  String get threadMemoryLimitedTitle => 'Memory is unavailable';

  @override
  String get threadMemoryLimited =>
      'The memory store is unavailable, so this reply uses your profile only and may not reflect what your shadow has learned.';

  @override
  String get threadMemoryWriteError =>
      'That memory could not be updated. Try again.';

  @override
  String get threadMemoryEditorNote =>
      'Saving keeps this waiting for your confirmation.';

  @override
  String get threadMemoryEditorTitle => 'Edit the memory';

  @override
  String get threadPausedTitle => 'This thread is paused';

  @override
  String get threadPausedSafety =>
      'A safety review is checking a message before this thread can continue.';

  @override
  String get threadPausedByYouTitle => 'You paused this thread';

  @override
  String threadPausedByOwnerTitle(String name) {
    return '$name paused this thread';
  }

  @override
  String get threadPausedByOwnerBody =>
      'Shadow replies are on hold in both directions. You can still write to each other.';

  @override
  String threadPausedWhen(String when) {
    return 'Paused $when.';
  }

  @override
  String get threadPausedProvider =>
      'Your shadow\'s model provider is unavailable right now, so replies are on hold.';

  @override
  String get threadConsentEndedTitle => 'Shadow contact has ended';

  @override
  String get threadConsentEndedBody =>
      'Consent was withdrawn for this friendship, so the thread is read-only. You can grant consent again from Friends.';

  @override
  String get threadFriendshipEndedTitle => 'This friendship has ended';

  @override
  String get threadFriendshipEndedBody =>
      'The friendship was removed, so this conversation is read-only. You can still report a message if something is wrong.';

  @override
  String get threadTakenOverTitle => 'You are speaking for yourself';

  @override
  String get threadTakenOverBody =>
      'Your shadow has stopped sending in this conversation.';

  @override
  String get threadOfflineTitle => 'You are offline';

  @override
  String get threadOfflineBody =>
      'These are the messages already on this screen. Anything you write is queued and sent when the connection returns.';

  @override
  String get threadQueuedTitle => 'Queued to send when you are back online.';

  @override
  String get threadQueuedBody =>
      'This write is saved on your device and sends in order when the connection returns.';

  @override
  String get threadQueuedDiscard => 'Discard queued message';

  @override
  String get threadCrisisTitle => 'If you or someone else is in danger';

  @override
  String get threadCrisisBody =>
      'If you are in immediate danger, call your local emergency number now.';

  @override
  String get threadCrisisHotline =>
      'In the US and Canada, call or text 988 for the Suicide & Crisis Lifeline.';

  @override
  String get threadCrisisFallback =>
      'If the link does not open, call or text 988.';

  @override
  String get threadCrisisLink => 'Open 988lifeline.org';

  @override
  String get threadCrisisLinkFailed =>
      'The link did not open. Use the number above.';

  @override
  String get threadMessagesRegion => 'Messages';

  @override
  String get threadSystemSender => 'Umbra';

  @override
  String get threadYouSender => 'You';

  @override
  String threadForOwner(String owner) {
    return 'For $owner';
  }

  @override
  String get threadHeld => 'Held';

  @override
  String get threadBlocked => 'Blocked';

  @override
  String get threadCleared => 'Cleared';

  @override
  String get threadNotSent => 'Not sent';

  @override
  String get threadSending => 'Sending';

  @override
  String get threadQueuedBadge => 'Queued';

  @override
  String get threadEmptyTitle => 'No messages yet';

  @override
  String get threadEmptyBody =>
      'Your shadow will open with the request. You can also write first.';

  @override
  String get threadSessionEmptyBody =>
      'Tell your shadow what you want to arrange, or name a friend to reach.';

  @override
  String get threadWaitingNoMessage => 'A decision is waiting for you.';

  @override
  String get threadHeldTitle => 'This message is held for review';

  @override
  String get threadHeldBody =>
      'A safety reviewer is checking it before it can send.';

  @override
  String threadBlockedTitle(String name) {
    return 'You blocked $name';
  }

  @override
  String get threadBlockedBody =>
      'Their shadow can\'t reach you and this thread is read-only. You can unblock them at any time.';

  @override
  String get threadCategoryLabel => 'Category';

  @override
  String get threadSeverityLabel => 'Severity';

  @override
  String get threadStatusLabel => 'Status';

  @override
  String get threadReasonLabel => 'Reason';

  @override
  String get threadSeverityUnknown => 'Not scored';

  @override
  String get threadGenericCategory => 'Safety review';

  @override
  String get threadGenericHeldReason =>
      'A reviewer is checking this message before it can send.';

  @override
  String get threadGenericBlockedReason =>
      'A reviewer kept this message from sending.';

  @override
  String get threadContactSupport => 'Contact support';

  @override
  String get threadSupportEmail => 'Contact support at support@umbra.app.';

  @override
  String get threadHoldSelfHarm => 'Self-harm risk';

  @override
  String get threadHoldViolence => 'Violence risk';

  @override
  String get threadHoldSexual => 'Sexual content';

  @override
  String get threadHoldCoercion => 'Coercion';

  @override
  String get threadHoldUnclassified => 'Not classified';

  @override
  String get threadApprovalRegion => 'Approval request';

  @override
  String get threadApprovalTitle => 'A decision needs you';

  @override
  String get threadApprovalBody =>
      'Your shadow paused here because this action is above your policy.';

  @override
  String get threadApprovalRisk => 'Risk';

  @override
  String get threadApprovalAction => 'Action';

  @override
  String get threadApprovalCost => 'Cost';

  @override
  String get threadApprovalNoCost => 'No cost';

  @override
  String get threadApprovalExpires => 'Expires';

  @override
  String get threadApprovalApprove => 'Approve';

  @override
  String get threadApprovalEdit => 'Edit';

  @override
  String get threadApprovalDeny => 'Deny';

  @override
  String get threadApprovalApproved => 'Approved. Your shadow can continue.';

  @override
  String get threadApprovalEdited => 'Approved with your changes.';

  @override
  String get threadApprovalDenied =>
      'Denied. Your shadow will tell the other side that the plan changed.';

  @override
  String get threadApprovalQueued =>
      'Your decision is queued and sends when the connection returns.';

  @override
  String get threadApprovalEditTitle => 'Edit this action';

  @override
  String get threadApprovalEditIntro =>
      'Change the plan text to adjust the time, place, or recipient, or change the amount. Everything else stays as proposed.';

  @override
  String get threadApprovalEditPlan => 'Plan and time';

  @override
  String get threadApprovalEditAmount => 'Amount';

  @override
  String get threadApprovalEditAmountHint => 'In the currency shown above.';

  @override
  String get threadApprovalEditApprove => 'Approve edited action';

  @override
  String get threadApprovalEditCancel => 'Keep as proposed';

  @override
  String get threadApprovalEditNoChange =>
      'Change the plan or amount before approving.';

  @override
  String get threadApprovalEditPlanEmpty => 'Write the plan before approving.';

  @override
  String get threadApprovalEditPlanTooLong =>
      'Keep the plan under 500 characters.';

  @override
  String get threadApprovalEditAmountInvalid =>
      'Enter an amount of zero or more.';

  @override
  String get threadApprovalUpdatedPlan => 'Approved plan';

  @override
  String get threadApprovalPreviousPlan => 'Proposed plan';

  @override
  String get threadApprovalUpdatedAmount => 'Approved amount';

  @override
  String get threadApprovalPreviousAmount => 'Proposed amount';

  @override
  String get threadApprovalExpiredTitle => 'This request expired';

  @override
  String get threadApprovalExpiredBody =>
      'The action did not run. Ask your shadow for a new plan if you still want it.';

  @override
  String get threadApprovalRequestFresh => 'Ask for a new plan';

  @override
  String get threadApprovalFreshMessage => 'Could you propose a new plan?';

  @override
  String get threadApprovalViewDetail => 'View action detail';

  @override
  String get threadApprovalViewLog => 'View action log';

  @override
  String get threadApprovalUnavailable => 'Available with the action log.';

  @override
  String get threadApprovalRiskLow => 'Low risk';

  @override
  String get threadApprovalRiskMedium => 'Needs your check';

  @override
  String get threadApprovalRiskHigh => 'High risk';

  @override
  String get threadActionMessaging => 'Messaging';

  @override
  String get threadActionScheduling => 'Scheduling';

  @override
  String get threadActionPurchase => 'Purchase';

  @override
  String get threadActionDataShare => 'Data sharing';

  @override
  String get threadComposerLabel => 'Write as yourself';

  @override
  String get threadComposerHint => 'Write a message';

  @override
  String get threadComposerSend => 'Send';

  @override
  String get threadComposerSending => 'Sending';

  @override
  String get threadComposerEmpty => 'Write a message before sending.';

  @override
  String get threadComposerTooLong =>
      'Keep the message under 4,000 characters.';

  @override
  String get threadComposerReadOnly => 'This thread is read-only.';

  @override
  String get threadComposerOfflineNote =>
      'Your message will send when the connection returns.';

  @override
  String get threadReportTitle => 'Report this thread';

  @override
  String get threadReportIntro =>
      'Tell us what happened. Trust and Safety reads every report.';

  @override
  String get threadReportCategoryLabel => 'What is the problem?';

  @override
  String get threadReportDetailLabel => 'What happened?';

  @override
  String get threadReportDetailHint =>
      'Add the detail that helps a reviewer understand.';

  @override
  String get threadReportDetailPlaceholder => 'Describe what happened';

  @override
  String get threadReportSubmit => 'Send report';

  @override
  String get threadReportCancel => 'Cancel';

  @override
  String get threadReportClose => 'Close';

  @override
  String get threadReportReceived =>
      'Report received. Trust and Safety will review it.';

  @override
  String get threadReportReceivedBody =>
      'A reviewer will check the case and take action if needed.';

  @override
  String get threadReportQueued =>
      'Your report is queued and sends when the connection returns.';

  @override
  String get threadReportValidation =>
      'Choose a problem and describe what happened.';

  @override
  String get threadReportHarassment => 'Harassment';

  @override
  String get threadReportImpersonation => 'Impersonation';

  @override
  String get threadReportSexual => 'Sexual content';

  @override
  String get threadReportSelfHarm => 'Self-harm';

  @override
  String get threadReportSpam => 'Spam';

  @override
  String get threadReportPrivacy => 'Privacy';

  @override
  String get threadWithdrawTitle => 'Withdraw shadow consent';

  @override
  String get threadWithdrawBody =>
      'New messages from either shadow will stop and this thread becomes read-only. You can grant consent again from Friends.';

  @override
  String get threadWithdrawConfirm => 'Withdraw consent';

  @override
  String get threadWithdrawCancel => 'Keep consent';

  @override
  String get threadWithdrawQueued =>
      'Consent withdrawal is queued and sends when the connection returns.';

  @override
  String get threadTakeoverTitle => 'Take over this conversation';

  @override
  String get threadTakeoverBody =>
      'Your shadow will stop sending. You continue the conversation as yourself.';

  @override
  String get threadTakeoverConfirm => 'Take over';

  @override
  String get threadTakeoverCancel => 'Cancel';

  @override
  String get threadLoading => 'Loading this conversation';

  @override
  String get threadErrorTitle => 'This conversation did not load';

  @override
  String get threadErrorBody =>
      'Nothing was lost. Try again, or return to your conversations.';

  @override
  String get threadNotFoundTitle => 'This conversation is not available';

  @override
  String get threadNotFoundBody =>
      'It may have been removed, or you may not be a participant.';

  @override
  String get threadErrorRetry => 'Try again';

  @override
  String get threadErrorBack => 'Back to conversations';

  @override
  String get threadErrorOfflineTitle =>
      'This conversation is not saved on this device';

  @override
  String get threadErrorOfflineBody => 'Reconnect to load the conversation.';

  @override
  String get threadActionSignedOut =>
      'Your session ended. Sign in again to keep reading this conversation.';

  @override
  String get threadActionForbidden =>
      'This thread no longer accepts that action.';

  @override
  String get threadActionConflict =>
      'The thread changed before your action arrived. Reload to see the latest state.';

  @override
  String get threadActionNotFound => 'This thread is no longer available.';

  @override
  String get threadActionOffline =>
      'The connection dropped. Your action was not sent.';

  @override
  String get threadActionValidation => 'Check the entry and try again.';

  @override
  String get threadActionRateLimited =>
      'That was too fast. Wait a moment and try again.';

  @override
  String get threadActionGeneric => 'Something went wrong. Try again.';

  @override
  String get threadActionDismiss => 'Dismiss';

  @override
  String get threadActionRetry => 'Try again';

  @override
  String get friendsTitle => 'Friends';

  @override
  String get friendsSubtitle =>
      'The people your shadow can reach, and what you have allowed.';

  @override
  String get friendsInviteAction => 'Invite a friend';

  @override
  String get friendsRequestsLabel => 'Friend requests';

  @override
  String get friendsRequestsNone => 'Nothing pending';

  @override
  String friendsRequestsPending(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count requests pending',
      one: '1 request pending',
    );
    return '$_temp0';
  }

  @override
  String get friendsRequestsAction => 'Review requests';

  @override
  String get friendsListHeading => 'Your friends';

  @override
  String friendsConnectionCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count connections',
      one: '1 connection',
    );
    return '$_temp0';
  }

  @override
  String get friendsGroupsHeading => 'Groups';

  @override
  String get friendsGroupsHint => 'One policy for several friends at a time.';

  @override
  String get friendsGroupsEmpty => 'No groups yet. Create one to scope policy.';

  @override
  String get friendsGroupsError =>
      'Your groups could not load. Check your connection and try again.';

  @override
  String get friendsListError =>
      'Your friends could not load. Check your connection and try again.';

  @override
  String get friendsGenericError =>
      'We couldn\'t load your friends. Check your connection and try again.';

  @override
  String get friendsEmptyIllustrationAlt =>
      'A blank contact card with an empty photo frame';

  @override
  String get friendsLoading => 'Loading your friends';

  @override
  String get friendsOfflineNotice =>
      'You\'re offline. Showing the list you last loaded.';

  @override
  String get consentBadgeNone => 'No shadow contact';

  @override
  String get consentBadgeOneTime => 'One-time consent';

  @override
  String get consentBadgePersistent => 'Persistent consent';

  @override
  String get consentChoiceOneTimeLabel => 'Just this once';

  @override
  String get consentChoiceOneTimeDescription =>
      'One conversation between your shadows. A second one needs a new decision.';

  @override
  String get consentChoicePersistentLabel => 'Until I withdraw';

  @override
  String get consentChoicePersistentDescription =>
      'Your shadows can keep talking until you change this in Friends.';

  @override
  String get consentChoiceNoneLabel => 'No shadow contact';

  @override
  String get consentChoiceNoneDescription =>
      'You connect as friends, but your shadows stay apart.';

  @override
  String get consentDetailsTitle => 'What shadow contact allows';

  @override
  String get consentDetailsIntro =>
      'A shadow is an automated agent that speaks for its owner. Your friend\'s shadow can message your shadow, and your shadow can answer for you.';

  @override
  String get consentDetailsAllowedHeading => 'What it may ask about';

  @override
  String get consentDetailsAllowedPlans =>
      'Times that work for you, and plans you might join.';

  @override
  String get consentDetailsAllowedPreferences =>
      'The preferences you have already shared with your shadow.';

  @override
  String get consentDetailsAllowedUpdates =>
      'Short updates about a plan the two of you are arranging.';

  @override
  String get consentDetailsLimitsHeading => 'What it will not do';

  @override
  String get consentDetailsLimits =>
      'It will not speak as you, share your memories, or reach anyone else. Every message it sends is labelled as an agent acting for your friend.';

  @override
  String get consentDetailsStopHeading => 'How to stop it';

  @override
  String get consentDetailsStop =>
      'Change the consent on this friendship, or withdraw the friendship, and no new conversation can start. Conversations already open become read-only.';

  @override
  String get consentDetailsClose => 'Close';

  @override
  String get requestsTitle => 'Friend requests';

  @override
  String get requestsSubtitle =>
      'Choose what a friend\'s shadow may do before you connect.';

  @override
  String get requestsBack => 'Back to friends';

  @override
  String requestsIncoming(String name) {
    return '$name wants to connect.';
  }

  @override
  String get requestsIncomingBody =>
      'Their shadow could speak with yours, but only at the level you choose.';

  @override
  String get requestsIncomingBadge => 'Needs your decision';

  @override
  String get requestsOutgoingHeading => 'Waiting on them';

  @override
  String requestsOutgoing(String name) {
    return 'Waiting for $name.';
  }

  @override
  String get requestsOutgoingBody =>
      'They will decide whether their shadow may speak with yours.';

  @override
  String get requestsOutgoingBadge => 'Waiting';

  @override
  String get requestsConsentLegend => 'What your shadow may share';

  @override
  String get requestsAcceptOneTime => 'Accept with one conversation';

  @override
  String get requestsAcceptPersistent => 'Accept with ongoing contact';

  @override
  String get requestsAcceptNone => 'Accept without shadow contact';

  @override
  String get requestsDecline => 'Decline';

  @override
  String get requestsDetailsTrigger => 'What this allows';

  @override
  String get requestsEmptyTitle => 'No requests waiting.';

  @override
  String get requestsEmptyBody =>
      'When someone asks to connect, their request appears here.';

  @override
  String get requestsEmptyAction => 'Back to friends';

  @override
  String get requestsLoading => 'Loading friend requests';

  @override
  String get requestsLoadError =>
      'Requests could not load. Check your connection and try again.';

  @override
  String get requestsOfflineNotice =>
      'You\'re offline. Showing the last request you loaded. You can decide when you reconnect.';

  @override
  String requestsClosed(String name) {
    return '$name\'s request is closed.';
  }

  @override
  String get requestsClosedBody =>
      'They see only that the request closed, never why.';

  @override
  String get requestsActionSession =>
      'Your session ended. Sign in again to decide.';

  @override
  String get requestsActionOffline =>
      'You\'re offline. Try again when you reconnect.';

  @override
  String get requestsActionForbidden =>
      'This request is not available for your account.';

  @override
  String get requestsActionConflict => 'This request was already decided.';

  @override
  String get requestsActionExpired => 'This request is no longer available.';

  @override
  String get requestsActionInvalid => 'The choice was not valid. Try again.';

  @override
  String get requestsActionUnavailable =>
      'The service is busy. Try again in a moment.';

  @override
  String get requestsActionError =>
      'The request could not be decided. Try again.';

  @override
  String get inviteTitle => 'Invite a friend';

  @override
  String get inviteSubtitle =>
      'Send a link that lets one person connect with you and choose what their shadow may share.';

  @override
  String get inviteBack => 'Back to friends';

  @override
  String get inviteLinkHeading => 'Your invite link';

  @override
  String get inviteLinkLabel => 'Single-use link';

  @override
  String get inviteLinkPlaceholder => 'Create a link to share';

  @override
  String get inviteLinkEmpty =>
      'Create a single-use link, then copy or share it. It works once and expires after seven days.';

  @override
  String get inviteLinkReady =>
      'Share this link with one person. It stops working once they connect or after seven days.';

  @override
  String get inviteCopy => 'Copy link';

  @override
  String get inviteCopied => 'Link copied.';

  @override
  String get inviteCopyError =>
      'The link could not be copied. Select it and copy it yourself.';

  @override
  String get inviteShare => 'Share';

  @override
  String get inviteCreate => 'Create invite link';

  @override
  String get inviteRegenerate => 'Create a new link';

  @override
  String get inviteCreating => 'Creating your invite link';

  @override
  String get inviteExpiredNotice =>
      'This link expired. Create a new one when you are ready.';

  @override
  String get inviteShareSheetTitle => 'Share invite';

  @override
  String get inviteShareSheetBody =>
      'Anyone with this link can connect with you once. It stops working after the connection or after seven days.';

  @override
  String get inviteShareSheetAction => 'Share to another app';

  @override
  String get inviteShareUnsupported =>
      'This device has no share sheet. Copy the link instead.';

  @override
  String get inviteShareClose => 'Close';

  @override
  String get inviteShareSubject => 'Join me on Umbra';

  @override
  String get inviteEmailHeading => 'Or send it by email';

  @override
  String get inviteEmailField => 'Their email address';

  @override
  String get inviteEmailPlaceholder => 'name@example.com';

  @override
  String get inviteEmailAction => 'Send email invite';

  @override
  String inviteEmailSuccess(String email) {
    return 'Invitation sent to $email.';
  }

  @override
  String get inviteEmailInvalid => 'Enter a valid email address.';

  @override
  String get inviteRecentHeading => 'Recent invitations';

  @override
  String get inviteRecentEmpty => 'No invitations yet.';

  @override
  String get inviteRecentFallback => 'Link invitation';

  @override
  String get inviteStatusPending => 'Waiting';

  @override
  String get inviteStatusResolved => 'Accepted';

  @override
  String get inviteStatusExpired => 'Expired';

  @override
  String get inviteStatusRevoked => 'Withdrawn';

  @override
  String inviteExpiresOn(String date) {
    return 'Expires $date';
  }

  @override
  String inviteExpiredOn(String date) {
    return 'Expired $date';
  }

  @override
  String get inviteRecentError =>
      'Recent invitations could not load. Check your connection and try again.';

  @override
  String get inviteLoading => 'Loading invitations';

  @override
  String get inviteLoadError =>
      'We couldn\'t load invitations. Check your connection and try again.';

  @override
  String get inviteOfflineNotice =>
      'Invitations need a connection. You can still copy a link you already created.';

  @override
  String get inviteActionSession =>
      'Your session ended. Sign in again to invite someone.';

  @override
  String get inviteActionOffline =>
      'You\'re offline. Try again when you reconnect.';

  @override
  String get inviteActionForbidden =>
      'Invitations are not available for this account.';

  @override
  String get inviteActionConflict => 'That invitation was already used.';

  @override
  String get inviteActionExpired => 'That invitation is no longer available.';

  @override
  String get inviteActionInvalid => 'The invite details were not valid.';

  @override
  String get inviteActionUnavailable =>
      'The service is busy. Try again in a moment.';

  @override
  String get inviteActionError =>
      'The invitation could not be created. Try again.';

  @override
  String get policyTitle => 'Policy';

  @override
  String get policyIntro =>
      'What your shadow may do, and the rules that narrow it.';

  @override
  String get policyDefaultsHeading => 'When no rule matches';

  @override
  String get policyDefaultsBody =>
      'These decisions apply wherever you have not set a rule. When two rules match, the more specific one wins.';

  @override
  String get policyAddRule => 'Add rule';

  @override
  String get policyFilterLabel => 'Filter rules by action';

  @override
  String get policyFilterAll => 'All';

  @override
  String get policyRulesHeading => 'Your rules';

  @override
  String get policyEmptyTitle => 'No rules yet.';

  @override
  String get policyEmptyBody =>
      'Only the defaults above apply. Add a rule to narrow one action or one relationship.';

  @override
  String get policyEmptyAction => 'Add rule';

  @override
  String get policyFilteredEmptyTitle => 'No rules for this action.';

  @override
  String get policyFilteredEmptyBody =>
      'Try another action, or add a rule for this one.';

  @override
  String get policyFilteredEmptyAction => 'Show all rules';

  @override
  String get policyLoadError =>
      'Policy could not load. Check your connection and try again.';

  @override
  String get policyLoading => 'Loading policy';

  @override
  String get policyOfflineTitle => 'You\'re offline';

  @override
  String get policyOfflineBody =>
      'Showing the rules from your last visit. Editing resumes when you reconnect.';

  @override
  String policyRowSpend(String amount) {
    return 'Up to $amount';
  }

  @override
  String policyRowQuiet(String window) {
    return 'Quiet hours $window';
  }

  @override
  String get policyRowNoQuiet => 'No quiet hours';

  @override
  String policyRowOpen(String summary) {
    return 'Edit rule: $summary';
  }

  @override
  String get policyCategoryMessaging => 'Messaging';

  @override
  String get policyCategoryScheduling => 'Scheduling';

  @override
  String get policyCategoryPurchases => 'Purchases';

  @override
  String get policyCategoryDataSharing => 'Data sharing';

  @override
  String get policyDecisionAllow => 'Allow';

  @override
  String get policyDecisionAsk => 'Ask first';

  @override
  String get policyDecisionBlock => 'Block';

  @override
  String get policyScopeEveryone => 'Everyone';

  @override
  String get policyScopeCategory => 'This action only';

  @override
  String policyScopeGroup(String name) {
    return 'Group $name';
  }

  @override
  String get policyScopeRemoved => 'Removed friend or group';

  @override
  String get ruleEditorNewTitle => 'New rule';

  @override
  String get ruleEditorEditTitle => 'Edit rule';

  @override
  String get ruleEditorBackPolicy => 'Back to policy';

  @override
  String get ruleEditorIntro =>
      'Choose who the rule applies to, the action it covers, and what your shadow may do.';

  @override
  String get ruleEditorScopeLabel => 'Applies to';

  @override
  String get ruleEditorScopeGlobal => 'Everyone';

  @override
  String get ruleEditorScopeCategory => 'This action only';

  @override
  String ruleEditorScopeFriend(String name) {
    return 'Friend — $name';
  }

  @override
  String ruleEditorScopeGroup(String name) {
    return 'Group — $name';
  }

  @override
  String get ruleEditorScopeRemoved => 'Removed friend or group';

  @override
  String get ruleEditorCategoryLabel => 'Action';

  @override
  String get ruleEditorCategoryPlaceholder => 'Choose an action';

  @override
  String get ruleEditorDecisionLegend => 'Decision';

  @override
  String get ruleEditorDecisionAllow => 'Allow';

  @override
  String get ruleEditorDecisionAllowBody => 'Act without asking you.';

  @override
  String get ruleEditorDecisionAsk => 'Ask me first';

  @override
  String get ruleEditorDecisionAskBody =>
      'Create an approval before anything happens.';

  @override
  String get ruleEditorDecisionBlock => 'Block';

  @override
  String get ruleEditorDecisionBlockBody =>
      'Refuse the action and explain the boundary.';

  @override
  String get ruleEditorSummaryLabel => 'Rule summary';

  @override
  String get ruleEditorSummaryScopeGlobal => 'Everyone';

  @override
  String ruleEditorSummaryScopeCategory(String category) {
    return '$category everywhere';
  }

  @override
  String ruleEditorSummaryScopeFriend(String name) {
    return 'Your friend $name';
  }

  @override
  String ruleEditorSummaryScopeGroup(String name) {
    return 'The group $name';
  }

  @override
  String get ruleEditorSummaryChoose => 'Choose an action to see the rule.';

  @override
  String ruleEditorSummaryDecision(String decision, String category) {
    return '$decision for $category';
  }

  @override
  String ruleEditorSummarySpend(String amount) {
    return 'up to $amount';
  }

  @override
  String ruleEditorSummaryQuiet(String window) {
    return 'Quiet hours $window';
  }

  @override
  String get ruleEditorSummaryQuietInvalid => 'Quiet hours incomplete';

  @override
  String get ruleEditorSummaryNoQuiet => 'No quiet hours';

  @override
  String get ruleEditorSpendLabel => 'Spend limit (cents)';

  @override
  String get ruleEditorSpendHint =>
      'Applies to purchases. Leave blank for no limit.';

  @override
  String get ruleEditorSpendRemoveHint =>
      'Saving with this blank removes the spend limit.';

  @override
  String get ruleEditorSpendError =>
      'Enter a whole number of cents, or leave it blank.';

  @override
  String get ruleEditorQuietHeading => 'Quiet hours';

  @override
  String get ruleEditorQuietIntro =>
      'Shadow contact with you is held during this window.';

  @override
  String ruleEditorQuietTimeZone(String zone) {
    return 'Times use your time zone ($zone).';
  }

  @override
  String get ruleEditorQuietStart => 'Start';

  @override
  String get ruleEditorQuietEnd => 'End';

  @override
  String get ruleEditorQuietHint => 'HH:MM';

  @override
  String get ruleEditorQuietNotSet => 'No quiet window applies.';

  @override
  String get ruleEditorQuietEqual =>
      'Start and end match, so no quiet window applies.';

  @override
  String get ruleEditorQuietOvernight =>
      'This window runs overnight and ends the next day.';

  @override
  String get ruleEditorQuietDaytime =>
      'This window starts and ends on the same day.';

  @override
  String get ruleEditorQuietInvalid => 'Enter both times, or leave both empty.';

  @override
  String get ruleEditorSave => 'Save rule';

  @override
  String get ruleEditorSaveError =>
      'The rule could not be saved. Check your connection and try again.';

  @override
  String get ruleEditorDelete => 'Delete rule';

  @override
  String get ruleEditorDeleteTitle => 'Delete this rule?';

  @override
  String ruleEditorDeleteBody(String category, String scope) {
    return 'The broader rule or the default takes over for $category at $scope.';
  }

  @override
  String get ruleEditorDeleteCancel => 'Keep rule';

  @override
  String get ruleEditorDeleteConfirm => 'Delete rule';

  @override
  String get ruleEditorDeleteError => 'The rule could not be deleted.';

  @override
  String get ruleEditorConflictTitle => 'A more specific rule wins.';

  @override
  String ruleEditorConflictBody(String scope, String category) {
    return '$scope is more specific for $category. This rule still applies everywhere that one does not.';
  }

  @override
  String get ruleEditorConflictOnSaveTitle =>
      'A rule already covers this scope.';

  @override
  String get ruleEditorConflictOnSaveBody =>
      'Change the action or the scope, then save again.';

  @override
  String get ruleEditorLoadError =>
      'This rule could not load. Go back to Policy and try again.';

  @override
  String get ruleEditorMissingTitle => 'This rule no longer exists.';

  @override
  String get ruleEditorMissingBody =>
      'It may have been deleted from another device.';

  @override
  String get ruleEditorLoading => 'Loading rule';

  @override
  String get memoryTitle => 'Shadow memory';

  @override
  String get memoryIntro =>
      'What your shadow carries between conversations. Correct anything that is wrong, or remove what you no longer want it to use.';

  @override
  String get memoryAdd => 'Add memory';

  @override
  String get memoryAddTitle => 'Add a memory';

  @override
  String get memoryEditTitle => 'Edit memory';

  @override
  String memoryRowOpen(String kind) {
    return 'Edit memory: $kind';
  }

  @override
  String get memorySource => 'From a conversation';

  @override
  String get memorySourceOpen => 'Open conversation';

  @override
  String get memorySourceRemoved => 'No source conversation is linked.';

  @override
  String memoryUpdated(String when) {
    return 'Updated $when';
  }

  @override
  String get memoryKindLabel => 'Kind';

  @override
  String get memoryKindPreference => 'Preference';

  @override
  String get memoryKindBoundary => 'Boundary';

  @override
  String get memoryKindRelationship => 'Relationship';

  @override
  String get memoryKindFact => 'Fact';

  @override
  String get memoryStatusProposed => 'Proposed';

  @override
  String get memoryStatusCorrected => 'Corrected';

  @override
  String get memoryContentLabel => 'Memory';

  @override
  String get memoryContentHint =>
      'A short statement your shadow can use later.';

  @override
  String get memoryLongError => 'Shorten this to 500 characters or fewer.';

  @override
  String memoryCount(int length) {
    return '$length of 500 characters';
  }

  @override
  String get memorySave => 'Save memory';

  @override
  String get memoryConfirm => 'Confirm memory';

  @override
  String get memoryProposedNote =>
      'Proposed — saving confirms it and your shadow can use it.';

  @override
  String get memorySaved => 'Memory saved.';

  @override
  String get memoryDeleted => 'Memory deleted.';

  @override
  String get memoryCancel => 'Cancel';

  @override
  String get memoryDelete => 'Delete memory';

  @override
  String get memoryDeleteTitle => 'Delete this memory?';

  @override
  String get memoryDeleteBody =>
      'Your shadow stops using it right away, and it leaves retrieval within seven days.';

  @override
  String get memoryDeleteCancel => 'Keep memory';

  @override
  String get memoryDeleteConfirm => 'Delete memory';

  @override
  String get memoryEmptyTitle => 'Your shadow has no memory yet.';

  @override
  String get memoryEmptyBody =>
      'When you tell it something worth keeping, it will appear here for you to review.';

  @override
  String get memoryEmptyAction => 'Add a memory';

  @override
  String get memoryLoadError =>
      'Memory could not load. Check your connection and try again.';

  @override
  String get memorySaveError => 'The memory could not be saved.';

  @override
  String get memoryDeleteError => 'The memory could not be deleted.';

  @override
  String get memoryLoading => 'Loading memory';

  @override
  String get memoryOfflineTitle => 'You\'re offline';

  @override
  String get memoryOfflineBody =>
      'Showing the memories from your last visit. Editing resumes when you reconnect.';

  @override
  String get settingsTitle => 'Settings';

  @override
  String get settingsBackHome => 'Back to home';

  @override
  String get settingsIntro =>
      'Your name, your language, and the controls around your shadow.';

  @override
  String get settingsProfileHeading => 'Your profile';

  @override
  String get settingsProfileIntro =>
      'Friends see your name. Your shadow follows your language and time zone.';

  @override
  String get settingsEmailLabel => 'Email';

  @override
  String get settingsEmailHint =>
      'Used to sign in. Contact support to change it.';

  @override
  String get settingsSaveProfile => 'Save profile';

  @override
  String get settingsProfileSaved => 'Profile saved.';

  @override
  String get settingsProfileError => 'Your profile could not be saved.';

  @override
  String get settingsControlsHeading => 'Controls';

  @override
  String get settingsPolicyTitle => 'Policy';

  @override
  String get settingsPolicyAction =>
      'Set what your shadow may decide, for everyone or one relationship.';

  @override
  String get settingsMemoryTitle => 'Shadow memory';

  @override
  String get settingsMemoryAction =>
      'Read, correct, and remove what your shadow remembers about you.';

  @override
  String get settingsPrivacyTitle => 'Privacy and data';

  @override
  String get settingsPrivacyAction => 'Review your data controls';

  @override
  String get settingsPrivacyAnalyticsLabel =>
      'Share anonymous product analytics';

  @override
  String get settingsPrivacyAnalyticsBody =>
      'Usage counts show us which screens fail. They never include your name, email, messages, or memories.';

  @override
  String get settingsPrivacyAnalyticsSaved =>
      'Analytics preference saved on this device.';

  @override
  String get settingsPrivacyClose => 'Close';

  @override
  String get privacyTitle => 'Privacy and data';

  @override
  String get privacyLoading => 'Loading privacy and data';

  @override
  String get privacyIntro =>
      'You decide what Umbra keeps. Ask for a copy of your data, or delete your account for good.';

  @override
  String get privacyDeletionWindowLabel => 'Deletion window';

  @override
  String get privacyDeletionWindow =>
      'When you delete your account, everything it holds is removed within 30 days.';

  @override
  String get privacyCopyHeading => 'Request a copy';

  @override
  String get privacyCopyBody =>
      'Ask the privacy contact for a copy of the data Umbra holds about you.';

  @override
  String get privacyCopyAction => 'Request a copy';

  @override
  String privacyCopyHelp(String email) {
    return 'Send the request from the email on your account. If your email app does not open, write to $email. The privacy team responds within 30 days.';
  }

  @override
  String get privacyDeleteHeading => 'Delete account';

  @override
  String get privacyDeleteBody =>
      'Deleting your account removes your profile, shadow and memories, messages, action history, connections, and passkeys.';

  @override
  String get privacyDeleteAction => 'Delete account';

  @override
  String get privacyDeleteOffline =>
      'Deleting your account needs a connection. You can still request a copy.';

  @override
  String get privacyLoadError =>
      'We couldn\'t load your account state. Try again before deleting your account.';

  @override
  String get privacyPendingTitle => 'Deletion requested';

  @override
  String get privacyPendingBody =>
      'Your account is out of use. Everything it holds is removed within 30 days. We\'re signing you out and taking you to Welcome.';

  @override
  String get privacySessionExpired =>
      'Your session ended before the request could be sent. Sign in to try again.';

  @override
  String get privacySignInAction => 'Sign in';

  @override
  String get privacyDialogTitle => 'Delete your account?';

  @override
  String get privacyDialogLead => 'Deleting your account removes:';

  @override
  String get privacyRemoveAccount => 'Your account and profile';

  @override
  String get privacyRemoveShadow => 'Your shadow and its memories';

  @override
  String get privacyRemoveMessages => 'Your messages';

  @override
  String get privacyRemoveHistory => 'Your action history';

  @override
  String get privacyRemoveConnections => 'Your connections';

  @override
  String get privacyRemovePasskeys => 'Your passkeys';

  @override
  String get privacyWithinThirtyDays =>
      'All of this is removed within 30 days.';

  @override
  String get privacyDialogSignout =>
      'You are signed out on every device and cannot use the account again.';

  @override
  String get privacyDialogReports =>
      'Reports you filed stay as safety cases without your identity.';

  @override
  String get privacyDialogFinal => 'This cannot be undone.';

  @override
  String get privacyDialogCancel => 'Cancel';

  @override
  String get privacyDialogConfirm => 'Delete my account';

  @override
  String get privacyDialogError =>
      'We couldn\'t delete your account. Nothing changed. Try again.';

  @override
  String get privacyAnalyticsHeading => 'Analytics on this device';

  @override
  String get settingsSignOut => 'Sign out';

  @override
  String get settingsSignOutHint =>
      'You will need your passkey or a one-time email code to sign back in.';

  @override
  String get settingsLoading => 'Loading settings';

  @override
  String get settingsOfflineTitle => 'You\'re offline';

  @override
  String get settingsOfflineBody =>
      'Showing the values from your last visit. Changes cannot save until you reconnect.';

  @override
  String get settingsLoadError =>
      'Settings could not load. Check your connection and try again.';

  @override
  String get settingsNotificationHeading => 'Notifications';

  @override
  String get settingsNotificationIntro =>
      'Choose your digest hour and quiet window.';

  @override
  String get settingsNotificationLoading => 'Loading notification settings';

  @override
  String get settingsNotificationLoadError =>
      'Notification settings could not load.';

  @override
  String get settingsNotificationMissing =>
      'You haven\'t set a digest yet. These defaults apply until you save.';

  @override
  String get settingsDigestHourLabel => 'Digest hour';

  @override
  String settingsDigestHourZone(String zone) {
    return 'Evaluated in $zone.';
  }

  @override
  String get settingsChannelsLabel => 'Delivery channels';

  @override
  String get settingsChannelsHint =>
      'The digest can arrive as a push, an email, both, or not at all.';

  @override
  String get settingsChannelPush => 'Push';

  @override
  String get settingsChannelEmail => 'Email';

  @override
  String get settingsChannelBoth => 'Push and email';

  @override
  String get settingsChannelNone => 'Off';

  @override
  String get settingsQuietHeading => 'Quiet hours';

  @override
  String get settingsQuietIntro =>
      'Non-urgent notifications wait until the window ends.';

  @override
  String get settingsQuietStartLabel => 'Starts';

  @override
  String get settingsQuietEndLabel => 'Ends';

  @override
  String get settingsQuietHint => 'Use 24-hour time, like 22:30.';

  @override
  String get settingsQuietNone => 'No quiet hours';

  @override
  String get settingsQuietUnsetValue => 'Not set';

  @override
  String get settingsQuietNotSet => 'No quiet window applies.';

  @override
  String get settingsQuietEqual =>
      'Start and end match, so no quiet window applies.';

  @override
  String get settingsQuietOvernight =>
      'Quiet hours run overnight and end the next day.';

  @override
  String settingsQuietDaytime(String start, String end) {
    return 'Quiet hours run from $start to $end.';
  }

  @override
  String get settingsQuietInvalid => 'Enter a time like 22:30.';

  @override
  String get settingsQuietInvalidOne => 'Set both times or leave both empty.';

  @override
  String get settingsSaveNotification => 'Save notifications';

  @override
  String get settingsNotificationSaved => 'Notification settings saved.';

  @override
  String get settingsNotificationError =>
      'Your notification settings could not be saved.';

  @override
  String get settingsDevicesHeading => 'Registered devices';

  @override
  String get settingsDevicesIntro =>
      'Passkeys that can sign in to your account.';

  @override
  String get settingsDevicesLoading => 'Loading registered devices';

  @override
  String get settingsDevicesLoadError => 'Registered devices could not load.';

  @override
  String get settingsDevicesOffline =>
      'Registered devices can\'t be checked while you\'re offline.';

  @override
  String get settingsDevicesEmptyTitle => 'No device registered';

  @override
  String get settingsDevicesEmptyBody =>
      'Sign-in uses a one-time email code until you add a passkey.';

  @override
  String get settingsDeviceUnknownTransport => 'Transport not reported';

  @override
  String get settingsTransportInternal => 'This device';

  @override
  String get settingsTransportHybrid => 'Phone or tablet';

  @override
  String get settingsTransportUsb => 'USB security key';

  @override
  String get settingsTransportNfc => 'NFC security key';

  @override
  String get settingsTransportBle => 'Bluetooth security key';

  @override
  String get settingsTransportSmartCard => 'Smart card';

  @override
  String settingsDeviceLastUsedDetail(String date) {
    return 'Last used $date.';
  }

  @override
  String settingsDeviceNeverUsedDetail(String date) {
    return 'Never used. Registered $date.';
  }

  @override
  String get settingsDeviceRemove => 'Remove device';

  @override
  String get settingsDeviceRemoveTitle => 'Remove this device?';

  @override
  String get settingsDeviceRemoveBody =>
      'This passkey will stop signing in. Your other passkeys and the one-time email code stay available.';

  @override
  String get settingsDeviceRemoveConfirm => 'Remove device';

  @override
  String get settingsDeviceRemoveCancel => 'Keep device';

  @override
  String get settingsDeviceRemoved => 'Device removed.';

  @override
  String get settingsDeviceRemoveError => 'The device could not be removed.';

  @override
  String get settingsConnectionsTitle => 'Connections';

  @override
  String get settingsConnectionsAction =>
      'Email, calendar, and Stripe payments';

  @override
  String get activityTitle => 'Activity';

  @override
  String get activitySubtitle => 'Every action, from proposal to result.';

  @override
  String get activitySearchLabel => 'Search activity';

  @override
  String get activitySearchHint => 'Search actions';

  @override
  String get activitySearchClose => 'Close search';

  @override
  String get activityFiltersPill => 'Filters';

  @override
  String activityFiltersPillCount(int count) {
    return 'Filters · $count';
  }

  @override
  String activityFilterRemove(String filter) {
    return 'Remove $filter';
  }

  @override
  String get activityFiltersClear => 'Clear';

  @override
  String activityFiltersSummary(String filters) {
    return 'Showing $filters';
  }

  @override
  String get activityFiltersSheetTitle => 'Filters';

  @override
  String get activityFiltersClearAll => 'Clear all';

  @override
  String get activityFiltersApply => 'Apply';

  @override
  String get activityFilterStatusLabel => 'Status';

  @override
  String get activityFilterCategoryLabel => 'Category';

  @override
  String get activityFilterAll => 'All';

  @override
  String get activityFilterDateLabel => 'Date';

  @override
  String get activityFilterDateAll => 'All time';

  @override
  String get activityFilterDateToday => 'Today';

  @override
  String get activityFilterDateLast7 => 'Last 7 days';

  @override
  String get activityFilterDateLast30 => 'Last 30 days';

  @override
  String get activityFilterDateCustom => 'Custom';

  @override
  String activityFilterDateCustomRange(String start, String end) {
    return '$start – $end';
  }

  @override
  String get activityFilterDatePickerTitle => 'Choose a date range';

  @override
  String get activityFilterDatePickerApply => 'Apply';

  @override
  String get activityFilterDatePickerCancel => 'Cancel';

  @override
  String get activityDateRangeToday => 'today';

  @override
  String get activityDateRangeLast7 => 'in the last 7 days';

  @override
  String get activityDateRangeLast30 => 'in the last 30 days';

  @override
  String get activityDateRangeAllTime => 'across all time';

  @override
  String activityDateRangeCustom(String start, String end) {
    return 'between $start and $end';
  }

  @override
  String get activityStatusPending => 'Pending';

  @override
  String get activityStatusExecuted => 'Executed';

  @override
  String get activityStatusFailed => 'Failed';

  @override
  String get activityStatusUndone => 'Undone';

  @override
  String get activityStatusDenied => 'Denied';

  @override
  String get activityLatestLabel => 'Most recent';

  @override
  String get activityLoadError =>
      'Activity couldn\'t load. Check your connection and try again.';

  @override
  String get activityOffline =>
      'You\'re offline. Showing the last saved activity.';

  @override
  String get activityNoMatchHeadline => 'No actions match these filters.';

  @override
  String get activityNoMatchBody =>
      'Try a different status, category, or search.';

  @override
  String activityNoMatchRangeBody(String range) {
    return 'Nothing $range. Try a different range, status, or category.';
  }

  @override
  String get activityNoMatchClear => 'Clear filters';

  @override
  String get activityLoadMore => 'Load more';

  @override
  String get activityLoadMoreError =>
      'Older actions couldn\'t load. Try again.';

  @override
  String get activityEarlierHeading => 'Earlier activity';

  @override
  String get actionDetailTitle => 'Action detail';

  @override
  String get actionDetailSummaryHeading => 'What happened';

  @override
  String get actionDetailPolicyHeading => 'Why it ran';

  @override
  String get actionDetailApprovalHeading => 'Approval history';

  @override
  String get actionDetailNoApproval =>
      'No approval was needed. Your policy allowed this action.';

  @override
  String get actionDetailApprovalsError =>
      'The approval history couldn\'t load.';

  @override
  String get actionDetailLoadError =>
      'This action couldn\'t load. Check your connection and try again.';

  @override
  String get actionDetailNotFound => 'This action isn\'t available.';

  @override
  String get actionDetailNotFoundBody =>
      'It may have been removed. Open your activity log to find another.';

  @override
  String get actionDetailOpenLog => 'Open activity';

  @override
  String get actionDetailLoading => 'Loading action';

  @override
  String get actionDetailService => 'Service';

  @override
  String get actionDetailServiceEmail => 'Email';

  @override
  String get actionDetailServiceCalendar => 'Calendar';

  @override
  String get actionDetailServiceStripe => 'Stripe';

  @override
  String get actionDetailServiceNone => 'No external service';

  @override
  String get actionDetailRisk => 'Risk';

  @override
  String get actionDetailCost => 'Cost';

  @override
  String get actionDetailReference => 'Reference';

  @override
  String get actionDetailCompleted => 'Completed';

  @override
  String get actionDetailProposed => 'Proposed';

  @override
  String get actionDetailUndoHeading => 'Undo';

  @override
  String get actionDetailUndo => 'Undo this action';

  @override
  String get actionDetailUndoTitle => 'Undo this action?';

  @override
  String actionDetailUndoBody(String service) {
    return 'This reverses the change in $service. If the service has already changed, the undo may fail.';
  }

  @override
  String get actionDetailUndoConfirm => 'Undo';

  @override
  String get actionDetailUndoCancel => 'Keep it';

  @override
  String get actionDetailUndoing => 'Undoing…';

  @override
  String get actionDetailUndoSucceeded => 'The action was undone.';

  @override
  String get actionDetailUndoFailed =>
      'The undo didn\'t go through. The action is still in place.';

  @override
  String actionDetailUndoRecovery(String service) {
    return 'You can correct it directly in $service.';
  }

  @override
  String get actionDetailUndoBodyNoService =>
      'This reverses the change. If the source has already changed, the undo may fail.';

  @override
  String get actionDetailUndoRecoveryNoService =>
      'You can correct it directly in the conversation.';

  @override
  String get actionDetailUndoUnavailable =>
      'This action can\'t be undone here.';

  @override
  String actionDetailManualPath(String service) {
    return 'Change it yourself in $service.';
  }

  @override
  String get actionDetailManualPathNoService =>
      'Correct it yourself in the conversation.';

  @override
  String get actionDetailAlreadyUndone => 'This action was undone.';

  @override
  String get actionDetailOnlyExecuted =>
      'Only completed actions can be undone.';

  @override
  String get actionDetailOpenThread => 'Open the conversation';

  @override
  String get actionDetailNoteLabel => 'Note';

  @override
  String actionDetailDecided(String time) {
    return 'Decided $time';
  }

  @override
  String get actionDetailWaiting => 'Still waiting for you';

  @override
  String get activityStatusAuthenticating => 'Confirming payment';

  @override
  String get activityEditedMarker => 'Edited';

  @override
  String get actionDetailAmount => 'Amount';

  @override
  String get actionDetailParametersHeading => 'Details';

  @override
  String get actionDetailParameterRecipient => 'Recipient';

  @override
  String get actionDetailParameterSubject => 'Subject';

  @override
  String get actionDetailParameterBody => 'Message';

  @override
  String get actionDetailParameterTitle => 'Event';

  @override
  String get actionDetailParameterStarts => 'Starts';

  @override
  String get actionDetailParameterEnds => 'Ends';

  @override
  String get actionDetailParameterParticipants => 'Participants';

  @override
  String get actionDetailParameterLocation => 'Location';

  @override
  String get actionDetailParameterMerchant => 'Merchant';

  @override
  String get actionDetailParameterCurrency => 'Currency';

  @override
  String get actionDetailParameterData => 'Data shared';

  @override
  String get actionDetailParameterPurpose => 'Purpose';

  @override
  String get actionDetailVersionsHeading => 'Plan history';

  @override
  String get actionDetailVersionsBody =>
      'You changed this action before approving it. Both versions are kept.';

  @override
  String get actionDetailVersionProposed => 'Proposed';

  @override
  String get actionDetailVersionApproved => 'Approved';

  @override
  String actionDetailVersionRecorded(String time) {
    return 'Recorded $time';
  }

  @override
  String get actionDetailVersionPlan => 'Plan';

  @override
  String get actionDetailAuthHeading => 'Confirm this payment';

  @override
  String get actionDetailAuthBody =>
      'Your bank needs you to confirm this payment. Nothing is charged until Stripe reports success.';

  @override
  String get actionDetailAuthPendingCharge => 'Pending charge';

  @override
  String get actionDetailAuthExpires => 'Step expires';

  @override
  String get actionDetailAuthContinue => 'Continue authentication';

  @override
  String get actionDetailAuthOpened =>
      'Finish the step in your browser. We\'ll update this action when Stripe confirms the result.';

  @override
  String get actionDetailAuthFailed =>
      'We couldn\'t open the authentication step. Nothing has been charged.';

  @override
  String get actionDetailAuthCheckStatus => 'Check status';

  @override
  String get actionDetailAuthChecking => 'Checking…';

  @override
  String get actionDetailAuthStatusFailed =>
      'We couldn\'t check the payment yet. Nothing has been charged from this screen.';

  @override
  String get actionDetailPurchaseFailedHeadline =>
      'The payment didn\'t go through.';

  @override
  String get actionDetailPurchaseFailedBody =>
      'Nothing was charged. If your card was declined, or the authentication step was cancelled or expired, approve a fresh purchase to try again.';

  @override
  String get actionDetailPurchaseFailedNext =>
      'Nothing was charged. Approve a fresh purchase to try again.';

  @override
  String get actionDetailRefundHeading => 'Refund';

  @override
  String get actionDetailRefundAction => 'Refund this purchase';

  @override
  String get actionDetailRefunding => 'Refunding…';

  @override
  String get actionDetailRefundTitle => 'Refund this purchase?';

  @override
  String actionDetailRefundBody(String amount) {
    return 'Stripe refunds $amount to the original payment method. The refund is confirmed only after Stripe reports it.';
  }

  @override
  String get actionDetailRefundConfirm => 'Refund';

  @override
  String get actionDetailRefundSucceeded =>
      'The purchase was refunded in full to the original payment method.';

  @override
  String get actionDetailRefundFailed =>
      'The refund didn\'t go through. The purchase is still in place.';

  @override
  String actionDetailRefundRecovery(String merchant) {
    return 'Contact $merchant or your card issuer to resolve the refund.';
  }

  @override
  String get actionDetailRefundRecoveryNoMerchant =>
      'Contact the merchant or your card issuer to resolve the refund.';

  @override
  String get actionDetailRefundUnavailable =>
      'This payment can\'t be refunded here.';

  @override
  String actionDetailRefundManualPath(String merchant) {
    return 'Contact $merchant or your card issuer.';
  }

  @override
  String get actionDetailRefundManualPathNoMerchant =>
      'Contact the merchant or your card issuer.';

  @override
  String get actionDetailRefunded =>
      'This purchase was refunded in full to the original payment method.';

  @override
  String get approvalStatusPending => 'Waiting for you';

  @override
  String get approvalStatusApproved => 'Approved';

  @override
  String get approvalStatusDenied => 'Denied';

  @override
  String get approvalStatusExpired => 'Expired';

  @override
  String get connectionsTitle => 'Connections';

  @override
  String get connectionsIntro => 'Email, calendar, and Stripe payments';

  @override
  String get connectionsLoading => 'Loading connections';

  @override
  String get connectionsLoadError =>
      'Connections couldn\'t load. Check your connection and try again.';

  @override
  String get connectionsOffline =>
      'You\'re offline. Showing the last saved connections.';

  @override
  String get connectionsEmptyHeadline => 'No account is connected.';

  @override
  String get connectionsEmptyBody =>
      'Connect Google, Microsoft, or Stripe so your shadow can send email, manage your calendar, and make approved purchases with the saved payment method.';

  @override
  String get connectionsProviderGoogle => 'Google';

  @override
  String get connectionsProviderMicrosoft => 'Microsoft';

  @override
  String get connectionsProviderStripe => 'Stripe';

  @override
  String get connectionsStatusActive => 'Connected';

  @override
  String get connectionsStatusReconnect => 'Reconnect needed';

  @override
  String get connectionsStatusDisconnected => 'Not connected';

  @override
  String get connectionsScopesLabel => 'Access';

  @override
  String get connectionsScopeMail => 'Read and send email';

  @override
  String get connectionsScopeCalendar => 'Create and change calendar events';

  @override
  String get connectionsScopePayments =>
      'Use the saved payment method and charge an approved amount';

  @override
  String get connectionsScopeRefunds =>
      'Refund a charge to the original payment method';

  @override
  String connectionsConnectedSince(String date) {
    return 'Connected $date';
  }

  @override
  String connectionsLastConnected(String date) {
    return 'Last connected $date';
  }

  @override
  String connectionsConnect(String provider) {
    return 'Connect $provider';
  }

  @override
  String connectionsReconnect(String provider) {
    return 'Reconnect $provider';
  }

  @override
  String connectionsDisconnect(String provider) {
    return 'Disconnect $provider';
  }

  @override
  String connectionsOpening(String provider) {
    return 'Opening $provider…';
  }

  @override
  String connectionsConnectError(String provider) {
    return 'Couldn\'t start the $provider connection. Try again.';
  }

  @override
  String get connectionsLaunchError => 'The browser couldn\'t open. Try again.';

  @override
  String connectionsAwaiting(String provider) {
    return 'Finish connecting $provider in your browser, then refresh.';
  }

  @override
  String get connectionsRefresh => 'Refresh';

  @override
  String connectionsDisconnectTitle(String provider) {
    return 'Disconnect $provider?';
  }

  @override
  String connectionsDisconnectStopBoth(String provider) {
    return '$provider will stop sending email and changing your calendar.';
  }

  @override
  String connectionsDisconnectStopCalendar(String provider) {
    return '$provider will stop creating and changing calendar events.';
  }

  @override
  String connectionsDisconnectStopMail(String provider) {
    return '$provider will stop sending email.';
  }

  @override
  String connectionsDisconnectStopGeneric(String provider) {
    return '$provider will stop carrying out actions in this account.';
  }

  @override
  String connectionsDisconnectStopPayments(String provider) {
    return '$provider will stop making purchases and refunds until you reconnect.';
  }

  @override
  String get connectionsDisconnectStopNote =>
      'Actions that rely on this account will be cancelled. Anything already done stays in your activity log.';

  @override
  String get connectionsDisconnectConfirm => 'Disconnect';

  @override
  String get connectionsDisconnectCancel => 'Keep connected';

  @override
  String connectionsRevoked(String provider) {
    return '$provider is disconnected.';
  }

  @override
  String connectionsDisconnecting(String provider) {
    return 'Disconnecting $provider…';
  }

  @override
  String connectionsRevokeError(String provider) {
    return '$provider couldn\'t be disconnected. Try again.';
  }

  @override
  String get connectionsScopeUnknown => 'Additional access';

  @override
  String get homeDigestActionsLabel => 'Actions completed';

  @override
  String get homeDigestResolvedLabel => 'Conversations resolved';

  @override
  String get homeDigestApprovalsLabel => 'Approvals waiting';

  @override
  String get homeDigestNothingToday => 'Nothing has happened yet today.';

  @override
  String get homeDigestOpenActivity => 'Open activity';

  @override
  String get homeDigestActionsError =>
      'Today\'s actions couldn\'t load. Check your connection and try again.';

  @override
  String get threadReportStatusOpenTitle => 'Report received';

  @override
  String get threadReportStatusTriagedTitle =>
      'A reviewer is looking into this';

  @override
  String get threadReportStatusResolvedTitle => 'Report resolved';

  @override
  String get threadReportStatusDismissedTitle => 'Report closed';

  @override
  String get threadReportStatusOpenBody =>
      'We received your report and will review it.';

  @override
  String get threadReportStatusTriagedBody =>
      'A reviewer is looking into your report.';

  @override
  String get threadReportStatusResolvedBody =>
      'We reviewed your report and took action.';

  @override
  String get threadReportStatusDismissedBody =>
      'We reviewed your report and found no violation.';

  @override
  String get threadReportStatusCategory => 'Category';

  @override
  String get threadReportStatusFiled => 'Filed';

  @override
  String get threadReportStatusResolvedOn => 'Resolved';

  @override
  String get threadReportStatusSettingsLink => 'See reports in Settings';

  @override
  String get threadReportStatusErrorTitle =>
      'Your report status could not load.';

  @override
  String get threadReportStatusErrorBody =>
      'The rest of this conversation still works. Try again when you reconnect.';

  @override
  String get threadReportStatusRetry => 'Try again';

  @override
  String threadBlockMenu(String name) {
    return 'Block $name';
  }

  @override
  String threadUnblockMenu(String name) {
    return 'Unblock $name';
  }

  @override
  String threadBlockTitle(String name) {
    return 'Block $name?';
  }

  @override
  String get threadBlockBody =>
      'Their shadow will stop contacting you and this thread becomes read-only. You can unblock them later; consent stays off until you grant it again.';

  @override
  String get threadBlockConfirm => 'Block';

  @override
  String get threadBlockCancel => 'Cancel';

  @override
  String get threadUnblock => 'Unblock';

  @override
  String get threadUnblocking => 'Unblocking';

  @override
  String threadUnblocked(String name) {
    return 'You unblocked $name. Consent stays off until you grant it again.';
  }

  @override
  String get threadUnavailableTitle => 'This contact is unavailable';

  @override
  String get threadUnavailableBody =>
      'You can\'t reach this person right now. This thread is read-only.';

  @override
  String get threadBlockError =>
      'The block could not be saved. Nothing changed.';

  @override
  String get threadUnblockError => 'The unblock could not be saved. Try again.';

  @override
  String get friendsBlockedBadge => 'Blocked';

  @override
  String friendsBlockedOn(String date) {
    return 'Blocked $date';
  }

  @override
  String get friendsUnavailableNote => 'This contact is unavailable.';

  @override
  String friendsBlockMenuLabel(String name) {
    return 'Options for $name';
  }

  @override
  String get friendsBlock => 'Block';

  @override
  String get friendsUnblock => 'Unblock';

  @override
  String friendsBlockTitle(String name) {
    return 'Block $name?';
  }

  @override
  String get friendsBlockBody =>
      'Their shadow will stop contacting you and any open conversation becomes read-only. You can unblock them later.';

  @override
  String get friendsBlockConfirm => 'Block';

  @override
  String get friendsBlockCancel => 'Cancel';

  @override
  String friendsBlockSaved(String name) {
    return 'You blocked $name.';
  }

  @override
  String friendsUnblockSaved(String name) {
    return 'You unblocked $name. Consent stays off until you grant it again.';
  }

  @override
  String get friendsBlockError =>
      'The block could not be saved. Nothing changed.';

  @override
  String get friendsUnblockError =>
      'The unblock could not be saved. Try again.';

  @override
  String get friendsChangeConsent => 'Change consent';

  @override
  String friendsConsentTitle(String name) {
    return 'Shadow consent for $name';
  }

  @override
  String get friendsConsentSubtitle =>
      'Choose what shadow contact allows. Only the owner who granted consent can change it.';

  @override
  String friendsConsentIntro(String name) {
    return 'You granted consent for $name. A change applies to both of you.';
  }

  @override
  String get friendsConsentNoneDescription =>
      'Your shadows stop contacting each other, and every open conversation becomes read-only.';

  @override
  String get friendsConsentSave => 'Save consent';

  @override
  String get friendsConsentCancel => 'Cancel';

  @override
  String friendsConsentSaved(String name) {
    return 'Consent updated for $name.';
  }

  @override
  String get friendsConsentQueued =>
      'Consent saved on this device. It will apply when you\'re back online.';

  @override
  String get friendsConsentError =>
      'The consent change could not be saved. Nothing changed.';

  @override
  String get friendsRemove => 'Remove friend';

  @override
  String friendsRemoveTitle(String name) {
    return 'Remove $name?';
  }

  @override
  String get friendsRemoveBody =>
      'Your shadows will stop contacting each other and every open conversation closes. Reconnecting takes a new request or invite.';

  @override
  String get friendsRemoveConfirm => 'Remove friend';

  @override
  String get friendsRemoveCancel => 'Cancel';

  @override
  String friendsRemoved(String name) {
    return '$name is no longer your friend.';
  }

  @override
  String get friendsRemoveError =>
      'The friend could not be removed. Nothing changed.';

  @override
  String get settingsReportsHeading => 'Your reports';

  @override
  String get settingsReportsIntro =>
      'Cases you filed from a conversation, and where each one stands.';

  @override
  String get settingsReportsEmpty =>
      'No reports yet. You can report a message from a conversation.';

  @override
  String get settingsReportsErrorTitle => 'Your reports could not load.';

  @override
  String get settingsReportsErrorBody => 'Check your connection and try again.';

  @override
  String get settingsReportsLoading => 'Loading your reports';

  @override
  String get settingsReportsOfflineBody =>
      'Showing the reports from your last visit.';

  @override
  String get settingsReportsThreadFallback => 'Conversation';

  @override
  String get settingsReportsCategoryLabel => 'Category';

  @override
  String get settingsReportsFiledLabel => 'Filed';

  @override
  String get settingsReportsResolvedLabel => 'Resolved';

  @override
  String get settingsReportsStatusOpen => 'Open';

  @override
  String get settingsReportsStatusTriaged => 'In review';

  @override
  String get settingsReportsStatusResolved => 'Resolved';

  @override
  String get settingsReportsStatusDismissed => 'Closed';

  @override
  String get settingsReportsOutcomeOpen =>
      'We received your report and will review it.';

  @override
  String get settingsReportsOutcomeTriaged =>
      'A reviewer is looking into your report.';

  @override
  String get settingsReportsOutcomeResolved =>
      'We reviewed your report and took action.';

  @override
  String get settingsReportsOutcomeDismissed =>
      'We reviewed your report and found no violation.';

  @override
  String get settingsReportsRetry => 'Try again';

  @override
  String get threadReportSafety => 'Safety';

  @override
  String get friendGroupsTitle => 'Groups';

  @override
  String get friendGroupsBack => 'Back to friends';

  @override
  String get friendGroupsIntro =>
      'A group lets one policy cover several friends.';

  @override
  String get friendGroupsCreate => 'Create group';

  @override
  String get friendGroupsManage => 'Manage groups';

  @override
  String friendGroupsMemberCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count members',
      one: '1 member',
    );
    return '$_temp0';
  }

  @override
  String get friendGroupsNoMembers => 'No members yet';

  @override
  String get friendGroupsEmptyTitle => 'No groups yet.';

  @override
  String get friendGroupsEmptyBody =>
      'Create one to apply a policy to several friends at once.';

  @override
  String get friendGroupsEmptyAction => 'Create group';

  @override
  String get friendGroupsLoadError => 'Your groups could not load.';

  @override
  String get friendGroupsLoadErrorBody =>
      'Check your connection and try again.';

  @override
  String get friendGroupsOffline =>
      'You\'re offline. Showing your saved groups; creating is paused.';

  @override
  String get friendGroupsLoading => 'Loading your groups';

  @override
  String get friendGroupsNameSheetTitle => 'New group';

  @override
  String get friendGroupsNameSheetSubtitle =>
      'Name the group now. You\'ll add friends next.';

  @override
  String get friendGroupsNameLabel => 'Group name';

  @override
  String get friendGroupsNameHint => 'Neighbours';

  @override
  String get friendGroupsNameEmpty => 'Enter a group name.';

  @override
  String get friendGroupsNameTooLong => 'Use 60 characters or fewer.';

  @override
  String friendGroupsNameDuplicate(String name) {
    return 'You already have a group named \"$name\".';
  }

  @override
  String get friendGroupsNameTaken => 'Another group already uses that name.';

  @override
  String get friendGroupsSave => 'Save group';

  @override
  String get friendGroupsCancel => 'Cancel';

  @override
  String get friendGroupsCreateError =>
      'The group could not be created. Try again.';

  @override
  String get groupEditorTitle => 'Group';

  @override
  String get groupEditorBack => 'Back to groups';

  @override
  String get groupEditorIntro =>
      'Name this group and choose the friends it covers.';

  @override
  String get groupEditorNameLabel => 'Group name';

  @override
  String get groupEditorSaveName => 'Save name';

  @override
  String get groupEditorNameSaved => 'Name saved.';

  @override
  String get groupEditorNameSaveError =>
      'The name could not be saved. Try again.';

  @override
  String get groupEditorRenameConflict =>
      'Another group already uses that name.';

  @override
  String get groupEditorMembersHeading => 'Members';

  @override
  String groupEditorMembersCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count members',
      one: '1 member',
      zero: 'No members',
    );
    return '$_temp0';
  }

  @override
  String get groupEditorConnected => 'Connected';

  @override
  String get groupEditorNotConnected => 'Not connected';

  @override
  String get groupEditorNotConnectedNote =>
      'Their rules wait for a new friendship.';

  @override
  String get groupEditorFormerFriend => 'Former friend';

  @override
  String get groupEditorMemberEmptyTitle => 'No members yet.';

  @override
  String get groupEditorMemberEmptyBody =>
      'This group\'s rules govern no one until you add a friend.';

  @override
  String get groupEditorAddMember => 'Add member';

  @override
  String get groupEditorRemoveMember => 'Remove';

  @override
  String groupEditorRemoveSaved(String name) {
    return '$name removed.';
  }

  @override
  String get groupEditorRemoveError =>
      'That member could not be removed. Try again.';

  @override
  String groupEditorAddSaved(String name) {
    return '$name added.';
  }

  @override
  String get groupEditorAddError =>
      'That friend could not be added. Try again.';

  @override
  String get groupEditorAddSheetTitle => 'Add a friend';

  @override
  String get groupEditorAddSheetSubtitle =>
      'Accepted friends who are not in this group yet.';

  @override
  String get groupEditorAddSheetEmpty =>
      'Every accepted friend is already in this group.';

  @override
  String get groupEditorAddSheetDismiss => 'Done';

  @override
  String get groupEditorAddAction => 'Add';

  @override
  String get groupEditorDelete => 'Delete group';

  @override
  String groupEditorDeleteTitle(String name) {
    return 'Delete $name?';
  }

  @override
  String groupEditorDeleteMemberships(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count memberships',
      one: '1 membership',
      zero: 'no memberships',
    );
    return '$_temp0';
  }

  @override
  String groupEditorDeleteRules(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count policy rules',
      one: '1 policy rule',
      zero: 'no policy rules',
    );
    return '$_temp0';
  }

  @override
  String get groupEditorDeleteRulesUnknown => 'the policy rules that use it';

  @override
  String groupEditorDeleteBody(String name, String memberships, String rules) {
    return 'Deleting $name removes $memberships and $rules. Actions those rules covered fall back to the next matching scope.';
  }

  @override
  String get groupEditorDeleteConfirm => 'Delete group';

  @override
  String get groupEditorDeleteCancel => 'Cancel';

  @override
  String get groupEditorDeleteError =>
      'The group could not be deleted. Try again.';

  @override
  String get groupEditorDeleteConflict =>
      'A policy rule still uses this group. Change or remove that rule in Policy first.';

  @override
  String get groupEditorLoadError => 'This group could not load.';

  @override
  String get groupEditorMissingTitle => 'Group not found.';

  @override
  String get groupEditorMissingBody =>
      'It may have been deleted, or it isn\'t yours.';

  @override
  String get groupEditorBackGroups => 'Back to groups';

  @override
  String get groupEditorOffline =>
      'You\'re offline. Showing the saved group; editing is paused.';

  @override
  String get groupEditorLoading => 'Loading the group';

  @override
  String get ruleEditorScopeNewGroup => 'New group';

  @override
  String get ruleEditorScopeNoGroups =>
      'You have no groups yet. Create one to apply a rule to several friends.';

  @override
  String get ruleEditorGroupCreated => 'Group created and selected.';

  @override
  String get ruleEditorSummaryEmptyGroup =>
      'This group has no members yet, so the rule governs no one.';

  @override
  String get digestTitle => 'Daily digest';

  @override
  String digestPeriod(String start, String end) {
    return '$start – $end';
  }

  @override
  String digestBuilt(String time) {
    return 'Built $time';
  }

  @override
  String digestEarlierPeriod(String day) {
    return '$day';
  }

  @override
  String digestNextDue(String time) {
    return 'Next digest is due around $time.';
  }

  @override
  String get digestNextDueOff =>
      'Digest delivery is off. Notification settings can turn it on.';

  @override
  String get digestCategoryPendingApproval => 'Waiting for you';

  @override
  String get digestCategoryResolvedThread => 'Resolved conversations';

  @override
  String get digestCategoryExecutedAction => 'Actions taken';

  @override
  String get digestCategoryUnfinished => 'Couldn\'t finish';

  @override
  String digestItemCount(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: '$count items',
      one: '1 item',
    );
    return '$_temp0';
  }

  @override
  String get digestGroupedHint => 'Tap a category to see every item.';

  @override
  String get digestOpenDigest => 'Open digest';

  @override
  String digestHeldNotice(String time) {
    return 'Held until quiet hours end at $time. Every item is readable now, and delivery resumes then.';
  }

  @override
  String get digestFailedNotice =>
      'This digest could not be built, and nothing was sent.';

  @override
  String get digestRetry => 'Retry digest';

  @override
  String get digestRetryHint => 'Retry the digest to try this item again.';

  @override
  String get digestErrorHeadline => 'The digest could not load';

  @override
  String get digestErrorBody => 'Check your connection and try again.';

  @override
  String get digestOfflineNotice =>
      'You\'re offline. Showing the last saved digest, which may be out of date.';

  @override
  String get digestEmptyHeadline => 'No digest has arrived yet';

  @override
  String get digestEmptyAction => 'Notification settings';

  @override
  String get digestEmptyDayHeadline => 'Nothing needed your shadow';

  @override
  String get digestEmptyDayBody =>
      'The period held no activity, so no digest was built.';

  @override
  String get digestLastDigest => 'Last digest';

  @override
  String get digestEarlierHeading => 'Earlier digests';

  @override
  String get digestFullLog => 'Full action log';

  @override
  String get digestRowYourShadow => 'Your shadow';

  @override
  String get digestThreadFallback => 'A conversation';

  @override
  String get digestActionFallback => 'An action';

  @override
  String digestThreadWithShadow(String category) {
    return '$category with your shadow';
  }

  @override
  String digestActionResult(String service, String status) {
    return '$service · $status';
  }

  @override
  String digestActionFailure(String result, String reason) {
    return '$result — $reason';
  }

  @override
  String get digestRowGone => 'No longer available';

  @override
  String get digestRowLoadFailed => 'Couldn\'t load this item';

  @override
  String digestWaited(String duration) {
    return 'Waited $duration';
  }

  @override
  String get digestStaleBadge => 'Over a day';

  @override
  String get digestStatusExecuted => 'Executed';

  @override
  String get digestStatusFailed => 'Failed';

  @override
  String get digestStatusUndone => 'Undone';

  @override
  String get digestStatusCancelled => 'Cancelled';

  @override
  String get digestStatusDenied => 'Denied';

  @override
  String get digestStatusAuthenticating => 'Awaiting confirmation';

  @override
  String get digestStatusApproved => 'Approved';

  @override
  String get digestStatusProposed => 'Proposed';

  @override
  String get digestOneDay => '1 day';

  @override
  String digestDays(int count) {
    return '$count days';
  }

  @override
  String digestHours(int count) {
    return '$count h';
  }

  @override
  String digestMinutes(int count) {
    return '$count min';
  }

  @override
  String get digestLoading => 'Loading the digest';

  @override
  String homeDigestNoDigest(String next) {
    return 'No digest yet. $next';
  }

  @override
  String homeDigestBuilt(String time) {
    return 'Built $time.';
  }

  @override
  String homeDigestHeld(String time) {
    return 'Held until quiet hours end at $time.';
  }

  @override
  String get homeDigestFailed => 'The last digest could not be built.';

  @override
  String get homeDigestOpenRetry => 'Open digest to retry';

  @override
  String get digestHeldNoticeGeneric =>
      'Held for quiet hours. Delivery resumes when the window ends.';

  @override
  String digestShortDays(int count) {
    return '${count}d';
  }

  @override
  String digestShortHours(int count) {
    return '${count}h';
  }

  @override
  String digestShortMinutes(int count) {
    return '${count}m';
  }

  @override
  String get settingsVoiceHeading => 'Shadow voice';

  @override
  String get settingsVoiceIntro =>
      'Choose how your shadow sounds. Messages already sent stay as they are.';

  @override
  String get settingsVoiceLoadError => 'Your voice settings could not load.';

  @override
  String get settingsVoiceLoading => 'Loading your shadow voice.';

  @override
  String get settingsVoicePresetLabel => 'Preset';

  @override
  String get settingsVoiceFormalityLabel => 'Formality';

  @override
  String get settingsVoiceReplyLengthLabel => 'Reply length';

  @override
  String get settingsVoiceEmojiLabel => 'Emoji';

  @override
  String get settingsVoicePreviewHeading => 'Preview';

  @override
  String get settingsVoicePreviewGenerating => 'Writing a preview…';

  @override
  String get settingsVoicePreviewStatic =>
      'This is a written example, not generated by your shadow.';

  @override
  String get settingsVoiceSave => 'Save voice';

  @override
  String get settingsVoiceSaving => 'Saving voice…';

  @override
  String get settingsVoiceSaved => 'Voice saved. New replies follow it.';

  @override
  String get settingsVoiceSaveError =>
      'That voice could not be saved. Your choices are still here.';

  @override
  String get settingsVoiceOffline => 'Reconnect to save voice changes.';

  @override
  String get voiceFormalityCasual => 'Casual';

  @override
  String get voiceFormalityNeutral => 'Neutral';

  @override
  String get voiceFormalityFormal => 'Formal';

  @override
  String get voiceReplyLengthBrief => 'Brief';

  @override
  String get voiceReplyLengthBalanced => 'Balanced';

  @override
  String get voiceReplyLengthDetailed => 'Detailed';

  @override
  String get voiceEmojiNever => 'Never';

  @override
  String get voiceEmojiSparing => 'Sparing';

  @override
  String get voiceEmojiFrequent => 'Frequent';

  @override
  String get voiceFormalitySummaryCasual => 'Casual formality';

  @override
  String get voiceFormalitySummaryNeutral => 'Neutral formality';

  @override
  String get voiceFormalitySummaryFormal => 'Formal formality';

  @override
  String get voiceLengthSummaryBrief => 'brief replies';

  @override
  String get voiceLengthSummaryBalanced => 'balanced replies';

  @override
  String get voiceLengthSummaryDetailed => 'detailed replies';

  @override
  String get voiceEmojiSummaryNever => 'no emoji';

  @override
  String get voiceEmojiSummarySparing => 'sparing emoji';

  @override
  String get voiceEmojiSummaryFrequent => 'frequent emoji';

  @override
  String get voiceSamplePlainOpener => 'Saturday works for me.';

  @override
  String get voiceSampleWarmOpener => 'Saturday sounds lovely.';

  @override
  String get voiceSampleFormalOpener => 'Saturday is suitable.';

  @override
  String get voiceSampleCasualNext =>
      'I\'ll book the table for seven and send you the details.';

  @override
  String get voiceSampleNeutralNext =>
      'I will book the table for seven and send you the details.';

  @override
  String get voiceSampleFormalNext =>
      'I will reserve a table for seven o\'clock and forward the details.';

  @override
  String get voiceSampleCasualExtra =>
      'If that time slips, I\'ll find another one.';

  @override
  String get voiceSampleNeutralExtra =>
      'If the time changes, I will find another slot.';

  @override
  String get voiceSampleFormalExtra =>
      'Should that time not suit, I will arrange an alternative.';

  @override
  String get voiceSampleEmojiSparing => '🙂';

  @override
  String get voiceSampleEmojiFrequent => '🎉';

  @override
  String get friendsVoiceMenu => 'Voice';

  @override
  String friendsVoiceBadge(String tone) {
    return '$tone voice';
  }

  @override
  String friendsVoiceTitle(String name) {
    return 'Voice for $name';
  }

  @override
  String get friendsVoiceSubtitle =>
      'Set how your shadow sounds to this friend.';

  @override
  String friendsVoiceInheritNote(String name) {
    return 'These choices follow your shadow voice. Saving sets a voice only for $name.';
  }

  @override
  String friendsVoiceOverrideNote(String name) {
    return 'This voice applies only to $name. Remove it with Use my default.';
  }

  @override
  String get friendsVoiceSave => 'Save voice';

  @override
  String get friendsVoiceUseDefault => 'Use my default';

  @override
  String friendsVoiceSaved(String name) {
    return 'Voice saved for $name.';
  }

  @override
  String friendsVoiceDefaultSaved(String name) {
    return '$name now uses your shadow voice.';
  }

  @override
  String get friendsVoiceError =>
      'That voice could not be saved. Your choices are still here.';

  @override
  String get friendsVoiceRemoveError =>
      'That voice could not be removed. Try again.';

  @override
  String get friendsVoiceLoadError => 'This friend\'s voice could not load.';

  @override
  String get friendsVoiceLoading => 'Loading this friend\'s voice.';

  @override
  String get friendsVoiceOffline => 'Reconnect to change this friend\'s voice.';

  @override
  String threadVoiceTitle(String tone) {
    return '$tone voice';
  }

  @override
  String threadVoiceOverride(String tone) {
    return '$tone voice, set for this friend';
  }

  @override
  String conversationsTalkToShadow(String name) {
    return 'Talk to $name';
  }

  @override
  String get conversationsWithFriends => 'With friends';

  @override
  String conversationsFriendsEmpty(String name) {
    return 'No friend threads yet. $name can arrange one.';
  }

  @override
  String conversationsEmptyBodyShadow(String name) {
    return 'Tell $name what you want to arrange, and the conversation opens with your intent ready.';
  }

  @override
  String conversationsSessionsTitle(String name) {
    return 'Sessions with $name';
  }

  @override
  String get conversationsNewSession => 'New session';

  @override
  String get conversationsSessionUntitled => 'New chat';

  @override
  String conversationsSessionStarted(String when) {
    return 'Started $when';
  }

  @override
  String conversationsSessionsEmpty(String name) {
    return 'No sessions yet. Start one and tell $name what you want to arrange.';
  }

  @override
  String get conversationsShadowProposalLabel =>
      'A thread proposal is waiting.';

  @override
  String conversationsShadowProposal(String name) {
    return '$name is proposed as a new friend thread.';
  }

  @override
  String get conversationsShadowWaitingReply => 'A shadow reply is waiting.';

  @override
  String get conversationsShadowWaitingApproval => 'An approval is waiting.';

  @override
  String get conversationsShadowQuiet => 'All quiet.';

  @override
  String get conversationsShadowOpen => 'Open conversation';

  @override
  String get conversationsShadowLoadError =>
      'Your shadow could not load. Try again.';

  @override
  String get conversationsShadowOpenError =>
      'The conversation could not open. Try again.';

  @override
  String conversationsSpawnedThread(String name) {
    return 'Opened by $name';
  }

  @override
  String conversationsNoMatchShadow(String name) {
    return 'Or ask $name to arrange a plan.';
  }

  @override
  String homeShadowThreadProposal(String name) {
    return 'A thread with $name is waiting for your confirmation.';
  }

  @override
  String get homeShadowThreadProposalLabel => 'Thread proposal';

  @override
  String get homeShadowThreadProposalAction => 'Review proposal';

  @override
  String get threadIntentComposerLabel => 'What do you want to arrange?';

  @override
  String get threadIntentComposerHint => 'Ask, or name a friend';

  @override
  String get threadIntentComposerSend => 'Send intent';

  @override
  String get threadIntentComposerReadOnly => 'This conversation is read-only.';

  @override
  String get threadProposalTitle => 'Thread proposal';

  @override
  String threadProposalWith(String name) {
    return 'With $name';
  }

  @override
  String get threadProposalDraftLabel => 'Draft opening message';

  @override
  String get threadProposalConsentNone =>
      'Contact is not permitted because this friend has not allowed shadow contact. Send is off until they do.';

  @override
  String threadProposalPolicyBlocked(String reason) {
    return 'A policy rule blocks contact with this friend: $reason';
  }

  @override
  String get threadProposalPolicyBlockedFallback => 'contact is not allowed';

  @override
  String get threadProposalSend => 'Send';

  @override
  String get threadProposalEdit => 'Edit';

  @override
  String get threadProposalCancel => 'Cancel';

  @override
  String get threadProposalSendError =>
      'The thread could not open. The proposal is still here.';

  @override
  String get threadProposalCancelError =>
      'The proposal could not be cancelled. Try again.';

  @override
  String get threadProposalEditorTitle => 'Edit the opening message';

  @override
  String get threadProposalEditorNote =>
      'This is the first message the thread sends.';

  @override
  String get threadProposalEditorHint =>
      'Write the message your shadow should open with.';

  @override
  String threadProposalEditorCount(int count) {
    return '$count / 4,000 characters';
  }

  @override
  String get threadProposalEditorLong =>
      'Keep the message under 4,000 characters.';

  @override
  String get threadProposalEditorError =>
      'The edit could not be saved. The sheet stays open.';

  @override
  String get threadProposalEditorSave => 'Save';

  @override
  String get threadProposalEditorCancel => 'Cancel';

  @override
  String get threadSpawnedActive => 'Active';

  @override
  String get threadSpawnedPaused => 'Paused';

  @override
  String get threadSpawnedClosed => 'Closed';

  @override
  String threadSpawnedLastReply(String when) {
    return 'Latest reply $when';
  }

  @override
  String get threadsTitle => 'Threads';

  @override
  String get threadsSubtitle => 'Threads your shadow opened from this chat.';

  @override
  String get threadsEmpty =>
      'No threads yet. Ask your shadow to reach a friend and the thread will appear here.';

  @override
  String get threadSpawnedApprovalTitle => 'Approval needed';

  @override
  String get threadSpawnedApprovalReview => 'Review approval';

  @override
  String get threadProposalNothingSent => 'Nothing was sent.';
}
