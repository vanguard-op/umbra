import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/session/session_providers.dart';
import '../../core/widgets/umbra_asset_icon.dart';
import '../../core/widgets/umbra_motion.dart';
import '../../l10n/app_localizations.dart';
import '../../theme/generated/umbra_tokens.dart';
import '../router/feature_module.dart';
import '../theme/umbra_theme.dart';
import 'app_shell_tab_meta.dart';

/// The signed-in shell around the four declared destinations (Screen 6).
///
/// Mobile and phablet use a bottom navigation bar; tablet uses a side rail;
/// desktop uses a persistent sidebar, following the responsive table in
/// `branding.md`. The shell reads navigation state from the supplied
/// [StatefulNavigationShell] and the owner projection from the session
/// provider, so no branch or account state lives in a widget.
class AppShell extends ConsumerWidget {
  const AppShell({super.key, required this.navigationShell});

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final deviceClass = umbraDeviceClassForWidth(
      MediaQuery.sizeOf(context).width,
    );
    final ownerName = ref
        .watch(sessionStateProvider)
        .asData
        ?.value
        .user
        ?.displayName;

    if (deviceClass == UmbraDeviceClass.mobile ||
        deviceClass == UmbraDeviceClass.phablet) {
      return _BottomShell(navigationShell: navigationShell);
    }
    if (deviceClass == UmbraDeviceClass.tablet) {
      return _RailShell(navigationShell: navigationShell);
    }
    return _SidebarShell(
      navigationShell: navigationShell,
      ownerName: ownerName,
    );
  }
}

void _selectBranch(StatefulNavigationShell shell, int index) {
  // Re-selecting the active tab resets it to its landing destination.
  shell.goBranch(index, initialLocation: index == shell.currentIndex);
}

class _BottomShell extends StatelessWidget {
  const _BottomShell({required this.navigationShell});

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    return Scaffold(
      backgroundColor: colors.surface,
      body: navigationShell,
      bottomNavigationBar: _BottomNavigation(
        currentIndex: navigationShell.currentIndex,
        onSelect: (index) => _selectBranch(navigationShell, index),
      ),
    );
  }
}

class _RailShell extends StatelessWidget {
  const _RailShell({required this.navigationShell});

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    return Scaffold(
      backgroundColor: colors.surface,
      body: Row(
        children: [
          _RailNavigation(
            currentIndex: navigationShell.currentIndex,
            onSelect: (index) => _selectBranch(navigationShell, index),
          ),
          Expanded(child: navigationShell),
        ],
      ),
    );
  }
}

class _SidebarShell extends StatelessWidget {
  const _SidebarShell({required this.navigationShell, required this.ownerName});

  final StatefulNavigationShell navigationShell;
  final String? ownerName;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    return Scaffold(
      backgroundColor: colors.surface,
      body: Row(
        children: [
          _SidebarNavigation(
            currentIndex: navigationShell.currentIndex,
            onSelect: (index) => _selectBranch(navigationShell, index),
            ownerName: ownerName,
          ),
          Expanded(child: navigationShell),
        ],
      ),
    );
  }
}

class _BottomNavigation extends StatelessWidget {
  const _BottomNavigation({required this.currentIndex, required this.onSelect});

  final int currentIndex;
  final ValueChanged<int> onSelect;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        border: Border(top: BorderSide(color: colors.border)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: spacing.space2),
          child: Row(
            children: [
              for (var index = 0; index < AppShellTab.values.length; index++)
                Expanded(
                  child: _BottomNavItem(
                    tab: AppShellTab.values[index],
                    selected: index == currentIndex,
                    onTap: () => onSelect(index),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _BottomNavItem extends StatelessWidget {
  const _BottomNavItem({
    required this.tab,
    required this.selected,
    required this.onTap,
  });

  final AppShellTab tab;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final label = tab.label(l10n);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final focus = context.umbra.focus;
    final duration = UmbraMotion.resolve(context, UmbraMotion.fast);
    final curve = UmbraMotion.curveFor(context);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      onTap: onTap,
      excludeSemantics: true,
      child: Tooltip(
        message: label,
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            child: ConstrainedBox(
              constraints: BoxConstraints(
                minWidth: sizing.buttonHeight,
                minHeight: sizing.buttonHeight,
              ),
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: spacing.space1,
                  vertical: spacing.space2,
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    AnimatedContainer(
                      duration: duration,
                      curve: curve,
                      height: focus.width,
                      width: selected ? sizing.iconLg : 0,
                      decoration: BoxDecoration(
                        color: selected
                            ? colors.dusk500
                            : colors.surfaceSecondary,
                        borderRadius: BorderRadius.circular(UmbraRadii.full),
                      ),
                    ),
                    SizedBox(height: spacing.space1),
                    UmbraSheetIcon(
                      cell: tab.sheetCell,
                      size: sizing.iconLg,
                      color: selected ? colors.dusk500 : colors.ink700,
                    ),
                    SizedBox(height: spacing.space1),
                    AnimatedDefaultTextStyle(
                      duration: duration,
                      curve: curve,
                      style: type.caption.copyWith(
                        color: selected ? colors.dusk500 : colors.ink700,
                      ),
                      child: Text(
                        label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RailNavigation extends StatelessWidget {
  const _RailNavigation({required this.currentIndex, required this.onSelect});

  final int currentIndex;
  final ValueChanged<int> onSelect;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final l10n = AppLocalizations.of(context);

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        border: Border(right: BorderSide(color: colors.border)),
      ),
      child: SafeArea(
        right: false,
        child: SizedBox(
          // Wide enough for the longest tab label at the caption role.
          width: sizing.buttonHeight + spacing.space8,
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: spacing.space2),
            child: Column(
              children: [
                Padding(
                  padding: EdgeInsets.only(
                    top: spacing.space4,
                    bottom: spacing.space5,
                  ),
                  child: UmbraBrandMark(
                    size: sizing.iconLg + spacing.space1,
                    semanticsLabel: l10n.appName,
                  ),
                ),
                for (var index = 0; index < AppShellTab.values.length; index++)
                  _RailNavItem(
                    tab: AppShellTab.values[index],
                    selected: index == currentIndex,
                    onTap: () => onSelect(index),
                  ),
                const Spacer(),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _RailNavItem extends StatelessWidget {
  const _RailNavItem({
    required this.tab,
    required this.selected,
    required this.onTap,
  });

  final AppShellTab tab;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final label = tab.label(l10n);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final focus = context.umbra.focus;
    final duration = UmbraMotion.resolve(context, UmbraMotion.fast);
    final curve = UmbraMotion.curveFor(context);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      onTap: onTap,
      excludeSemantics: true,
      child: Tooltip(
        message: label,
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            child: ConstrainedBox(
              constraints: BoxConstraints(
                minWidth: sizing.buttonHeight,
                minHeight: sizing.buttonHeight + spacing.space3,
              ),
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: spacing.space1,
                  vertical: spacing.space2,
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    AnimatedContainer(
                      duration: duration,
                      curve: curve,
                      width: focus.width,
                      height: selected ? sizing.iconLg : 0,
                      decoration: BoxDecoration(
                        color: selected
                            ? colors.dusk500
                            : colors.surfaceSecondary,
                        borderRadius: BorderRadius.circular(UmbraRadii.full),
                      ),
                    ),
                    SizedBox(width: spacing.space1),
                    Expanded(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          UmbraSheetIcon(
                            cell: tab.sheetCell,
                            size: sizing.iconLg,
                            color: selected ? colors.dusk500 : colors.ink700,
                          ),
                          SizedBox(height: spacing.space1),
                          AnimatedDefaultTextStyle(
                            duration: duration,
                            curve: curve,
                            style: type.caption.copyWith(
                              color: selected ? colors.dusk500 : colors.ink700,
                            ),
                            child: Text(
                              label,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _SidebarNavigation extends StatelessWidget {
  const _SidebarNavigation({
    required this.currentIndex,
    required this.onSelect,
    required this.ownerName,
  });

  final int currentIndex;
  final ValueChanged<int> onSelect;
  final String? ownerName;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final l10n = AppLocalizations.of(context);
    final trimmedName = ownerName?.trim();

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        border: Border(right: BorderSide(color: colors.border)),
      ),
      child: SafeArea(
        right: false,
        child: SizedBox(
          width: spacing.space8 * 4,
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: spacing.space4),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: EdgeInsets.symmetric(vertical: spacing.space5),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          UmbraBrandMark(
                            size:
                                context.umbraSize.iconLg +
                                context.umbraSpace.space1,
                            semanticsLabel: l10n.appName,
                          ),
                          SizedBox(width: spacing.space2),
                          Expanded(
                            child: Text(
                              l10n.appName,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: type.heading2.copyWith(
                                color: colors.textPrimary,
                              ),
                            ),
                          ),
                        ],
                      ),
                      SizedBox(height: spacing.space1),
                      Text(
                        l10n.homeTagline,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.caption.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                for (var index = 0; index < AppShellTab.values.length; index++)
                  _SidebarNavItem(
                    tab: AppShellTab.values[index],
                    selected: index == currentIndex,
                    onTap: () => onSelect(index),
                  ),
                const Spacer(),
                if (trimmedName != null && trimmedName.isNotEmpty)
                  _OwnerFooter(name: trimmedName),
                SizedBox(height: spacing.space4),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SidebarNavItem extends StatelessWidget {
  const _SidebarNavItem({
    required this.tab,
    required this.selected,
    required this.onTap,
  });

  final AppShellTab tab;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final label = tab.label(l10n);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final focus = context.umbra.focus;
    final duration = UmbraMotion.resolve(context, UmbraMotion.fast);
    final curve = UmbraMotion.curveFor(context);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      onTap: onTap,
      excludeSemantics: true,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: sizing.buttonHeight),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: spacing.space3,
                vertical: spacing.space2,
              ),
              child: Row(
                children: [
                  AnimatedContainer(
                    duration: duration,
                    curve: curve,
                    width: focus.width,
                    height: selected ? sizing.iconLg : 0,
                    decoration: BoxDecoration(
                      color: selected
                          ? colors.dusk500
                          : colors.surfaceSecondary,
                      borderRadius: BorderRadius.circular(UmbraRadii.full),
                    ),
                  ),
                  SizedBox(width: spacing.space3),
                  UmbraSheetIcon(
                    cell: tab.sheetCell,
                    size: sizing.iconMd,
                    color: selected ? colors.dusk500 : colors.ink700,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: AnimatedDefaultTextStyle(
                      duration: duration,
                      curve: curve,
                      style: type.label.copyWith(
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                      child: Text(
                        label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _OwnerFooter extends StatelessWidget {
  const _OwnerFooter({required this.name});

  final String name;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Row(
      children: [
        Container(
          width: sizing.buttonHeight,
          height: sizing.buttonHeight,
          decoration: BoxDecoration(
            color: colors.surface,
            shape: BoxShape.circle,
          ),
          child: Center(
            child: UmbraSheetIcon(
              cell: UmbraSheetCell.friends,
              size: sizing.iconMd,
              color: colors.textSecondary,
            ),
          ),
        ),
        SizedBox(width: spacing.space3),
        Expanded(
          child: Text(
            name,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.label.copyWith(color: colors.textPrimary),
          ),
        ),
      ],
    );
  }
}
