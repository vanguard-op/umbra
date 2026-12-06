import '../../core/widgets/umbra_asset_icon.dart';
import '../../l10n/app_localizations.dart';
import '../router/feature_module.dart';

/// Presentation metadata shared by the shell and its tab fallback.
extension AppShellTabPresentation on AppShellTab {
  /// The localised destination label (Screen 6 bottom navigation).
  String label(AppLocalizations l10n) => switch (this) {
    AppShellTab.home => l10n.tabHome,
    AppShellTab.conversations => l10n.tabConversations,
    AppShellTab.friends => l10n.tabFriends,
    AppShellTab.activity => l10n.tabActivity,
  };

  /// The matching cell of the custom icon sheet (`assets/icon-set/set.svg`).
  UmbraSheetCell get sheetCell => switch (this) {
    AppShellTab.home => UmbraSheetCell.home,
    AppShellTab.conversations => UmbraSheetCell.conversations,
    AppShellTab.friends => UmbraSheetCell.friends,
    AppShellTab.activity => UmbraSheetCell.activity,
  };
}
