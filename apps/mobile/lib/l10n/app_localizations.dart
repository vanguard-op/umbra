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
