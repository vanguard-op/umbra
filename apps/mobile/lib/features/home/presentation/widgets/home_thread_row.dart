import 'package:flutter/material.dart';

import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/home_models.dart';
import '../home_format.dart';

/// One quiet active-thread row beneath the decision card (Screen 6).
class HomeThreadRow extends StatelessWidget {
  const HomeThreadRow({
    super.key,
    required this.item,
    required this.now,
    required this.onOpen,
    this.showDivider = false,
  });

  final ThreadListItem item;
  final DateTime now;
  final VoidCallback onOpen;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return UmbraListRow(
      title: threadRowName(l10n, item),
      subtitle: threadRowPreview(l10n, item),
      meta: relativePast(l10n, item.thread.lastMessageAt, now),
      onTap: onOpen,
      showDivider: showDivider,
    );
  }
}
