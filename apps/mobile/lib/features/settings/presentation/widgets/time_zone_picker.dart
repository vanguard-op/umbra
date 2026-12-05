import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// Opens the searchable IANA picker for Screen 18: a sheet on phones and a
/// dialog on wider screens (`docs/Umbra/branding.md` responsive posture).
Future<String?> showSettingsTimeZonePicker(
  BuildContext context, {
  required List<String> zones,
  required String selected,
}) {
  final compact =
      umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width) ==
      UmbraDeviceClass.mobile;
  final content = _TimeZonePickerContent(zones: zones, selected: selected);

  if (compact) {
    return showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) {
        return SizedBox(
          height: MediaQuery.sizeOf(context).height * 0.86,
          child: content,
        );
      },
    );
  }

  return showDialog<String>(
    context: context,
    builder: (context) {
      return Dialog(
        clipBehavior: Clip.antiAlias,
        child: SizedBox(
          width: MediaQuery.sizeOf(context).width * 0.45,
          height: MediaQuery.sizeOf(context).height * 0.75,
          child: content,
        ),
      );
    },
  );
}

class _TimeZonePickerContent extends StatefulWidget {
  const _TimeZonePickerContent({required this.zones, required this.selected});

  final List<String> zones;
  final String selected;

  @override
  State<_TimeZonePickerContent> createState() => _TimeZonePickerContentState();
}

class _TimeZonePickerContentState extends State<_TimeZonePickerContent> {
  late final TextEditingController _search;
  late List<String> _filtered;

  @override
  void initState() {
    super.initState();
    _search = TextEditingController();
    _filtered = widget.zones;
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _filter(String value) {
    final query = value.trim().toLowerCase().replaceAll(' ', '_');
    setState(() {
      _filtered = query.isEmpty
          ? widget.zones
          : widget.zones
                .where((zone) => zone.toLowerCase().contains(query))
                .toList(growable: false);
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Material(
      color: colors.surface,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: EdgeInsets.fromLTRB(
              space.space5,
              space.space5,
              space.space5,
              space.space3,
            ),
            child: Row(
              children: [
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(
                      l10n.timeZonePickerTitle,
                      style: tokens.typography.heading2.copyWith(
                        color: colors.textPrimary,
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: l10n.backLabel,
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
          ),
          Padding(
            padding: EdgeInsets.symmetric(horizontal: inset),
            child: TextField(
              controller: _search,
              autofocus: true,
              decoration: InputDecoration(
                hintText: l10n.timeZoneSearchHint,
                prefixIcon: const Icon(Icons.search),
              ),
              onChanged: _filter,
            ),
          ),
          SizedBox(height: space.space3),
          Expanded(
            child: _filtered.isEmpty
                ? Center(
                    child: Padding(
                      padding: EdgeInsets.all(inset),
                      child: Text(
                        l10n.timeZoneNoResults,
                        textAlign: TextAlign.center,
                        style: tokens.typography.body.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    ),
                  )
                : ListView.builder(
                    itemCount: _filtered.length,
                    itemBuilder: (context, index) {
                      final zone = _filtered[index];
                      final selected = zone == widget.selected;
                      return ListTile(
                        title: Text(
                          zone == 'Etc/UTC' ? l10n.timeZoneUtcLabel : zone,
                        ),
                        trailing: selected
                            ? Icon(Icons.check, color: colors.dusk700)
                            : null,
                        selected: selected,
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
