import 'package:freezed_annotation/freezed_annotation.dart';

import '../../settings/data/voice_models.dart';

part 'friends_models.freezed.dart';
part 'friends_models.g.dart';

/// A consented connection between two owners (`docs/Umbra/schema.md`
/// Friendship, C-001).
///
/// [shadowConsent] is the scope the addressee granted: `none`, `one_time`, or
/// `persistent`. Either side sees the same value, and Screen 9 renders it
/// beside each friend.
@freezed
abstract class FriendshipEntity with _$FriendshipEntity {
  const factory FriendshipEntity({
    required String id,
    required String requesterId,
    required String addresseeId,
    required String status,
    required String shadowConsent,
    required DateTime createdAt,
    DateTime? respondedAt,
  }) = _FriendshipEntity;

  factory FriendshipEntity.fromJson(Map<String, Object?> json) =>
      _$FriendshipEntityFromJson(json);
}

/// One owner's voice override for one friend (C-001 FriendshipVoice,
/// FEAT-013, Screen 9).
///
/// The override belongs to the owner whose shadow applies it, so a friend
/// never sees the other side's row. Its four values match Shadow's voice fields
/// and are selected through the same control.
@immutable
class FriendshipVoiceEntity {
  const FriendshipVoiceEntity({
    required this.id,
    required this.userId,
    required this.friendshipId,
    required this.tone,
    required this.formality,
    required this.replyLength,
    required this.emojiUse,
    required this.createdAt,
    required this.updatedAt,
  });

  final String id;
  final String userId;
  final String friendshipId;
  final String tone;
  final String formality;
  final String replyLength;
  final String emojiUse;
  final DateTime createdAt;
  final DateTime updatedAt;

  /// The four fields as the shared voice control reads them.
  VoiceSettings get voice => VoiceSettings(
    tone: tone,
    formality: formality,
    replyLength: replyLength,
    emojiUse: emojiUse,
  );

  factory FriendshipVoiceEntity.fromJson(Map<String, Object?> json) {
    final createdAt = json['createdAt'];
    final updatedAt = json['updatedAt'];
    if (createdAt is! String || updatedAt is! String) {
      throw const FormatException('A friendship voice is missing its times.');
    }
    final created = DateTime.tryParse(createdAt);
    final updated = DateTime.tryParse(updatedAt);
    if (created == null || updated == null) {
      throw const FormatException(
        'A friendship voice carries an invalid date-time.',
      );
    }
    final voice = VoiceSettings.fromJson(json);
    final id = json['id'];
    final userId = json['userId'];
    final friendshipId = json['friendshipId'];
    if (id is! String || userId is! String || friendshipId is! String) {
      throw const FormatException(
        'A friendship voice is missing a required identifier.',
      );
    }
    return FriendshipVoiceEntity(
      id: id,
      userId: userId,
      friendshipId: friendshipId,
      tone: voice.tone,
      formality: voice.formality,
      replyLength: voice.replyLength,
      emojiUse: voice.emojiUse,
      createdAt: created,
      updatedAt: updated,
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'userId': userId,
    'friendshipId': friendshipId,
    ...voice.toJson(),
    'createdAt': createdAt.toUtc().toIso8601String(),
    'updatedAt': updatedAt.toUtc().toIso8601String(),
  };

  @override
  bool operator ==(Object other) =>
      other is FriendshipVoiceEntity &&
      other.id == id &&
      other.userId == userId &&
      other.friendshipId == friendshipId &&
      other.voice == voice &&
      other.createdAt == createdAt &&
      other.updatedAt == updatedAt;

  @override
  int get hashCode =>
      Object.hash(id, userId, friendshipId, voice, createdAt, updatedAt);
}

/// The other party in a social-graph view (C-001 UserSummary).
///
/// C-001 revision 2 deliberately omits email, role, and another person's photo
/// path, so the row shows a display name and a local initials mark only.
@freezed
abstract class FriendUserSummary with _$FriendUserSummary {
  const factory FriendUserSummary({
    required String id,
    required String displayName,
  }) = _FriendUserSummary;

  factory FriendUserSummary.fromJson(Map<String, Object?> json) =>
      _$FriendUserSummaryFromJson(json);
}

/// One friendship with its counterpart (C-001 FriendshipListItem, Screens 9
/// and 10).
@freezed
abstract class FriendshipListItem with _$FriendshipListItem {
  const factory FriendshipListItem({
    required FriendshipEntity friendship,
    required FriendUserSummary counterpart,
  }) = _FriendshipListItem;

  factory FriendshipListItem.fromJson(Map<String, Object?> json) =>
      _$FriendshipListItemFromJson(json);
}

/// One person's block against another person, covering both the person and
/// their shadow (C-001 Block, FEAT-010).
@immutable
class BlockEntity {
  const BlockEntity({
    required this.id,
    required this.userId,
    required this.blockedUserId,
    required this.createdAt,
  });

  final String id;
  final String userId;
  final String blockedUserId;
  final DateTime createdAt;

  factory BlockEntity.fromJson(Map<String, Object?> json) {
    final id = json['id'];
    final userId = json['userId'];
    final blockedUserId = json['blockedUserId'];
    final createdAt = json['createdAt'];
    if (id is! String ||
        userId is! String ||
        blockedUserId is! String ||
        createdAt is! String) {
      throw const FormatException('A block is missing a required field.');
    }
    final parsed = DateTime.tryParse(createdAt);
    if (parsed == null) {
      throw const FormatException('createdAt is not a valid date-time.');
    }
    return BlockEntity(
      id: id,
      userId: userId,
      blockedUserId: blockedUserId,
      createdAt: parsed,
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'userId': userId,
    'blockedUserId': blockedUserId,
    'createdAt': createdAt.toUtc().toIso8601String(),
  };
}

/// A cursor page of the owner's blocks (C-001 BlockPage).
@immutable
class BlockPage {
  const BlockPage({required this.items, this.nextCursor});

  final List<BlockEntity> items;
  final String? nextCursor;

  Map<String, Object?> toJson() => {
    'items': [for (final block in items) block.toJson()],
    'nextCursor': nextCursor,
  };

  factory BlockPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return BlockPage(
      items: [
        for (final item in items)
          if (item is Map)
            BlockEntity.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            )
          else
            throw const FormatException('a block item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }
}

/// A cursor page of friendship rows (C-001 FriendshipPage).
@freezed
abstract class FriendshipPage with _$FriendshipPage {
  const factory FriendshipPage({
    required List<FriendshipListItem> items,
    String? nextCursor,
  }) = _FriendshipPage;

  factory FriendshipPage.fromJson(Map<String, Object?> json) =>
      _$FriendshipPageFromJson(json);
}

/// A named set of friends that shares one policy scope (`docs/Umbra/schema.md`
/// FriendGroup, C-001).
@freezed
abstract class FriendGroupEntity with _$FriendGroupEntity {
  const factory FriendGroupEntity({
    required String id,
    required String ownerId,
    required String name,
    required DateTime createdAt,
  }) = _FriendGroupEntity;

  factory FriendGroupEntity.fromJson(Map<String, Object?> json) =>
      _$FriendGroupEntityFromJson(json);
}

/// A cursor page of friend groups (C-001 FriendGroupPage).
@freezed
abstract class FriendGroupPage with _$FriendGroupPage {
  const factory FriendGroupPage({
    required List<FriendGroupEntity> items,
    String? nextCursor,
  }) = _FriendGroupPage;

  factory FriendGroupPage.fromJson(Map<String, Object?> json) =>
      _$FriendGroupPageFromJson(json);
}

/// One friend's membership in one group (`docs/Umbra/schema.md`
/// FriendGroupMember, C-001).
@freezed
abstract class FriendGroupMemberEntity with _$FriendGroupMemberEntity {
  const factory FriendGroupMemberEntity({
    required String id,
    required String groupId,
    required String userId,
    required DateTime addedAt,
  }) = _FriendGroupMemberEntity;

  factory FriendGroupMemberEntity.fromJson(Map<String, Object?> json) =>
      _$FriendGroupMemberEntityFromJson(json);
}

/// A cursor page of a group's memberships (C-001 FriendGroupMemberPage).
@freezed
abstract class FriendGroupMemberPage with _$FriendGroupMemberPage {
  const factory FriendGroupMemberPage({
    required List<FriendGroupMemberEntity> items,
    String? nextCursor,
  }) = _FriendGroupMemberPage;

  factory FriendGroupMemberPage.fromJson(Map<String, Object?> json) =>
      _$FriendGroupMemberPageFromJson(json);
}

/// One single-use invitation and its lifecycle (`docs/Umbra/schema.md` Invite,
/// C-001 InviteView). `tokenHash` is deliberately absent.
@freezed
abstract class InviteEntity with _$InviteEntity {
  const factory InviteEntity({
    required String id,
    required String ownerId,
    String? invitedEmail,
    required String status,
    String? friendshipId,
    required DateTime createdAt,
    required DateTime expiresAt,
    DateTime? resolvedAt,
  }) = _InviteEntity;

  factory InviteEntity.fromJson(Map<String, Object?> json) =>
      _$InviteEntityFromJson(json);
}

/// A cursor page of the owner's invitations (C-001 InvitePage).
@freezed
abstract class InvitePage with _$InvitePage {
  const factory InvitePage({
    required List<InviteEntity> items,
    String? nextCursor,
  }) = _InvitePage;

  factory InvitePage.fromJson(Map<String, Object?> json) =>
      _$InvitePageFromJson(json);
}

/// The creation response: the Invite record and the plaintext token C-001
/// returns exactly once so the client can build the shareable link (C-001
/// InviteLink).
@freezed
abstract class InviteLinkEntity with _$InviteLinkEntity {
  const factory InviteLinkEntity({
    required InviteEntity invite,
    required String token,
  }) = _InviteLinkEntity;

  factory InviteLinkEntity.fromJson(Map<String, Object?> json) =>
      _$InviteLinkEntityFromJson(json);
}
