// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'friends_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_FriendshipEntity _$FriendshipEntityFromJson(Map<String, dynamic> json) =>
    _FriendshipEntity(
      id: json['id'] as String,
      requesterId: json['requesterId'] as String,
      addresseeId: json['addresseeId'] as String,
      status: json['status'] as String,
      shadowConsent: json['shadowConsent'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
      respondedAt: json['respondedAt'] == null
          ? null
          : DateTime.parse(json['respondedAt'] as String),
    );

Map<String, dynamic> _$FriendshipEntityToJson(_FriendshipEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'requesterId': instance.requesterId,
      'addresseeId': instance.addresseeId,
      'status': instance.status,
      'shadowConsent': instance.shadowConsent,
      'createdAt': instance.createdAt.toIso8601String(),
      'respondedAt': instance.respondedAt?.toIso8601String(),
    };

_FriendUserSummary _$FriendUserSummaryFromJson(Map<String, dynamic> json) =>
    _FriendUserSummary(
      id: json['id'] as String,
      displayName: json['displayName'] as String,
    );

Map<String, dynamic> _$FriendUserSummaryToJson(_FriendUserSummary instance) =>
    <String, dynamic>{'id': instance.id, 'displayName': instance.displayName};

_FriendshipListItem _$FriendshipListItemFromJson(Map<String, dynamic> json) =>
    _FriendshipListItem(
      friendship: FriendshipEntity.fromJson(
        json['friendship'] as Map<String, dynamic>,
      ),
      counterpart: FriendUserSummary.fromJson(
        json['counterpart'] as Map<String, dynamic>,
      ),
    );

Map<String, dynamic> _$FriendshipListItemToJson(_FriendshipListItem instance) =>
    <String, dynamic>{
      'friendship': instance.friendship,
      'counterpart': instance.counterpart,
    };

_FriendshipPage _$FriendshipPageFromJson(Map<String, dynamic> json) =>
    _FriendshipPage(
      items: (json['items'] as List<dynamic>)
          .map((e) => FriendshipListItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$FriendshipPageToJson(_FriendshipPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_FriendGroupEntity _$FriendGroupEntityFromJson(Map<String, dynamic> json) =>
    _FriendGroupEntity(
      id: json['id'] as String,
      ownerId: json['ownerId'] as String,
      name: json['name'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
    );

Map<String, dynamic> _$FriendGroupEntityToJson(_FriendGroupEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'ownerId': instance.ownerId,
      'name': instance.name,
      'createdAt': instance.createdAt.toIso8601String(),
    };

_FriendGroupPage _$FriendGroupPageFromJson(Map<String, dynamic> json) =>
    _FriendGroupPage(
      items: (json['items'] as List<dynamic>)
          .map((e) => FriendGroupEntity.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$FriendGroupPageToJson(_FriendGroupPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_FriendGroupMemberEntity _$FriendGroupMemberEntityFromJson(
  Map<String, dynamic> json,
) => _FriendGroupMemberEntity(
  id: json['id'] as String,
  groupId: json['groupId'] as String,
  userId: json['userId'] as String,
  addedAt: DateTime.parse(json['addedAt'] as String),
);

Map<String, dynamic> _$FriendGroupMemberEntityToJson(
  _FriendGroupMemberEntity instance,
) => <String, dynamic>{
  'id': instance.id,
  'groupId': instance.groupId,
  'userId': instance.userId,
  'addedAt': instance.addedAt.toIso8601String(),
};

_FriendGroupMemberPage _$FriendGroupMemberPageFromJson(
  Map<String, dynamic> json,
) => _FriendGroupMemberPage(
  items: (json['items'] as List<dynamic>)
      .map((e) => FriendGroupMemberEntity.fromJson(e as Map<String, dynamic>))
      .toList(),
  nextCursor: json['nextCursor'] as String?,
);

Map<String, dynamic> _$FriendGroupMemberPageToJson(
  _FriendGroupMemberPage instance,
) => <String, dynamic>{
  'items': instance.items,
  'nextCursor': instance.nextCursor,
};

_InviteEntity _$InviteEntityFromJson(Map<String, dynamic> json) =>
    _InviteEntity(
      id: json['id'] as String,
      ownerId: json['ownerId'] as String,
      invitedEmail: json['invitedEmail'] as String?,
      status: json['status'] as String,
      friendshipId: json['friendshipId'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
      expiresAt: DateTime.parse(json['expiresAt'] as String),
      resolvedAt: json['resolvedAt'] == null
          ? null
          : DateTime.parse(json['resolvedAt'] as String),
    );

Map<String, dynamic> _$InviteEntityToJson(_InviteEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'ownerId': instance.ownerId,
      'invitedEmail': instance.invitedEmail,
      'status': instance.status,
      'friendshipId': instance.friendshipId,
      'createdAt': instance.createdAt.toIso8601String(),
      'expiresAt': instance.expiresAt.toIso8601String(),
      'resolvedAt': instance.resolvedAt?.toIso8601String(),
    };

_InvitePage _$InvitePageFromJson(Map<String, dynamic> json) => _InvitePage(
  items: (json['items'] as List<dynamic>)
      .map((e) => InviteEntity.fromJson(e as Map<String, dynamic>))
      .toList(),
  nextCursor: json['nextCursor'] as String?,
);

Map<String, dynamic> _$InvitePageToJson(_InvitePage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_InviteLinkEntity _$InviteLinkEntityFromJson(Map<String, dynamic> json) =>
    _InviteLinkEntity(
      invite: InviteEntity.fromJson(json['invite'] as Map<String, dynamic>),
      token: json['token'] as String,
    );

Map<String, dynamic> _$InviteLinkEntityToJson(_InviteLinkEntity instance) =>
    <String, dynamic>{'invite': instance.invite, 'token': instance.token};
