import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/settings_providers.dart';

/// The Screen 18 time-zone select.
///
/// The picker reads the bundled IANA list and the owner's current zone from
/// [settingsTimeZonesProvider], so an existing choice never disappears. It
/// returns the chosen zone to the profile form, which owns the draft value.
abstract final class TimeZonePicker {
  static Future<String?> show(BuildContext context, {required String current}) {
    return showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => SizedBox(
        height: MediaQuery.sizeOf(context).height * 0.85,
        child: _TimeZonePickerBody(current: current),
      ),
    );
  }
}

class _TimeZonePickerBody extends ConsumerStatefulWidget {
  const _TimeZonePickerBody({required this.current});

  final String current;

  @override
  ConsumerState<_TimeZonePickerBody> createState() =>
      _TimeZonePickerBodyState();
}

class _TimeZonePickerBodyState extends ConsumerState<_TimeZonePickerBody> {
  final _searchController = TextEditingController();
  String _query = '';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  String _label(AppLocalizations l10n, String zone) {
    return zone == 'Etc/UTC'
        ? l10n.timeZoneUtcLabel
        : zone.replaceAll('_', ' ');
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final zones = ref.watch(settingsTimeZonesProvider);
    final query = _query.trim().toLowerCase();
    final filtered = query.isEmpty
        ? zones
        : zones
              .where(
                (zone) =>
                    zone.toLowerCase().contains(query) ||
                    _label(l10n, zone).toLowerCase().contains(query),
              )
              .toList();

    return Padding(
      padding: EdgeInsets.fromLTRB(
        spacing.space5,
        spacing.space2,
        spacing.space5,
        spacing.space5,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  l10n.timeZonePickerTitle,
                  style: type.heading2.copyWith(color: colors.textPrimary),
                ),
              ),
              IconButton(
                tooltip: l10n.settingsPrivacyClose,
                icon: Icon(
                  Icons.close,
                  size: sizing.iconMd,
                  color: colors.textSecondary,
                ),
                onPressed: () => Navigator.of(context).pop(),
              ),
            ],
          ),
          SizedBox(height: spacing.space2),
          UmbraField(
            hint: l10n.timeZoneSearchHint,
            controller: _searchController,
            textInputAction: TextInputAction.search,
            onChanged: (value) => setState(() => _query = value),
          ),
          SizedBox(height: spacing.space3),
          Expanded(
            child: filtered.isEmpty
                ? Center(
                    child: Text(
                      l10n.timeZoneNoResults,
                      textAlign: TextAlign.center,
                      style: type.body.copyWith(color: colors.textSecondary),
                    ),
                  )
                : ListView.separated(
                    itemCount: filtered.length,
                    separatorBuilder: (context, index) =>
                        Divider(height: spacing.space1, color: colors.border),
                    itemBuilder: (context, index) {
                      final zone = filtered[index];
                      final selected = zone == widget.current;
                      return UmbraListRow(
                        title: _label(l10n, zone),
                        trailing: selected
                            ? Icon(
                                Icons.check,
                                size: sizing.iconMd,
                                color: colors.dusk700,
                              )
                            : null,
                        onTap: () => Navigator.of(context).pop(zone),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
