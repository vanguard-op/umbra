import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[Locale('en')];

  /// The product name, shown in the system task switcher and the app shell.
  ///
  /// In en, this message translates to:
  /// **'Umbra'**
  String get appName;

  /// The line shown on the signed-out entry point and app shell.
  ///
  /// In en, this message translates to:
  /// **'Plans, handled quietly.'**
  String get homeTagline;

  /// Label for the Home tab in the signed-in shell.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get tabHome;

  /// Label for the Conversations tab in the signed-in shell.
  ///
  /// In en, this message translates to:
  /// **'Conversations'**
  String get tabConversations;

  /// Label for the Friends tab in the signed-in shell.
  ///
  /// In en, this message translates to:
  /// **'Friends'**
  String get tabFriends;

  /// Label for the Activity tab in the signed-in shell.
  ///
  /// In en, this message translates to:
  /// **'Activity'**
  String get tabActivity;

  /// Screen 15 empty-state headline when no action exists.
  ///
  /// In en, this message translates to:
  /// **'No action recorded yet.'**
  String get activityEmptyHeadline;

  /// Screen 15 empty-state supporting line.
  ///
  /// In en, this message translates to:
  /// **'When your shadow proposes, completes, or reverses something, it will appear here.'**
  String get activityEmptyBody;

  /// Action that leaves the empty Activity tab and returns to Home.
  ///
  /// In en, this message translates to:
  /// **'Back to Home'**
  String get activityEmptyAction;

  /// Headline used when the Home tab has no decision, thread, or digest to show.
  ///
  /// In en, this message translates to:
  /// **'Nothing needs you yet.'**
  String get homeEmptyHeadline;

  /// Supporting line for the Home tab's empty state.
  ///
  /// In en, this message translates to:
  /// **'When a friend connects or your shadow has a question, it will appear here.'**
  String get homeEmptyBody;

  /// Headline for the Conversations tab's empty state.
  ///
  /// In en, this message translates to:
  /// **'No conversations yet.'**
  String get conversationsEmptyHeadline;

  /// Supporting line for the Conversations tab's empty state.
  ///
  /// In en, this message translates to:
  /// **'Invite a friend and your shadows will take it from there.'**
  String get conversationsEmptyBody;

  /// Action that opens the Friends tab from the empty Conversations state.
  ///
  /// In en, this message translates to:
  /// **'Find friends'**
  String get conversationsEmptyAction;

  /// Headline for the Friends tab's empty state.
  ///
  /// In en, this message translates to:
  /// **'No friends yet.'**
  String get friendsEmptyHeadline;

  /// Supporting line for the Friends tab's empty state.
  ///
  /// In en, this message translates to:
  /// **'Invite someone you trust so your shadows can coordinate.'**
  String get friendsEmptyBody;

  /// Label for retrying a failed section.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get retryLabel;

  /// Semantics label announced while a screen or section is loading.
  ///
  /// In en, this message translates to:
  /// **'Loading'**
  String get loadingLabel;

  /// Notice shown above cached content while the device is offline.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the last saved view.'**
  String get offlineNotice;

  /// Notice shown on a queued offline write.
  ///
  /// In en, this message translates to:
  /// **'Waiting to send.'**
  String get pendingNotice;

  /// Action on the signed-out entry point that opens Age Attestation.
  ///
  /// In en, this message translates to:
  /// **'Get started'**
  String get getStartedLabel;

  /// Headline when a deep link does not match a route.
  ///
  /// In en, this message translates to:
  /// **'This page isn\'t available.'**
  String get routeErrorHeadline;

  /// Supporting line for an unmatched deep link.
  ///
  /// In en, this message translates to:
  /// **'Check the link, or head back to where you were.'**
  String get routeErrorBody;

  /// Accessible label for content that is not available in this build.
  ///
  /// In en, this message translates to:
  /// **'Unavailable'**
  String get unavailableLabel;

  /// Action that leaves an unmatched deep link and opens Home.
  ///
  /// In en, this message translates to:
  /// **'Go to Home'**
  String get routeErrorAction;

  /// Generic primary action on an onboarding step that advances without saving a named entity.
  ///
  /// In en, this message translates to:
  /// **'Continue'**
  String get continueLabel;

  /// Accessible label for the app bar back action.
  ///
  /// In en, this message translates to:
  /// **'Back'**
  String get backLabel;

  /// Link that opens a support email from an inline error.
  ///
  /// In en, this message translates to:
  /// **'Contact support'**
  String get supportLinkLabel;

  /// The support mailbox the onboarding error states open.
  ///
  /// In en, this message translates to:
  /// **'support@umbra.app'**
  String get supportEmail;

  /// Fallback message when an onboarding request fails without a typed explanation.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Check your connection and try again.'**
  String get onboardingGenericError;

  /// Notice shown on onboarding screens while the device is offline.
  ///
  /// In en, this message translates to:
  /// **'Signing in, creating an account, and saving need a connection.'**
  String get onboardingOfflineNotice;

  /// Screen 1 headline; the product's one-line explanation.
  ///
  /// In en, this message translates to:
  /// **'Your shadow, in the room.'**
  String get welcomeHeadline;

  /// Screen 1 supporting line that explains what a shadow does.
  ///
  /// In en, this message translates to:
  /// **'A quiet agent that handles plans, keeps your voice, and asks before it acts.'**
  String get welcomeBody;

  /// Screen 1 primary action that starts onboarding.
  ///
  /// In en, this message translates to:
  /// **'Create account'**
  String get welcomeCreateAccount;

  /// Screen 1 secondary action for an existing account.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get welcomeSignIn;

  /// Screen 1 privacy note about recipient consent.
  ///
  /// In en, this message translates to:
  /// **'Your shadow can\'t contact anyone until they agree to it.'**
  String get welcomePrivacyNote;

  /// Screen reader label for the brand mark on Screen 1.
  ///
  /// In en, this message translates to:
  /// **'The Umbra mark: a person and the shadow they cast.'**
  String get welcomeBrandSemantics;

  /// Screen 1 Error state when a deep link cannot resolve.
  ///
  /// In en, this message translates to:
  /// **'That link didn\'t lead anywhere.'**
  String get welcomeErrorHeadline;

  /// Screen 1 Error state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Start again from the beginning, or sign in to pick up where you left off.'**
  String get welcomeErrorBody;

  /// Screen 1 Error state action that clears the failed return path.
  ///
  /// In en, this message translates to:
  /// **'Start again'**
  String get welcomeErrorAction;

  /// Screen 2 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Age confirmation'**
  String get ageAppBarTitle;

  /// Screen 2 headline.
  ///
  /// In en, this message translates to:
  /// **'A quick check before you start.'**
  String get ageHeadline;

  /// Screen 2 explanation of the age floor.
  ///
  /// In en, this message translates to:
  /// **'Umbra is for adults. Your shadow can speak for you and act on your behalf, so we need you to confirm you\'re 18 or older.'**
  String get ageBody;

  /// Screen 2 checkbox label that records the adult statement.
  ///
  /// In en, this message translates to:
  /// **'I\'m 18 or older'**
  String get ageConfirmLabel;

  /// Screen 2 primary action that submits the attestation.
  ///
  /// In en, this message translates to:
  /// **'Confirm and continue'**
  String get ageContinue;

  /// Screen 2 secondary action that reveals the age floor state.
  ///
  /// In en, this message translates to:
  /// **'I\'m not 18 yet'**
  String get ageUnderAgeLink;

  /// Screen 2 Under age state headline.
  ///
  /// In en, this message translates to:
  /// **'Umbra is for adults.'**
  String get ageFloorHeadline;

  /// Screen 2 Under age state explanation.
  ///
  /// In en, this message translates to:
  /// **'We can\'t create an account for someone under 18. Thanks for understanding.'**
  String get ageFloorBody;

  /// Screen 2 Under age state action that returns to Welcome.
  ///
  /// In en, this message translates to:
  /// **'Back to Welcome'**
  String get ageFloorAction;

  /// Screen 2 Pending account state headline.
  ///
  /// In en, this message translates to:
  /// **'Finish activating your account.'**
  String get agePendingHeadline;

  /// Screen 2 Pending account state names the blocked actions.
  ///
  /// In en, this message translates to:
  /// **'Until you confirm your age, your shadow can\'t message friends, accept invites, or act for you.'**
  String get agePendingBody;

  /// Screen 2 Pending account state primary action.
  ///
  /// In en, this message translates to:
  /// **'Confirm my age'**
  String get agePendingAction;

  /// Screen 2 Error state supporting line before the support link.
  ///
  /// In en, this message translates to:
  /// **'If the check keeps failing, contact support and we\'ll help you finish.'**
  String get ageSupportBody;

  /// Screen 3 app bar title when creating an account.
  ///
  /// In en, this message translates to:
  /// **'Sign up'**
  String get signUpTitle;

  /// Screen 3 heading when creating an account.
  ///
  /// In en, this message translates to:
  /// **'Create your account'**
  String get createTitle;

  /// Screen 3 heading when resuming an existing account.
  ///
  /// In en, this message translates to:
  /// **'Welcome back'**
  String get signInTitle;

  /// Screen 3 supporting line when creating an account.
  ///
  /// In en, this message translates to:
  /// **'Use a passkey to sign in without a password. Your email is only used for sign-in and recovery.'**
  String get createBody;

  /// Screen 3 supporting line when signing in.
  ///
  /// In en, this message translates to:
  /// **'Use your passkey to pick up where you left off.'**
  String get signInBody;

  /// Screen 3 email field label.
  ///
  /// In en, this message translates to:
  /// **'Email address'**
  String get emailLabel;

  /// Screen 3 email field hint.
  ///
  /// In en, this message translates to:
  /// **'you@example.com'**
  String get emailHint;

  /// Screen 3 validation message for an invalid address.
  ///
  /// In en, this message translates to:
  /// **'Enter a valid email address.'**
  String get emailInvalid;

  /// Screen 3 primary action when creating an account with a passkey.
  ///
  /// In en, this message translates to:
  /// **'Create account'**
  String get createAccountAction;

  /// Screen 3 primary action when signing in with a passkey.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get signInAction;

  /// Screen 3 action that reveals the one-time email code fallback.
  ///
  /// In en, this message translates to:
  /// **'Use an email code instead'**
  String get useEmailCodeAction;

  /// Screen 3 action that returns from the email code fallback to a passkey.
  ///
  /// In en, this message translates to:
  /// **'Use a passkey instead'**
  String get usePasskeyAction;

  /// Screen 3 Code fallback helper before a code is requested.
  ///
  /// In en, this message translates to:
  /// **'We\'ll email you a one-time code to use instead of a passkey.'**
  String get emailCodeHelper;

  /// Screen 3 email code field label.
  ///
  /// In en, this message translates to:
  /// **'One-time code'**
  String get emailCodeLabel;

  /// Screen 3 email code field hint.
  ///
  /// In en, this message translates to:
  /// **'Paste the code from your email'**
  String get emailCodeHint;

  /// Screen 3 validation message for an empty code.
  ///
  /// In en, this message translates to:
  /// **'Enter the code from your email.'**
  String get emailCodeInvalid;

  /// Screen 3 action that requests a one-time email code.
  ///
  /// In en, this message translates to:
  /// **'Email me a code'**
  String get sendEmailCodeAction;

  /// Screen 3 action that requests another email code.
  ///
  /// In en, this message translates to:
  /// **'Send a new code'**
  String get resendEmailCodeAction;

  /// Screen 3 countdown before another code can be requested.
  ///
  /// In en, this message translates to:
  /// **'Send a new code in {seconds}s'**
  String resendEmailCodeIn(int seconds);

  /// Screen 3 confirmation that an email code was sent. The address is the owner's own address.
  ///
  /// In en, this message translates to:
  /// **'We sent a code to {email}.'**
  String emailCodeSentNotice(String email);

  /// Screen 3 action that submits the one-time email code.
  ///
  /// In en, this message translates to:
  /// **'Use this code'**
  String get verifyEmailCodeAction;

  /// Screen 3 Duplicate email state message.
  ///
  /// In en, this message translates to:
  /// **'That email already has an account. Sign in instead.'**
  String get duplicateEmailAlert;

  /// Screen 3 Code fallback notice when the authenticator cannot offer a passkey.
  ///
  /// In en, this message translates to:
  /// **'Passkeys aren\'t available on this device. We\'ll use an email code instead.'**
  String get passkeyUnavailableNotice;

  /// Screen 3 notice when the visitor reaches sign-up without an attestation token.
  ///
  /// In en, this message translates to:
  /// **'Confirm your age before creating an account.'**
  String get attestationRequiredNotice;

  /// Screen 3 action that opens Age Attestation.
  ///
  /// In en, this message translates to:
  /// **'Confirm my age'**
  String get attestationRequiredAction;

  /// Screen 3 progress label while registration runs.
  ///
  /// In en, this message translates to:
  /// **'Creating your account…'**
  String get creatingAccountLabel;

  /// Screen 3 progress label while sign-in runs.
  ///
  /// In en, this message translates to:
  /// **'Signing you in…'**
  String get signingInLabel;

  /// Screen 3 progress label while the email code is requested.
  ///
  /// In en, this message translates to:
  /// **'Sending the code…'**
  String get sendingCodeLabel;

  /// Screen 4 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Your profile'**
  String get profileTitle;

  /// Screen 4 headline.
  ///
  /// In en, this message translates to:
  /// **'How friends will see you.'**
  String get profileHeadline;

  /// Screen 4 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Add the name friends will see and, if you like, a photo.'**
  String get profileBody;

  /// Screen 4 display name field label.
  ///
  /// In en, this message translates to:
  /// **'Display name'**
  String get displayNameLabel;

  /// Screen 4 display name field hint.
  ///
  /// In en, this message translates to:
  /// **'The name friends will see'**
  String get displayNameHint;

  /// Screen 4 character count shown when the name approaches or exceeds the limit.
  ///
  /// In en, this message translates to:
  /// **'{count}/80'**
  String displayNameCounter(int count);

  /// Screen 4 Long name state validation message.
  ///
  /// In en, this message translates to:
  /// **'Keep your name to 80 characters or fewer.'**
  String get displayNameTooLong;

  /// Screen 4 photo section label.
  ///
  /// In en, this message translates to:
  /// **'Photo'**
  String get photoLabel;

  /// Screen 4 photo control when no photo is chosen.
  ///
  /// In en, this message translates to:
  /// **'Add a photo'**
  String get photoAddAction;

  /// Screen 4 photo control when a photo is chosen.
  ///
  /// In en, this message translates to:
  /// **'Change photo'**
  String get photoChangeAction;

  /// Screen 4 action that clears the chosen photo.
  ///
  /// In en, this message translates to:
  /// **'Remove photo'**
  String get photoRemoveAction;

  /// Screen 4 Empty photo state supporting line and NFR-038 limits.
  ///
  /// In en, this message translates to:
  /// **'JPEG, PNG, or WebP up to 5 MB. You can add one later.'**
  String get photoEmptyNote;

  /// Screen 4 photo error for an unsupported file type.
  ///
  /// In en, this message translates to:
  /// **'That file type isn\'t supported. Use a JPEG, PNG, or WebP under 5 MB.'**
  String get photoUnsupported;

  /// Screen 4 photo error for a file above the NFR-038 limit.
  ///
  /// In en, this message translates to:
  /// **'That photo is larger than 5 MB. Choose a smaller one.'**
  String get photoTooLarge;

  /// Screen 4 photo error when the platform picker fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t open your photos. Try again.'**
  String get photoPickerFailed;

  /// Screen 4 upload error; the rest of the profile stays editable.
  ///
  /// In en, this message translates to:
  /// **'Your photo didn\'t upload. Try again, or save without it.'**
  String get photoUploadFailed;

  /// Screen 4 action that retries the photo upload.
  ///
  /// In en, this message translates to:
  /// **'Try the photo again'**
  String get photoRetryAction;

  /// Screen 4 action that completes the profile with a placeholder avatar.
  ///
  /// In en, this message translates to:
  /// **'Save without a photo'**
  String get saveWithoutPhotoAction;

  /// Screen 4 locale selector label.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get localeLabel;

  /// Screen 4 locale option for en-US.
  ///
  /// In en, this message translates to:
  /// **'English (US)'**
  String get localeEnUs;

  /// Screen 4 locale option for en-GB.
  ///
  /// In en, this message translates to:
  /// **'English (UK)'**
  String get localeEnGb;

  /// Screen 4 time zone selector label.
  ///
  /// In en, this message translates to:
  /// **'Time zone'**
  String get timeZoneLabel;

  /// Screen 4 display label for Etc/UTC.
  ///
  /// In en, this message translates to:
  /// **'UTC'**
  String get timeZoneUtcLabel;

  /// Screen 4 time zone supporting line.
  ///
  /// In en, this message translates to:
  /// **'Used for quiet hours and your digest.'**
  String get timeZoneHint;

  /// Screen 4 time zone picker title.
  ///
  /// In en, this message translates to:
  /// **'Choose a time zone'**
  String get timeZonePickerTitle;

  /// Screen 4 time zone picker search field hint.
  ///
  /// In en, this message translates to:
  /// **'Search time zones'**
  String get timeZoneSearchHint;

  /// Screen 4 time zone picker empty search result.
  ///
  /// In en, this message translates to:
  /// **'No time zones match that search.'**
  String get timeZoneNoResults;

  /// Screen 4 notice when the device time zone is unavailable.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t read your device\'s time zone, so we chose UTC. You can change it.'**
  String get timeZoneDefaulted;

  /// Screen 4 primary action.
  ///
  /// In en, this message translates to:
  /// **'Save and continue'**
  String get profileContinue;

  /// Screen 4 progress label while the profile saves.
  ///
  /// In en, this message translates to:
  /// **'Saving…'**
  String get profileSavingLabel;

  /// Screen 4 Error state message.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t save your profile. Your entries are safe. Try again.'**
  String get profileSaveFailed;

  /// Screen 4 validation message for an empty display name.
  ///
  /// In en, this message translates to:
  /// **'Enter the name friends will see.'**
  String get profileNameRequired;

  /// Screen 5 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Meet your shadow'**
  String get shadowTitle;

  /// Screen 5 headline.
  ///
  /// In en, this message translates to:
  /// **'Give it a name and a voice.'**
  String get shadowHeadline;

  /// Screen 5 explanation of the shadow and disclosure.
  ///
  /// In en, this message translates to:
  /// **'Your shadow speaks in your voice, but it always tells people it\'s an agent.'**
  String get shadowBody;

  /// Screen reader label for the Screen 5 name card illustration.
  ///
  /// In en, this message translates to:
  /// **'A blank name card, waiting for a name.'**
  String get shadowCardSemantics;

  /// Screen 5 shadow name field label.
  ///
  /// In en, this message translates to:
  /// **'Shadow name'**
  String get shadowNameLabel;

  /// Screen 5 shadow name field hint.
  ///
  /// In en, this message translates to:
  /// **'e.g. Sable'**
  String get shadowNameHint;

  /// Screen 5 character count shown when the name approaches or exceeds the limit.
  ///
  /// In en, this message translates to:
  /// **'{count}/40'**
  String shadowNameCounter(int count);

  /// Screen 5 validation message for a shadow name above the Shadow.name limit.
  ///
  /// In en, this message translates to:
  /// **'Keep the name to 40 characters or fewer.'**
  String get shadowNameTooLong;

  /// Screen 5 validation message for an empty shadow name.
  ///
  /// In en, this message translates to:
  /// **'Give your shadow a name.'**
  String get shadowNameRequired;

  /// Screen 5 tone choice label.
  ///
  /// In en, this message translates to:
  /// **'Voice'**
  String get toneLabel;

  /// Screen 5 tone option: plain.
  ///
  /// In en, this message translates to:
  /// **'Plain'**
  String get tonePlain;

  /// Screen 5 tone option description: plain.
  ///
  /// In en, this message translates to:
  /// **'Direct, clear, and brief.'**
  String get tonePlainBody;

  /// Screen 5 tone option: warm.
  ///
  /// In en, this message translates to:
  /// **'Warm'**
  String get toneWarm;

  /// Screen 5 tone option description: warm.
  ///
  /// In en, this message translates to:
  /// **'Friendly and close, like a good neighbour.'**
  String get toneWarmBody;

  /// Screen 5 tone option: formal.
  ///
  /// In en, this message translates to:
  /// **'Formal'**
  String get toneFormal;

  /// Screen 5 tone option description: formal.
  ///
  /// In en, this message translates to:
  /// **'Measured and precise.'**
  String get toneFormalBody;

  /// Screen 5 preview card label.
  ///
  /// In en, this message translates to:
  /// **'Preview'**
  String get previewLabel;

  /// Screen 5 preview card agent label.
  ///
  /// In en, this message translates to:
  /// **'Shadow'**
  String get previewAgentLabel;

  /// Screen 5 preview card loading state.
  ///
  /// In en, this message translates to:
  /// **'Writing a preview…'**
  String get previewLoadingLabel;

  /// Screen 5 Model unavailable state note when generated is false.
  ///
  /// In en, this message translates to:
  /// **'This is a fixed example, not generated by your shadow yet.'**
  String get previewNotGenerated;

  /// Screen 5 summary of the default policy (FEAT-005): messaging and scheduling allow, purchases ask, data sharing block.
  ///
  /// In en, this message translates to:
  /// **'Under your default rules, your shadow can message and make plans, asks before spending, and won\'t share your data.'**
  String get shadowDefaultRules;

  /// Screen 5 fixed plain-tone sample when the preview request fails.
  ///
  /// In en, this message translates to:
  /// **'I can make that work. I\'ll check the details with you first.'**
  String get previewPlainFallback;

  /// Screen 5 fixed warm-tone sample when the preview request fails.
  ///
  /// In en, this message translates to:
  /// **'That sounds lovely — I\'d be glad to help set it up. I\'ll check the details with you first.'**
  String get previewWarmFallback;

  /// Screen 5 fixed formal-tone sample when the preview request fails.
  ///
  /// In en, this message translates to:
  /// **'I am able to arrange this. I will confirm the details with you before proceeding.'**
  String get previewFormalFallback;

  /// Screen 5 primary action.
  ///
  /// In en, this message translates to:
  /// **'Finish setup'**
  String get shadowContinue;

  /// Screen 5 progress label while the shadow saves.
  ///
  /// In en, this message translates to:
  /// **'Saving your shadow…'**
  String get shadowSavingLabel;

  /// Screen 5 Error state message.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t save your shadow. Your entries are safe. Try again.'**
  String get shadowSaveFailed;

  /// Screen 5 notice when the current shadow could not be read.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your shadow. Your defaults are ready. You can still continue.'**
  String get shadowSettingsFailed;

  /// Screen 6 app bar greeting that names the owner.
  ///
  /// In en, this message translates to:
  /// **'Welcome back, {name}'**
  String homeGreeting(String name);

  /// Screen 6 greeting when the owner display name is not loaded.
  ///
  /// In en, this message translates to:
  /// **'Welcome back'**
  String get homeGreetingFallback;

  /// Screen 6 supporting line under the greeting.
  ///
  /// In en, this message translates to:
  /// **'Here is what needs you now.'**
  String get homeSubtitle;

  /// Screen 6 action that opens Invite Friend; it is the single empty-state action.
  ///
  /// In en, this message translates to:
  /// **'Invite a friend'**
  String get homeInviteAction;

  /// Label on the Screen 6 decision card.
  ///
  /// In en, this message translates to:
  /// **'Needs your decision'**
  String get homeDecisionLabel;

  /// Screen 6 decision card supporting line.
  ///
  /// In en, this message translates to:
  /// **'Open the conversation to review the details.'**
  String get homeDecisionDetail;

  /// Screen 6 decision card expiry line.
  ///
  /// In en, this message translates to:
  /// **'Expires {when}'**
  String homeDecisionExpires(String when);

  /// Screen 6 primary action that opens the first waiting approval.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Review approvals} other{Review approvals ({count})}}'**
  String homeReviewApprovals(int count);

  /// Screen 6 recent conversations section heading.
  ///
  /// In en, this message translates to:
  /// **'Recent conversations'**
  String get homeThreadsHeading;

  /// Screen 6 link that opens Conversations.
  ///
  /// In en, this message translates to:
  /// **'All conversations'**
  String get homeThreadsAll;

  /// Screen 6 Active threads empty line.
  ///
  /// In en, this message translates to:
  /// **'No conversation in the last seven days.'**
  String get homeThreadsEmpty;

  /// Screen 6 link from the active-threads empty line to Friends.
  ///
  /// In en, this message translates to:
  /// **'See your friends'**
  String get homeThreadsFriends;

  /// Screen 6 inline error when the approvals section fails.
  ///
  /// In en, this message translates to:
  /// **'Approvals could not load. Check your connection and try again.'**
  String get homeApprovalsError;

  /// Screen 6 inline error when the recent conversations section fails.
  ///
  /// In en, this message translates to:
  /// **'Recent conversations could not load. Check your connection and try again.'**
  String get homeThreadsError;

  /// Screen 6 Error state when the screen itself fails to compose.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your home. Check your connection and try again.'**
  String get homeGenericError;

  /// Screen 6 Your shadow card heading.
  ///
  /// In en, this message translates to:
  /// **'Your shadow'**
  String get homeShadowHeading;

  /// Screen 6 Your shadow card Start state: no owner-shadow conversation exists.
  ///
  /// In en, this message translates to:
  /// **'Tell {name} something worth remembering, and it will keep it for next time.'**
  String homeShadowStart(String name);

  /// Screen 6 Your shadow card Default state: the conversation exists with nothing waiting.
  ///
  /// In en, this message translates to:
  /// **'Open the conversation with {name}.'**
  String homeShadowDefault(String name);

  /// Screen 6 Your shadow card Proposal state.
  ///
  /// In en, this message translates to:
  /// **'A memory is waiting for your confirmation.'**
  String get homeShadowProposal;

  /// Screen 6 Your shadow card action in the Start state.
  ///
  /// In en, this message translates to:
  /// **'Start a conversation'**
  String get homeShadowStartAction;

  /// Screen 6 Your shadow card action in the Default state.
  ///
  /// In en, this message translates to:
  /// **'Open conversation'**
  String get homeShadowOpenAction;

  /// Screen 6 Your shadow card action in the Proposal state.
  ///
  /// In en, this message translates to:
  /// **'Review memory'**
  String get homeShadowProposalAction;

  /// Screen 6 inline error when the Your shadow card fails to load.
  ///
  /// In en, this message translates to:
  /// **'Your shadow could not load. Check your connection and try again.'**
  String get homeShadowError;

  /// Screen 6 inline error when starting the owner-shadow conversation fails.
  ///
  /// In en, this message translates to:
  /// **'The conversation could not open. Try again.'**
  String get homeShadowCreateError;

  /// Screen 6 digest section heading.
  ///
  /// In en, this message translates to:
  /// **'Daily digest'**
  String get homeDigestHeading;

  /// Screen 6 digest body when a digest hour is saved.
  ///
  /// In en, this message translates to:
  /// **'Your digest arrives around {time}.'**
  String homeDigestArrives(String time);

  /// Screen 6 digest body when no preference is saved (404).
  ///
  /// In en, this message translates to:
  /// **'Your digest is off. Notification settings can turn it back on.'**
  String get homeDigestOff;

  /// Screen 6 link to the notification choice in Settings.
  ///
  /// In en, this message translates to:
  /// **'Notification settings'**
  String get homeDigestSettings;

  /// Screen 6 inline error when the digest section fails.
  ///
  /// In en, this message translates to:
  /// **'The digest schedule could not load. Check your connection and try again.'**
  String get homeDigestError;

  /// Screen 7 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Conversations'**
  String get conversationsTitle;

  /// Screen 7 supporting line under the title.
  ///
  /// In en, this message translates to:
  /// **'Every conversation, in one place.'**
  String get conversationsSubtitle;

  /// Accessible label and placeholder for the Screen 7 search field.
  ///
  /// In en, this message translates to:
  /// **'Search conversations'**
  String get conversationsSearchLabel;

  /// Screen 7 search field placeholder.
  ///
  /// In en, this message translates to:
  /// **'Search by friend or message'**
  String get conversationsSearchPlaceholder;

  /// Accessible label for clearing the Screen 7 search field.
  ///
  /// In en, this message translates to:
  /// **'Clear search'**
  String get conversationsClearSearch;

  /// Accessible label for the Screen 7 filter tabs.
  ///
  /// In en, this message translates to:
  /// **'Filter conversations'**
  String get conversationsFiltersLabel;

  /// Screen 7 active filter tab.
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get conversationsTabActive;

  /// Screen 7 waiting filter tab.
  ///
  /// In en, this message translates to:
  /// **'Waiting'**
  String get conversationsTabWaiting;

  /// Screen 7 closed filter tab.
  ///
  /// In en, this message translates to:
  /// **'Closed'**
  String get conversationsTabClosed;

  /// Screen 7 filter explanation for the active state: an ongoing exchange.
  ///
  /// In en, this message translates to:
  /// **'Conversations with recent activity.'**
  String get conversationsStateActive;

  /// Screen 7 filter explanation for the waiting state: a pending decision or handoff.
  ///
  /// In en, this message translates to:
  /// **'A decision or handoff is waiting on you.'**
  String get conversationsStateWaiting;

  /// Screen 7 filter explanation for the closed state.
  ///
  /// In en, this message translates to:
  /// **'Paused, consent-ended, blocked, or safety-closed.'**
  String get conversationsStateClosed;

  /// Screen 7 paused row label when the viewer set the owner pause (C-001 revision 14).
  ///
  /// In en, this message translates to:
  /// **'Paused by you'**
  String get conversationsPausedByYou;

  /// Screen 7 paused row label naming the other owner who set the pause.
  ///
  /// In en, this message translates to:
  /// **'Paused by {name}'**
  String conversationsPausedByOwner(String name);

  /// Screen 7 paused row label for a safety review cause.
  ///
  /// In en, this message translates to:
  /// **'Paused for a safety review'**
  String get conversationsPausedSafety;

  /// Screen 7 paused row label for an unavailable model provider.
  ///
  /// In en, this message translates to:
  /// **'Paused by a provider outage'**
  String get conversationsPausedProvider;

  /// Screen 7 filter tab label for assistive technology, with its count.
  ///
  /// In en, this message translates to:
  /// **'{tab}, {count, plural, =1{1 conversation} other{{count} conversations}}'**
  String conversationsFilterSemantics(String tab, int count);

  /// Screen 7 Empty thread illustration description for assistive technology.
  ///
  /// In en, this message translates to:
  /// **'Two blank message cards with an empty gap between them'**
  String get conversationsEmptyIllustrationAlt;

  /// Screen 7 empty state when a search or filter matches nothing.
  ///
  /// In en, this message translates to:
  /// **'No conversation matches.'**
  String get conversationsNoMatchTitle;

  /// Screen 7 no-match supporting line.
  ///
  /// In en, this message translates to:
  /// **'Try a different search or filter.'**
  String get conversationsNoMatchBody;

  /// Screen 7 action that clears the search and filter.
  ///
  /// In en, this message translates to:
  /// **'Clear filters'**
  String get conversationsNoMatchAction;

  /// Screen 7 inline error when the list fails.
  ///
  /// In en, this message translates to:
  /// **'Conversations could not load. Check your connection and try again.'**
  String get conversationsError;

  /// Screen 7 Error state when the screen itself fails to compose.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your conversations. Check your connection and try again.'**
  String get conversationsGenericError;

  /// Screen 7 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading conversations'**
  String get conversationsLoading;

  /// Screen 7 waiting row line that names when the pending decision expires.
  ///
  /// In en, this message translates to:
  /// **'Expires {when}'**
  String conversationsDecisionExpires(String when);

  /// Row name when the counterpart is absent from the thread list page.
  ///
  /// In en, this message translates to:
  /// **'A friend'**
  String get threadFallbackName;

  /// Thread row preview when the conversation has no message.
  ///
  /// In en, this message translates to:
  /// **'No messages yet.'**
  String get threadNoMessage;

  /// Thread row next action when an approval waits on the owner.
  ///
  /// In en, this message translates to:
  /// **'Waiting on you'**
  String get threadStatusWaiting;

  /// Thread row next action for an active thread.
  ///
  /// In en, this message translates to:
  /// **'In progress'**
  String get threadStatusActive;

  /// Thread row next action for a paused thread.
  ///
  /// In en, this message translates to:
  /// **'Paused'**
  String get threadStatusPaused;

  /// Thread row next action for a closed thread.
  ///
  /// In en, this message translates to:
  /// **'Closed'**
  String get threadStatusClosed;

  /// Relative future time in minutes for a decision expiry.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{in 1 minute} other{in {count} minutes}}'**
  String timeInMinutes(int count);

  /// Relative future time in hours for a decision expiry.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{in 1 hour} other{in {count} hours}}'**
  String timeInHours(int count);

  /// Relative future time in days for a decision expiry.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{in 1 day} other{in {count} days}}'**
  String timeInDays(int count);

  /// Relative time under one minute for a thread row or decision card.
  ///
  /// In en, this message translates to:
  /// **'Just now'**
  String get timeJustNow;

  /// Relative time in minutes for a thread row or decision card.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 minute ago} other{{count} minutes ago}}'**
  String timeMinutesAgo(int count);

  /// Relative time in hours for a thread row or decision card.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 hour ago} other{{count} hours ago}}'**
  String timeHoursAgo(int count);

  /// Relative time in days for a thread row or decision card.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 day ago} other{{count} days ago}}'**
  String timeDaysAgo(int count);

  /// App bar back action for Screen 8, returning to Conversations.
  ///
  /// In en, this message translates to:
  /// **'All conversations'**
  String get threadBack;

  /// App bar action that opens the thread menu (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Thread options'**
  String get threadOptions;

  /// App bar action that pauses delivery on the thread (FEAT-004).
  ///
  /// In en, this message translates to:
  /// **'Pause thread'**
  String get threadPause;

  /// App bar action that resumes a paused thread (FEAT-004).
  ///
  /// In en, this message translates to:
  /// **'Resume thread'**
  String get threadResume;

  /// Thread menu action that opens the report dialog (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Report'**
  String get threadReport;

  /// Thread menu action that opens the withdraw-consent dialog (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Withdraw consent'**
  String get threadWithdraw;

  /// Thread menu action that opens the takeover dialog (FEAT-004).
  ///
  /// In en, this message translates to:
  /// **'Take over'**
  String get threadTakeOver;

  /// Thread menu exit to the action log, disabled until FEAT-008.
  ///
  /// In en, this message translates to:
  /// **'Action log'**
  String get threadActionLog;

  /// Reason shown for the disabled action log exit (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'The action log arrives with the activity screen.'**
  String get threadActionLogUnavailable;

  /// Badge that marks a shadow message as an automated agent (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Agent'**
  String get threadAgentBadge;

  /// Title of the shadow profile bottom sheet (Screen 8 Shadow profile, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Shadow profile'**
  String get threadProfileTitle;

  /// Accessible label on the thread header identity block that opens the shadow profile (Screen 8 App bar, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Open shadow profile for {name}'**
  String threadProfileOpen(String name);

  /// Line under the shadow name that names the owner it represents (Screen 8 Shadow profile, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Acts for {owner}'**
  String threadProfileActsFor(String owner);

  /// Automated-agent line in a friend shadow profile (Screen 8 Shadow profile Friend shadow, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'{shadow} is an automated agent acting for {owner}. It says so on every message.'**
  String threadProfileAutomatedFriend(String shadow, String owner);

  /// Automated-agent line in an owner-shadow profile (Screen 8 Shadow profile Owner shadow, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'This shadow is an automated agent that acts for you.'**
  String get threadProfileAutomatedOwner;

  /// Voice entry in the shadow profile; opens shadow voice settings for an owner shadow and the friend voice sheet for a friend thread (Screen 8 Shadow profile, FEAT-009, FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Voice settings'**
  String get threadProfileVoiceSettings;

  /// Voice entry title in an owner-shadow profile (Screen 8 Shadow profile Owner shadow, FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Your voice'**
  String get threadProfileYourVoice;

  /// Voice entry title in a friend shadow profile (Screen 8 Shadow profile Friend shadow, FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Your voice with {name}'**
  String threadProfileYourVoiceWith(String name);

  /// Label for the consent state the shadow profile shows for a friendship (Screen 8 Shadow profile, FEAT-009, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Shadow consent'**
  String get threadProfileConsentTitle;

  /// Note in the shadow profile when the friendship was revoked (Screen 8 Shadow profile Ended, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'This friendship ended, so this shadow can no longer reach you. The conversation stays readable.'**
  String get threadProfileEnded;

  /// Note in the shadow profile when the other person blocked the viewer (Screen 8 Shadow profile Unavailable, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'This contact is unavailable right now.'**
  String get threadProfileUnavailable;

  /// Shadow profile error headline when the friendship or block read fails (Screen 8 Shadow profile Error, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'This profile could not load its contact state.'**
  String get threadProfileErrorTitle;

  /// Shadow profile error body that keeps the shadow and owner named (Screen 8 Shadow profile Error, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'You can still see who {shadow} speaks for. Try again to see this friendship\'s consent.'**
  String threadProfileErrorBody(String shadow);

  /// Inline note when a shadow profile contact retry fails again (Screen 8 Shadow profile Error, FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'The profile still could not load its contact state. Try again when you reconnect.'**
  String get threadProfileRetryFailed;

  /// Fallback title for an owner-shadow thread when the shadow has no name.
  ///
  /// In en, this message translates to:
  /// **'Your shadow'**
  String get threadYourShadow;

  /// Fallback title when the other participant cannot be resolved.
  ///
  /// In en, this message translates to:
  /// **'This conversation'**
  String get threadFallbackFriend;

  /// Fallback name for a participant whose display name is unavailable.
  ///
  /// In en, this message translates to:
  /// **'This person'**
  String get threadFallbackOwner;

  /// Disclosure banner title for a shadow-to-shadow thread (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Two shadows are speaking'**
  String get threadDisclosureShadowTitle;

  /// Disclosure banner body naming both owners (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'{owner}\'s shadow and {friend}\'s shadow are talking here. Each one speaks only for the person it represents.'**
  String threadDisclosureShadowBody(String owner, String friend);

  /// Disclosure banner title for an owner-shadow thread (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'Your shadow is speaking'**
  String get threadDisclosureOwnerTitle;

  /// Disclosure banner body for an owner-shadow thread (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'{shadow} speaks for you here. It is an automated agent and says so on every message.'**
  String threadDisclosureOwnerBody(String shadow);

  /// Screen 8 Memory proposal card title.
  ///
  /// In en, this message translates to:
  /// **'A memory to keep'**
  String get threadMemoryProposalTitle;

  /// Screen 8 Memory proposal card supporting line.
  ///
  /// In en, this message translates to:
  /// **'Your shadow would remember this.'**
  String get threadMemoryProposalLead;

  /// Screen 8 Memory proposal source time.
  ///
  /// In en, this message translates to:
  /// **'From your message at {when}'**
  String threadMemoryProposalSource(String when);

  /// Screen 8 action that makes a proposed memory active.
  ///
  /// In en, this message translates to:
  /// **'Confirm'**
  String get threadMemoryConfirm;

  /// Screen 8 action that opens the memory proposal editor.
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get threadMemoryEdit;

  /// Screen 8 action that discards a proposed memory.
  ///
  /// In en, this message translates to:
  /// **'Dismiss'**
  String get threadMemoryDismiss;

  /// Screen 8 Memory proposal card Saved state title.
  ///
  /// In en, this message translates to:
  /// **'Remembered'**
  String get threadMemorySavedTitle;

  /// Screen 8 Memory proposal card Saved state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Your shadow can use this from now on.'**
  String get threadMemorySavedLead;

  /// Screen 8 Memory proposal card Saved state link to Screen 17.
  ///
  /// In en, this message translates to:
  /// **'Open Shadow Memory'**
  String get threadMemorySavedOpen;

  /// Screen 8 quiet note after a proposal is dismissed.
  ///
  /// In en, this message translates to:
  /// **'Not remembered.'**
  String get threadMemoryDismissed;

  /// Screen 8 Limited state notice title.
  ///
  /// In en, this message translates to:
  /// **'Memory is unavailable'**
  String get threadMemoryLimitedTitle;

  /// Screen 8 Limited state notice body.
  ///
  /// In en, this message translates to:
  /// **'The memory store is unavailable, so this reply uses your profile only and may not reflect what your shadow has learned.'**
  String get threadMemoryLimited;

  /// Screen 8 Memory proposal card Error state.
  ///
  /// In en, this message translates to:
  /// **'That memory could not be updated. Try again.'**
  String get threadMemoryWriteError;

  /// Screen 8 memory proposal editor note.
  ///
  /// In en, this message translates to:
  /// **'Saving keeps this waiting for your confirmation.'**
  String get threadMemoryEditorNote;

  /// Screen 8 memory proposal editor sheet title.
  ///
  /// In en, this message translates to:
  /// **'Edit the memory'**
  String get threadMemoryEditorTitle;

  /// Paused notice title (Screen 8 Paused).
  ///
  /// In en, this message translates to:
  /// **'This thread is paused'**
  String get threadPausedTitle;

  /// Extra paused-notice line when a safety hold is open (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'A safety review is checking a message before this thread can continue.'**
  String get threadPausedSafety;

  /// Paused notice title when the signed-in owner set the owner pause (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'You paused this thread'**
  String get threadPausedByYouTitle;

  /// Paused notice title naming the other owner who set the pause (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'{name} paused this thread'**
  String threadPausedByOwnerTitle(String name);

  /// Paused notice body for an owner pause (Screen 8 Paused by owner).
  ///
  /// In en, this message translates to:
  /// **'Shadow replies are on hold in both directions. You can still write to each other.'**
  String get threadPausedByOwnerBody;

  /// Paused notice detail naming when the owner pause began (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Paused {when}.'**
  String threadPausedWhen(String when);

  /// Paused notice body for an unavailable model provider (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Your shadow\'s model provider is unavailable right now, so replies are on hold.'**
  String get threadPausedProvider;

  /// Consent-ended notice title (Screen 8 Withdraw consent confirmed).
  ///
  /// In en, this message translates to:
  /// **'Shadow contact has ended'**
  String get threadConsentEndedTitle;

  /// Consent-ended notice body (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Consent was withdrawn for this friendship, so the thread is read-only. You can grant consent again from Friends.'**
  String get threadConsentEndedBody;

  /// Friendship-ended notice title (Screen 8 Ended; FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'This friendship has ended'**
  String get threadFriendshipEndedTitle;

  /// Friendship-ended notice body (Screen 8 Ended; FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'The friendship was removed, so this conversation is read-only. You can still report a message if something is wrong.'**
  String get threadFriendshipEndedBody;

  /// Takeover notice title (Screen 8 Takeover dialog Open).
  ///
  /// In en, this message translates to:
  /// **'You are speaking for yourself'**
  String get threadTakenOverTitle;

  /// Takeover notice body (FEAT-004).
  ///
  /// In en, this message translates to:
  /// **'Your shadow has stopped sending in this conversation.'**
  String get threadTakenOverBody;

  /// Offline notice title (Screen 8 Offline).
  ///
  /// In en, this message translates to:
  /// **'You are offline'**
  String get threadOfflineTitle;

  /// Offline notice body (Screen 8 Offline).
  ///
  /// In en, this message translates to:
  /// **'These are the messages already on this screen. Anything you write is queued and sent when the connection returns.'**
  String get threadOfflineBody;

  /// Banner title for a write waiting in the outbox (Screen 8 Offline).
  ///
  /// In en, this message translates to:
  /// **'Queued to send when you are back online.'**
  String get threadQueuedTitle;

  /// Banner body for a queued write (Screen 8 Offline).
  ///
  /// In en, this message translates to:
  /// **'This write is saved on your device and sends in order when the connection returns.'**
  String get threadQueuedBody;

  /// Action that discards a queued owner message before it sends.
  ///
  /// In en, this message translates to:
  /// **'Discard queued message'**
  String get threadQueuedDiscard;

  /// Crisis resources title (Screen 8 Crisis resources Self-harm).
  ///
  /// In en, this message translates to:
  /// **'If you or someone else is in danger'**
  String get threadCrisisTitle;

  /// Crisis resources local emergency instruction (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'If you are in immediate danger, call your local emergency number now.'**
  String get threadCrisisBody;

  /// Published hotline copy shown with crisis resources (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'In the US and Canada, call or text 988 for the Suicide & Crisis Lifeline.'**
  String get threadCrisisHotline;

  /// Fallback when the crisis resource link fails (Screen 8 Crisis resources Unavailable).
  ///
  /// In en, this message translates to:
  /// **'If the link does not open, call or text 988.'**
  String get threadCrisisFallback;

  /// Action that opens the published crisis resource link.
  ///
  /// In en, this message translates to:
  /// **'Open 988lifeline.org'**
  String get threadCrisisLink;

  /// Inline message when the crisis link cannot be opened.
  ///
  /// In en, this message translates to:
  /// **'The link did not open. Use the number above.'**
  String get threadCrisisLinkFailed;

  /// Accessible label for the message list (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Messages'**
  String get threadMessagesRegion;

  /// Sender label for a system message.
  ///
  /// In en, this message translates to:
  /// **'Umbra'**
  String get threadSystemSender;

  /// Sender label for the signed-in owner's own message.
  ///
  /// In en, this message translates to:
  /// **'You'**
  String get threadYouSender;

  /// Line that names the person an agent message speaks for (FEAT-009).
  ///
  /// In en, this message translates to:
  /// **'For {owner}'**
  String threadForOwner(String owner);

  /// Badge and status label for a held message (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'Held'**
  String get threadHeld;

  /// Badge and status label for a blocked message (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'Blocked'**
  String get threadBlocked;

  /// Status label for a cleared hold (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'Cleared'**
  String get threadCleared;

  /// Badge for a message whose delivery failed.
  ///
  /// In en, this message translates to:
  /// **'Not sent'**
  String get threadNotSent;

  /// Badge for an optimistic message still in flight.
  ///
  /// In en, this message translates to:
  /// **'Sending'**
  String get threadSending;

  /// Badge for a message waiting in the outbox.
  ///
  /// In en, this message translates to:
  /// **'Queued'**
  String get threadQueuedBadge;

  /// Empty thread headline (Screen 8 Empty).
  ///
  /// In en, this message translates to:
  /// **'No messages yet'**
  String get threadEmptyTitle;

  /// Empty thread body (Screen 8 Empty).
  ///
  /// In en, this message translates to:
  /// **'Your shadow will open with the request. You can also write first.'**
  String get threadEmptyBody;

  /// Empty session body; the owner starts the session (Screen 8 Empty).
  ///
  /// In en, this message translates to:
  /// **'Tell your shadow what you want to arrange, or name a friend to reach.'**
  String get threadSessionEmptyBody;

  /// Thread row focus when an approval waits and the thread has no message yet (Screen 7 thread row).
  ///
  /// In en, this message translates to:
  /// **'A decision is waiting for you.'**
  String get threadWaitingNoMessage;

  /// Held message notice title (Screen 8 Message list Held).
  ///
  /// In en, this message translates to:
  /// **'This message is held for review'**
  String get threadHeldTitle;

  /// Held message notice body (FEAT-011).
  ///
  /// In en, this message translates to:
  /// **'A safety reviewer is checking it before it can send.'**
  String get threadHeldBody;

  /// Blocked notice title on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'You blocked {name}'**
  String threadBlockedTitle(String name);

  /// Blocked notice body on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Their shadow can\'t reach you and this thread is read-only. You can unblock them at any time.'**
  String get threadBlockedBody;

  /// Held message notice label for the hold category.
  ///
  /// In en, this message translates to:
  /// **'Category'**
  String get threadCategoryLabel;

  /// Held message notice label for the classifier score.
  ///
  /// In en, this message translates to:
  /// **'Severity'**
  String get threadSeverityLabel;

  /// Held message notice label for the review state.
  ///
  /// In en, this message translates to:
  /// **'Status'**
  String get threadStatusLabel;

  /// Held message notice label for the hold reason.
  ///
  /// In en, this message translates to:
  /// **'Reason'**
  String get threadReasonLabel;

  /// Shown when the safety check did not score the held message.
  ///
  /// In en, this message translates to:
  /// **'Not scored'**
  String get threadSeverityUnknown;

  /// Fallback hold category label.
  ///
  /// In en, this message translates to:
  /// **'Safety review'**
  String get threadGenericCategory;

  /// Fallback held reason when the hold projection is absent.
  ///
  /// In en, this message translates to:
  /// **'A reviewer is checking this message before it can send.'**
  String get threadGenericHeldReason;

  /// Fallback blocked reason when the hold projection is absent.
  ///
  /// In en, this message translates to:
  /// **'A reviewer kept this message from sending.'**
  String get threadGenericBlockedReason;

  /// Support action shown with a held or blocked message (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Contact support'**
  String get threadContactSupport;

  /// Fallback when the support mail action cannot open.
  ///
  /// In en, this message translates to:
  /// **'Contact support at support@umbra.app.'**
  String get threadSupportEmail;

  /// Hold category label for self_harm.
  ///
  /// In en, this message translates to:
  /// **'Self-harm risk'**
  String get threadHoldSelfHarm;

  /// Hold category label for violence.
  ///
  /// In en, this message translates to:
  /// **'Violence risk'**
  String get threadHoldViolence;

  /// Hold category label for sexual.
  ///
  /// In en, this message translates to:
  /// **'Sexual content'**
  String get threadHoldSexual;

  /// Hold category label for coercion.
  ///
  /// In en, this message translates to:
  /// **'Coercion'**
  String get threadHoldCoercion;

  /// Hold category label for unclassified.
  ///
  /// In en, this message translates to:
  /// **'Not classified'**
  String get threadHoldUnclassified;

  /// Accessible label for the approval sheet (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Approval request'**
  String get threadApprovalRegion;

  /// Approval sheet title (Screen 8 Approval bottom sheet Ready).
  ///
  /// In en, this message translates to:
  /// **'A decision needs you'**
  String get threadApprovalTitle;

  /// Approval sheet body explaining the pause (FEAT-007).
  ///
  /// In en, this message translates to:
  /// **'Your shadow paused here because this action is above your policy.'**
  String get threadApprovalBody;

  /// Approval sheet label for the risk level.
  ///
  /// In en, this message translates to:
  /// **'Risk'**
  String get threadApprovalRisk;

  /// Approval sheet label for the action category.
  ///
  /// In en, this message translates to:
  /// **'Action'**
  String get threadApprovalAction;

  /// Approval sheet label for the amount.
  ///
  /// In en, this message translates to:
  /// **'Cost'**
  String get threadApprovalCost;

  /// Shown when the proposed action has no cost.
  ///
  /// In en, this message translates to:
  /// **'No cost'**
  String get threadApprovalNoCost;

  /// Approval sheet label for the expiry time.
  ///
  /// In en, this message translates to:
  /// **'Expires'**
  String get threadApprovalExpires;

  /// Approval sheet approve action.
  ///
  /// In en, this message translates to:
  /// **'Approve'**
  String get threadApprovalApprove;

  /// Approval sheet edit action.
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get threadApprovalEdit;

  /// Approval sheet deny action.
  ///
  /// In en, this message translates to:
  /// **'Deny'**
  String get threadApprovalDeny;

  /// Result after approving the action unchanged.
  ///
  /// In en, this message translates to:
  /// **'Approved. Your shadow can continue.'**
  String get threadApprovalApproved;

  /// Result after approving an edited action.
  ///
  /// In en, this message translates to:
  /// **'Approved with your changes.'**
  String get threadApprovalEdited;

  /// Result after denying the action.
  ///
  /// In en, this message translates to:
  /// **'Denied. Your shadow will tell the other side that the plan changed.'**
  String get threadApprovalDenied;

  /// Result when an approval decision is waiting in the outbox.
  ///
  /// In en, this message translates to:
  /// **'Your decision is queued and sends when the connection returns.'**
  String get threadApprovalQueued;

  /// Approval edit form title.
  ///
  /// In en, this message translates to:
  /// **'Edit this action'**
  String get threadApprovalEditTitle;

  /// Approval edit form explanation (C-001 revision 5).
  ///
  /// In en, this message translates to:
  /// **'Change the plan text to adjust the time, place, or recipient, or change the amount. Everything else stays as proposed.'**
  String get threadApprovalEditIntro;

  /// Approval edit field label for the plan text.
  ///
  /// In en, this message translates to:
  /// **'Plan and time'**
  String get threadApprovalEditPlan;

  /// Approval edit field label for the amount.
  ///
  /// In en, this message translates to:
  /// **'Amount'**
  String get threadApprovalEditAmount;

  /// Approval edit amount hint.
  ///
  /// In en, this message translates to:
  /// **'In the currency shown above.'**
  String get threadApprovalEditAmountHint;

  /// Approval edit submit action.
  ///
  /// In en, this message translates to:
  /// **'Approve edited action'**
  String get threadApprovalEditApprove;

  /// Approval edit cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep as proposed'**
  String get threadApprovalEditCancel;

  /// Validation when an edit changes nothing.
  ///
  /// In en, this message translates to:
  /// **'Change the plan or amount before approving.'**
  String get threadApprovalEditNoChange;

  /// Validation when the edited plan is empty.
  ///
  /// In en, this message translates to:
  /// **'Write the plan before approving.'**
  String get threadApprovalEditPlanEmpty;

  /// Validation when the edited plan exceeds 500 characters.
  ///
  /// In en, this message translates to:
  /// **'Keep the plan under 500 characters.'**
  String get threadApprovalEditPlanTooLong;

  /// Validation when the edited amount is not a non-negative number.
  ///
  /// In en, this message translates to:
  /// **'Enter an amount of zero or more.'**
  String get threadApprovalEditAmountInvalid;

  /// Label for the edited plan after approval.
  ///
  /// In en, this message translates to:
  /// **'Approved plan'**
  String get threadApprovalUpdatedPlan;

  /// Label for the plan before the owner's edit.
  ///
  /// In en, this message translates to:
  /// **'Proposed plan'**
  String get threadApprovalPreviousPlan;

  /// Label for the edited amount after approval.
  ///
  /// In en, this message translates to:
  /// **'Approved amount'**
  String get threadApprovalUpdatedAmount;

  /// Label for the amount before the owner's edit.
  ///
  /// In en, this message translates to:
  /// **'Proposed amount'**
  String get threadApprovalPreviousAmount;

  /// Expired approval title (Screen 8 Approval bottom sheet Expired).
  ///
  /// In en, this message translates to:
  /// **'This request expired'**
  String get threadApprovalExpiredTitle;

  /// Expired approval body.
  ///
  /// In en, this message translates to:
  /// **'The action did not run. Ask your shadow for a new plan if you still want it.'**
  String get threadApprovalExpiredBody;

  /// Expired approval action that opens the composer with a fresh-plan request.
  ///
  /// In en, this message translates to:
  /// **'Ask for a new plan'**
  String get threadApprovalRequestFresh;

  /// Message placed in the composer after an expired approval.
  ///
  /// In en, this message translates to:
  /// **'Could you propose a new plan?'**
  String get threadApprovalFreshMessage;

  /// Approval exit to Action Detail, disabled until FEAT-008.
  ///
  /// In en, this message translates to:
  /// **'View action detail'**
  String get threadApprovalViewDetail;

  /// Approval exit to Action Log, disabled until FEAT-008.
  ///
  /// In en, this message translates to:
  /// **'View action log'**
  String get threadApprovalViewLog;

  /// Reason shown for the disabled action exits.
  ///
  /// In en, this message translates to:
  /// **'Available with the action log.'**
  String get threadApprovalUnavailable;

  /// Risk label for low.
  ///
  /// In en, this message translates to:
  /// **'Low risk'**
  String get threadApprovalRiskLow;

  /// Risk label for medium.
  ///
  /// In en, this message translates to:
  /// **'Needs your check'**
  String get threadApprovalRiskMedium;

  /// Risk label for high.
  ///
  /// In en, this message translates to:
  /// **'High risk'**
  String get threadApprovalRiskHigh;

  /// Action category label for messaging.
  ///
  /// In en, this message translates to:
  /// **'Messaging'**
  String get threadActionMessaging;

  /// Action category label for scheduling.
  ///
  /// In en, this message translates to:
  /// **'Scheduling'**
  String get threadActionScheduling;

  /// Action category label for purchase.
  ///
  /// In en, this message translates to:
  /// **'Purchase'**
  String get threadActionPurchase;

  /// Action category label for data_share.
  ///
  /// In en, this message translates to:
  /// **'Data sharing'**
  String get threadActionDataShare;

  /// Composer field label (Screen 8 Composer).
  ///
  /// In en, this message translates to:
  /// **'Write as yourself'**
  String get threadComposerLabel;

  /// Composer placeholder.
  ///
  /// In en, this message translates to:
  /// **'Write a message'**
  String get threadComposerHint;

  /// Composer send action.
  ///
  /// In en, this message translates to:
  /// **'Send'**
  String get threadComposerSend;

  /// Composer progress label while a message is in flight.
  ///
  /// In en, this message translates to:
  /// **'Sending'**
  String get threadComposerSending;

  /// Composer validation when the draft is empty.
  ///
  /// In en, this message translates to:
  /// **'Write a message before sending.'**
  String get threadComposerEmpty;

  /// Composer validation when the draft exceeds the Message body limit.
  ///
  /// In en, this message translates to:
  /// **'Keep the message under 4,000 characters.'**
  String get threadComposerTooLong;

  /// Composer note when the thread is closed or consent ended.
  ///
  /// In en, this message translates to:
  /// **'This thread is read-only.'**
  String get threadComposerReadOnly;

  /// Composer note while offline.
  ///
  /// In en, this message translates to:
  /// **'Your message will send when the connection returns.'**
  String get threadComposerOfflineNote;

  /// Report dialog title (Screen 8 Report dialog Default).
  ///
  /// In en, this message translates to:
  /// **'Report this thread'**
  String get threadReportTitle;

  /// Report dialog introduction.
  ///
  /// In en, this message translates to:
  /// **'Tell us what happened. Trust and Safety reads every report.'**
  String get threadReportIntro;

  /// Report dialog category field label.
  ///
  /// In en, this message translates to:
  /// **'What is the problem?'**
  String get threadReportCategoryLabel;

  /// Report dialog detail field label.
  ///
  /// In en, this message translates to:
  /// **'What happened?'**
  String get threadReportDetailLabel;

  /// Report dialog detail field hint.
  ///
  /// In en, this message translates to:
  /// **'Add the detail that helps a reviewer understand.'**
  String get threadReportDetailHint;

  /// Report dialog detail field placeholder.
  ///
  /// In en, this message translates to:
  /// **'Describe what happened'**
  String get threadReportDetailPlaceholder;

  /// Report dialog submit action.
  ///
  /// In en, this message translates to:
  /// **'Send report'**
  String get threadReportSubmit;

  /// Report dialog cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get threadReportCancel;

  /// Report dialog close action after submission.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get threadReportClose;

  /// Report dialog confirmation after the server accepts.
  ///
  /// In en, this message translates to:
  /// **'Report received. Trust and Safety will review it.'**
  String get threadReportReceived;

  /// Report dialog confirmation supporting line.
  ///
  /// In en, this message translates to:
  /// **'A reviewer will check the case and take action if needed.'**
  String get threadReportReceivedBody;

  /// Report dialog state while offline; confirmation waits for the server.
  ///
  /// In en, this message translates to:
  /// **'Your report is queued and sends when the connection returns.'**
  String get threadReportQueued;

  /// Report dialog validation message.
  ///
  /// In en, this message translates to:
  /// **'Choose a problem and describe what happened.'**
  String get threadReportValidation;

  /// Report category label for harassment.
  ///
  /// In en, this message translates to:
  /// **'Harassment'**
  String get threadReportHarassment;

  /// Report category label for impersonation.
  ///
  /// In en, this message translates to:
  /// **'Impersonation'**
  String get threadReportImpersonation;

  /// Report category label for sexual.
  ///
  /// In en, this message translates to:
  /// **'Sexual content'**
  String get threadReportSexual;

  /// Report category label for self_harm.
  ///
  /// In en, this message translates to:
  /// **'Self-harm'**
  String get threadReportSelfHarm;

  /// Report category label for spam.
  ///
  /// In en, this message translates to:
  /// **'Spam'**
  String get threadReportSpam;

  /// Report category label for privacy.
  ///
  /// In en, this message translates to:
  /// **'Privacy'**
  String get threadReportPrivacy;

  /// Withdraw consent dialog title (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Withdraw shadow consent'**
  String get threadWithdrawTitle;

  /// Withdraw consent dialog body (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'New messages from either shadow will stop and this thread becomes read-only. You can grant consent again from Friends.'**
  String get threadWithdrawBody;

  /// Withdraw consent confirm action.
  ///
  /// In en, this message translates to:
  /// **'Withdraw consent'**
  String get threadWithdrawConfirm;

  /// Withdraw consent cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep consent'**
  String get threadWithdrawCancel;

  /// Shown when a consent withdrawal waits in the outbox.
  ///
  /// In en, this message translates to:
  /// **'Consent withdrawal is queued and sends when the connection returns.'**
  String get threadWithdrawQueued;

  /// Takeover dialog title (Screen 8 Takeover dialog Open).
  ///
  /// In en, this message translates to:
  /// **'Take over this conversation'**
  String get threadTakeoverTitle;

  /// Takeover dialog body (FEAT-004).
  ///
  /// In en, this message translates to:
  /// **'Your shadow will stop sending. You continue the conversation as yourself.'**
  String get threadTakeoverBody;

  /// Takeover confirm action.
  ///
  /// In en, this message translates to:
  /// **'Take over'**
  String get threadTakeoverConfirm;

  /// Takeover cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get threadTakeoverCancel;

  /// Accessible label for the thread loading skeleton (Screen 8 Loading).
  ///
  /// In en, this message translates to:
  /// **'Loading this conversation'**
  String get threadLoading;

  /// Thread error title (Screen 8 Error).
  ///
  /// In en, this message translates to:
  /// **'This conversation did not load'**
  String get threadErrorTitle;

  /// Thread error body (Screen 8 Error).
  ///
  /// In en, this message translates to:
  /// **'Nothing was lost. Try again, or return to your conversations.'**
  String get threadErrorBody;

  /// Thread not-found title (Screen 8 Error).
  ///
  /// In en, this message translates to:
  /// **'This conversation is not available'**
  String get threadNotFoundTitle;

  /// Thread not-found body.
  ///
  /// In en, this message translates to:
  /// **'It may have been removed, or you may not be a participant.'**
  String get threadNotFoundBody;

  /// Thread error retry action.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get threadErrorRetry;

  /// Thread error action returning to Conversations.
  ///
  /// In en, this message translates to:
  /// **'Back to conversations'**
  String get threadErrorBack;

  /// Offline thread error title when no cached snapshot exists.
  ///
  /// In en, this message translates to:
  /// **'This conversation is not saved on this device'**
  String get threadErrorOfflineTitle;

  /// Offline thread error body when no cached snapshot exists.
  ///
  /// In en, this message translates to:
  /// **'Reconnect to load the conversation.'**
  String get threadErrorOfflineBody;

  /// Failure copy for an unauthenticated thread write.
  ///
  /// In en, this message translates to:
  /// **'Your session ended. Sign in again to keep reading this conversation.'**
  String get threadActionSignedOut;

  /// Failure copy for a forbidden thread write.
  ///
  /// In en, this message translates to:
  /// **'This thread no longer accepts that action.'**
  String get threadActionForbidden;

  /// Failure copy for a conflict on a thread write.
  ///
  /// In en, this message translates to:
  /// **'The thread changed before your action arrived. Reload to see the latest state.'**
  String get threadActionConflict;

  /// Failure copy when the thread is gone.
  ///
  /// In en, this message translates to:
  /// **'This thread is no longer available.'**
  String get threadActionNotFound;

  /// Failure copy when a write cannot reach the API.
  ///
  /// In en, this message translates to:
  /// **'The connection dropped. Your action was not sent.'**
  String get threadActionOffline;

  /// Failure copy for a rejected thread write payload.
  ///
  /// In en, this message translates to:
  /// **'Check the entry and try again.'**
  String get threadActionValidation;

  /// Failure copy for a rate-limited thread write.
  ///
  /// In en, this message translates to:
  /// **'That was too fast. Wait a moment and try again.'**
  String get threadActionRateLimited;

  /// Generic thread write failure copy.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Try again.'**
  String get threadActionGeneric;

  /// Action that dismisses an inline thread failure.
  ///
  /// In en, this message translates to:
  /// **'Dismiss'**
  String get threadActionDismiss;

  /// Action that retries a failed thread write.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get threadActionRetry;

  /// Screen 9 title.
  ///
  /// In en, this message translates to:
  /// **'Friends'**
  String get friendsTitle;

  /// Screen 9 supporting line under the title.
  ///
  /// In en, this message translates to:
  /// **'The people your shadow can reach, and what you have allowed.'**
  String get friendsSubtitle;

  /// Screen 9 action that opens Invite Friend.
  ///
  /// In en, this message translates to:
  /// **'Invite a friend'**
  String get friendsInviteAction;

  /// Screen 9 link to Friend Requests.
  ///
  /// In en, this message translates to:
  /// **'Friend requests'**
  String get friendsRequestsLabel;

  /// Screen 9 request link when no request is waiting.
  ///
  /// In en, this message translates to:
  /// **'Nothing pending'**
  String get friendsRequestsNone;

  /// Screen 9 request link count.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 request pending} other{{count} requests pending}}'**
  String friendsRequestsPending(int count);

  /// Screen 9 request link action label.
  ///
  /// In en, this message translates to:
  /// **'Review requests'**
  String get friendsRequestsAction;

  /// Heading above the accepted friend list.
  ///
  /// In en, this message translates to:
  /// **'Your friends'**
  String get friendsListHeading;

  /// Screen 9 count of accepted friends.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 connection} other{{count} connections}}'**
  String friendsConnectionCount(int count);

  /// Screen 9 group section heading.
  ///
  /// In en, this message translates to:
  /// **'Groups'**
  String get friendsGroupsHeading;

  /// Screen 9 explanation of what groups are for.
  ///
  /// In en, this message translates to:
  /// **'One policy for several friends at a time.'**
  String get friendsGroupsHint;

  /// Screen 9 group section when the owner has no groups.
  ///
  /// In en, this message translates to:
  /// **'No groups yet. Create one to scope policy.'**
  String get friendsGroupsEmpty;

  /// Screen 9 inline error for the group section.
  ///
  /// In en, this message translates to:
  /// **'Your groups could not load. Check your connection and try again.'**
  String get friendsGroupsError;

  /// Screen 9 inline error for the friend list.
  ///
  /// In en, this message translates to:
  /// **'Your friends could not load. Check your connection and try again.'**
  String get friendsListError;

  /// Screen 9 error state when the whole screen fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your friends. Check your connection and try again.'**
  String get friendsGenericError;

  /// Alt text for the Screen 9 empty-contact illustration.
  ///
  /// In en, this message translates to:
  /// **'A blank contact card with an empty photo frame'**
  String get friendsEmptyIllustrationAlt;

  /// Screen 9 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading your friends'**
  String get friendsLoading;

  /// Screen 9 offline notice above cached friends.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the list you last loaded.'**
  String get friendsOfflineNotice;

  /// Consent badge for a friendship with shadow consent none.
  ///
  /// In en, this message translates to:
  /// **'No shadow contact'**
  String get consentBadgeNone;

  /// Consent badge for one-time shadow consent.
  ///
  /// In en, this message translates to:
  /// **'One-time consent'**
  String get consentBadgeOneTime;

  /// Consent badge for persistent shadow consent.
  ///
  /// In en, this message translates to:
  /// **'Persistent consent'**
  String get consentBadgePersistent;

  /// Default consent choice on Screen 10.
  ///
  /// In en, this message translates to:
  /// **'Just this once'**
  String get consentChoiceOneTimeLabel;

  /// Explanation of the one-time consent choice.
  ///
  /// In en, this message translates to:
  /// **'One conversation between your shadows. A second one needs a new decision.'**
  String get consentChoiceOneTimeDescription;

  /// Persistent consent choice on Screen 10.
  ///
  /// In en, this message translates to:
  /// **'Until I withdraw'**
  String get consentChoicePersistentLabel;

  /// Explanation of the persistent consent choice.
  ///
  /// In en, this message translates to:
  /// **'Your shadows can keep talking until you change this in Friends.'**
  String get consentChoicePersistentDescription;

  /// Consent choice that connects without shadow contact.
  ///
  /// In en, this message translates to:
  /// **'No shadow contact'**
  String get consentChoiceNoneLabel;

  /// Explanation of the no-shadow-contact choice.
  ///
  /// In en, this message translates to:
  /// **'You connect as friends, but your shadows stay apart.'**
  String get consentChoiceNoneDescription;

  /// Consent details sheet title (Screen 10).
  ///
  /// In en, this message translates to:
  /// **'What shadow contact allows'**
  String get consentDetailsTitle;

  /// Consent details introduction.
  ///
  /// In en, this message translates to:
  /// **'A shadow is an automated agent that speaks for its owner. Your friend\'s shadow can message your shadow, and your shadow can answer for you.'**
  String get consentDetailsIntro;

  /// Consent details heading for allowed requests.
  ///
  /// In en, this message translates to:
  /// **'What it may ask about'**
  String get consentDetailsAllowedHeading;

  /// First allowed request in the consent disclosure.
  ///
  /// In en, this message translates to:
  /// **'Times that work for you, and plans you might join.'**
  String get consentDetailsAllowedPlans;

  /// Second allowed request in the consent disclosure.
  ///
  /// In en, this message translates to:
  /// **'The preferences you have already shared with your shadow.'**
  String get consentDetailsAllowedPreferences;

  /// Third allowed request in the consent disclosure.
  ///
  /// In en, this message translates to:
  /// **'Short updates about a plan the two of you are arranging.'**
  String get consentDetailsAllowedUpdates;

  /// Consent details heading for limits.
  ///
  /// In en, this message translates to:
  /// **'What it will not do'**
  String get consentDetailsLimitsHeading;

  /// Consent disclosure limits.
  ///
  /// In en, this message translates to:
  /// **'It will not speak as you, share your memories, or reach anyone else. Every message it sends is labelled as an agent acting for your friend.'**
  String get consentDetailsLimits;

  /// Consent details heading for withdrawal.
  ///
  /// In en, this message translates to:
  /// **'How to stop it'**
  String get consentDetailsStopHeading;

  /// Consent disclosure withdrawal instructions.
  ///
  /// In en, this message translates to:
  /// **'Change the consent on this friendship, or withdraw the friendship, and no new conversation can start. Conversations already open become read-only.'**
  String get consentDetailsStop;

  /// Closes the consent details sheet.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get consentDetailsClose;

  /// Screen 10 title.
  ///
  /// In en, this message translates to:
  /// **'Friend requests'**
  String get requestsTitle;

  /// Screen 10 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Choose what a friend\'s shadow may do before you connect.'**
  String get requestsSubtitle;

  /// Screen 10 app bar back action.
  ///
  /// In en, this message translates to:
  /// **'Back to friends'**
  String get requestsBack;

  /// Screen 10 request card headline naming the requester.
  ///
  /// In en, this message translates to:
  /// **'{name} wants to connect.'**
  String requestsIncoming(String name);

  /// Screen 10 request card supporting line.
  ///
  /// In en, this message translates to:
  /// **'Their shadow could speak with yours, but only at the level you choose.'**
  String get requestsIncomingBody;

  /// Badge on an incoming friend request.
  ///
  /// In en, this message translates to:
  /// **'Needs your decision'**
  String get requestsIncomingBadge;

  /// Heading above requests the owner sent.
  ///
  /// In en, this message translates to:
  /// **'Waiting on them'**
  String get requestsOutgoingHeading;

  /// Outgoing request headline.
  ///
  /// In en, this message translates to:
  /// **'Waiting for {name}.'**
  String requestsOutgoing(String name);

  /// Outgoing request supporting line.
  ///
  /// In en, this message translates to:
  /// **'They will decide whether their shadow may speak with yours.'**
  String get requestsOutgoingBody;

  /// Badge on an outgoing friend request.
  ///
  /// In en, this message translates to:
  /// **'Waiting'**
  String get requestsOutgoingBadge;

  /// Legend for the Screen 10 consent choice.
  ///
  /// In en, this message translates to:
  /// **'What your shadow may share'**
  String get requestsConsentLegend;

  /// Accept action when one-time consent is selected.
  ///
  /// In en, this message translates to:
  /// **'Accept with one conversation'**
  String get requestsAcceptOneTime;

  /// Accept action when persistent consent is selected.
  ///
  /// In en, this message translates to:
  /// **'Accept with ongoing contact'**
  String get requestsAcceptPersistent;

  /// Accept action when no shadow contact is selected.
  ///
  /// In en, this message translates to:
  /// **'Accept without shadow contact'**
  String get requestsAcceptNone;

  /// Decline action on Screen 10.
  ///
  /// In en, this message translates to:
  /// **'Decline'**
  String get requestsDecline;

  /// Opens the consent details sheet.
  ///
  /// In en, this message translates to:
  /// **'What this allows'**
  String get requestsDetailsTrigger;

  /// Screen 10 empty state headline.
  ///
  /// In en, this message translates to:
  /// **'No requests waiting.'**
  String get requestsEmptyTitle;

  /// Screen 10 empty state body.
  ///
  /// In en, this message translates to:
  /// **'When someone asks to connect, their request appears here.'**
  String get requestsEmptyBody;

  /// Screen 10 empty state action.
  ///
  /// In en, this message translates to:
  /// **'Back to friends'**
  String get requestsEmptyAction;

  /// Screen 10 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading friend requests'**
  String get requestsLoading;

  /// Screen 10 inline error with retry.
  ///
  /// In en, this message translates to:
  /// **'Requests could not load. Check your connection and try again.'**
  String get requestsLoadError;

  /// Screen 10 offline notice above a cached request.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the last request you loaded. You can decide when you reconnect.'**
  String get requestsOfflineNotice;

  /// Screen 10 confirmation after a decline.
  ///
  /// In en, this message translates to:
  /// **'{name}\'s request is closed.'**
  String requestsClosed(String name);

  /// Screen 10 decline confirmation body (FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'They see only that the request closed, never why.'**
  String get requestsClosedBody;

  /// Screen 10 failure when the session ended.
  ///
  /// In en, this message translates to:
  /// **'Your session ended. Sign in again to decide.'**
  String get requestsActionSession;

  /// Screen 10 failure when a decision cannot reach the API.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Try again when you reconnect.'**
  String get requestsActionOffline;

  /// Screen 10 failure for a forbidden decision.
  ///
  /// In en, this message translates to:
  /// **'This request is not available for your account.'**
  String get requestsActionForbidden;

  /// Screen 10 failure when another device decided first.
  ///
  /// In en, this message translates to:
  /// **'This request was already decided.'**
  String get requestsActionConflict;

  /// Screen 10 failure when the request is gone.
  ///
  /// In en, this message translates to:
  /// **'This request is no longer available.'**
  String get requestsActionExpired;

  /// Screen 10 failure for a rejected decision payload.
  ///
  /// In en, this message translates to:
  /// **'The choice was not valid. Try again.'**
  String get requestsActionInvalid;

  /// Screen 10 failure for a rate-limited or failed server write.
  ///
  /// In en, this message translates to:
  /// **'The service is busy. Try again in a moment.'**
  String get requestsActionUnavailable;

  /// Generic Screen 10 failure copy.
  ///
  /// In en, this message translates to:
  /// **'The request could not be decided. Try again.'**
  String get requestsActionError;

  /// Screen 11 title.
  ///
  /// In en, this message translates to:
  /// **'Invite a friend'**
  String get inviteTitle;

  /// Screen 11 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Send a link that lets one person connect with you and choose what their shadow may share.'**
  String get inviteSubtitle;

  /// Screen 11 app bar back action.
  ///
  /// In en, this message translates to:
  /// **'Back to friends'**
  String get inviteBack;

  /// Screen 11 link card heading.
  ///
  /// In en, this message translates to:
  /// **'Your invite link'**
  String get inviteLinkHeading;

  /// Label for the read-only invite link field.
  ///
  /// In en, this message translates to:
  /// **'Single-use link'**
  String get inviteLinkLabel;

  /// Placeholder in the invite link field before a link exists.
  ///
  /// In en, this message translates to:
  /// **'Create a link to share'**
  String get inviteLinkPlaceholder;

  /// Screen 11 link card before a link exists.
  ///
  /// In en, this message translates to:
  /// **'Create a single-use link, then copy or share it. It works once and expires after seven days.'**
  String get inviteLinkEmpty;

  /// Screen 11 link card after a link is created.
  ///
  /// In en, this message translates to:
  /// **'Share this link with one person. It stops working once they connect or after seven days.'**
  String get inviteLinkReady;

  /// Screen 11 copy action.
  ///
  /// In en, this message translates to:
  /// **'Copy link'**
  String get inviteCopy;

  /// Screen 11 copied confirmation.
  ///
  /// In en, this message translates to:
  /// **'Link copied.'**
  String get inviteCopied;

  /// Screen 11 copy failure.
  ///
  /// In en, this message translates to:
  /// **'The link could not be copied. Select it and copy it yourself.'**
  String get inviteCopyError;

  /// Opens the Screen 11 share sheet.
  ///
  /// In en, this message translates to:
  /// **'Share'**
  String get inviteShare;

  /// Screen 11 action that creates the first link.
  ///
  /// In en, this message translates to:
  /// **'Create invite link'**
  String get inviteCreate;

  /// Screen 11 action after a link expires.
  ///
  /// In en, this message translates to:
  /// **'Create a new link'**
  String get inviteRegenerate;

  /// Screen 11 loading announcement while the link is created.
  ///
  /// In en, this message translates to:
  /// **'Creating your invite link'**
  String get inviteCreating;

  /// Screen 11 Expired state notice.
  ///
  /// In en, this message translates to:
  /// **'This link expired. Create a new one when you are ready.'**
  String get inviteExpiredNotice;

  /// Screen 11 share sheet title.
  ///
  /// In en, this message translates to:
  /// **'Share invite'**
  String get inviteShareSheetTitle;

  /// Screen 11 share sheet body.
  ///
  /// In en, this message translates to:
  /// **'Anyone with this link can connect with you once. It stops working after the connection or after seven days.'**
  String get inviteShareSheetBody;

  /// Screen 11 share sheet action that opens the platform share sheet.
  ///
  /// In en, this message translates to:
  /// **'Share to another app'**
  String get inviteShareSheetAction;

  /// Screen 11 share sheet fallback when the platform cannot share.
  ///
  /// In en, this message translates to:
  /// **'This device has no share sheet. Copy the link instead.'**
  String get inviteShareUnsupported;

  /// Closes the Screen 11 share sheet.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get inviteShareClose;

  /// Subject line for the platform share sheet.
  ///
  /// In en, this message translates to:
  /// **'Join me on Umbra'**
  String get inviteShareSubject;

  /// Screen 11 email section heading.
  ///
  /// In en, this message translates to:
  /// **'Or send it by email'**
  String get inviteEmailHeading;

  /// Screen 11 email field label.
  ///
  /// In en, this message translates to:
  /// **'Their email address'**
  String get inviteEmailField;

  /// Screen 11 email field placeholder.
  ///
  /// In en, this message translates to:
  /// **'name@example.com'**
  String get inviteEmailPlaceholder;

  /// Screen 11 action that sends the email invitation.
  ///
  /// In en, this message translates to:
  /// **'Send email invite'**
  String get inviteEmailAction;

  /// Screen 11 confirmation after an email invitation.
  ///
  /// In en, this message translates to:
  /// **'Invitation sent to {email}.'**
  String inviteEmailSuccess(String email);

  /// Screen 11 email validation message.
  ///
  /// In en, this message translates to:
  /// **'Enter a valid email address.'**
  String get inviteEmailInvalid;

  /// Screen 11 recent invitations heading.
  ///
  /// In en, this message translates to:
  /// **'Recent invitations'**
  String get inviteRecentHeading;

  /// Screen 11 recent invitations empty line.
  ///
  /// In en, this message translates to:
  /// **'No invitations yet.'**
  String get inviteRecentEmpty;

  /// Recent invitation label when no email was supplied.
  ///
  /// In en, this message translates to:
  /// **'Link invitation'**
  String get inviteRecentFallback;

  /// Recent invitation status for a pending invite.
  ///
  /// In en, this message translates to:
  /// **'Waiting'**
  String get inviteStatusPending;

  /// Recent invitation status for a resolved invite.
  ///
  /// In en, this message translates to:
  /// **'Accepted'**
  String get inviteStatusResolved;

  /// Recent invitation status for an expired invite.
  ///
  /// In en, this message translates to:
  /// **'Expired'**
  String get inviteStatusExpired;

  /// Recent invitation status for a revoked invite.
  ///
  /// In en, this message translates to:
  /// **'Withdrawn'**
  String get inviteStatusRevoked;

  /// Recent invitation expiry date.
  ///
  /// In en, this message translates to:
  /// **'Expires {date}'**
  String inviteExpiresOn(String date);

  /// Recent invitation already-expired date.
  ///
  /// In en, this message translates to:
  /// **'Expired {date}'**
  String inviteExpiredOn(String date);

  /// Screen 11 inline error for the recent invitation list.
  ///
  /// In en, this message translates to:
  /// **'Recent invitations could not load. Check your connection and try again.'**
  String get inviteRecentError;

  /// Screen 11 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading invitations'**
  String get inviteLoading;

  /// Screen 11 error state when the screen fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load invitations. Check your connection and try again.'**
  String get inviteLoadError;

  /// Screen 11 offline notice.
  ///
  /// In en, this message translates to:
  /// **'Invitations need a connection. You can still copy a link you already created.'**
  String get inviteOfflineNotice;

  /// Screen 11 failure when the session ended.
  ///
  /// In en, this message translates to:
  /// **'Your session ended. Sign in again to invite someone.'**
  String get inviteActionSession;

  /// Screen 11 failure when an invite write cannot reach the API.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Try again when you reconnect.'**
  String get inviteActionOffline;

  /// Screen 11 failure for a forbidden invite write.
  ///
  /// In en, this message translates to:
  /// **'Invitations are not available for this account.'**
  String get inviteActionForbidden;

  /// Screen 11 failure when an invitation is already resolved.
  ///
  /// In en, this message translates to:
  /// **'That invitation was already used.'**
  String get inviteActionConflict;

  /// Screen 11 failure when an invitation is gone.
  ///
  /// In en, this message translates to:
  /// **'That invitation is no longer available.'**
  String get inviteActionExpired;

  /// Screen 11 failure for a rejected invite payload.
  ///
  /// In en, this message translates to:
  /// **'The invite details were not valid.'**
  String get inviteActionInvalid;

  /// Screen 11 failure for a rate-limited or failed server write.
  ///
  /// In en, this message translates to:
  /// **'The service is busy. Try again in a moment.'**
  String get inviteActionUnavailable;

  /// Generic Screen 11 failure copy.
  ///
  /// In en, this message translates to:
  /// **'The invitation could not be created. Try again.'**
  String get inviteActionError;

  /// Screen 12 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Policy'**
  String get policyTitle;

  /// Screen 12 supporting line.
  ///
  /// In en, this message translates to:
  /// **'What your shadow may do, and the rules that narrow it.'**
  String get policyIntro;

  /// Screen 12 default-policy card heading and visual focus.
  ///
  /// In en, this message translates to:
  /// **'When no rule matches'**
  String get policyDefaultsHeading;

  /// Screen 12 default-policy card explanation of scope precedence.
  ///
  /// In en, this message translates to:
  /// **'These decisions apply wherever you have not set a rule. When two rules match, the more specific one wins.'**
  String get policyDefaultsBody;

  /// Screen 12 action that opens a new rule.
  ///
  /// In en, this message translates to:
  /// **'Add rule'**
  String get policyAddRule;

  /// Accessible label for the Screen 12 category filter.
  ///
  /// In en, this message translates to:
  /// **'Filter rules by action'**
  String get policyFilterLabel;

  /// Screen 12 filter option that shows every rule.
  ///
  /// In en, this message translates to:
  /// **'All'**
  String get policyFilterAll;

  /// Screen 12 rules section heading.
  ///
  /// In en, this message translates to:
  /// **'Your rules'**
  String get policyRulesHeading;

  /// Screen 12 Empty state headline.
  ///
  /// In en, this message translates to:
  /// **'No rules yet.'**
  String get policyEmptyTitle;

  /// Screen 12 Empty state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Only the defaults above apply. Add a rule to narrow one action or one relationship.'**
  String get policyEmptyBody;

  /// Screen 12 Empty state action.
  ///
  /// In en, this message translates to:
  /// **'Add rule'**
  String get policyEmptyAction;

  /// Screen 12 state when the selected category has no rule.
  ///
  /// In en, this message translates to:
  /// **'No rules for this action.'**
  String get policyFilteredEmptyTitle;

  /// Screen 12 filtered-empty supporting line.
  ///
  /// In en, this message translates to:
  /// **'Try another action, or add a rule for this one.'**
  String get policyFilteredEmptyBody;

  /// Screen 12 action that clears the category filter.
  ///
  /// In en, this message translates to:
  /// **'Show all rules'**
  String get policyFilteredEmptyAction;

  /// Screen 12 Error state message.
  ///
  /// In en, this message translates to:
  /// **'Policy could not load. Check your connection and try again.'**
  String get policyLoadError;

  /// Screen 12 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading policy'**
  String get policyLoading;

  /// Screen 12 Offline notice title.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline'**
  String get policyOfflineTitle;

  /// Screen 12 Offline notice body.
  ///
  /// In en, this message translates to:
  /// **'Showing the rules from your last visit. Editing resumes when you reconnect.'**
  String get policyOfflineBody;

  /// Screen 12 rule row spend-limit summary.
  ///
  /// In en, this message translates to:
  /// **'Up to {amount}'**
  String policyRowSpend(String amount);

  /// Screen 12 rule row quiet-window summary.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours {window}'**
  String policyRowQuiet(String window);

  /// Screen 12 rule row when no quiet window applies.
  ///
  /// In en, this message translates to:
  /// **'No quiet hours'**
  String get policyRowNoQuiet;

  /// Accessible label for a Screen 12 rule row that opens the editor.
  ///
  /// In en, this message translates to:
  /// **'Edit rule: {summary}'**
  String policyRowOpen(String summary);

  /// Action category label for messaging.
  ///
  /// In en, this message translates to:
  /// **'Messaging'**
  String get policyCategoryMessaging;

  /// Action category label for scheduling.
  ///
  /// In en, this message translates to:
  /// **'Scheduling'**
  String get policyCategoryScheduling;

  /// Action category label for purchases.
  ///
  /// In en, this message translates to:
  /// **'Purchases'**
  String get policyCategoryPurchases;

  /// Action category label for data sharing.
  ///
  /// In en, this message translates to:
  /// **'Data sharing'**
  String get policyCategoryDataSharing;

  /// Decision label for allow.
  ///
  /// In en, this message translates to:
  /// **'Allow'**
  String get policyDecisionAllow;

  /// Decision label for ask.
  ///
  /// In en, this message translates to:
  /// **'Ask first'**
  String get policyDecisionAsk;

  /// Decision label for block.
  ///
  /// In en, this message translates to:
  /// **'Block'**
  String get policyDecisionBlock;

  /// Scope label for an account-wide rule.
  ///
  /// In en, this message translates to:
  /// **'Everyone'**
  String get policyScopeEveryone;

  /// Scope label for a category-scoped rule.
  ///
  /// In en, this message translates to:
  /// **'This action only'**
  String get policyScopeCategory;

  /// Scope label for a friend-group rule.
  ///
  /// In en, this message translates to:
  /// **'Group {name}'**
  String policyScopeGroup(String name);

  /// Scope label when the friendship or group is gone.
  ///
  /// In en, this message translates to:
  /// **'Removed friend or group'**
  String get policyScopeRemoved;

  /// Screen 13 app bar title for a new rule.
  ///
  /// In en, this message translates to:
  /// **'New rule'**
  String get ruleEditorNewTitle;

  /// Screen 13 app bar title for an existing rule.
  ///
  /// In en, this message translates to:
  /// **'Edit rule'**
  String get ruleEditorEditTitle;

  /// Screen 13 back action.
  ///
  /// In en, this message translates to:
  /// **'Back to policy'**
  String get ruleEditorBackPolicy;

  /// Screen 13 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Choose who the rule applies to, the action it covers, and what your shadow may do.'**
  String get ruleEditorIntro;

  /// Screen 13 scope select label.
  ///
  /// In en, this message translates to:
  /// **'Applies to'**
  String get ruleEditorScopeLabel;

  /// Screen 13 scope option for the whole account.
  ///
  /// In en, this message translates to:
  /// **'Everyone'**
  String get ruleEditorScopeGlobal;

  /// Screen 13 scope option for an existing category-scoped rule.
  ///
  /// In en, this message translates to:
  /// **'This action only'**
  String get ruleEditorScopeCategory;

  /// Screen 13 scope option for one friendship.
  ///
  /// In en, this message translates to:
  /// **'Friend — {name}'**
  String ruleEditorScopeFriend(String name);

  /// Screen 13 scope option for one friend group.
  ///
  /// In en, this message translates to:
  /// **'Group — {name}'**
  String ruleEditorScopeGroup(String name);

  /// Screen 13 scope option when the friendship or group is gone.
  ///
  /// In en, this message translates to:
  /// **'Removed friend or group'**
  String get ruleEditorScopeRemoved;

  /// Screen 13 category select label.
  ///
  /// In en, this message translates to:
  /// **'Action'**
  String get ruleEditorCategoryLabel;

  /// Screen 13 category select placeholder.
  ///
  /// In en, this message translates to:
  /// **'Choose an action'**
  String get ruleEditorCategoryPlaceholder;

  /// Screen 13 decision control legend.
  ///
  /// In en, this message translates to:
  /// **'Decision'**
  String get ruleEditorDecisionLegend;

  /// Screen 13 allow decision label.
  ///
  /// In en, this message translates to:
  /// **'Allow'**
  String get ruleEditorDecisionAllow;

  /// Screen 13 allow decision explanation.
  ///
  /// In en, this message translates to:
  /// **'Act without asking you.'**
  String get ruleEditorDecisionAllowBody;

  /// Screen 13 ask decision label.
  ///
  /// In en, this message translates to:
  /// **'Ask me first'**
  String get ruleEditorDecisionAsk;

  /// Screen 13 ask decision explanation.
  ///
  /// In en, this message translates to:
  /// **'Create an approval before anything happens.'**
  String get ruleEditorDecisionAskBody;

  /// Screen 13 block decision label.
  ///
  /// In en, this message translates to:
  /// **'Block'**
  String get ruleEditorDecisionBlock;

  /// Screen 13 block decision explanation.
  ///
  /// In en, this message translates to:
  /// **'Refuse the action and explain the boundary.'**
  String get ruleEditorDecisionBlockBody;

  /// Screen 13 live summary label.
  ///
  /// In en, this message translates to:
  /// **'Rule summary'**
  String get ruleEditorSummaryLabel;

  /// Screen 13 summary for an account-wide rule.
  ///
  /// In en, this message translates to:
  /// **'Everyone'**
  String get ruleEditorSummaryScopeGlobal;

  /// Screen 13 summary for a category-scoped rule.
  ///
  /// In en, this message translates to:
  /// **'{category} everywhere'**
  String ruleEditorSummaryScopeCategory(String category);

  /// Screen 13 summary for a friendship rule.
  ///
  /// In en, this message translates to:
  /// **'Your friend {name}'**
  String ruleEditorSummaryScopeFriend(String name);

  /// Screen 13 summary for a group rule.
  ///
  /// In en, this message translates to:
  /// **'The group {name}'**
  String ruleEditorSummaryScopeGroup(String name);

  /// Screen 13 summary before a category is chosen.
  ///
  /// In en, this message translates to:
  /// **'Choose an action to see the rule.'**
  String get ruleEditorSummaryChoose;

  /// Screen 13 summary of the selected decision and category.
  ///
  /// In en, this message translates to:
  /// **'{decision} for {category}'**
  String ruleEditorSummaryDecision(String decision, String category);

  /// Screen 13 summary of the spend limit.
  ///
  /// In en, this message translates to:
  /// **'up to {amount}'**
  String ruleEditorSummarySpend(String amount);

  /// Screen 13 summary of the quiet window.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours {window}'**
  String ruleEditorSummaryQuiet(String window);

  /// Screen 13 summary when the quiet fields are invalid.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours incomplete'**
  String get ruleEditorSummaryQuietInvalid;

  /// Screen 13 summary when no quiet window applies.
  ///
  /// In en, this message translates to:
  /// **'No quiet hours'**
  String get ruleEditorSummaryNoQuiet;

  /// Screen 13 spend limit field label.
  ///
  /// In en, this message translates to:
  /// **'Spend limit (cents)'**
  String get ruleEditorSpendLabel;

  /// Screen 13 spend limit helper.
  ///
  /// In en, this message translates to:
  /// **'Applies to purchases. Leave blank for no limit.'**
  String get ruleEditorSpendHint;

  /// Screen 13 spend helper when a saved limit can be cleared.
  ///
  /// In en, this message translates to:
  /// **'Saving with this blank removes the spend limit.'**
  String get ruleEditorSpendRemoveHint;

  /// Screen 13 spend validation message.
  ///
  /// In en, this message translates to:
  /// **'Enter a whole number of cents, or leave it blank.'**
  String get ruleEditorSpendError;

  /// Screen 13 quiet hours heading.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours'**
  String get ruleEditorQuietHeading;

  /// Screen 13 quiet hours explanation.
  ///
  /// In en, this message translates to:
  /// **'Shadow contact with you is held during this window.'**
  String get ruleEditorQuietIntro;

  /// Screen 13 quiet hours zone note.
  ///
  /// In en, this message translates to:
  /// **'Times use your time zone ({zone}).'**
  String ruleEditorQuietTimeZone(String zone);

  /// Screen 13 quiet start field label.
  ///
  /// In en, this message translates to:
  /// **'Start'**
  String get ruleEditorQuietStart;

  /// Screen 13 quiet end field label.
  ///
  /// In en, this message translates to:
  /// **'End'**
  String get ruleEditorQuietEnd;

  /// Screen 13 quiet time field format hint.
  ///
  /// In en, this message translates to:
  /// **'HH:MM'**
  String get ruleEditorQuietHint;

  /// Screen 13 Quiet hours Not set state.
  ///
  /// In en, this message translates to:
  /// **'No quiet window applies.'**
  String get ruleEditorQuietNotSet;

  /// Screen 13 Quiet hours Equal state.
  ///
  /// In en, this message translates to:
  /// **'Start and end match, so no quiet window applies.'**
  String get ruleEditorQuietEqual;

  /// Screen 13 Quiet hours Overnight state.
  ///
  /// In en, this message translates to:
  /// **'This window runs overnight and ends the next day.'**
  String get ruleEditorQuietOvernight;

  /// Screen 13 quiet window within one day.
  ///
  /// In en, this message translates to:
  /// **'This window starts and ends on the same day.'**
  String get ruleEditorQuietDaytime;

  /// Screen 13 Quiet hours Invalid state.
  ///
  /// In en, this message translates to:
  /// **'Enter both times, or leave both empty.'**
  String get ruleEditorQuietInvalid;

  /// Screen 13 primary action.
  ///
  /// In en, this message translates to:
  /// **'Save rule'**
  String get ruleEditorSave;

  /// Screen 13 Error state message.
  ///
  /// In en, this message translates to:
  /// **'The rule could not be saved. Check your connection and try again.'**
  String get ruleEditorSaveError;

  /// Screen 13 delete action.
  ///
  /// In en, this message translates to:
  /// **'Delete rule'**
  String get ruleEditorDelete;

  /// Screen 13 delete confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Delete this rule?'**
  String get ruleEditorDeleteTitle;

  /// Screen 13 delete confirmation explanation.
  ///
  /// In en, this message translates to:
  /// **'The broader rule or the default takes over for {category} at {scope}.'**
  String ruleEditorDeleteBody(String category, String scope);

  /// Screen 13 delete confirmation cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep rule'**
  String get ruleEditorDeleteCancel;

  /// Screen 13 delete confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Delete rule'**
  String get ruleEditorDeleteConfirm;

  /// Screen 13 delete failure message.
  ///
  /// In en, this message translates to:
  /// **'The rule could not be deleted.'**
  String get ruleEditorDeleteError;

  /// Screen 13 Conflict state title.
  ///
  /// In en, this message translates to:
  /// **'A more specific rule wins.'**
  String get ruleEditorConflictTitle;

  /// Screen 13 Conflict state explanation.
  ///
  /// In en, this message translates to:
  /// **'{scope} is more specific for {category}. This rule still applies everywhere that one does not.'**
  String ruleEditorConflictBody(String scope, String category);

  /// Screen 13 notice when a duplicate scope is rejected.
  ///
  /// In en, this message translates to:
  /// **'A rule already covers this scope.'**
  String get ruleEditorConflictOnSaveTitle;

  /// Screen 13 duplicate-scope guidance.
  ///
  /// In en, this message translates to:
  /// **'Change the action or the scope, then save again.'**
  String get ruleEditorConflictOnSaveBody;

  /// Screen 13 load failure message.
  ///
  /// In en, this message translates to:
  /// **'This rule could not load. Go back to Policy and try again.'**
  String get ruleEditorLoadError;

  /// Screen 13 state when the rule identifier is gone.
  ///
  /// In en, this message translates to:
  /// **'This rule no longer exists.'**
  String get ruleEditorMissingTitle;

  /// Screen 13 missing-rule supporting line.
  ///
  /// In en, this message translates to:
  /// **'It may have been deleted from another device.'**
  String get ruleEditorMissingBody;

  /// Screen 13 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading rule'**
  String get ruleEditorLoading;

  /// Screen 17 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Shadow memory'**
  String get memoryTitle;

  /// Screen 17 supporting line.
  ///
  /// In en, this message translates to:
  /// **'What your shadow carries between conversations. Correct anything that is wrong, or remove what you no longer want it to use.'**
  String get memoryIntro;

  /// Screen 17 add action.
  ///
  /// In en, this message translates to:
  /// **'Add memory'**
  String get memoryAdd;

  /// Screen 17 add sheet title.
  ///
  /// In en, this message translates to:
  /// **'Add a memory'**
  String get memoryAddTitle;

  /// Screen 17 edit sheet title.
  ///
  /// In en, this message translates to:
  /// **'Edit memory'**
  String get memoryEditTitle;

  /// Accessible label for a Screen 17 memory row.
  ///
  /// In en, this message translates to:
  /// **'Edit memory: {kind}'**
  String memoryRowOpen(String kind);

  /// Screen 17 row marker for a memory with a source thread.
  ///
  /// In en, this message translates to:
  /// **'From a conversation'**
  String get memorySource;

  /// Screen 17 action that opens the source thread.
  ///
  /// In en, this message translates to:
  /// **'Open conversation'**
  String get memorySourceOpen;

  /// Screen 17 Source removed state.
  ///
  /// In en, this message translates to:
  /// **'No source conversation is linked.'**
  String get memorySourceRemoved;

  /// Screen 17 last-change line.
  ///
  /// In en, this message translates to:
  /// **'Updated {when}'**
  String memoryUpdated(String when);

  /// Screen 17 memory kind label.
  ///
  /// In en, this message translates to:
  /// **'Kind'**
  String get memoryKindLabel;

  /// Memory kind label for preference.
  ///
  /// In en, this message translates to:
  /// **'Preference'**
  String get memoryKindPreference;

  /// Memory kind label for boundary.
  ///
  /// In en, this message translates to:
  /// **'Boundary'**
  String get memoryKindBoundary;

  /// Memory kind label for relationship.
  ///
  /// In en, this message translates to:
  /// **'Relationship'**
  String get memoryKindRelationship;

  /// Memory kind label for fact.
  ///
  /// In en, this message translates to:
  /// **'Fact'**
  String get memoryKindFact;

  /// Memory status badge for proposed.
  ///
  /// In en, this message translates to:
  /// **'Proposed'**
  String get memoryStatusProposed;

  /// Memory status badge for corrected.
  ///
  /// In en, this message translates to:
  /// **'Corrected'**
  String get memoryStatusCorrected;

  /// Screen 17 memory statement field label.
  ///
  /// In en, this message translates to:
  /// **'Memory'**
  String get memoryContentLabel;

  /// Screen 17 memory statement hint.
  ///
  /// In en, this message translates to:
  /// **'A short statement your shadow can use later.'**
  String get memoryContentHint;

  /// Screen 17 Long content state.
  ///
  /// In en, this message translates to:
  /// **'Shorten this to 500 characters or fewer.'**
  String get memoryLongError;

  /// Screen 17 character count.
  ///
  /// In en, this message translates to:
  /// **'{length} of 500 characters'**
  String memoryCount(int length);

  /// Screen 17 save action.
  ///
  /// In en, this message translates to:
  /// **'Save memory'**
  String get memorySave;

  /// Screen 17 action that confirms a proposed memory.
  ///
  /// In en, this message translates to:
  /// **'Confirm memory'**
  String get memoryConfirm;

  /// Screen 17 note on a proposed memory.
  ///
  /// In en, this message translates to:
  /// **'Proposed — saving confirms it and your shadow can use it.'**
  String get memoryProposedNote;

  /// Screen 17 confirmation after a save.
  ///
  /// In en, this message translates to:
  /// **'Memory saved.'**
  String get memorySaved;

  /// Screen 17 confirmation after a delete.
  ///
  /// In en, this message translates to:
  /// **'Memory deleted.'**
  String get memoryDeleted;

  /// Screen 17 sheet cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get memoryCancel;

  /// Screen 17 delete action.
  ///
  /// In en, this message translates to:
  /// **'Delete memory'**
  String get memoryDelete;

  /// Screen 17 delete confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Delete this memory?'**
  String get memoryDeleteTitle;

  /// Screen 17 delete confirmation explanation.
  ///
  /// In en, this message translates to:
  /// **'Your shadow stops using it right away, and it leaves retrieval within seven days.'**
  String get memoryDeleteBody;

  /// Screen 17 delete confirmation cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep memory'**
  String get memoryDeleteCancel;

  /// Screen 17 delete confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Delete memory'**
  String get memoryDeleteConfirm;

  /// Screen 17 Empty state headline.
  ///
  /// In en, this message translates to:
  /// **'Your shadow has no memory yet.'**
  String get memoryEmptyTitle;

  /// Screen 17 Empty state supporting line.
  ///
  /// In en, this message translates to:
  /// **'When you tell it something worth keeping, it will appear here for you to review.'**
  String get memoryEmptyBody;

  /// Screen 17 Empty state action.
  ///
  /// In en, this message translates to:
  /// **'Add a memory'**
  String get memoryEmptyAction;

  /// Screen 17 load failure message.
  ///
  /// In en, this message translates to:
  /// **'Memory could not load. Check your connection and try again.'**
  String get memoryLoadError;

  /// Screen 17 save failure message.
  ///
  /// In en, this message translates to:
  /// **'The memory could not be saved.'**
  String get memorySaveError;

  /// Screen 17 delete failure message.
  ///
  /// In en, this message translates to:
  /// **'The memory could not be deleted.'**
  String get memoryDeleteError;

  /// Screen 17 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading memory'**
  String get memoryLoading;

  /// Screen 17 Offline notice title.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline'**
  String get memoryOfflineTitle;

  /// Screen 17 Offline notice body.
  ///
  /// In en, this message translates to:
  /// **'Showing the memories from your last visit. Editing resumes when you reconnect.'**
  String get memoryOfflineBody;

  /// Screen 18 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settingsTitle;

  /// Screen 18 back action.
  ///
  /// In en, this message translates to:
  /// **'Back to home'**
  String get settingsBackHome;

  /// Screen 18 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Your name, your language, and the controls around your shadow.'**
  String get settingsIntro;

  /// Screen 18 profile section heading and visual focus.
  ///
  /// In en, this message translates to:
  /// **'Your profile'**
  String get settingsProfileHeading;

  /// Screen 18 profile section explanation.
  ///
  /// In en, this message translates to:
  /// **'Friends see your name. Your shadow follows your language and time zone.'**
  String get settingsProfileIntro;

  /// Screen 18 email label.
  ///
  /// In en, this message translates to:
  /// **'Email'**
  String get settingsEmailLabel;

  /// Screen 18 email helper.
  ///
  /// In en, this message translates to:
  /// **'Used to sign in. Contact support to change it.'**
  String get settingsEmailHint;

  /// Screen 18 primary action.
  ///
  /// In en, this message translates to:
  /// **'Save profile'**
  String get settingsSaveProfile;

  /// Screen 18 confirmation after a save.
  ///
  /// In en, this message translates to:
  /// **'Profile saved.'**
  String get settingsProfileSaved;

  /// Screen 18 save failure message.
  ///
  /// In en, this message translates to:
  /// **'Your profile could not be saved.'**
  String get settingsProfileError;

  /// Screen 18 controls section heading.
  ///
  /// In en, this message translates to:
  /// **'Controls'**
  String get settingsControlsHeading;

  /// Screen 18 Policy path title.
  ///
  /// In en, this message translates to:
  /// **'Policy'**
  String get settingsPolicyTitle;

  /// Screen 18 Policy path caption.
  ///
  /// In en, this message translates to:
  /// **'Set what your shadow may decide, for everyone or one relationship.'**
  String get settingsPolicyAction;

  /// Screen 18 Shadow memory path title.
  ///
  /// In en, this message translates to:
  /// **'Shadow memory'**
  String get settingsMemoryTitle;

  /// Screen 18 Shadow memory path caption.
  ///
  /// In en, this message translates to:
  /// **'Read, correct, and remove what your shadow remembers about you.'**
  String get settingsMemoryAction;

  /// Screen 18 privacy link title.
  ///
  /// In en, this message translates to:
  /// **'Privacy and data'**
  String get settingsPrivacyTitle;

  /// Screen 18 privacy link caption.
  ///
  /// In en, this message translates to:
  /// **'Review your data controls'**
  String get settingsPrivacyAction;

  /// Privacy sheet analytics switch label.
  ///
  /// In en, this message translates to:
  /// **'Share anonymous product analytics'**
  String get settingsPrivacyAnalyticsLabel;

  /// Privacy sheet analytics switch explanation.
  ///
  /// In en, this message translates to:
  /// **'Usage counts show us which screens fail. They never include your name, email, messages, or memories.'**
  String get settingsPrivacyAnalyticsBody;

  /// Privacy sheet confirmation after a change.
  ///
  /// In en, this message translates to:
  /// **'Analytics preference saved on this device.'**
  String get settingsPrivacyAnalyticsSaved;

  /// Close tooltip shared by the settings pickers.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get settingsPrivacyClose;

  /// Screen 24 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Privacy and data'**
  String get privacyTitle;

  /// Screen 24 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading privacy and data'**
  String get privacyLoading;

  /// Screen 24 introduction beneath the deletion window.
  ///
  /// In en, this message translates to:
  /// **'You decide what Umbra keeps. Ask for a copy of your data, or delete your account for good.'**
  String get privacyIntro;

  /// Screen 24 label above the deletion window statement.
  ///
  /// In en, this message translates to:
  /// **'Deletion window'**
  String get privacyDeletionWindowLabel;

  /// Screen 24 statement of the 30-day deletion window.
  ///
  /// In en, this message translates to:
  /// **'When you delete your account, everything it holds is removed within 30 days.'**
  String get privacyDeletionWindow;

  /// Screen 24 data-copy section heading.
  ///
  /// In en, this message translates to:
  /// **'Request a copy'**
  String get privacyCopyHeading;

  /// Screen 24 data-copy section explanation.
  ///
  /// In en, this message translates to:
  /// **'Ask the privacy contact for a copy of the data Umbra holds about you.'**
  String get privacyCopyBody;

  /// Screen 24 data-copy action.
  ///
  /// In en, this message translates to:
  /// **'Request a copy'**
  String get privacyCopyAction;

  /// Screen 24 copy-request help naming the contact address and the 30-day response window.
  ///
  /// In en, this message translates to:
  /// **'Send the request from the email on your account. If your email app does not open, write to {email}. The privacy team responds within 30 days.'**
  String privacyCopyHelp(String email);

  /// Screen 24 delete-account section heading.
  ///
  /// In en, this message translates to:
  /// **'Delete account'**
  String get privacyDeleteHeading;

  /// Screen 24 delete-account section explanation.
  ///
  /// In en, this message translates to:
  /// **'Deleting your account removes your profile, shadow and memories, messages, action history, connections, and passkeys.'**
  String get privacyDeleteBody;

  /// Screen 24 action that opens the deletion confirmation.
  ///
  /// In en, this message translates to:
  /// **'Delete account'**
  String get privacyDeleteAction;

  /// Screen 24 Offline notice beside the disabled delete action.
  ///
  /// In en, this message translates to:
  /// **'Deleting your account needs a connection. You can still request a copy.'**
  String get privacyDeleteOffline;

  /// Screen 24 inline error when the account read fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your account state. Try again before deleting your account.'**
  String get privacyLoadError;

  /// Screen 24 pending-deletion notice heading.
  ///
  /// In en, this message translates to:
  /// **'Deletion requested'**
  String get privacyPendingTitle;

  /// Screen 24 pending-deletion notice body before the session ends.
  ///
  /// In en, this message translates to:
  /// **'Your account is out of use. Everything it holds is removed within 30 days. We\'re signing you out and taking you to Welcome.'**
  String get privacyPendingBody;

  /// Screen 24 session-expired notice after the confirmation closes.
  ///
  /// In en, this message translates to:
  /// **'Your session ended before the request could be sent. Sign in to try again.'**
  String get privacySessionExpired;

  /// Screen 24 action that returns to Welcome after an expired session.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get privacySignInAction;

  /// Screen 24 delete-account confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Delete your account?'**
  String get privacyDialogTitle;

  /// Screen 24 confirmation lead into the consequence list.
  ///
  /// In en, this message translates to:
  /// **'Deleting your account removes:'**
  String get privacyDialogLead;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your account and profile'**
  String get privacyRemoveAccount;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your shadow and its memories'**
  String get privacyRemoveShadow;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your messages'**
  String get privacyRemoveMessages;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your action history'**
  String get privacyRemoveHistory;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your connections'**
  String get privacyRemoveConnections;

  /// Screen 24 consequence list item.
  ///
  /// In en, this message translates to:
  /// **'Your passkeys'**
  String get privacyRemovePasskeys;

  /// Screen 24 confirmation statement of the deletion window.
  ///
  /// In en, this message translates to:
  /// **'All of this is removed within 30 days.'**
  String get privacyWithinThirtyDays;

  /// Screen 24 confirmation statement about the session and account.
  ///
  /// In en, this message translates to:
  /// **'You are signed out on every device and cannot use the account again.'**
  String get privacyDialogSignout;

  /// Screen 24 confirmation statement about filed reports.
  ///
  /// In en, this message translates to:
  /// **'Reports you filed stay as safety cases without your identity.'**
  String get privacyDialogReports;

  /// Screen 24 confirmation statement of finality.
  ///
  /// In en, this message translates to:
  /// **'This cannot be undone.'**
  String get privacyDialogFinal;

  /// Screen 24 confirmation cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get privacyDialogCancel;

  /// Screen 24 destructive confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Delete my account'**
  String get privacyDialogConfirm;

  /// Screen 24 inline error inside the confirmation when deletion fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t delete your account. Nothing changed. Try again.'**
  String get privacyDialogError;

  /// Screen 24 heading for the device-local analytics choice.
  ///
  /// In en, this message translates to:
  /// **'Analytics on this device'**
  String get privacyAnalyticsHeading;

  /// Screen 18 sign-out action.
  ///
  /// In en, this message translates to:
  /// **'Sign out'**
  String get settingsSignOut;

  /// Screen 18 sign-out helper.
  ///
  /// In en, this message translates to:
  /// **'You will need your passkey or a one-time email code to sign back in.'**
  String get settingsSignOutHint;

  /// Screen 18 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading settings'**
  String get settingsLoading;

  /// Screen 18 Offline notice title.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline'**
  String get settingsOfflineTitle;

  /// Screen 18 Offline notice body.
  ///
  /// In en, this message translates to:
  /// **'Showing the values from your last visit. Changes cannot save until you reconnect.'**
  String get settingsOfflineBody;

  /// Screen 18 Error state message.
  ///
  /// In en, this message translates to:
  /// **'Settings could not load. Check your connection and try again.'**
  String get settingsLoadError;

  /// Screen 18 notification section heading and visual focus.
  ///
  /// In en, this message translates to:
  /// **'Notifications'**
  String get settingsNotificationHeading;

  /// Screen 18 notification section explanation.
  ///
  /// In en, this message translates to:
  /// **'Choose your digest hour and quiet window.'**
  String get settingsNotificationIntro;

  /// Screen 18 notification loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading notification settings'**
  String get settingsNotificationLoading;

  /// Screen 18 notification read failure message.
  ///
  /// In en, this message translates to:
  /// **'Notification settings could not load.'**
  String get settingsNotificationLoadError;

  /// Screen 18 notification Empty state showing defaults.
  ///
  /// In en, this message translates to:
  /// **'You haven\'t set a digest yet. These defaults apply until you save.'**
  String get settingsNotificationMissing;

  /// Screen 18 digest hour select label.
  ///
  /// In en, this message translates to:
  /// **'Digest hour'**
  String get settingsDigestHourLabel;

  /// Screen 18 digest hour helper naming the profile time zone.
  ///
  /// In en, this message translates to:
  /// **'Evaluated in {zone}.'**
  String settingsDigestHourZone(String zone);

  /// Screen 18 notification channels label.
  ///
  /// In en, this message translates to:
  /// **'Delivery channels'**
  String get settingsChannelsLabel;

  /// Screen 18 notification channels helper.
  ///
  /// In en, this message translates to:
  /// **'The digest can arrive as a push, an email, both, or not at all.'**
  String get settingsChannelsHint;

  /// Screen 18 notification channel option.
  ///
  /// In en, this message translates to:
  /// **'Push'**
  String get settingsChannelPush;

  /// Screen 18 notification channel option.
  ///
  /// In en, this message translates to:
  /// **'Email'**
  String get settingsChannelEmail;

  /// Screen 18 notification channel option.
  ///
  /// In en, this message translates to:
  /// **'Push and email'**
  String get settingsChannelBoth;

  /// Screen 18 notification channel option.
  ///
  /// In en, this message translates to:
  /// **'Off'**
  String get settingsChannelNone;

  /// Screen 18 quiet hours heading.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours'**
  String get settingsQuietHeading;

  /// Screen 18 quiet hours explanation.
  ///
  /// In en, this message translates to:
  /// **'Non-urgent notifications wait until the window ends.'**
  String get settingsQuietIntro;

  /// Screen 18 quiet window start field label.
  ///
  /// In en, this message translates to:
  /// **'Starts'**
  String get settingsQuietStartLabel;

  /// Screen 18 quiet window end field label.
  ///
  /// In en, this message translates to:
  /// **'Ends'**
  String get settingsQuietEndLabel;

  /// Screen 18 quiet time field format hint.
  ///
  /// In en, this message translates to:
  /// **'Use 24-hour time, like 22:30.'**
  String get settingsQuietHint;

  /// Screen 18 quiet-hours option that clears the window.
  ///
  /// In en, this message translates to:
  /// **'No quiet hours'**
  String get settingsQuietNone;

  /// Muted value of a quiet-hours picker before a time is chosen.
  ///
  /// In en, this message translates to:
  /// **'Not set'**
  String get settingsQuietUnsetValue;

  /// Screen 18 quiet hours Not set state.
  ///
  /// In en, this message translates to:
  /// **'No quiet window applies.'**
  String get settingsQuietNotSet;

  /// Screen 18 quiet hours Equal state.
  ///
  /// In en, this message translates to:
  /// **'Start and end match, so no quiet window applies.'**
  String get settingsQuietEqual;

  /// Screen 18 quiet hours Overnight state.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours run overnight and end the next day.'**
  String get settingsQuietOvernight;

  /// Screen 18 quiet hours in-range summary.
  ///
  /// In en, this message translates to:
  /// **'Quiet hours run from {start} to {end}.'**
  String settingsQuietDaytime(String start, String end);

  /// Screen 18 quiet time malformed validation message.
  ///
  /// In en, this message translates to:
  /// **'Enter a time like 22:30.'**
  String get settingsQuietInvalid;

  /// Screen 18 quiet time single-field validation message.
  ///
  /// In en, this message translates to:
  /// **'Set both times or leave both empty.'**
  String get settingsQuietInvalidOne;

  /// Screen 18 notification save action.
  ///
  /// In en, this message translates to:
  /// **'Save notifications'**
  String get settingsSaveNotification;

  /// Screen 18 confirmation after a notification save.
  ///
  /// In en, this message translates to:
  /// **'Notification settings saved.'**
  String get settingsNotificationSaved;

  /// Screen 18 notification save failure message.
  ///
  /// In en, this message translates to:
  /// **'Your notification settings could not be saved.'**
  String get settingsNotificationError;

  /// Screen 18 device section heading.
  ///
  /// In en, this message translates to:
  /// **'Registered devices'**
  String get settingsDevicesHeading;

  /// Screen 18 device section explanation.
  ///
  /// In en, this message translates to:
  /// **'Passkeys that can sign in to your account.'**
  String get settingsDevicesIntro;

  /// Screen 18 device loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading registered devices'**
  String get settingsDevicesLoading;

  /// Screen 18 device read failure message.
  ///
  /// In en, this message translates to:
  /// **'Registered devices could not load.'**
  String get settingsDevicesLoadError;

  /// Screen 18 device Offline state with no cached list.
  ///
  /// In en, this message translates to:
  /// **'Registered devices can\'t be checked while you\'re offline.'**
  String get settingsDevicesOffline;

  /// Screen 18 device Empty state headline.
  ///
  /// In en, this message translates to:
  /// **'No device registered'**
  String get settingsDevicesEmptyTitle;

  /// Screen 18 device Empty state body.
  ///
  /// In en, this message translates to:
  /// **'Sign-in uses a one-time email code until you add a passkey.'**
  String get settingsDevicesEmptyBody;

  /// Screen 18 device row when transports are empty.
  ///
  /// In en, this message translates to:
  /// **'Transport not reported'**
  String get settingsDeviceUnknownTransport;

  /// Screen 18 device row for the internal authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'This device'**
  String get settingsTransportInternal;

  /// Screen 18 device row for the hybrid authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'Phone or tablet'**
  String get settingsTransportHybrid;

  /// Screen 18 device row for the USB authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'USB security key'**
  String get settingsTransportUsb;

  /// Screen 18 device row for the NFC authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'NFC security key'**
  String get settingsTransportNfc;

  /// Screen 18 device row for the Bluetooth authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'Bluetooth security key'**
  String get settingsTransportBle;

  /// Screen 18 device row for the smart-card authenticator transport.
  ///
  /// In en, this message translates to:
  /// **'Smart card'**
  String get settingsTransportSmartCard;

  /// Screen 18 device row last-used detail.
  ///
  /// In en, this message translates to:
  /// **'Last used {date}.'**
  String settingsDeviceLastUsedDetail(String date);

  /// Screen 18 device row Never used state, showing registration time.
  ///
  /// In en, this message translates to:
  /// **'Never used. Registered {date}.'**
  String settingsDeviceNeverUsedDetail(String date);

  /// Screen 18 device row remove action.
  ///
  /// In en, this message translates to:
  /// **'Remove device'**
  String get settingsDeviceRemove;

  /// Screen 18 remove-device confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Remove this device?'**
  String get settingsDeviceRemoveTitle;

  /// Screen 18 remove-device confirmation body.
  ///
  /// In en, this message translates to:
  /// **'This passkey will stop signing in. Your other passkeys and the one-time email code stay available.'**
  String get settingsDeviceRemoveBody;

  /// Screen 18 remove-device confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Remove device'**
  String get settingsDeviceRemoveConfirm;

  /// Screen 18 remove-device cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep device'**
  String get settingsDeviceRemoveCancel;

  /// Screen 18 confirmation after a device is removed.
  ///
  /// In en, this message translates to:
  /// **'Device removed.'**
  String get settingsDeviceRemoved;

  /// Screen 18 device removal failure message.
  ///
  /// In en, this message translates to:
  /// **'The device could not be removed.'**
  String get settingsDeviceRemoveError;

  /// Screen 18 control path that opens Screen 14.
  ///
  /// In en, this message translates to:
  /// **'Connections'**
  String get settingsConnectionsTitle;

  /// Screen 18 supporting line for the Connections path.
  ///
  /// In en, this message translates to:
  /// **'Email, calendar, and Stripe payments'**
  String get settingsConnectionsAction;

  /// Screen 15 app bar title and Activity tab destination label.
  ///
  /// In en, this message translates to:
  /// **'Activity'**
  String get activityTitle;

  /// Screen 15 supporting line under the app bar title.
  ///
  /// In en, this message translates to:
  /// **'Every action, from proposal to result.'**
  String get activitySubtitle;

  /// Screen 15 app bar search action and field label.
  ///
  /// In en, this message translates to:
  /// **'Search activity'**
  String get activitySearchLabel;

  /// Screen 15 search field placeholder.
  ///
  /// In en, this message translates to:
  /// **'Search actions'**
  String get activitySearchHint;

  /// Screen 15 action that closes the search field.
  ///
  /// In en, this message translates to:
  /// **'Close search'**
  String get activitySearchClose;

  /// Screen 15 toolbar pill that opens the filter sheet when no filter is applied.
  ///
  /// In en, this message translates to:
  /// **'Filters'**
  String get activityFiltersPill;

  /// Screen 15 toolbar pill that opens the filter sheet and names how many filters are applied.
  ///
  /// In en, this message translates to:
  /// **'Filters · {count}'**
  String activityFiltersPillCount(int count);

  /// Screen 15 applied filter chip action that removes one status, category, or date range filter.
  ///
  /// In en, this message translates to:
  /// **'Remove {filter}'**
  String activityFilterRemove(String filter);

  /// Screen 15 toolbar action that clears every applied filter.
  ///
  /// In en, this message translates to:
  /// **'Clear'**
  String get activityFiltersClear;

  /// Screen 15 one-line summary of the filters applied to the log.
  ///
  /// In en, this message translates to:
  /// **'Showing {filters}'**
  String activityFiltersSummary(String filters);

  /// Screen 15 filter sheet headline.
  ///
  /// In en, this message translates to:
  /// **'Filters'**
  String get activityFiltersSheetTitle;

  /// Screen 15 filter sheet action that clears every drafted filter.
  ///
  /// In en, this message translates to:
  /// **'Clear all'**
  String get activityFiltersClearAll;

  /// Screen 15 filter sheet action that applies the drafted filters.
  ///
  /// In en, this message translates to:
  /// **'Apply'**
  String get activityFiltersApply;

  /// Screen 15 status filter group label.
  ///
  /// In en, this message translates to:
  /// **'Status'**
  String get activityFilterStatusLabel;

  /// Screen 15 category filter group label.
  ///
  /// In en, this message translates to:
  /// **'Category'**
  String get activityFilterCategoryLabel;

  /// Screen 15 filter value that clears the status or category selection.
  ///
  /// In en, this message translates to:
  /// **'All'**
  String get activityFilterAll;

  /// Screen 15 date range filter group label.
  ///
  /// In en, this message translates to:
  /// **'Date'**
  String get activityFilterDateLabel;

  /// Screen 15 date filter value that applies no date bound.
  ///
  /// In en, this message translates to:
  /// **'All time'**
  String get activityFilterDateAll;

  /// Screen 15 date filter preset for actions created since local midnight.
  ///
  /// In en, this message translates to:
  /// **'Today'**
  String get activityFilterDateToday;

  /// Screen 15 date filter preset for the seven calendar days ending today.
  ///
  /// In en, this message translates to:
  /// **'Last 7 days'**
  String get activityFilterDateLast7;

  /// Screen 15 date filter preset for the thirty calendar days ending today.
  ///
  /// In en, this message translates to:
  /// **'Last 30 days'**
  String get activityFilterDateLast30;

  /// Screen 15 date filter value that opens a custom start and end date picker.
  ///
  /// In en, this message translates to:
  /// **'Custom'**
  String get activityFilterDateCustom;

  /// Screen 15 date filter pill once a custom range is applied. The dates are already formatted for the locale.
  ///
  /// In en, this message translates to:
  /// **'{start} – {end}'**
  String activityFilterDateCustomRange(String start, String end);

  /// Screen 15 custom date range picker headline.
  ///
  /// In en, this message translates to:
  /// **'Choose a date range'**
  String get activityFilterDatePickerTitle;

  /// Screen 15 custom date range picker action that applies the selected days.
  ///
  /// In en, this message translates to:
  /// **'Apply'**
  String get activityFilterDatePickerApply;

  /// Screen 15 custom date range picker action that keeps the previous range.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get activityFilterDatePickerCancel;

  /// Screen 15 no-match phrase for the Today date filter.
  ///
  /// In en, this message translates to:
  /// **'today'**
  String get activityDateRangeToday;

  /// Screen 15 no-match phrase for the Last 7 days date filter.
  ///
  /// In en, this message translates to:
  /// **'in the last 7 days'**
  String get activityDateRangeLast7;

  /// Screen 15 no-match phrase for the Last 30 days date filter.
  ///
  /// In en, this message translates to:
  /// **'in the last 30 days'**
  String get activityDateRangeLast30;

  /// Screen 15 no-match phrase when the date filter is All time.
  ///
  /// In en, this message translates to:
  /// **'across all time'**
  String get activityDateRangeAllTime;

  /// Screen 15 no-match phrase for a custom date range. The dates are already formatted for the locale.
  ///
  /// In en, this message translates to:
  /// **'between {start} and {end}'**
  String activityDateRangeCustom(String start, String end);

  /// Screen 15 badge and filter label for proposed or approved actions.
  ///
  /// In en, this message translates to:
  /// **'Pending'**
  String get activityStatusPending;

  /// Screen 15 badge and filter label for executed actions.
  ///
  /// In en, this message translates to:
  /// **'Executed'**
  String get activityStatusExecuted;

  /// Screen 15 badge and filter label for failed or cancelled actions.
  ///
  /// In en, this message translates to:
  /// **'Failed'**
  String get activityStatusFailed;

  /// Screen 15 badge and filter label for undone actions.
  ///
  /// In en, this message translates to:
  /// **'Undone'**
  String get activityStatusUndone;

  /// Screen 15 badge label for an action the owner denied.
  ///
  /// In en, this message translates to:
  /// **'Denied'**
  String get activityStatusDenied;

  /// Screen 15 label on the most recent action that owns the list.
  ///
  /// In en, this message translates to:
  /// **'Most recent'**
  String get activityLatestLabel;

  /// Screen 15 inline error headline when the action list fails.
  ///
  /// In en, this message translates to:
  /// **'Activity couldn\'t load. Check your connection and try again.'**
  String get activityLoadError;

  /// Screen 15 stale notice above the cached action list.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the last saved activity.'**
  String get activityOffline;

  /// Screen 15 no-match headline when the status, category, date range, or search returns nothing.
  ///
  /// In en, this message translates to:
  /// **'No actions match these filters.'**
  String get activityNoMatchHeadline;

  /// Screen 15 no-match supporting line when no date range narrows the list.
  ///
  /// In en, this message translates to:
  /// **'Try a different status, category, or search.'**
  String get activityNoMatchBody;

  /// Screen 15 no-match supporting line that names the applied date range.
  ///
  /// In en, this message translates to:
  /// **'Nothing {range}. Try a different range, status, or category.'**
  String activityNoMatchRangeBody(String range);

  /// Screen 15 action that clears every filter and the search.
  ///
  /// In en, this message translates to:
  /// **'Clear filters'**
  String get activityNoMatchClear;

  /// Screen 15 action that fetches the next page of actions.
  ///
  /// In en, this message translates to:
  /// **'Load more'**
  String get activityLoadMore;

  /// Screen 15 inline notice when a later page fails.
  ///
  /// In en, this message translates to:
  /// **'Older actions couldn\'t load. Try again.'**
  String get activityLoadMoreError;

  /// Screen 15 heading above the rows after the most recent action.
  ///
  /// In en, this message translates to:
  /// **'Earlier activity'**
  String get activityEarlierHeading;

  /// Screen 16 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Action detail'**
  String get actionDetailTitle;

  /// Screen 16 summary card heading.
  ///
  /// In en, this message translates to:
  /// **'What happened'**
  String get actionDetailSummaryHeading;

  /// Screen 16 policy card heading.
  ///
  /// In en, this message translates to:
  /// **'Why it ran'**
  String get actionDetailPolicyHeading;

  /// Screen 16 approval history heading.
  ///
  /// In en, this message translates to:
  /// **'Approval history'**
  String get actionDetailApprovalHeading;

  /// Screen 16 policy card when the action required no owner decision.
  ///
  /// In en, this message translates to:
  /// **'No approval was needed. Your policy allowed this action.'**
  String get actionDetailNoApproval;

  /// Screen 16 inline error when the approval read fails.
  ///
  /// In en, this message translates to:
  /// **'The approval history couldn\'t load.'**
  String get actionDetailApprovalsError;

  /// Screen 16 inline error when the action read fails.
  ///
  /// In en, this message translates to:
  /// **'This action couldn\'t load. Check your connection and try again.'**
  String get actionDetailLoadError;

  /// Screen 16 empty-state headline when the action record is missing.
  ///
  /// In en, this message translates to:
  /// **'This action isn\'t available.'**
  String get actionDetailNotFound;

  /// Screen 16 empty-state supporting line.
  ///
  /// In en, this message translates to:
  /// **'It may have been removed. Open your activity log to find another.'**
  String get actionDetailNotFoundBody;

  /// Screen 16 empty-state action that returns to Screen 15.
  ///
  /// In en, this message translates to:
  /// **'Open activity'**
  String get actionDetailOpenLog;

  /// Screen 16 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading action'**
  String get actionDetailLoading;

  /// Screen 16 summary fact label for the target service.
  ///
  /// In en, this message translates to:
  /// **'Service'**
  String get actionDetailService;

  /// Screen 16 target service value for email.
  ///
  /// In en, this message translates to:
  /// **'Email'**
  String get actionDetailServiceEmail;

  /// Screen 16 target service value for calendar.
  ///
  /// In en, this message translates to:
  /// **'Calendar'**
  String get actionDetailServiceCalendar;

  /// Screen 16 target service value for a purchase paid through Stripe.
  ///
  /// In en, this message translates to:
  /// **'Stripe'**
  String get actionDetailServiceStripe;

  /// Screen 16 target service value when the action touched no provider.
  ///
  /// In en, this message translates to:
  /// **'No external service'**
  String get actionDetailServiceNone;

  /// Screen 16 summary fact label for the risk level.
  ///
  /// In en, this message translates to:
  /// **'Risk'**
  String get actionDetailRisk;

  /// Screen 16 summary fact label for the cost.
  ///
  /// In en, this message translates to:
  /// **'Cost'**
  String get actionDetailCost;

  /// Screen 16 summary fact label for the provider reference.
  ///
  /// In en, this message translates to:
  /// **'Reference'**
  String get actionDetailReference;

  /// Screen 16 summary fact label for the execution time.
  ///
  /// In en, this message translates to:
  /// **'Completed'**
  String get actionDetailCompleted;

  /// Screen 16 summary fact label for the creation time.
  ///
  /// In en, this message translates to:
  /// **'Proposed'**
  String get actionDetailProposed;

  /// Screen 16 undo section heading.
  ///
  /// In en, this message translates to:
  /// **'Undo'**
  String get actionDetailUndoHeading;

  /// Screen 16 primary undo action.
  ///
  /// In en, this message translates to:
  /// **'Undo this action'**
  String get actionDetailUndo;

  /// Screen 16 undo confirmation dialog title.
  ///
  /// In en, this message translates to:
  /// **'Undo this action?'**
  String get actionDetailUndoTitle;

  /// Screen 16 undo confirmation dialog body.
  ///
  /// In en, this message translates to:
  /// **'This reverses the change in {service}. If the service has already changed, the undo may fail.'**
  String actionDetailUndoBody(String service);

  /// Screen 16 undo confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Undo'**
  String get actionDetailUndoConfirm;

  /// Screen 16 undo confirmation cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep it'**
  String get actionDetailUndoCancel;

  /// Screen 16 undo action while the request is in flight.
  ///
  /// In en, this message translates to:
  /// **'Undoing…'**
  String get actionDetailUndoing;

  /// Screen 16 success notice after an undo.
  ///
  /// In en, this message translates to:
  /// **'The action was undone.'**
  String get actionDetailUndoSucceeded;

  /// Screen 16 failure notice when the provider rejects the undo.
  ///
  /// In en, this message translates to:
  /// **'The undo didn\'t go through. The action is still in place.'**
  String get actionDetailUndoFailed;

  /// Screen 16 recovery note after a failed undo.
  ///
  /// In en, this message translates to:
  /// **'You can correct it directly in {service}.'**
  String actionDetailUndoRecovery(String service);

  /// Screen 16 undo confirmation body when the action touched no provider.
  ///
  /// In en, this message translates to:
  /// **'This reverses the change. If the source has already changed, the undo may fail.'**
  String get actionDetailUndoBodyNoService;

  /// Screen 16 recovery note after a failed undo when no provider is involved.
  ///
  /// In en, this message translates to:
  /// **'You can correct it directly in the conversation.'**
  String get actionDetailUndoRecoveryNoService;

  /// Screen 16 non-reversible state headline.
  ///
  /// In en, this message translates to:
  /// **'This action can\'t be undone here.'**
  String get actionDetailUndoUnavailable;

  /// Screen 16 manual recovery path when the provider does not allow undo.
  ///
  /// In en, this message translates to:
  /// **'Change it yourself in {service}.'**
  String actionDetailManualPath(String service);

  /// Screen 16 manual recovery path when the action touched no provider.
  ///
  /// In en, this message translates to:
  /// **'Correct it yourself in the conversation.'**
  String get actionDetailManualPathNoService;

  /// Screen 16 undo section when the action is already undone.
  ///
  /// In en, this message translates to:
  /// **'This action was undone.'**
  String get actionDetailAlreadyUndone;

  /// Screen 16 undo section when the action has not completed.
  ///
  /// In en, this message translates to:
  /// **'Only completed actions can be undone.'**
  String get actionDetailOnlyExecuted;

  /// Screen 16 secondary action that returns to the thread.
  ///
  /// In en, this message translates to:
  /// **'Open the conversation'**
  String get actionDetailOpenThread;

  /// Screen 16 approval history label for the owner note.
  ///
  /// In en, this message translates to:
  /// **'Note'**
  String get actionDetailNoteLabel;

  /// Screen 16 approval history line for a decision time.
  ///
  /// In en, this message translates to:
  /// **'Decided {time}'**
  String actionDetailDecided(String time);

  /// Screen 16 approval history line for a pending decision.
  ///
  /// In en, this message translates to:
  /// **'Still waiting for you'**
  String get actionDetailWaiting;

  /// Screen 15 status label for a purchase waiting on Stripe authentication.
  ///
  /// In en, this message translates to:
  /// **'Confirming payment'**
  String get activityStatusAuthenticating;

  /// Screen 15 marker on an action the owner edited before approving.
  ///
  /// In en, this message translates to:
  /// **'Edited'**
  String get activityEditedMarker;

  /// Screen 16 label for the charged amount of a purchase or a plan version.
  ///
  /// In en, this message translates to:
  /// **'Amount'**
  String get actionDetailAmount;

  /// Screen 16 heading above the category-specific plan fields.
  ///
  /// In en, this message translates to:
  /// **'Details'**
  String get actionDetailParametersHeading;

  /// Screen 16 messaging and data-share field for who receives the action.
  ///
  /// In en, this message translates to:
  /// **'Recipient'**
  String get actionDetailParameterRecipient;

  /// Screen 16 messaging field for the subject line.
  ///
  /// In en, this message translates to:
  /// **'Subject'**
  String get actionDetailParameterSubject;

  /// Screen 16 messaging field for the message body.
  ///
  /// In en, this message translates to:
  /// **'Message'**
  String get actionDetailParameterBody;

  /// Screen 16 scheduling field for the event title.
  ///
  /// In en, this message translates to:
  /// **'Event'**
  String get actionDetailParameterTitle;

  /// Screen 16 scheduling field for the event start time.
  ///
  /// In en, this message translates to:
  /// **'Starts'**
  String get actionDetailParameterStarts;

  /// Screen 16 scheduling field for the event end time.
  ///
  /// In en, this message translates to:
  /// **'Ends'**
  String get actionDetailParameterEnds;

  /// Screen 16 scheduling field for the invited people.
  ///
  /// In en, this message translates to:
  /// **'Participants'**
  String get actionDetailParameterParticipants;

  /// Screen 16 scheduling field for the event place or link.
  ///
  /// In en, this message translates to:
  /// **'Location'**
  String get actionDetailParameterLocation;

  /// Screen 16 purchase field for the merchant the payment goes to.
  ///
  /// In en, this message translates to:
  /// **'Merchant'**
  String get actionDetailParameterMerchant;

  /// Screen 16 purchase field for the ISO currency of the charge.
  ///
  /// In en, this message translates to:
  /// **'Currency'**
  String get actionDetailParameterCurrency;

  /// Screen 16 data-share field for the owner data shared.
  ///
  /// In en, this message translates to:
  /// **'Data shared'**
  String get actionDetailParameterData;

  /// Screen 16 data-share field for why the data is shared.
  ///
  /// In en, this message translates to:
  /// **'Purpose'**
  String get actionDetailParameterPurpose;

  /// Screen 16 heading above the proposed and approved versions.
  ///
  /// In en, this message translates to:
  /// **'Plan history'**
  String get actionDetailVersionsHeading;

  /// Screen 16 supporting line above the two version snapshots.
  ///
  /// In en, this message translates to:
  /// **'You changed this action before approving it. Both versions are kept.'**
  String get actionDetailVersionsBody;

  /// Screen 16 version label for the shadow's original plan.
  ///
  /// In en, this message translates to:
  /// **'Proposed'**
  String get actionDetailVersionProposed;

  /// Screen 16 version label for the plan the owner approved.
  ///
  /// In en, this message translates to:
  /// **'Approved'**
  String get actionDetailVersionApproved;

  /// Screen 16 version line for when the snapshot was recorded.
  ///
  /// In en, this message translates to:
  /// **'Recorded {time}'**
  String actionDetailVersionRecorded(String time);

  /// Screen 16 version field for the one-line plan summary.
  ///
  /// In en, this message translates to:
  /// **'Plan'**
  String get actionDetailVersionPlan;

  /// Screen 16 heading for a purchase waiting on Stripe authentication.
  ///
  /// In en, this message translates to:
  /// **'Confirm this payment'**
  String get actionDetailAuthHeading;

  /// Screen 16 explanation of why strong customer authentication is required.
  ///
  /// In en, this message translates to:
  /// **'Your bank needs you to confirm this payment. Nothing is charged until Stripe reports success.'**
  String get actionDetailAuthBody;

  /// Screen 16 label for the charge that is not yet confirmed.
  ///
  /// In en, this message translates to:
  /// **'Pending charge'**
  String get actionDetailAuthPendingCharge;

  /// Screen 16 label for the time the Stripe step stops being usable.
  ///
  /// In en, this message translates to:
  /// **'Step expires'**
  String get actionDetailAuthExpires;

  /// Screen 16 action that opens the Stripe-hosted authentication step.
  ///
  /// In en, this message translates to:
  /// **'Continue authentication'**
  String get actionDetailAuthContinue;

  /// Screen 16 notice after the Stripe step was opened.
  ///
  /// In en, this message translates to:
  /// **'Finish the step in your browser. We\'ll update this action when Stripe confirms the result.'**
  String get actionDetailAuthOpened;

  /// Screen 16 notice when the Stripe handoff could not be opened.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t open the authentication step. Nothing has been charged.'**
  String get actionDetailAuthFailed;

  /// Screen 16 action that re-reads a purchase after the Stripe step.
  ///
  /// In en, this message translates to:
  /// **'Check status'**
  String get actionDetailAuthCheckStatus;

  /// Screen 16 check-status action while the re-read is in flight.
  ///
  /// In en, this message translates to:
  /// **'Checking…'**
  String get actionDetailAuthChecking;

  /// Screen 16 notice when re-reading a pending purchase fails.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t check the payment yet. Nothing has been charged from this screen.'**
  String get actionDetailAuthStatusFailed;

  /// Screen 16 headline for a failed purchase.
  ///
  /// In en, this message translates to:
  /// **'The payment didn\'t go through.'**
  String get actionDetailPurchaseFailedHeadline;

  /// Screen 16 explanation covering a declined card and an abandoned authentication step.
  ///
  /// In en, this message translates to:
  /// **'Nothing was charged. If your card was declined, or the authentication step was cancelled or expired, approve a fresh purchase to try again.'**
  String get actionDetailPurchaseFailedBody;

  /// Screen 16 next step for a failed purchase that already carries its failure reason.
  ///
  /// In en, this message translates to:
  /// **'Nothing was charged. Approve a fresh purchase to try again.'**
  String get actionDetailPurchaseFailedNext;

  /// Screen 16 section heading for reversing a purchase.
  ///
  /// In en, this message translates to:
  /// **'Refund'**
  String get actionDetailRefundHeading;

  /// Screen 16 primary refund action for a purchase.
  ///
  /// In en, this message translates to:
  /// **'Refund this purchase'**
  String get actionDetailRefundAction;

  /// Screen 16 refund action while the request is in flight.
  ///
  /// In en, this message translates to:
  /// **'Refunding…'**
  String get actionDetailRefunding;

  /// Screen 16 refund confirmation dialog title.
  ///
  /// In en, this message translates to:
  /// **'Refund this purchase?'**
  String get actionDetailRefundTitle;

  /// Screen 16 refund confirmation dialog body.
  ///
  /// In en, this message translates to:
  /// **'Stripe refunds {amount} to the original payment method. The refund is confirmed only after Stripe reports it.'**
  String actionDetailRefundBody(String amount);

  /// Screen 16 refund confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Refund'**
  String get actionDetailRefundConfirm;

  /// Screen 16 success notice after a confirmed refund.
  ///
  /// In en, this message translates to:
  /// **'The purchase was refunded in full to the original payment method.'**
  String get actionDetailRefundSucceeded;

  /// Screen 16 failure notice when Stripe rejects the refund.
  ///
  /// In en, this message translates to:
  /// **'The refund didn\'t go through. The purchase is still in place.'**
  String get actionDetailRefundFailed;

  /// Screen 16 recovery note after a rejected refund.
  ///
  /// In en, this message translates to:
  /// **'Contact {merchant} or your card issuer to resolve the refund.'**
  String actionDetailRefundRecovery(String merchant);

  /// Screen 16 recovery note after a rejected refund when no merchant is projected.
  ///
  /// In en, this message translates to:
  /// **'Contact the merchant or your card issuer to resolve the refund.'**
  String get actionDetailRefundRecoveryNoMerchant;

  /// Screen 16 non-refundable purchase headline.
  ///
  /// In en, this message translates to:
  /// **'This payment can\'t be refunded here.'**
  String get actionDetailRefundUnavailable;

  /// Screen 16 manual path for a payment Stripe will not refund.
  ///
  /// In en, this message translates to:
  /// **'Contact {merchant} or your card issuer.'**
  String actionDetailRefundManualPath(String merchant);

  /// Screen 16 manual path when no merchant is projected.
  ///
  /// In en, this message translates to:
  /// **'Contact the merchant or your card issuer.'**
  String get actionDetailRefundManualPathNoMerchant;

  /// Screen 16 refund section when the purchase is already refunded.
  ///
  /// In en, this message translates to:
  /// **'This purchase was refunded in full to the original payment method.'**
  String get actionDetailRefunded;

  /// Approval status label for pending.
  ///
  /// In en, this message translates to:
  /// **'Waiting for you'**
  String get approvalStatusPending;

  /// Approval status label for approved.
  ///
  /// In en, this message translates to:
  /// **'Approved'**
  String get approvalStatusApproved;

  /// Approval status label for denied.
  ///
  /// In en, this message translates to:
  /// **'Denied'**
  String get approvalStatusDenied;

  /// Approval status label for expired.
  ///
  /// In en, this message translates to:
  /// **'Expired'**
  String get approvalStatusExpired;

  /// Screen 14 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Connections'**
  String get connectionsTitle;

  /// Screen 14 supporting line under the app bar title.
  ///
  /// In en, this message translates to:
  /// **'Email, calendar, and Stripe payments'**
  String get connectionsIntro;

  /// Screen 14 loading semantics label.
  ///
  /// In en, this message translates to:
  /// **'Loading connections'**
  String get connectionsLoading;

  /// Screen 14 inline error headline when the grant read fails.
  ///
  /// In en, this message translates to:
  /// **'Connections couldn\'t load. Check your connection and try again.'**
  String get connectionsLoadError;

  /// Screen 14 stale notice above the cached provider cards.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the last saved connections.'**
  String get connectionsOffline;

  /// Screen 14 empty-state headline when no grant exists.
  ///
  /// In en, this message translates to:
  /// **'No account is connected.'**
  String get connectionsEmptyHeadline;

  /// Screen 14 empty-state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Connect Google, Microsoft, or Stripe so your shadow can send email, manage your calendar, and make approved purchases with the saved payment method.'**
  String get connectionsEmptyBody;

  /// Screen 14 Google provider name.
  ///
  /// In en, this message translates to:
  /// **'Google'**
  String get connectionsProviderGoogle;

  /// Screen 14 Microsoft provider name.
  ///
  /// In en, this message translates to:
  /// **'Microsoft'**
  String get connectionsProviderMicrosoft;

  /// Screen 14 Stripe provider name.
  ///
  /// In en, this message translates to:
  /// **'Stripe'**
  String get connectionsProviderStripe;

  /// Screen 14 grant status for an active connection.
  ///
  /// In en, this message translates to:
  /// **'Connected'**
  String get connectionsStatusActive;

  /// Screen 14 grant status for an expired or revoked connection.
  ///
  /// In en, this message translates to:
  /// **'Reconnect needed'**
  String get connectionsStatusReconnect;

  /// Screen 14 grant status when no connection exists for a provider.
  ///
  /// In en, this message translates to:
  /// **'Not connected'**
  String get connectionsStatusDisconnected;

  /// Screen 14 scope list label.
  ///
  /// In en, this message translates to:
  /// **'Access'**
  String get connectionsScopesLabel;

  /// Screen 14 scope label for email scopes.
  ///
  /// In en, this message translates to:
  /// **'Read and send email'**
  String get connectionsScopeMail;

  /// Screen 14 scope label for calendar scopes.
  ///
  /// In en, this message translates to:
  /// **'Create and change calendar events'**
  String get connectionsScopeCalendar;

  /// Screen 14 scope label for Stripe payment scopes.
  ///
  /// In en, this message translates to:
  /// **'Use the saved payment method and charge an approved amount'**
  String get connectionsScopePayments;

  /// Screen 14 scope label for Stripe refund scopes.
  ///
  /// In en, this message translates to:
  /// **'Refund a charge to the original payment method'**
  String get connectionsScopeRefunds;

  /// Screen 14 last-good time for an active grant.
  ///
  /// In en, this message translates to:
  /// **'Connected {date}'**
  String connectionsConnectedSince(String date);

  /// Screen 14 last-good time for a connection that needs reconnecting.
  ///
  /// In en, this message translates to:
  /// **'Last connected {date}'**
  String connectionsLastConnected(String date);

  /// Screen 14 action that starts the provider consent flow.
  ///
  /// In en, this message translates to:
  /// **'Connect {provider}'**
  String connectionsConnect(String provider);

  /// Screen 14 action that restarts an expired consent flow.
  ///
  /// In en, this message translates to:
  /// **'Reconnect {provider}'**
  String connectionsReconnect(String provider);

  /// Screen 14 action that revokes a grant.
  ///
  /// In en, this message translates to:
  /// **'Disconnect {provider}'**
  String connectionsDisconnect(String provider);

  /// Screen 14 connect action while the consent URL is requested and opened.
  ///
  /// In en, this message translates to:
  /// **'Opening {provider}…'**
  String connectionsOpening(String provider);

  /// Screen 14 inline failure when the authorization request fails.
  ///
  /// In en, this message translates to:
  /// **'Couldn\'t start the {provider} connection. Try again.'**
  String connectionsConnectError(String provider);

  /// Screen 14 inline failure when the provider URL cannot open in the system browser.
  ///
  /// In en, this message translates to:
  /// **'The browser couldn\'t open. Try again.'**
  String get connectionsLaunchError;

  /// Screen 14 notice after the consent URL opens.
  ///
  /// In en, this message translates to:
  /// **'Finish connecting {provider} in your browser, then refresh.'**
  String connectionsAwaiting(String provider);

  /// Screen 14 action that reloads the grant list after browser consent.
  ///
  /// In en, this message translates to:
  /// **'Refresh'**
  String get connectionsRefresh;

  /// Screen 14 disconnect confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Disconnect {provider}?'**
  String connectionsDisconnectTitle(String provider);

  /// Screen 14 disconnect confirmation for email and calendar scopes.
  ///
  /// In en, this message translates to:
  /// **'{provider} will stop sending email and changing your calendar.'**
  String connectionsDisconnectStopBoth(String provider);

  /// Screen 14 disconnect confirmation for calendar scopes.
  ///
  /// In en, this message translates to:
  /// **'{provider} will stop creating and changing calendar events.'**
  String connectionsDisconnectStopCalendar(String provider);

  /// Screen 14 disconnect confirmation for email scopes.
  ///
  /// In en, this message translates to:
  /// **'{provider} will stop sending email.'**
  String connectionsDisconnectStopMail(String provider);

  /// Screen 14 disconnect confirmation when the granted scopes are unknown.
  ///
  /// In en, this message translates to:
  /// **'{provider} will stop carrying out actions in this account.'**
  String connectionsDisconnectStopGeneric(String provider);

  /// Screen 14 disconnect confirmation for Stripe payment scopes.
  ///
  /// In en, this message translates to:
  /// **'{provider} will stop making purchases and refunds until you reconnect.'**
  String connectionsDisconnectStopPayments(String provider);

  /// Screen 14 disconnect confirmation note about cancelled and completed actions.
  ///
  /// In en, this message translates to:
  /// **'Actions that rely on this account will be cancelled. Anything already done stays in your activity log.'**
  String get connectionsDisconnectStopNote;

  /// Screen 14 disconnect confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Disconnect'**
  String get connectionsDisconnectConfirm;

  /// Screen 14 disconnect confirmation cancel action.
  ///
  /// In en, this message translates to:
  /// **'Keep connected'**
  String get connectionsDisconnectCancel;

  /// Screen 14 success notice after revoking a grant.
  ///
  /// In en, this message translates to:
  /// **'{provider} is disconnected.'**
  String connectionsRevoked(String provider);

  /// Screen 14 disconnect action while the revocation is in flight.
  ///
  /// In en, this message translates to:
  /// **'Disconnecting {provider}…'**
  String connectionsDisconnecting(String provider);

  /// Screen 14 failure notice when revocation fails.
  ///
  /// In en, this message translates to:
  /// **'{provider} couldn\'t be disconnected. Try again.'**
  String connectionsRevokeError(String provider);

  /// Screen 14 scope chip for a scope the client does not recognise.
  ///
  /// In en, this message translates to:
  /// **'Additional access'**
  String get connectionsScopeUnknown;

  /// Screen 6 digest summary label for today's executed actions.
  ///
  /// In en, this message translates to:
  /// **'Actions completed'**
  String get homeDigestActionsLabel;

  /// Screen 6 digest summary label for today's closed threads.
  ///
  /// In en, this message translates to:
  /// **'Conversations resolved'**
  String get homeDigestResolvedLabel;

  /// Screen 6 digest summary label for pending approvals.
  ///
  /// In en, this message translates to:
  /// **'Approvals waiting'**
  String get homeDigestApprovalsLabel;

  /// Screen 6 digest summary line when the day has no action, resolved thread, or approval.
  ///
  /// In en, this message translates to:
  /// **'Nothing has happened yet today.'**
  String get homeDigestNothingToday;

  /// Screen 6 digest action that opens Screen 15.
  ///
  /// In en, this message translates to:
  /// **'Open activity'**
  String get homeDigestOpenActivity;

  /// Screen 6 inline error when the digest summary action read fails.
  ///
  /// In en, this message translates to:
  /// **'Today\'s actions couldn\'t load. Check your connection and try again.'**
  String get homeDigestActionsError;

  /// Screen 8 report status notice title after submission and while the case is open (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Report received'**
  String get threadReportStatusOpenTitle;

  /// Screen 8 report status notice title while a reviewer investigates (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'A reviewer is looking into this'**
  String get threadReportStatusTriagedTitle;

  /// Screen 8 report status notice title when the case closed after action (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Report resolved'**
  String get threadReportStatusResolvedTitle;

  /// Screen 8 report status notice title when the case closed with no violation (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Report closed'**
  String get threadReportStatusDismissedTitle;

  /// Screen 8 report status notice outcome while the case is open (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We received your report and will review it.'**
  String get threadReportStatusOpenBody;

  /// Screen 8 report status notice outcome while the case is triaged (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'A reviewer is looking into your report.'**
  String get threadReportStatusTriagedBody;

  /// Screen 8 report status notice outcome when the case is resolved (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We reviewed your report and took action.'**
  String get threadReportStatusResolvedBody;

  /// Screen 8 report status notice outcome when the case is dismissed (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We reviewed your report and found no violation.'**
  String get threadReportStatusDismissedBody;

  /// Label for the report category in the Screen 8 notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Category'**
  String get threadReportStatusCategory;

  /// Label for the report filed time in the Screen 8 notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Filed'**
  String get threadReportStatusFiled;

  /// Label for the resolution date in the Screen 8 notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Resolved'**
  String get threadReportStatusResolvedOn;

  /// Link from the Screen 8 report status notice to the reports section in Settings (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'See reports in Settings'**
  String get threadReportStatusSettingsLink;

  /// Screen 8 report status notice error title (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Your report status could not load.'**
  String get threadReportStatusErrorTitle;

  /// Screen 8 report status notice error body (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'The rest of this conversation still works. Try again when you reconnect.'**
  String get threadReportStatusErrorBody;

  /// Retry action for the Screen 8 report status notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get threadReportStatusRetry;

  /// Thread menu item that blocks the other person (Screen 8, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block {name}'**
  String threadBlockMenu(String name);

  /// Thread menu item that removes the viewer's block (Screen 8, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Unblock {name}'**
  String threadUnblockMenu(String name);

  /// Block confirmation dialog title on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block {name}?'**
  String threadBlockTitle(String name);

  /// Block confirmation dialog body on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Their shadow will stop contacting you and this thread becomes read-only. You can unblock them later; consent stays off until you grant it again.'**
  String get threadBlockBody;

  /// Block confirmation action on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block'**
  String get threadBlockConfirm;

  /// Block confirmation cancel action on Screen 8 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get threadBlockCancel;

  /// Unblock action in the Screen 8 blocked notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Unblock'**
  String get threadUnblock;

  /// Busy label while the Screen 8 unblock saves (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Unblocking'**
  String get threadUnblocking;

  /// Confirmation after unblocking from the thread (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'You unblocked {name}. Consent stays off until you grant it again.'**
  String threadUnblocked(String name);

  /// Screen 8 Unavailable state title when the other person blocked the viewer (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'This contact is unavailable'**
  String get threadUnavailableTitle;

  /// Screen 8 Unavailable state body (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'You can\'t reach this person right now. This thread is read-only.'**
  String get threadUnavailableBody;

  /// Screen 8 Block confirmation error (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'The block could not be saved. Nothing changed.'**
  String get threadBlockError;

  /// Screen 8 blocked notice error when the unblock fails (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'The unblock could not be saved. Try again.'**
  String get threadUnblockError;

  /// Badge shown in place of consent for a friend the viewer blocked (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Blocked'**
  String get friendsBlockedBadge;

  /// Quiet detail under the blocked badge with the block date (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Blocked {date}'**
  String friendsBlockedOn(String date);

  /// Friend row note when the other person blocked the viewer (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'This contact is unavailable.'**
  String get friendsUnavailableNote;

  /// Accessible label for a friend row's options menu (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Options for {name}'**
  String friendsBlockMenuLabel(String name);

  /// Friend menu item that blocks the person (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block'**
  String get friendsBlock;

  /// Friend row action that removes the viewer's block (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Unblock'**
  String get friendsUnblock;

  /// Block confirmation dialog title on Screen 9 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block {name}?'**
  String friendsBlockTitle(String name);

  /// Block confirmation dialog body on Screen 9 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Their shadow will stop contacting you and any open conversation becomes read-only. You can unblock them later.'**
  String get friendsBlockBody;

  /// Block confirmation action on Screen 9 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Block'**
  String get friendsBlockConfirm;

  /// Block confirmation cancel action on Screen 9 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get friendsBlockCancel;

  /// Confirmation after a block saves (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'You blocked {name}.'**
  String friendsBlockSaved(String name);

  /// Confirmation after an unblock saves (Screen 9, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'You unblocked {name}. Consent stays off until you grant it again.'**
  String friendsUnblockSaved(String name);

  /// Screen 9 Block confirmation error (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'The block could not be saved. Nothing changed.'**
  String get friendsBlockError;

  /// Screen 9 Unblock action error (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'The unblock could not be saved. Try again.'**
  String get friendsUnblockError;

  /// Friend menu item that opens the consent scope sheet (Screen 9, FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'Change consent'**
  String get friendsChangeConsent;

  /// Consent scope sheet title naming the friend (Screen 9, FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'Shadow consent for {name}'**
  String friendsConsentTitle(String name);

  /// Consent scope sheet subtitle (Screen 9, FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'Choose what shadow contact allows. Only the owner who granted consent can change it.'**
  String get friendsConsentSubtitle;

  /// Consent scope sheet introduction naming the friend (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'You granted consent for {name}. A change applies to both of you.'**
  String friendsConsentIntro(String name);

  /// Consent scope option explaining that none closes open conversations (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Your shadows stop contacting each other, and every open conversation becomes read-only.'**
  String get friendsConsentNoneDescription;

  /// Consent scope sheet save action (Screen 9, FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'Save consent'**
  String get friendsConsentSave;

  /// Consent scope sheet cancel action (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get friendsConsentCancel;

  /// Confirmation after a consent change saves (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Consent updated for {name}.'**
  String friendsConsentSaved(String name);

  /// Queued notice after an offline consent change (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Consent saved on this device. It will apply when you\'re back online.'**
  String get friendsConsentQueued;

  /// Consent scope sheet error (Screen 9, FEAT-003).
  ///
  /// In en, this message translates to:
  /// **'The consent change could not be saved. Nothing changed.'**
  String get friendsConsentError;

  /// Friend menu item that opens the removal confirmation (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'Remove friend'**
  String get friendsRemove;

  /// Remove friend confirmation title (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'Remove {name}?'**
  String friendsRemoveTitle(String name);

  /// Remove friend confirmation consequence copy (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'Your shadows will stop contacting each other and every open conversation closes. Reconnecting takes a new request or invite.'**
  String get friendsRemoveBody;

  /// Remove friend confirmation action (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'Remove friend'**
  String get friendsRemoveConfirm;

  /// Remove friend confirmation cancel action (Screen 9).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get friendsRemoveCancel;

  /// Confirmation after a friendship is removed (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'{name} is no longer your friend.'**
  String friendsRemoved(String name);

  /// Remove friend confirmation error (Screen 9, Flow 9).
  ///
  /// In en, this message translates to:
  /// **'The friend could not be removed. Nothing changed.'**
  String get friendsRemoveError;

  /// Reports section heading on Screen 18 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Your reports'**
  String get settingsReportsHeading;

  /// Reports section intro on Screen 18 (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Cases you filed from a conversation, and where each one stands.'**
  String get settingsReportsIntro;

  /// Screen 18 Reports section Empty state (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'No reports yet. You can report a message from a conversation.'**
  String get settingsReportsEmpty;

  /// Screen 18 Reports section error title (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Your reports could not load.'**
  String get settingsReportsErrorTitle;

  /// Screen 18 Reports section error body (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Check your connection and try again.'**
  String get settingsReportsErrorBody;

  /// Accessible label for the Screen 18 Reports section skeleton (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Loading your reports'**
  String get settingsReportsLoading;

  /// Screen 18 Reports section offline notice (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Showing the reports from your last visit.'**
  String get settingsReportsOfflineBody;

  /// Fallback thread name on a Screen 18 report row (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Conversation'**
  String get settingsReportsThreadFallback;

  /// Category label on a Screen 18 report row (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Category'**
  String get settingsReportsCategoryLabel;

  /// Filed time label on a Screen 18 report row (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Filed'**
  String get settingsReportsFiledLabel;

  /// Resolution date label on a Screen 18 report row (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Resolved'**
  String get settingsReportsResolvedLabel;

  /// Status label for an open report (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Open'**
  String get settingsReportsStatusOpen;

  /// Status label for a triaged report (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'In review'**
  String get settingsReportsStatusTriaged;

  /// Status label for a resolved report (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Resolved'**
  String get settingsReportsStatusResolved;

  /// Status label for a dismissed report (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Closed'**
  String get settingsReportsStatusDismissed;

  /// Outcome line for an open report row (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We received your report and will review it.'**
  String get settingsReportsOutcomeOpen;

  /// Outcome line for a triaged report row (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'A reviewer is looking into your report.'**
  String get settingsReportsOutcomeTriaged;

  /// Outcome line for a resolved report row (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We reviewed your report and took action.'**
  String get settingsReportsOutcomeResolved;

  /// Outcome line for a dismissed report row (Screen 18, FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'We reviewed your report and found no violation.'**
  String get settingsReportsOutcomeDismissed;

  /// Retry action for the Screen 18 Reports section (FEAT-010).
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get settingsReportsRetry;

  /// Report category label for a safety-check case shown in the report status notice and Settings.
  ///
  /// In en, this message translates to:
  /// **'Safety'**
  String get threadReportSafety;

  /// Screens 25 and 26 group list title.
  ///
  /// In en, this message translates to:
  /// **'Groups'**
  String get friendGroupsTitle;

  /// Screen 25 back action to Friends.
  ///
  /// In en, this message translates to:
  /// **'Back to friends'**
  String get friendGroupsBack;

  /// Screen 25 supporting line.
  ///
  /// In en, this message translates to:
  /// **'A group lets one policy cover several friends.'**
  String get friendGroupsIntro;

  /// Action that opens the group name sheet on Screens 9 and 25.
  ///
  /// In en, this message translates to:
  /// **'Create group'**
  String get friendGroupsCreate;

  /// Screen 9 link that opens the group list.
  ///
  /// In en, this message translates to:
  /// **'Manage groups'**
  String get friendGroupsManage;

  /// Member count on a group row (Screens 9 and 25).
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 member} other{{count} members}}'**
  String friendGroupsMemberCount(int count);

  /// Member count on a group with no member.
  ///
  /// In en, this message translates to:
  /// **'No members yet'**
  String get friendGroupsNoMembers;

  /// Screen 25 Empty state headline.
  ///
  /// In en, this message translates to:
  /// **'No groups yet.'**
  String get friendGroupsEmptyTitle;

  /// Screen 25 Empty state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Create one to apply a policy to several friends at once.'**
  String get friendGroupsEmptyBody;

  /// Screen 25 Empty state action.
  ///
  /// In en, this message translates to:
  /// **'Create group'**
  String get friendGroupsEmptyAction;

  /// Screen 25 inline error headline.
  ///
  /// In en, this message translates to:
  /// **'Your groups could not load.'**
  String get friendGroupsLoadError;

  /// Screen 25 inline error supporting line.
  ///
  /// In en, this message translates to:
  /// **'Check your connection and try again.'**
  String get friendGroupsLoadErrorBody;

  /// Screen 25 Offline notice.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing your saved groups; creating is paused.'**
  String get friendGroupsOffline;

  /// Screen 25 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading your groups'**
  String get friendGroupsLoading;

  /// Title of the shared group name sheet (Screens 13, 9, and 25).
  ///
  /// In en, this message translates to:
  /// **'New group'**
  String get friendGroupsNameSheetTitle;

  /// Supporting line in the group name sheet.
  ///
  /// In en, this message translates to:
  /// **'Name the group now. You\'ll add friends next.'**
  String get friendGroupsNameSheetSubtitle;

  /// Label of the group name field.
  ///
  /// In en, this message translates to:
  /// **'Group name'**
  String get friendGroupsNameLabel;

  /// Example group name in the empty field.
  ///
  /// In en, this message translates to:
  /// **'Neighbours'**
  String get friendGroupsNameHint;

  /// Error when the group name is empty or whitespace only.
  ///
  /// In en, this message translates to:
  /// **'Enter a group name.'**
  String get friendGroupsNameEmpty;

  /// Error when the group name is longer than 60 characters.
  ///
  /// In en, this message translates to:
  /// **'Use 60 characters or fewer.'**
  String get friendGroupsNameTooLong;

  /// Error when the group name matches another group.
  ///
  /// In en, this message translates to:
  /// **'You already have a group named \"{name}\".'**
  String friendGroupsNameDuplicate(String name);

  /// Duplicate error when the server reports a conflict without a name.
  ///
  /// In en, this message translates to:
  /// **'Another group already uses that name.'**
  String get friendGroupsNameTaken;

  /// Group name sheet save action.
  ///
  /// In en, this message translates to:
  /// **'Save group'**
  String get friendGroupsSave;

  /// Group name sheet cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get friendGroupsCancel;

  /// Inline error in the group name sheet when creation fails.
  ///
  /// In en, this message translates to:
  /// **'The group could not be created. Try again.'**
  String get friendGroupsCreateError;

  /// Screen 26 app bar fallback title.
  ///
  /// In en, this message translates to:
  /// **'Group'**
  String get groupEditorTitle;

  /// Screen 26 back action.
  ///
  /// In en, this message translates to:
  /// **'Back to groups'**
  String get groupEditorBack;

  /// Screen 26 supporting line.
  ///
  /// In en, this message translates to:
  /// **'Name this group and choose the friends it covers.'**
  String get groupEditorIntro;

  /// Screen 26 name field label.
  ///
  /// In en, this message translates to:
  /// **'Group name'**
  String get groupEditorNameLabel;

  /// Screen 26 save-name action.
  ///
  /// In en, this message translates to:
  /// **'Save name'**
  String get groupEditorSaveName;

  /// Screen 26 confirmation after a rename.
  ///
  /// In en, this message translates to:
  /// **'Name saved.'**
  String get groupEditorNameSaved;

  /// Screen 26 inline error when a rename fails.
  ///
  /// In en, this message translates to:
  /// **'The name could not be saved. Try again.'**
  String get groupEditorNameSaveError;

  /// Screen 26 duplicate error when the server rejects a rename.
  ///
  /// In en, this message translates to:
  /// **'Another group already uses that name.'**
  String get groupEditorRenameConflict;

  /// Screen 26 member list heading.
  ///
  /// In en, this message translates to:
  /// **'Members'**
  String get groupEditorMembersHeading;

  /// Screen 26 member count beside the heading.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{No members} =1{1 member} other{{count} members}}'**
  String groupEditorMembersCount(int count);

  /// Screen 26 connection state for a member who is still an accepted friend.
  ///
  /// In en, this message translates to:
  /// **'Connected'**
  String get groupEditorConnected;

  /// Screen 26 connection state for a member who is no longer an accepted friend.
  ///
  /// In en, this message translates to:
  /// **'Not connected'**
  String get groupEditorNotConnected;

  /// Screen 26 note beside a member who is no longer connected.
  ///
  /// In en, this message translates to:
  /// **'Their rules wait for a new friendship.'**
  String get groupEditorNotConnectedNote;

  /// Screen 26 member name fallback when no friendship names the person.
  ///
  /// In en, this message translates to:
  /// **'Former friend'**
  String get groupEditorFormerFriend;

  /// Screen 26 empty member list headline.
  ///
  /// In en, this message translates to:
  /// **'No members yet.'**
  String get groupEditorMemberEmptyTitle;

  /// Screen 26 empty member list supporting line.
  ///
  /// In en, this message translates to:
  /// **'This group\'s rules govern no one until you add a friend.'**
  String get groupEditorMemberEmptyBody;

  /// Screen 26 action that opens the add member sheet.
  ///
  /// In en, this message translates to:
  /// **'Add member'**
  String get groupEditorAddMember;

  /// Screen 26 action that removes one member.
  ///
  /// In en, this message translates to:
  /// **'Remove'**
  String get groupEditorRemoveMember;

  /// Screen 26 confirmation after removing a member.
  ///
  /// In en, this message translates to:
  /// **'{name} removed.'**
  String groupEditorRemoveSaved(String name);

  /// Screen 26 inline error when removing a member fails.
  ///
  /// In en, this message translates to:
  /// **'That member could not be removed. Try again.'**
  String get groupEditorRemoveError;

  /// Screen 26 confirmation after adding a member.
  ///
  /// In en, this message translates to:
  /// **'{name} added.'**
  String groupEditorAddSaved(String name);

  /// Inline error in the add member sheet.
  ///
  /// In en, this message translates to:
  /// **'That friend could not be added. Try again.'**
  String get groupEditorAddError;

  /// Add member sheet title.
  ///
  /// In en, this message translates to:
  /// **'Add a friend'**
  String get groupEditorAddSheetTitle;

  /// Add member sheet supporting line.
  ///
  /// In en, this message translates to:
  /// **'Accepted friends who are not in this group yet.'**
  String get groupEditorAddSheetSubtitle;

  /// Add member sheet state when no friend is left to add.
  ///
  /// In en, this message translates to:
  /// **'Every accepted friend is already in this group.'**
  String get groupEditorAddSheetEmpty;

  /// Add member sheet dismiss action.
  ///
  /// In en, this message translates to:
  /// **'Done'**
  String get groupEditorAddSheetDismiss;

  /// Add member sheet action on one friend row.
  ///
  /// In en, this message translates to:
  /// **'Add'**
  String get groupEditorAddAction;

  /// Screen 26 action that opens the delete confirmation.
  ///
  /// In en, this message translates to:
  /// **'Delete group'**
  String get groupEditorDelete;

  /// Delete group confirmation title.
  ///
  /// In en, this message translates to:
  /// **'Delete {name}?'**
  String groupEditorDeleteTitle(String name);

  /// Memberships a group delete removes.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{no memberships} =1{1 membership} other{{count} memberships}}'**
  String groupEditorDeleteMemberships(int count);

  /// Group-scoped rules a group delete removes.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =0{no policy rules} =1{1 policy rule} other{{count} policy rules}}'**
  String groupEditorDeleteRules(int count);

  /// Group delete wording when the rule count could not be read.
  ///
  /// In en, this message translates to:
  /// **'the policy rules that use it'**
  String get groupEditorDeleteRulesUnknown;

  /// Delete group confirmation body.
  ///
  /// In en, this message translates to:
  /// **'Deleting {name} removes {memberships} and {rules}. Actions those rules covered fall back to the next matching scope.'**
  String groupEditorDeleteBody(String name, String memberships, String rules);

  /// Delete group confirmation action.
  ///
  /// In en, this message translates to:
  /// **'Delete group'**
  String get groupEditorDeleteConfirm;

  /// Delete group cancel action.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get groupEditorDeleteCancel;

  /// Inline error in the delete group confirmation.
  ///
  /// In en, this message translates to:
  /// **'The group could not be deleted. Try again.'**
  String get groupEditorDeleteError;

  /// Inline explanation when C-001 refuses to delete a group a rule still scopes to.
  ///
  /// In en, this message translates to:
  /// **'A policy rule still uses this group. Change or remove that rule in Policy first.'**
  String get groupEditorDeleteConflict;

  /// Screen 26 inline error headline.
  ///
  /// In en, this message translates to:
  /// **'This group could not load.'**
  String get groupEditorLoadError;

  /// Screen 26 state when the group no longer exists.
  ///
  /// In en, this message translates to:
  /// **'Group not found.'**
  String get groupEditorMissingTitle;

  /// Screen 26 missing group supporting line.
  ///
  /// In en, this message translates to:
  /// **'It may have been deleted, or it isn\'t yours.'**
  String get groupEditorMissingBody;

  /// Screen 26 missing state action.
  ///
  /// In en, this message translates to:
  /// **'Back to groups'**
  String get groupEditorBackGroups;

  /// Screen 26 Offline notice.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the saved group; editing is paused.'**
  String get groupEditorOffline;

  /// Screen 26 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading the group'**
  String get groupEditorLoading;

  /// Screen 13 scope sheet action that creates a group.
  ///
  /// In en, this message translates to:
  /// **'New group'**
  String get ruleEditorScopeNewGroup;

  /// Screen 13 scope sheet note when the owner has no group.
  ///
  /// In en, this message translates to:
  /// **'You have no groups yet. Create one to apply a rule to several friends.'**
  String get ruleEditorScopeNoGroups;

  /// Screen 13 confirmation after creating a group for the scope.
  ///
  /// In en, this message translates to:
  /// **'Group created and selected.'**
  String get ruleEditorGroupCreated;

  /// Screen 13 rule summary when the chosen group has no member.
  ///
  /// In en, this message translates to:
  /// **'This group has no members yet, so the rule governs no one.'**
  String get ruleEditorSummaryEmptyGroup;

  /// Screen 27 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Daily digest'**
  String get digestTitle;

  /// Screen 27 period heading; both ends are formatted in the owner's time zone.
  ///
  /// In en, this message translates to:
  /// **'{start} – {end}'**
  String digestPeriod(String start, String end);

  /// Screen 27 period heading line naming when the digest was built.
  ///
  /// In en, this message translates to:
  /// **'Built {time}'**
  String digestBuilt(String time);

  /// Screen 27 earlier-digest selector label naming that digest's day.
  ///
  /// In en, this message translates to:
  /// **'{day}'**
  String digestEarlierPeriod(String day);

  /// Screen 27 Empty state naming when the next digest is due.
  ///
  /// In en, this message translates to:
  /// **'Next digest is due around {time}.'**
  String digestNextDue(String time);

  /// Screen 27 Empty state when the owner has no digest hour saved.
  ///
  /// In en, this message translates to:
  /// **'Digest delivery is off. Notification settings can turn it on.'**
  String get digestNextDueOff;

  /// Screen 27 category group for pending approvals.
  ///
  /// In en, this message translates to:
  /// **'Waiting for you'**
  String get digestCategoryPendingApproval;

  /// Screen 27 category group for resolved threads.
  ///
  /// In en, this message translates to:
  /// **'Resolved conversations'**
  String get digestCategoryResolvedThread;

  /// Screen 27 category group for executed actions.
  ///
  /// In en, this message translates to:
  /// **'Actions taken'**
  String get digestCategoryExecutedAction;

  /// Screen 27 category group for failed actions and paused threads.
  ///
  /// In en, this message translates to:
  /// **'Couldn\'t finish'**
  String get digestCategoryUnfinished;

  /// Screen 27 category count label.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 item} other{{count} items}}'**
  String digestItemCount(int count);

  /// Screen 27 Grouped state hint when a category collapses to its count.
  ///
  /// In en, this message translates to:
  /// **'Tap a category to see every item.'**
  String get digestGroupedHint;

  /// Screen 6 digest card action that opens Screen 27.
  ///
  /// In en, this message translates to:
  /// **'Open digest'**
  String get digestOpenDigest;

  /// Screen 27 Held notice naming when the quiet window ends.
  ///
  /// In en, this message translates to:
  /// **'Held until quiet hours end at {time}. Every item is readable now, and delivery resumes then.'**
  String digestHeldNotice(String time);

  /// Screen 27 Failed notice.
  ///
  /// In en, this message translates to:
  /// **'This digest could not be built, and nothing was sent.'**
  String get digestFailedNotice;

  /// Screen 27 Failed action that rebuilds the digest.
  ///
  /// In en, this message translates to:
  /// **'Retry digest'**
  String get digestRetry;

  /// Screen 27 row supporting line when its target could not load.
  ///
  /// In en, this message translates to:
  /// **'Retry the digest to try this item again.'**
  String get digestRetryHint;

  /// Screen 27 Error state headline.
  ///
  /// In en, this message translates to:
  /// **'The digest could not load'**
  String get digestErrorHeadline;

  /// Screen 27 Error state supporting line.
  ///
  /// In en, this message translates to:
  /// **'Check your connection and try again.'**
  String get digestErrorBody;

  /// Screen 27 Offline state stale notice.
  ///
  /// In en, this message translates to:
  /// **'You\'re offline. Showing the last saved digest, which may be out of date.'**
  String get digestOfflineNotice;

  /// Screen 27 Empty state headline.
  ///
  /// In en, this message translates to:
  /// **'No digest has arrived yet'**
  String get digestEmptyHeadline;

  /// Screen 27 Empty state action that opens notification settings.
  ///
  /// In en, this message translates to:
  /// **'Notification settings'**
  String get digestEmptyAction;

  /// Screen 27 Empty day headline.
  ///
  /// In en, this message translates to:
  /// **'Nothing needed your shadow'**
  String get digestEmptyDayHeadline;

  /// Screen 27 Empty day supporting line.
  ///
  /// In en, this message translates to:
  /// **'The period held no activity, so no digest was built.'**
  String get digestEmptyDayBody;

  /// Screen 27 Empty day heading over the last digest when one exists.
  ///
  /// In en, this message translates to:
  /// **'Last digest'**
  String get digestLastDigest;

  /// Screen 27 earlier-digest selector heading.
  ///
  /// In en, this message translates to:
  /// **'Earlier digests'**
  String get digestEarlierHeading;

  /// Screen 27 link that opens Screen 15 in the digest's range.
  ///
  /// In en, this message translates to:
  /// **'Full action log'**
  String get digestFullLog;

  /// Screen 27 thread row title for the owner's own shadow.
  ///
  /// In en, this message translates to:
  /// **'Your shadow'**
  String get digestRowYourShadow;

  /// Screen 27 thread row title when the participant name is absent.
  ///
  /// In en, this message translates to:
  /// **'A conversation'**
  String get digestThreadFallback;

  /// Screen 27 action row title when the description is absent.
  ///
  /// In en, this message translates to:
  /// **'An action'**
  String get digestActionFallback;

  /// Screen 27 thread row supporting line for an owner-shadow thread.
  ///
  /// In en, this message translates to:
  /// **'{category} with your shadow'**
  String digestThreadWithShadow(String category);

  /// Screen 27 action row supporting line naming the service and result.
  ///
  /// In en, this message translates to:
  /// **'{service} · {status}'**
  String digestActionResult(String service, String status);

  /// Screen 27 action row supporting line adding the failure reason.
  ///
  /// In en, this message translates to:
  /// **'{result} — {reason}'**
  String digestActionFailure(String result, String reason);

  /// Screen 27 item row title when its thread or action is gone.
  ///
  /// In en, this message translates to:
  /// **'No longer available'**
  String get digestRowGone;

  /// Screen 27 item row title when its target read failed.
  ///
  /// In en, this message translates to:
  /// **'Couldn\'t load this item'**
  String get digestRowLoadFailed;

  /// Screen 27 pending approval row metadata naming how long it has waited.
  ///
  /// In en, this message translates to:
  /// **'Waited {duration}'**
  String digestWaited(String duration);

  /// Screen 27 stale approval badge.
  ///
  /// In en, this message translates to:
  /// **'Over a day'**
  String get digestStaleBadge;

  /// Screen 27 action status: executed.
  ///
  /// In en, this message translates to:
  /// **'Executed'**
  String get digestStatusExecuted;

  /// Screen 27 action status: failed.
  ///
  /// In en, this message translates to:
  /// **'Failed'**
  String get digestStatusFailed;

  /// Screen 27 action status: undone.
  ///
  /// In en, this message translates to:
  /// **'Undone'**
  String get digestStatusUndone;

  /// Screen 27 action status: cancelled.
  ///
  /// In en, this message translates to:
  /// **'Cancelled'**
  String get digestStatusCancelled;

  /// Screen 27 action status: denied.
  ///
  /// In en, this message translates to:
  /// **'Denied'**
  String get digestStatusDenied;

  /// Screen 27 action status: authenticating.
  ///
  /// In en, this message translates to:
  /// **'Awaiting confirmation'**
  String get digestStatusAuthenticating;

  /// Screen 27 action status: approved.
  ///
  /// In en, this message translates to:
  /// **'Approved'**
  String get digestStatusApproved;

  /// Screen 27 action status: proposed.
  ///
  /// In en, this message translates to:
  /// **'Proposed'**
  String get digestStatusProposed;

  /// Screen 27 waited duration of one day.
  ///
  /// In en, this message translates to:
  /// **'1 day'**
  String get digestOneDay;

  /// Screen 27 waited duration in days.
  ///
  /// In en, this message translates to:
  /// **'{count} days'**
  String digestDays(int count);

  /// Screen 27 waited duration in hours.
  ///
  /// In en, this message translates to:
  /// **'{count} h'**
  String digestHours(int count);

  /// Screen 27 waited duration in minutes.
  ///
  /// In en, this message translates to:
  /// **'{count} min'**
  String digestMinutes(int count);

  /// Screen 27 loading announcement.
  ///
  /// In en, this message translates to:
  /// **'Loading the digest'**
  String get digestLoading;

  /// Screen 6 Digest card Empty state body.
  ///
  /// In en, this message translates to:
  /// **'No digest yet. {next}'**
  String homeDigestNoDigest(String next);

  /// Screen 6 Digest card Newest state naming when it was built.
  ///
  /// In en, this message translates to:
  /// **'Built {time}.'**
  String homeDigestBuilt(String time);

  /// Screen 6 Digest card Held state.
  ///
  /// In en, this message translates to:
  /// **'Held until quiet hours end at {time}.'**
  String homeDigestHeld(String time);

  /// Screen 6 Digest card Failed state.
  ///
  /// In en, this message translates to:
  /// **'The last digest could not be built.'**
  String get homeDigestFailed;

  /// Screen 6 Digest card Failed state action.
  ///
  /// In en, this message translates to:
  /// **'Open digest to retry'**
  String get homeDigestOpenRetry;

  /// Screen 27 Held notice when no quiet-window end is saved.
  ///
  /// In en, this message translates to:
  /// **'Held for quiet hours. Delivery resumes when the window ends.'**
  String get digestHeldNoticeGeneric;

  /// Screen 27 compact waited duration in days.
  ///
  /// In en, this message translates to:
  /// **'{count}d'**
  String digestShortDays(int count);

  /// Screen 27 compact waited duration in hours.
  ///
  /// In en, this message translates to:
  /// **'{count}h'**
  String digestShortHours(int count);

  /// Screen 27 compact waited duration in minutes.
  ///
  /// In en, this message translates to:
  /// **'{count}m'**
  String digestShortMinutes(int count);

  /// Screen 18 Shadow voice section heading (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Shadow voice'**
  String get settingsVoiceHeading;

  /// Screen 18 Shadow voice section supporting line (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Choose how your shadow sounds. Messages already sent stay as they are.'**
  String get settingsVoiceIntro;

  /// Screen 18 Shadow voice section error (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Your voice settings could not load.'**
  String get settingsVoiceLoadError;

  /// Screen 18 Shadow voice section loading announcement (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Loading your shadow voice.'**
  String get settingsVoiceLoading;

  /// Screen 18 Shadow voice tone preset choice label (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Preset'**
  String get settingsVoicePresetLabel;

  /// Screen 18 Shadow voice formality choice label (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Formality'**
  String get settingsVoiceFormalityLabel;

  /// Screen 18 Shadow voice reply length choice label (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Reply length'**
  String get settingsVoiceReplyLengthLabel;

  /// Screen 18 Shadow voice emoji use choice label (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Emoji'**
  String get settingsVoiceEmojiLabel;

  /// Screen 18 voice preview container label (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Preview'**
  String get settingsVoicePreviewHeading;

  /// Screen 18 voice preview loading line (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Writing a preview…'**
  String get settingsVoicePreviewGenerating;

  /// Screen 18 voice preview Model unavailable state (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'This is a written example, not generated by your shadow.'**
  String get settingsVoicePreviewStatic;

  /// Screen 18 Save voice action (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Save voice'**
  String get settingsVoiceSave;

  /// Screen 18 Shadow voice section Saving state (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Saving voice…'**
  String get settingsVoiceSaving;

  /// Screen 18 Shadow voice section saved confirmation (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Voice saved. New replies follow it.'**
  String get settingsVoiceSaved;

  /// Screen 18 Shadow voice section Error state (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'That voice could not be saved. Your choices are still here.'**
  String get settingsVoiceSaveError;

  /// Screen 18 Shadow voice section offline line (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Reconnect to save voice changes.'**
  String get settingsVoiceOffline;

  /// Voice formality choice: casual.
  ///
  /// In en, this message translates to:
  /// **'Casual'**
  String get voiceFormalityCasual;

  /// Voice formality choice: neutral.
  ///
  /// In en, this message translates to:
  /// **'Neutral'**
  String get voiceFormalityNeutral;

  /// Voice formality choice: formal.
  ///
  /// In en, this message translates to:
  /// **'Formal'**
  String get voiceFormalityFormal;

  /// Voice reply length choice: brief.
  ///
  /// In en, this message translates to:
  /// **'Brief'**
  String get voiceReplyLengthBrief;

  /// Voice reply length choice: balanced.
  ///
  /// In en, this message translates to:
  /// **'Balanced'**
  String get voiceReplyLengthBalanced;

  /// Voice reply length choice: detailed.
  ///
  /// In en, this message translates to:
  /// **'Detailed'**
  String get voiceReplyLengthDetailed;

  /// Voice emoji use choice: never.
  ///
  /// In en, this message translates to:
  /// **'Never'**
  String get voiceEmojiNever;

  /// Voice emoji use choice: sparing.
  ///
  /// In en, this message translates to:
  /// **'Sparing'**
  String get voiceEmojiSparing;

  /// Voice emoji use choice: frequent.
  ///
  /// In en, this message translates to:
  /// **'Frequent'**
  String get voiceEmojiFrequent;

  /// Voice summary descriptor: casual.
  ///
  /// In en, this message translates to:
  /// **'Casual formality'**
  String get voiceFormalitySummaryCasual;

  /// Voice summary descriptor: neutral.
  ///
  /// In en, this message translates to:
  /// **'Neutral formality'**
  String get voiceFormalitySummaryNeutral;

  /// Voice summary descriptor: formal.
  ///
  /// In en, this message translates to:
  /// **'Formal formality'**
  String get voiceFormalitySummaryFormal;

  /// Voice summary descriptor: brief replies.
  ///
  /// In en, this message translates to:
  /// **'brief replies'**
  String get voiceLengthSummaryBrief;

  /// Voice summary descriptor: balanced replies.
  ///
  /// In en, this message translates to:
  /// **'balanced replies'**
  String get voiceLengthSummaryBalanced;

  /// Voice summary descriptor: detailed replies.
  ///
  /// In en, this message translates to:
  /// **'detailed replies'**
  String get voiceLengthSummaryDetailed;

  /// Voice summary descriptor: no emoji.
  ///
  /// In en, this message translates to:
  /// **'no emoji'**
  String get voiceEmojiSummaryNever;

  /// Voice summary descriptor: sparing emoji.
  ///
  /// In en, this message translates to:
  /// **'sparing emoji'**
  String get voiceEmojiSummarySparing;

  /// Voice summary descriptor: frequent emoji.
  ///
  /// In en, this message translates to:
  /// **'frequent emoji'**
  String get voiceEmojiSummaryFrequent;

  /// Voice preview written sample opener: plain.
  ///
  /// In en, this message translates to:
  /// **'Saturday works for me.'**
  String get voiceSamplePlainOpener;

  /// Voice preview written sample opener: warm.
  ///
  /// In en, this message translates to:
  /// **'Saturday sounds lovely.'**
  String get voiceSampleWarmOpener;

  /// Voice preview written sample opener: formal.
  ///
  /// In en, this message translates to:
  /// **'Saturday is suitable.'**
  String get voiceSampleFormalOpener;

  /// Voice preview written sample body: casual.
  ///
  /// In en, this message translates to:
  /// **'I\'ll book the table for seven and send you the details.'**
  String get voiceSampleCasualNext;

  /// Voice preview written sample body: neutral.
  ///
  /// In en, this message translates to:
  /// **'I will book the table for seven and send you the details.'**
  String get voiceSampleNeutralNext;

  /// Voice preview written sample body: formal.
  ///
  /// In en, this message translates to:
  /// **'I will reserve a table for seven o\'clock and forward the details.'**
  String get voiceSampleFormalNext;

  /// Voice preview written sample detail sentence: casual.
  ///
  /// In en, this message translates to:
  /// **'If that time slips, I\'ll find another one.'**
  String get voiceSampleCasualExtra;

  /// Voice preview written sample detail sentence: neutral.
  ///
  /// In en, this message translates to:
  /// **'If the time changes, I will find another slot.'**
  String get voiceSampleNeutralExtra;

  /// Voice preview written sample detail sentence: formal.
  ///
  /// In en, this message translates to:
  /// **'Should that time not suit, I will arrange an alternative.'**
  String get voiceSampleFormalExtra;

  /// Voice preview written sample emoji: sparing.
  ///
  /// In en, this message translates to:
  /// **'🙂'**
  String get voiceSampleEmojiSparing;

  /// Voice preview written sample emoji: frequent.
  ///
  /// In en, this message translates to:
  /// **'🎉'**
  String get voiceSampleEmojiFrequent;

  /// Screen 9 friend menu Voice action (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Voice'**
  String get friendsVoiceMenu;

  /// Screen 9 Voice badge for a friend with an override (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'{tone} voice'**
  String friendsVoiceBadge(String tone);

  /// Screen 9 Friend voice sheet title (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Voice for {name}'**
  String friendsVoiceTitle(String name);

  /// Screen 9 Friend voice sheet subtitle (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Set how your shadow sounds to this friend.'**
  String get friendsVoiceSubtitle;

  /// Screen 9 Friend voice sheet Inherit state note (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'These choices follow your shadow voice. Saving sets a voice only for {name}.'**
  String friendsVoiceInheritNote(String name);

  /// Screen 9 Friend voice sheet Open state note (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'This voice applies only to {name}. Remove it with Use my default.'**
  String friendsVoiceOverrideNote(String name);

  /// Screen 9 Save voice action (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Save voice'**
  String get friendsVoiceSave;

  /// Screen 9 Use my default action (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Use my default'**
  String get friendsVoiceUseDefault;

  /// Screen 9 Friend voice saved confirmation (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Voice saved for {name}.'**
  String friendsVoiceSaved(String name);

  /// Screen 9 friend voice removed confirmation (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'{name} now uses your shadow voice.'**
  String friendsVoiceDefaultSaved(String name);

  /// Screen 9 Friend voice sheet Error state (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'That voice could not be saved. Your choices are still here.'**
  String get friendsVoiceError;

  /// Screen 9 Friend voice sheet removal error (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'That voice could not be removed. Try again.'**
  String get friendsVoiceRemoveError;

  /// Screen 9 Friend voice sheet load error (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'This friend\'s voice could not load.'**
  String get friendsVoiceLoadError;

  /// Screen 9 Friend voice sheet loading announcement (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Loading this friend\'s voice.'**
  String get friendsVoiceLoading;

  /// Screen 9 Friend voice sheet offline line (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'Reconnect to change this friend\'s voice.'**
  String get friendsVoiceOffline;

  /// Screen 8 Voice indicator naming the shadow voice (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'{tone} voice'**
  String threadVoiceTitle(String tone);

  /// Screen 8 Voice indicator Friend override state (FEAT-013).
  ///
  /// In en, this message translates to:
  /// **'{tone} voice, set for this friend'**
  String threadVoiceOverride(String tone);

  /// Action that opens the owner-shadow conversation at the intent composer (Screen 7 empty, + action).
  ///
  /// In en, this message translates to:
  /// **'Talk to {name}'**
  String conversationsTalkToShadow(String name);

  /// Heading above the friend threads in Conversations (Screen 7).
  ///
  /// In en, this message translates to:
  /// **'With friends'**
  String get conversationsWithFriends;

  /// With friends section empty state (Screen 7).
  ///
  /// In en, this message translates to:
  /// **'No friend threads yet. {name} can arrange one.'**
  String conversationsFriendsEmpty(String name);

  /// Conversations empty state body naming the owner shadow (Screen 7 Empty).
  ///
  /// In en, this message translates to:
  /// **'Tell {name} what you want to arrange, and the conversation opens with your intent ready.'**
  String conversationsEmptyBodyShadow(String name);

  /// Sessions sheet title and the Conversations app bar action that opens it (Screen 7 Sessions bottom sheet).
  ///
  /// In en, this message translates to:
  /// **'Sessions with {name}'**
  String conversationsSessionsTitle(String name);

  /// Row pinned at the top of the Sessions sheet; creates a session and opens its composer (Screen 7 New session).
  ///
  /// In en, this message translates to:
  /// **'New session'**
  String get conversationsNewSession;

  /// A session row whose first owner message has not named it yet (Screen 7 Session row New).
  ///
  /// In en, this message translates to:
  /// **'New chat'**
  String get conversationsSessionUntitled;

  /// When a session started, shown under its title in the Sessions sheet (Screen 7 Sessions bottom sheet).
  ///
  /// In en, this message translates to:
  /// **'Started {when}'**
  String conversationsSessionStarted(String when);

  /// Sessions sheet empty state under the pinned New session row (Screen 7 Sessions bottom sheet Empty).
  ///
  /// In en, this message translates to:
  /// **'No sessions yet. Start one and tell {name} what you want to arrange.'**
  String conversationsSessionsEmpty(String name);

  /// Pinned shadow row state label when a thread proposal waits (Screen 7 Shadow row Proposal).
  ///
  /// In en, this message translates to:
  /// **'A thread proposal is waiting.'**
  String get conversationsShadowProposalLabel;

  /// Pinned shadow row detail naming the proposed friend (Screen 7 Shadow row Proposal).
  ///
  /// In en, this message translates to:
  /// **'{name} is proposed as a new friend thread.'**
  String conversationsShadowProposal(String name);

  /// Pinned shadow row state label when a reply waits (Screen 7 Shadow row Waiting).
  ///
  /// In en, this message translates to:
  /// **'A shadow reply is waiting.'**
  String get conversationsShadowWaitingReply;

  /// Pinned shadow row state label when a spawned thread carries an approval (Screen 7 Shadow row Waiting).
  ///
  /// In en, this message translates to:
  /// **'An approval is waiting.'**
  String get conversationsShadowWaitingApproval;

  /// Pinned shadow row state label when nothing waits (Screen 7 Shadow row Quiet).
  ///
  /// In en, this message translates to:
  /// **'All quiet.'**
  String get conversationsShadowQuiet;

  /// Semantics action for the pinned shadow row (Screen 7).
  ///
  /// In en, this message translates to:
  /// **'Open conversation'**
  String get conversationsShadowOpen;

  /// Inline retry on the pinned shadow row when its read fails (Screen 7 Shadow row Error).
  ///
  /// In en, this message translates to:
  /// **'Your shadow could not load. Try again.'**
  String get conversationsShadowLoadError;

  /// Inline error when starting the owner-shadow conversation fails (Screen 7 App bar +).
  ///
  /// In en, this message translates to:
  /// **'The conversation could not open. Try again.'**
  String get conversationsShadowOpenError;

  /// Marker on a friend thread a thread proposal opened (Screen 7 Thread row Spawned).
  ///
  /// In en, this message translates to:
  /// **'Opened by {name}'**
  String conversationsSpawnedThread(String name);

  /// Line under No match that offers the shadow conversation (Screen 7 No match).
  ///
  /// In en, this message translates to:
  /// **'Or ask {name} to arrange a plan.'**
  String conversationsNoMatchShadow(String name);

  /// Your shadow card state when a thread proposal waits (Screen 6 Your shadow card Thread proposal).
  ///
  /// In en, this message translates to:
  /// **'A thread with {name} is waiting for your confirmation.'**
  String homeShadowThreadProposal(String name);

  /// Label above the friend a waiting thread proposal names (Screen 6).
  ///
  /// In en, this message translates to:
  /// **'Thread proposal'**
  String get homeShadowThreadProposalLabel;

  /// Your shadow card action for a waiting thread proposal (Screen 6).
  ///
  /// In en, this message translates to:
  /// **'Review proposal'**
  String get homeShadowThreadProposalAction;

  /// Intent composer label in the owner-shadow conversation (Screen 8 Intent composer).
  ///
  /// In en, this message translates to:
  /// **'What do you want to arrange?'**
  String get threadIntentComposerLabel;

  /// Intent composer hint in the owner-shadow conversation (Screen 8 Intent composer).
  ///
  /// In en, this message translates to:
  /// **'Ask, or name a friend'**
  String get threadIntentComposerHint;

  /// Intent composer send action in the owner-shadow conversation (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Send intent'**
  String get threadIntentComposerSend;

  /// Owner-shadow composer read-only notice (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'This conversation is read-only.'**
  String get threadIntentComposerReadOnly;

  /// Thread proposal card title (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Thread proposal'**
  String get threadProposalTitle;

  /// The friend a thread proposal names (Screen 8 Thread proposal card).
  ///
  /// In en, this message translates to:
  /// **'With {name}'**
  String threadProposalWith(String name);

  /// Label above the draft opening message (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Draft opening message'**
  String get threadProposalDraftLabel;

  /// Consent-none notice on the thread proposal card (Screen 8 Consent none).
  ///
  /// In en, this message translates to:
  /// **'Contact is not permitted because this friend has not allowed shadow contact. Send is off until they do.'**
  String get threadProposalConsentNone;

  /// Policy-blocked notice on the thread proposal card (Screen 8 Policy blocked).
  ///
  /// In en, this message translates to:
  /// **'A policy rule blocks contact with this friend: {reason}'**
  String threadProposalPolicyBlocked(String reason);

  /// Fallback reason when the server sends a blocked proposal without text (Screen 8 Policy blocked).
  ///
  /// In en, this message translates to:
  /// **'contact is not allowed'**
  String get threadProposalPolicyBlockedFallback;

  /// Send proposal action (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Send'**
  String get threadProposalSend;

  /// Edit proposal action (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get threadProposalEdit;

  /// Cancel proposal action (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get threadProposalCancel;

  /// Inline error when sending a proposal fails (Screen 8 Thread proposal card Error).
  ///
  /// In en, this message translates to:
  /// **'The thread could not open. The proposal is still here.'**
  String get threadProposalSendError;

  /// Inline error when cancelling a proposal fails (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'The proposal could not be cancelled. Try again.'**
  String get threadProposalCancelError;

  /// Proposal draft editor sheet title (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Edit the opening message'**
  String get threadProposalEditorTitle;

  /// Proposal draft editor supporting line (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'This is the first message the thread sends.'**
  String get threadProposalEditorNote;

  /// Proposal draft editor field hint (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Write the message your shadow should open with.'**
  String get threadProposalEditorHint;

  /// Proposal draft editor character count (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'{count} / 4,000 characters'**
  String threadProposalEditorCount(int count);

  /// Proposal draft editor error above the limit (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Keep the message under 4,000 characters.'**
  String get threadProposalEditorLong;

  /// Proposal draft editor save error (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'The edit could not be saved. The sheet stays open.'**
  String get threadProposalEditorError;

  /// Save the edited draft (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Save'**
  String get threadProposalEditorSave;

  /// Cancel the draft editor (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get threadProposalEditorCancel;

  /// Spawned thread status when active (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get threadSpawnedActive;

  /// Spawned thread status when paused (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Paused'**
  String get threadSpawnedPaused;

  /// Spawned thread status when closed (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Closed'**
  String get threadSpawnedClosed;

  /// Spawned thread card relative time (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Latest reply {when}'**
  String threadSpawnedLastReply(String when);

  /// Threads app bar action and sheet title (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Threads'**
  String get threadsTitle;

  /// Threads sheet supporting line (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Threads your shadow opened from this chat.'**
  String get threadsSubtitle;

  /// Threads sheet empty state (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'No threads yet. Ask your shadow to reach a friend and the thread will appear here.'**
  String get threadsEmpty;

  /// Approval card surfaced from a spawned thread (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Approval needed'**
  String get threadSpawnedApprovalTitle;

  /// Approval card action that opens the spawned thread with the decision in view (Screen 8).
  ///
  /// In en, this message translates to:
  /// **'Review approval'**
  String get threadSpawnedApprovalReview;

  /// Quiet notice after cancelling a thread proposal (Screen 8, Flow 12 path C).
  ///
  /// In en, this message translates to:
  /// **'Nothing was sent.'**
  String get threadProposalNothingSent;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
