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

  /// Headline for the Activity tab's Phase 1 empty state (Screen 15, FEAT-008).
  ///
  /// In en, this message translates to:
  /// **'Nothing has been acted on yet.'**
  String get activityEmptyHeadline;

  /// Supporting line for the Activity tab's Phase 1 empty state.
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
  /// **'English (United States)'**
  String get localeEnUs;

  /// Screen 4 locale option for en-GB.
  ///
  /// In en, this message translates to:
  /// **'English (United Kingdom)'**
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

  /// Screen 6 active-threads section heading.
  ///
  /// In en, this message translates to:
  /// **'Active threads'**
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

  /// Screen 6 inline error when the active-threads section fails.
  ///
  /// In en, this message translates to:
  /// **'Active threads could not load. Check your connection and try again.'**
  String get homeThreadsError;

  /// Screen 6 Error state when the screen itself fails to compose.
  ///
  /// In en, this message translates to:
  /// **'We couldn\'t load your home. Check your connection and try again.'**
  String get homeGenericError;

  /// Screen 7 app bar title.
  ///
  /// In en, this message translates to:
  /// **'Conversations'**
  String get conversationsTitle;

  /// Screen 7 supporting line under the title.
  ///
  /// In en, this message translates to:
  /// **'Every conversation your shadow is part of, in one place.'**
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
