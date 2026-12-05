import 'package:flutter/material.dart';

import '../../../core/api/api_failure.dart';
import '../../../l10n/app_localizations.dart';

/// The failures Screens 10 and 11 map to their own sentences.
///
/// A server problem message or stack trace never reaches the owner; the screen
/// picks copy from its area catalog (`apps/mobile/AGENTS.md`).
enum FriendActionFailure {
  session,
  offline,
  forbidden,
  conflict,
  expired,
  invalid,
  unavailable,
  error,
}

FriendActionFailure friendActionFailure(ApiFailure failure) {
  if (failure is UnauthorizedFailure) {
    return FriendActionFailure.session;
  }
  if (failure is ForbiddenFailure) {
    return FriendActionFailure.forbidden;
  }
  if (failure is ConflictFailure) {
    return FriendActionFailure.conflict;
  }
  if (failure is NotFoundFailure) {
    return FriendActionFailure.expired;
  }
  if (failure is NetworkFailure) {
    return FriendActionFailure.offline;
  }
  if (failure is ValidationFailure) {
    return FriendActionFailure.invalid;
  }
  if (failure is RateLimitedFailure || failure is ServerFailure) {
    return FriendActionFailure.unavailable;
  }
  return FriendActionFailure.error;
}

String requestsFailureMessage(
  AppLocalizations l10n,
  FriendActionFailure failure,
) {
  return switch (failure) {
    FriendActionFailure.session => l10n.requestsActionSession,
    FriendActionFailure.offline => l10n.requestsActionOffline,
    FriendActionFailure.forbidden => l10n.requestsActionForbidden,
    FriendActionFailure.conflict => l10n.requestsActionConflict,
    FriendActionFailure.expired => l10n.requestsActionExpired,
    FriendActionFailure.invalid => l10n.requestsActionInvalid,
    FriendActionFailure.unavailable => l10n.requestsActionUnavailable,
    FriendActionFailure.error => l10n.requestsActionError,
  };
}

String inviteFailureMessage(
  AppLocalizations l10n,
  FriendActionFailure failure,
) {
  return switch (failure) {
    FriendActionFailure.session => l10n.inviteActionSession,
    FriendActionFailure.offline => l10n.inviteActionOffline,
    FriendActionFailure.forbidden => l10n.inviteActionForbidden,
    FriendActionFailure.conflict => l10n.inviteActionConflict,
    FriendActionFailure.expired => l10n.inviteActionExpired,
    FriendActionFailure.invalid => l10n.inviteActionInvalid,
    FriendActionFailure.unavailable => l10n.inviteActionUnavailable,
    FriendActionFailure.error => l10n.inviteActionError,
  };
}

/// The consent badge label beside a friend (Screen 9).
String consentBadgeLabel(AppLocalizations l10n, String consent) {
  return switch (consent) {
    'none' => l10n.consentBadgeNone,
    'persistent' => l10n.consentBadgePersistent,
    _ => l10n.consentBadgeOneTime,
  };
}

/// The selected consent option's label (Screen 10).
String consentChoiceLabel(AppLocalizations l10n, String consent) {
  return switch (consent) {
    'none' => l10n.consentChoiceNoneLabel,
    'persistent' => l10n.consentChoicePersistentLabel,
    _ => l10n.consentChoiceOneTimeLabel,
  };
}

String consentChoiceDescription(AppLocalizations l10n, String consent) {
  return switch (consent) {
    'none' => l10n.consentChoiceNoneDescription,
    'persistent' => l10n.consentChoicePersistentDescription,
    _ => l10n.consentChoiceOneTimeDescription,
  };
}

/// The accept action that names the selected scope (Screen 10).
String consentAcceptLabel(AppLocalizations l10n, String consent) {
  return switch (consent) {
    'none' => l10n.requestsAcceptNone,
    'persistent' => l10n.requestsAcceptPersistent,
    _ => l10n.requestsAcceptOneTime,
  };
}

/// The invitation lifecycle label in the recent list (Screen 11).
String inviteStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'resolved' => l10n.inviteStatusResolved,
    'expired' => l10n.inviteStatusExpired,
    'revoked' => l10n.inviteStatusRevoked,
    _ => l10n.inviteStatusPending,
  };
}

/// Up to two initials for the avatar fallback; a blank name still yields one
/// visible mark.
String friendInitials(String displayName) {
  final words = displayName
      .trim()
      .split(RegExp(r'\s+'))
      .where((word) => word.isNotEmpty)
      .toList();
  if (words.isEmpty) {
    return '?';
  }
  return words.take(2).map((word) => word.substring(0, 1).toUpperCase()).join();
}

/// The short calendar date the invitation expiry uses. The owner deciding
/// whether to share a link needs the last day it works, not a relative span.
String formatFriendDate(BuildContext context, DateTime value) {
  return MaterialLocalizations.of(context).formatShortDate(value.toLocal());
}

/// An invitation is expired at or after its `expiresAt` instant.
bool inviteIsExpired(DateTime expiresAt, DateTime now) =>
    !expiresAt.isAfter(now);

/// The format the invite field and the email invite both accept
/// (`docs/Umbra/schema.md` Invite.invitedEmail).
bool isValidInviteEmail(String value) {
  final candidate = value.trim();
  if (candidate.isEmpty || candidate.length > 320) {
    return false;
  }
  return RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(candidate);
}
