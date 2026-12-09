// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'thread_models.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$ThreadEntity {

 String get id; String get kind; String get status; List<String> get pauseCauses; String? get pausedByUserId; DateTime? get pausedAt; String get disclosureState; DateTime get createdAt; DateTime get lastMessageAt;
/// Create a copy of ThreadEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<ThreadEntity> get copyWith => _$ThreadEntityCopyWithImpl<ThreadEntity>(this as ThreadEntity, _$identity);

  /// Serializes this ThreadEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.kind, _this.kind) || other.kind == _this.kind)&&(identical(other.status, _this.status) || other.status == _this.status)&&const DeepCollectionEquality().equals(other.pauseCauses, _this.pauseCauses)&&(identical(other.pausedByUserId, _this.pausedByUserId) || other.pausedByUserId == _this.pausedByUserId)&&(identical(other.pausedAt, _this.pausedAt) || other.pausedAt == _this.pausedAt)&&(identical(other.disclosureState, _this.disclosureState) || other.disclosureState == _this.disclosureState)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.lastMessageAt, _this.lastMessageAt) || other.lastMessageAt == _this.lastMessageAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadEntity;
  return Object.hash(runtimeType,_this.id,_this.kind,_this.status,const DeepCollectionEquality().hash(_this.pauseCauses),_this.pausedByUserId,_this.pausedAt,_this.disclosureState,_this.createdAt,_this.lastMessageAt);
}

@override
String toString() {
  final _this = this as ThreadEntity;
  return 'ThreadEntity(id: ${_this.id}, kind: ${_this.kind}, status: ${_this.status}, pauseCauses: ${_this.pauseCauses}, pausedByUserId: ${_this.pausedByUserId}, pausedAt: ${_this.pausedAt}, disclosureState: ${_this.disclosureState}, createdAt: ${_this.createdAt}, lastMessageAt: ${_this.lastMessageAt})';
}


}

/// @nodoc
abstract mixin class $ThreadEntityCopyWith<$Res>  {
  factory $ThreadEntityCopyWith(ThreadEntity value, $Res Function(ThreadEntity) _then) = _$ThreadEntityCopyWithImpl;
@useResult
$Res call({
 String id, String kind, String status, List<String> pauseCauses, String? pausedByUserId, DateTime? pausedAt, String disclosureState, DateTime createdAt, DateTime lastMessageAt
});




}
/// @nodoc
class _$ThreadEntityCopyWithImpl<$Res>
    implements $ThreadEntityCopyWith<$Res> {
  _$ThreadEntityCopyWithImpl(this._self, this._then);

  final ThreadEntity _self;
  final $Res Function(ThreadEntity) _then;

/// Create a copy of ThreadEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? kind = null,Object? status = null,Object? pauseCauses = null,Object? pausedByUserId = freezed,Object? pausedAt = freezed,Object? disclosureState = null,Object? createdAt = null,Object? lastMessageAt = null,}) {
  return _then(ThreadEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,kind: null == kind ? _self.kind : kind // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,pauseCauses: null == pauseCauses ? _self.pauseCauses : pauseCauses // ignore: cast_nullable_to_non_nullable
as List<String>,pausedByUserId: freezed == pausedByUserId ? _self.pausedByUserId : pausedByUserId // ignore: cast_nullable_to_non_nullable
as String?,pausedAt: freezed == pausedAt ? _self.pausedAt : pausedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,disclosureState: null == disclosureState ? _self.disclosureState : disclosureState // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,lastMessageAt: null == lastMessageAt ? _self.lastMessageAt : lastMessageAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadEntity].
extension ThreadEntityPatterns on ThreadEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String kind,  String status,  List<String> pauseCauses,  String? pausedByUserId,  DateTime? pausedAt,  String disclosureState,  DateTime createdAt,  DateTime lastMessageAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadEntity() when $default != null:
return $default(_that.id,_that.kind,_that.status,_that.pauseCauses,_that.pausedByUserId,_that.pausedAt,_that.disclosureState,_that.createdAt,_that.lastMessageAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String kind,  String status,  List<String> pauseCauses,  String? pausedByUserId,  DateTime? pausedAt,  String disclosureState,  DateTime createdAt,  DateTime lastMessageAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadEntity():
return $default(_that.id,_that.kind,_that.status,_that.pauseCauses,_that.pausedByUserId,_that.pausedAt,_that.disclosureState,_that.createdAt,_that.lastMessageAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String kind,  String status,  List<String> pauseCauses,  String? pausedByUserId,  DateTime? pausedAt,  String disclosureState,  DateTime createdAt,  DateTime lastMessageAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadEntity() when $default != null:
return $default(_that.id,_that.kind,_that.status,_that.pauseCauses,_that.pausedByUserId,_that.pausedAt,_that.disclosureState,_that.createdAt,_that.lastMessageAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadEntity implements ThreadEntity {
  const _ThreadEntity({required this.id, required this.kind, required this.status,  List<String> pauseCauses = const <String>[], this.pausedByUserId, this.pausedAt, required this.disclosureState, required this.createdAt, required this.lastMessageAt}): _pauseCauses = pauseCauses;
  factory _ThreadEntity.fromJson(Map<String, dynamic> json) => _$ThreadEntityFromJson(json);

@override final  String id;
@override final  String kind;
@override final  String status;
 final  List<String> _pauseCauses;
@override@JsonKey() List<String> get pauseCauses {
  if (_pauseCauses is EqualUnmodifiableListView) return _pauseCauses;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_pauseCauses);
}

@override final  String? pausedByUserId;
@override final  DateTime? pausedAt;
@override final  String disclosureState;
@override final  DateTime createdAt;
@override final  DateTime lastMessageAt;

/// Create a copy of ThreadEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadEntityCopyWith<_ThreadEntity> get copyWith => __$ThreadEntityCopyWithImpl<_ThreadEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.kind, kind) || other.kind == kind)&&(identical(other.status, status) || other.status == status)&&const DeepCollectionEquality().equals(other.pauseCauses, _pauseCauses)&&(identical(other.pausedByUserId, pausedByUserId) || other.pausedByUserId == pausedByUserId)&&(identical(other.pausedAt, pausedAt) || other.pausedAt == pausedAt)&&(identical(other.disclosureState, disclosureState) || other.disclosureState == disclosureState)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.lastMessageAt, lastMessageAt) || other.lastMessageAt == lastMessageAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,kind,status,const DeepCollectionEquality().hash(_pauseCauses),pausedByUserId,pausedAt,disclosureState,createdAt,lastMessageAt);
}

@override
String toString() {
    return 'ThreadEntity(id: $id, kind: $kind, status: $status, pauseCauses: $pauseCauses, pausedByUserId: $pausedByUserId, pausedAt: $pausedAt, disclosureState: $disclosureState, createdAt: $createdAt, lastMessageAt: $lastMessageAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadEntityCopyWith<$Res> implements $ThreadEntityCopyWith<$Res> {
  factory _$ThreadEntityCopyWith(_ThreadEntity value, $Res Function(_ThreadEntity) _then) = __$ThreadEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String kind, String status, List<String> pauseCauses, String? pausedByUserId, DateTime? pausedAt, String disclosureState, DateTime createdAt, DateTime lastMessageAt
});




}
/// @nodoc
class __$ThreadEntityCopyWithImpl<$Res>
    implements _$ThreadEntityCopyWith<$Res> {
  __$ThreadEntityCopyWithImpl(this._self, this._then);

  final _ThreadEntity _self;
  final $Res Function(_ThreadEntity) _then;

/// Create a copy of ThreadEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? kind = null,Object? status = null,Object? pauseCauses = null,Object? pausedByUserId = freezed,Object? pausedAt = freezed,Object? disclosureState = null,Object? createdAt = null,Object? lastMessageAt = null,}) {
  return _then(_ThreadEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,kind: null == kind ? _self.kind : kind // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,pauseCauses: null == pauseCauses ? _self._pauseCauses : pauseCauses // ignore: cast_nullable_to_non_nullable
as List<String>,pausedByUserId: freezed == pausedByUserId ? _self.pausedByUserId : pausedByUserId // ignore: cast_nullable_to_non_nullable
as String?,pausedAt: freezed == pausedAt ? _self.pausedAt : pausedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,disclosureState: null == disclosureState ? _self.disclosureState : disclosureState // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,lastMessageAt: null == lastMessageAt ? _self.lastMessageAt : lastMessageAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadParticipantEntity {

 String get id; String get threadId; String get userId; String get role; DateTime get joinedAt;
/// Create a copy of ThreadParticipantEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadParticipantEntityCopyWith<ThreadParticipantEntity> get copyWith => _$ThreadParticipantEntityCopyWithImpl<ThreadParticipantEntity>(this as ThreadParticipantEntity, _$identity);

  /// Serializes this ThreadParticipantEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadParticipantEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadParticipantEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.userId, _this.userId) || other.userId == _this.userId)&&(identical(other.role, _this.role) || other.role == _this.role)&&(identical(other.joinedAt, _this.joinedAt) || other.joinedAt == _this.joinedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadParticipantEntity;
  return Object.hash(runtimeType,_this.id,_this.threadId,_this.userId,_this.role,_this.joinedAt);
}

@override
String toString() {
  final _this = this as ThreadParticipantEntity;
  return 'ThreadParticipantEntity(id: ${_this.id}, threadId: ${_this.threadId}, userId: ${_this.userId}, role: ${_this.role}, joinedAt: ${_this.joinedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadParticipantEntityCopyWith<$Res>  {
  factory $ThreadParticipantEntityCopyWith(ThreadParticipantEntity value, $Res Function(ThreadParticipantEntity) _then) = _$ThreadParticipantEntityCopyWithImpl;
@useResult
$Res call({
 String id, String threadId, String userId, String role, DateTime joinedAt
});




}
/// @nodoc
class _$ThreadParticipantEntityCopyWithImpl<$Res>
    implements $ThreadParticipantEntityCopyWith<$Res> {
  _$ThreadParticipantEntityCopyWithImpl(this._self, this._then);

  final ThreadParticipantEntity _self;
  final $Res Function(ThreadParticipantEntity) _then;

/// Create a copy of ThreadParticipantEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? threadId = null,Object? userId = null,Object? role = null,Object? joinedAt = null,}) {
  return _then(ThreadParticipantEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,role: null == role ? _self.role : role // ignore: cast_nullable_to_non_nullable
as String,joinedAt: null == joinedAt ? _self.joinedAt : joinedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadParticipantEntity].
extension ThreadParticipantEntityPatterns on ThreadParticipantEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadParticipantEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadParticipantEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadParticipantEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadParticipantEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadParticipantEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadParticipantEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String threadId,  String userId,  String role,  DateTime joinedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadParticipantEntity() when $default != null:
return $default(_that.id,_that.threadId,_that.userId,_that.role,_that.joinedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String threadId,  String userId,  String role,  DateTime joinedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadParticipantEntity():
return $default(_that.id,_that.threadId,_that.userId,_that.role,_that.joinedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String threadId,  String userId,  String role,  DateTime joinedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadParticipantEntity() when $default != null:
return $default(_that.id,_that.threadId,_that.userId,_that.role,_that.joinedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadParticipantEntity implements ThreadParticipantEntity {
  const _ThreadParticipantEntity({required this.id, required this.threadId, required this.userId, required this.role, required this.joinedAt});
  factory _ThreadParticipantEntity.fromJson(Map<String, dynamic> json) => _$ThreadParticipantEntityFromJson(json);

@override final  String id;
@override final  String threadId;
@override final  String userId;
@override final  String role;
@override final  DateTime joinedAt;

/// Create a copy of ThreadParticipantEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadParticipantEntityCopyWith<_ThreadParticipantEntity> get copyWith => __$ThreadParticipantEntityCopyWithImpl<_ThreadParticipantEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadParticipantEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadParticipantEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.userId, userId) || other.userId == userId)&&(identical(other.role, role) || other.role == role)&&(identical(other.joinedAt, joinedAt) || other.joinedAt == joinedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,threadId,userId,role,joinedAt);
}

@override
String toString() {
    return 'ThreadParticipantEntity(id: $id, threadId: $threadId, userId: $userId, role: $role, joinedAt: $joinedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadParticipantEntityCopyWith<$Res> implements $ThreadParticipantEntityCopyWith<$Res> {
  factory _$ThreadParticipantEntityCopyWith(_ThreadParticipantEntity value, $Res Function(_ThreadParticipantEntity) _then) = __$ThreadParticipantEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String threadId, String userId, String role, DateTime joinedAt
});




}
/// @nodoc
class __$ThreadParticipantEntityCopyWithImpl<$Res>
    implements _$ThreadParticipantEntityCopyWith<$Res> {
  __$ThreadParticipantEntityCopyWithImpl(this._self, this._then);

  final _ThreadParticipantEntity _self;
  final $Res Function(_ThreadParticipantEntity) _then;

/// Create a copy of ThreadParticipantEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? threadId = null,Object? userId = null,Object? role = null,Object? joinedAt = null,}) {
  return _then(_ThreadParticipantEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,role: null == role ? _self.role : role // ignore: cast_nullable_to_non_nullable
as String,joinedAt: null == joinedAt ? _self.joinedAt : joinedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadUserSummary {

 String get id; String get displayName;
/// Create a copy of ThreadUserSummary
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadUserSummaryCopyWith<ThreadUserSummary> get copyWith => _$ThreadUserSummaryCopyWithImpl<ThreadUserSummary>(this as ThreadUserSummary, _$identity);

  /// Serializes this ThreadUserSummary to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadUserSummary;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadUserSummary&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.displayName, _this.displayName) || other.displayName == _this.displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadUserSummary;
  return Object.hash(runtimeType,_this.id,_this.displayName);
}

@override
String toString() {
  final _this = this as ThreadUserSummary;
  return 'ThreadUserSummary(id: ${_this.id}, displayName: ${_this.displayName})';
}


}

/// @nodoc
abstract mixin class $ThreadUserSummaryCopyWith<$Res>  {
  factory $ThreadUserSummaryCopyWith(ThreadUserSummary value, $Res Function(ThreadUserSummary) _then) = _$ThreadUserSummaryCopyWithImpl;
@useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class _$ThreadUserSummaryCopyWithImpl<$Res>
    implements $ThreadUserSummaryCopyWith<$Res> {
  _$ThreadUserSummaryCopyWithImpl(this._self, this._then);

  final ThreadUserSummary _self;
  final $Res Function(ThreadUserSummary) _then;

/// Create a copy of ThreadUserSummary
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(ThreadUserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadUserSummary].
extension ThreadUserSummaryPatterns on ThreadUserSummary {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadUserSummary value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadUserSummary() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadUserSummary value)  $default,){
final _that = this;
switch (_that) {
case _ThreadUserSummary():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadUserSummary value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadUserSummary() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String displayName)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadUserSummary() when $default != null:
return $default(_that.id,_that.displayName);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String displayName)  $default,) {final _that = this;
switch (_that) {
case _ThreadUserSummary():
return $default(_that.id,_that.displayName);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String displayName)?  $default,) {final _that = this;
switch (_that) {
case _ThreadUserSummary() when $default != null:
return $default(_that.id,_that.displayName);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadUserSummary implements ThreadUserSummary {
  const _ThreadUserSummary({required this.id, required this.displayName});
  factory _ThreadUserSummary.fromJson(Map<String, dynamic> json) => _$ThreadUserSummaryFromJson(json);

@override final  String id;
@override final  String displayName;

/// Create a copy of ThreadUserSummary
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadUserSummaryCopyWith<_ThreadUserSummary> get copyWith => __$ThreadUserSummaryCopyWithImpl<_ThreadUserSummary>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadUserSummaryToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadUserSummary&&(identical(other.id, id) || other.id == id)&&(identical(other.displayName, displayName) || other.displayName == displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,displayName);
}

@override
String toString() {
    return 'ThreadUserSummary(id: $id, displayName: $displayName)';
}


}

/// @nodoc
abstract mixin class _$ThreadUserSummaryCopyWith<$Res> implements $ThreadUserSummaryCopyWith<$Res> {
  factory _$ThreadUserSummaryCopyWith(_ThreadUserSummary value, $Res Function(_ThreadUserSummary) _then) = __$ThreadUserSummaryCopyWithImpl;
@override @useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class __$ThreadUserSummaryCopyWithImpl<$Res>
    implements _$ThreadUserSummaryCopyWith<$Res> {
  __$ThreadUserSummaryCopyWithImpl(this._self, this._then);

  final _ThreadUserSummary _self;
  final $Res Function(_ThreadUserSummary) _then;

/// Create a copy of ThreadUserSummary
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(_ThreadUserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}


}


/// @nodoc
mixin _$ThreadShadow {

 String get id; String get userId; String get name; String get tone; String get formality; String get replyLength; String get emojiUse; String get status; String get modelVersion; DateTime get createdAt;
/// Create a copy of ThreadShadow
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadShadowCopyWith<ThreadShadow> get copyWith => _$ThreadShadowCopyWithImpl<ThreadShadow>(this as ThreadShadow, _$identity);

  /// Serializes this ThreadShadow to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadShadow;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadShadow&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.userId, _this.userId) || other.userId == _this.userId)&&(identical(other.name, _this.name) || other.name == _this.name)&&(identical(other.tone, _this.tone) || other.tone == _this.tone)&&(identical(other.formality, _this.formality) || other.formality == _this.formality)&&(identical(other.replyLength, _this.replyLength) || other.replyLength == _this.replyLength)&&(identical(other.emojiUse, _this.emojiUse) || other.emojiUse == _this.emojiUse)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.modelVersion, _this.modelVersion) || other.modelVersion == _this.modelVersion)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadShadow;
  return Object.hash(runtimeType,_this.id,_this.userId,_this.name,_this.tone,_this.formality,_this.replyLength,_this.emojiUse,_this.status,_this.modelVersion,_this.createdAt);
}

@override
String toString() {
  final _this = this as ThreadShadow;
  return 'ThreadShadow(id: ${_this.id}, userId: ${_this.userId}, name: ${_this.name}, tone: ${_this.tone}, formality: ${_this.formality}, replyLength: ${_this.replyLength}, emojiUse: ${_this.emojiUse}, status: ${_this.status}, modelVersion: ${_this.modelVersion}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $ThreadShadowCopyWith<$Res>  {
  factory $ThreadShadowCopyWith(ThreadShadow value, $Res Function(ThreadShadow) _then) = _$ThreadShadowCopyWithImpl;
@useResult
$Res call({
 String id, String userId, String name, String tone, String formality, String replyLength, String emojiUse, String status, String modelVersion, DateTime createdAt
});




}
/// @nodoc
class _$ThreadShadowCopyWithImpl<$Res>
    implements $ThreadShadowCopyWith<$Res> {
  _$ThreadShadowCopyWithImpl(this._self, this._then);

  final ThreadShadow _self;
  final $Res Function(ThreadShadow) _then;

/// Create a copy of ThreadShadow
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? userId = null,Object? name = null,Object? tone = null,Object? formality = null,Object? replyLength = null,Object? emojiUse = null,Object? status = null,Object? modelVersion = null,Object? createdAt = null,}) {
  return _then(ThreadShadow(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,tone: null == tone ? _self.tone : tone // ignore: cast_nullable_to_non_nullable
as String,formality: null == formality ? _self.formality : formality // ignore: cast_nullable_to_non_nullable
as String,replyLength: null == replyLength ? _self.replyLength : replyLength // ignore: cast_nullable_to_non_nullable
as String,emojiUse: null == emojiUse ? _self.emojiUse : emojiUse // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,modelVersion: null == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadShadow].
extension ThreadShadowPatterns on ThreadShadow {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadShadow value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadShadow() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadShadow value)  $default,){
final _that = this;
switch (_that) {
case _ThreadShadow():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadShadow value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadShadow() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String userId,  String name,  String tone,  String formality,  String replyLength,  String emojiUse,  String status,  String modelVersion,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadShadow() when $default != null:
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.formality,_that.replyLength,_that.emojiUse,_that.status,_that.modelVersion,_that.createdAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String userId,  String name,  String tone,  String formality,  String replyLength,  String emojiUse,  String status,  String modelVersion,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadShadow():
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.formality,_that.replyLength,_that.emojiUse,_that.status,_that.modelVersion,_that.createdAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String userId,  String name,  String tone,  String formality,  String replyLength,  String emojiUse,  String status,  String modelVersion,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadShadow() when $default != null:
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.formality,_that.replyLength,_that.emojiUse,_that.status,_that.modelVersion,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadShadow implements ThreadShadow {
  const _ThreadShadow({required this.id, required this.userId, required this.name, required this.tone, this.formality = 'neutral', this.replyLength = 'balanced', this.emojiUse = 'sparing', required this.status, required this.modelVersion, required this.createdAt});
  factory _ThreadShadow.fromJson(Map<String, dynamic> json) => _$ThreadShadowFromJson(json);

@override final  String id;
@override final  String userId;
@override final  String name;
@override final  String tone;
@override@JsonKey() final  String formality;
@override@JsonKey() final  String replyLength;
@override@JsonKey() final  String emojiUse;
@override final  String status;
@override final  String modelVersion;
@override final  DateTime createdAt;

/// Create a copy of ThreadShadow
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadShadowCopyWith<_ThreadShadow> get copyWith => __$ThreadShadowCopyWithImpl<_ThreadShadow>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadShadowToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadShadow&&(identical(other.id, id) || other.id == id)&&(identical(other.userId, userId) || other.userId == userId)&&(identical(other.name, name) || other.name == name)&&(identical(other.tone, tone) || other.tone == tone)&&(identical(other.formality, formality) || other.formality == formality)&&(identical(other.replyLength, replyLength) || other.replyLength == replyLength)&&(identical(other.emojiUse, emojiUse) || other.emojiUse == emojiUse)&&(identical(other.status, status) || other.status == status)&&(identical(other.modelVersion, modelVersion) || other.modelVersion == modelVersion)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,userId,name,tone,formality,replyLength,emojiUse,status,modelVersion,createdAt);
}

@override
String toString() {
    return 'ThreadShadow(id: $id, userId: $userId, name: $name, tone: $tone, formality: $formality, replyLength: $replyLength, emojiUse: $emojiUse, status: $status, modelVersion: $modelVersion, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadShadowCopyWith<$Res> implements $ThreadShadowCopyWith<$Res> {
  factory _$ThreadShadowCopyWith(_ThreadShadow value, $Res Function(_ThreadShadow) _then) = __$ThreadShadowCopyWithImpl;
@override @useResult
$Res call({
 String id, String userId, String name, String tone, String formality, String replyLength, String emojiUse, String status, String modelVersion, DateTime createdAt
});




}
/// @nodoc
class __$ThreadShadowCopyWithImpl<$Res>
    implements _$ThreadShadowCopyWith<$Res> {
  __$ThreadShadowCopyWithImpl(this._self, this._then);

  final _ThreadShadow _self;
  final $Res Function(_ThreadShadow) _then;

/// Create a copy of ThreadShadow
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? userId = null,Object? name = null,Object? tone = null,Object? formality = null,Object? replyLength = null,Object? emojiUse = null,Object? status = null,Object? modelVersion = null,Object? createdAt = null,}) {
  return _then(_ThreadShadow(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,tone: null == tone ? _self.tone : tone // ignore: cast_nullable_to_non_nullable
as String,formality: null == formality ? _self.formality : formality // ignore: cast_nullable_to_non_nullable
as String,replyLength: null == replyLength ? _self.replyLength : replyLength // ignore: cast_nullable_to_non_nullable
as String,emojiUse: null == emojiUse ? _self.emojiUse : emojiUse // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,modelVersion: null == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadProposalEntity {

 String get id; String get ownerUserId; String get friendshipId; String get recipientUserId; String get draftBody; String get status; String? get threadId; DateTime get createdAt; DateTime? get decidedAt;
/// Create a copy of ThreadProposalEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadProposalEntityCopyWith<ThreadProposalEntity> get copyWith => _$ThreadProposalEntityCopyWithImpl<ThreadProposalEntity>(this as ThreadProposalEntity, _$identity);

  /// Serializes this ThreadProposalEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadProposalEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadProposalEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.ownerUserId, _this.ownerUserId) || other.ownerUserId == _this.ownerUserId)&&(identical(other.friendshipId, _this.friendshipId) || other.friendshipId == _this.friendshipId)&&(identical(other.recipientUserId, _this.recipientUserId) || other.recipientUserId == _this.recipientUserId)&&(identical(other.draftBody, _this.draftBody) || other.draftBody == _this.draftBody)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.decidedAt, _this.decidedAt) || other.decidedAt == _this.decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadProposalEntity;
  return Object.hash(runtimeType,_this.id,_this.ownerUserId,_this.friendshipId,_this.recipientUserId,_this.draftBody,_this.status,_this.threadId,_this.createdAt,_this.decidedAt);
}

@override
String toString() {
  final _this = this as ThreadProposalEntity;
  return 'ThreadProposalEntity(id: ${_this.id}, ownerUserId: ${_this.ownerUserId}, friendshipId: ${_this.friendshipId}, recipientUserId: ${_this.recipientUserId}, draftBody: ${_this.draftBody}, status: ${_this.status}, threadId: ${_this.threadId}, createdAt: ${_this.createdAt}, decidedAt: ${_this.decidedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadProposalEntityCopyWith<$Res>  {
  factory $ThreadProposalEntityCopyWith(ThreadProposalEntity value, $Res Function(ThreadProposalEntity) _then) = _$ThreadProposalEntityCopyWithImpl;
@useResult
$Res call({
 String id, String ownerUserId, String friendshipId, String recipientUserId, String draftBody, String status, String? threadId, DateTime createdAt, DateTime? decidedAt
});




}
/// @nodoc
class _$ThreadProposalEntityCopyWithImpl<$Res>
    implements $ThreadProposalEntityCopyWith<$Res> {
  _$ThreadProposalEntityCopyWithImpl(this._self, this._then);

  final ThreadProposalEntity _self;
  final $Res Function(ThreadProposalEntity) _then;

/// Create a copy of ThreadProposalEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? ownerUserId = null,Object? friendshipId = null,Object? recipientUserId = null,Object? draftBody = null,Object? status = null,Object? threadId = freezed,Object? createdAt = null,Object? decidedAt = freezed,}) {
  return _then(ThreadProposalEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,friendshipId: null == friendshipId ? _self.friendshipId : friendshipId // ignore: cast_nullable_to_non_nullable
as String,recipientUserId: null == recipientUserId ? _self.recipientUserId : recipientUserId // ignore: cast_nullable_to_non_nullable
as String,draftBody: null == draftBody ? _self.draftBody : draftBody // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,threadId: freezed == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,decidedAt: freezed == decidedAt ? _self.decidedAt : decidedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadProposalEntity].
extension ThreadProposalEntityPatterns on ThreadProposalEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadProposalEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadProposalEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadProposalEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadProposalEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String ownerUserId,  String friendshipId,  String recipientUserId,  String draftBody,  String status,  String? threadId,  DateTime createdAt,  DateTime? decidedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadProposalEntity() when $default != null:
return $default(_that.id,_that.ownerUserId,_that.friendshipId,_that.recipientUserId,_that.draftBody,_that.status,_that.threadId,_that.createdAt,_that.decidedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String ownerUserId,  String friendshipId,  String recipientUserId,  String draftBody,  String status,  String? threadId,  DateTime createdAt,  DateTime? decidedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalEntity():
return $default(_that.id,_that.ownerUserId,_that.friendshipId,_that.recipientUserId,_that.draftBody,_that.status,_that.threadId,_that.createdAt,_that.decidedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String ownerUserId,  String friendshipId,  String recipientUserId,  String draftBody,  String status,  String? threadId,  DateTime createdAt,  DateTime? decidedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalEntity() when $default != null:
return $default(_that.id,_that.ownerUserId,_that.friendshipId,_that.recipientUserId,_that.draftBody,_that.status,_that.threadId,_that.createdAt,_that.decidedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadProposalEntity implements ThreadProposalEntity {
  const _ThreadProposalEntity({required this.id, required this.ownerUserId, required this.friendshipId, required this.recipientUserId, required this.draftBody, required this.status, this.threadId, required this.createdAt, this.decidedAt});
  factory _ThreadProposalEntity.fromJson(Map<String, dynamic> json) => _$ThreadProposalEntityFromJson(json);

@override final  String id;
@override final  String ownerUserId;
@override final  String friendshipId;
@override final  String recipientUserId;
@override final  String draftBody;
@override final  String status;
@override final  String? threadId;
@override final  DateTime createdAt;
@override final  DateTime? decidedAt;

/// Create a copy of ThreadProposalEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadProposalEntityCopyWith<_ThreadProposalEntity> get copyWith => __$ThreadProposalEntityCopyWithImpl<_ThreadProposalEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadProposalEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadProposalEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.ownerUserId, ownerUserId) || other.ownerUserId == ownerUserId)&&(identical(other.friendshipId, friendshipId) || other.friendshipId == friendshipId)&&(identical(other.recipientUserId, recipientUserId) || other.recipientUserId == recipientUserId)&&(identical(other.draftBody, draftBody) || other.draftBody == draftBody)&&(identical(other.status, status) || other.status == status)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.decidedAt, decidedAt) || other.decidedAt == decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,ownerUserId,friendshipId,recipientUserId,draftBody,status,threadId,createdAt,decidedAt);
}

@override
String toString() {
    return 'ThreadProposalEntity(id: $id, ownerUserId: $ownerUserId, friendshipId: $friendshipId, recipientUserId: $recipientUserId, draftBody: $draftBody, status: $status, threadId: $threadId, createdAt: $createdAt, decidedAt: $decidedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadProposalEntityCopyWith<$Res> implements $ThreadProposalEntityCopyWith<$Res> {
  factory _$ThreadProposalEntityCopyWith(_ThreadProposalEntity value, $Res Function(_ThreadProposalEntity) _then) = __$ThreadProposalEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String ownerUserId, String friendshipId, String recipientUserId, String draftBody, String status, String? threadId, DateTime createdAt, DateTime? decidedAt
});




}
/// @nodoc
class __$ThreadProposalEntityCopyWithImpl<$Res>
    implements _$ThreadProposalEntityCopyWith<$Res> {
  __$ThreadProposalEntityCopyWithImpl(this._self, this._then);

  final _ThreadProposalEntity _self;
  final $Res Function(_ThreadProposalEntity) _then;

/// Create a copy of ThreadProposalEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? ownerUserId = null,Object? friendshipId = null,Object? recipientUserId = null,Object? draftBody = null,Object? status = null,Object? threadId = freezed,Object? createdAt = null,Object? decidedAt = freezed,}) {
  return _then(_ThreadProposalEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,friendshipId: null == friendshipId ? _self.friendshipId : friendshipId // ignore: cast_nullable_to_non_nullable
as String,recipientUserId: null == recipientUserId ? _self.recipientUserId : recipientUserId // ignore: cast_nullable_to_non_nullable
as String,draftBody: null == draftBody ? _self.draftBody : draftBody // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,threadId: freezed == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,decidedAt: freezed == decidedAt ? _self.decidedAt : decidedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}


/// @nodoc
mixin _$ThreadProposalCardEntity {

 ThreadProposalEntity get proposal; ThreadUserSummary get recipient; String get shadowConsent; bool get policyBlocked; String? get policyReason; ThreadEntity? get thread;
/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadProposalCardEntityCopyWith<ThreadProposalCardEntity> get copyWith => _$ThreadProposalCardEntityCopyWithImpl<ThreadProposalCardEntity>(this as ThreadProposalCardEntity, _$identity);

  /// Serializes this ThreadProposalCardEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadProposalCardEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadProposalCardEntity&&(identical(other.proposal, _this.proposal) || other.proposal == _this.proposal)&&(identical(other.recipient, _this.recipient) || other.recipient == _this.recipient)&&(identical(other.shadowConsent, _this.shadowConsent) || other.shadowConsent == _this.shadowConsent)&&(identical(other.policyBlocked, _this.policyBlocked) || other.policyBlocked == _this.policyBlocked)&&(identical(other.policyReason, _this.policyReason) || other.policyReason == _this.policyReason)&&(identical(other.thread, _this.thread) || other.thread == _this.thread));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadProposalCardEntity;
  return Object.hash(runtimeType,_this.proposal,_this.recipient,_this.shadowConsent,_this.policyBlocked,_this.policyReason,_this.thread);
}

@override
String toString() {
  final _this = this as ThreadProposalCardEntity;
  return 'ThreadProposalCardEntity(proposal: ${_this.proposal}, recipient: ${_this.recipient}, shadowConsent: ${_this.shadowConsent}, policyBlocked: ${_this.policyBlocked}, policyReason: ${_this.policyReason}, thread: ${_this.thread})';
}


}

/// @nodoc
abstract mixin class $ThreadProposalCardEntityCopyWith<$Res>  {
  factory $ThreadProposalCardEntityCopyWith(ThreadProposalCardEntity value, $Res Function(ThreadProposalCardEntity) _then) = _$ThreadProposalCardEntityCopyWithImpl;
@useResult
$Res call({
 ThreadProposalEntity proposal, ThreadUserSummary recipient, String shadowConsent, bool policyBlocked, String? policyReason, ThreadEntity? thread
});


$ThreadProposalEntityCopyWith<$Res> get proposal;$ThreadUserSummaryCopyWith<$Res> get recipient;$ThreadEntityCopyWith<$Res>? get thread;

}
/// @nodoc
class _$ThreadProposalCardEntityCopyWithImpl<$Res>
    implements $ThreadProposalCardEntityCopyWith<$Res> {
  _$ThreadProposalCardEntityCopyWithImpl(this._self, this._then);

  final ThreadProposalCardEntity _self;
  final $Res Function(ThreadProposalCardEntity) _then;

/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? proposal = null,Object? recipient = null,Object? shadowConsent = null,Object? policyBlocked = null,Object? policyReason = freezed,Object? thread = freezed,}) {
  return _then(ThreadProposalCardEntity(
proposal: null == proposal ? _self.proposal : proposal // ignore: cast_nullable_to_non_nullable
as ThreadProposalEntity,recipient: null == recipient ? _self.recipient : recipient // ignore: cast_nullable_to_non_nullable
as ThreadUserSummary,shadowConsent: null == shadowConsent ? _self.shadowConsent : shadowConsent // ignore: cast_nullable_to_non_nullable
as String,policyBlocked: null == policyBlocked ? _self.policyBlocked : policyBlocked // ignore: cast_nullable_to_non_nullable
as bool,policyReason: freezed == policyReason ? _self.policyReason : policyReason // ignore: cast_nullable_to_non_nullable
as String?,thread: freezed == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity?,
  ));
}
/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadProposalEntityCopyWith<$Res> get proposal {

  return $ThreadProposalEntityCopyWith<$Res>(_self.proposal, (value) {
    return _then(_self.copyWith(proposal: value));
  });
}/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadUserSummaryCopyWith<$Res> get recipient {

  return $ThreadUserSummaryCopyWith<$Res>(_self.recipient, (value) {
    return _then(_self.copyWith(recipient: value));
  });
}/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res>? get thread {
    if (_self.thread == null) {
    return null;
  }

  return $ThreadEntityCopyWith<$Res>(_self.thread!, (value) {
    return _then(_self.copyWith(thread: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadProposalCardEntity].
extension ThreadProposalCardEntityPatterns on ThreadProposalCardEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadProposalCardEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadProposalCardEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadProposalCardEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalCardEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadProposalCardEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalCardEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadProposalEntity proposal,  ThreadUserSummary recipient,  String shadowConsent,  bool policyBlocked,  String? policyReason,  ThreadEntity? thread)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadProposalCardEntity() when $default != null:
return $default(_that.proposal,_that.recipient,_that.shadowConsent,_that.policyBlocked,_that.policyReason,_that.thread);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadProposalEntity proposal,  ThreadUserSummary recipient,  String shadowConsent,  bool policyBlocked,  String? policyReason,  ThreadEntity? thread)  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalCardEntity():
return $default(_that.proposal,_that.recipient,_that.shadowConsent,_that.policyBlocked,_that.policyReason,_that.thread);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadProposalEntity proposal,  ThreadUserSummary recipient,  String shadowConsent,  bool policyBlocked,  String? policyReason,  ThreadEntity? thread)?  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalCardEntity() when $default != null:
return $default(_that.proposal,_that.recipient,_that.shadowConsent,_that.policyBlocked,_that.policyReason,_that.thread);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadProposalCardEntity implements ThreadProposalCardEntity {
  const _ThreadProposalCardEntity({required this.proposal, required this.recipient, required this.shadowConsent, required this.policyBlocked, this.policyReason, this.thread});
  factory _ThreadProposalCardEntity.fromJson(Map<String, dynamic> json) => _$ThreadProposalCardEntityFromJson(json);

@override final  ThreadProposalEntity proposal;
@override final  ThreadUserSummary recipient;
@override final  String shadowConsent;
@override final  bool policyBlocked;
@override final  String? policyReason;
@override final  ThreadEntity? thread;

/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadProposalCardEntityCopyWith<_ThreadProposalCardEntity> get copyWith => __$ThreadProposalCardEntityCopyWithImpl<_ThreadProposalCardEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadProposalCardEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadProposalCardEntity&&(identical(other.proposal, proposal) || other.proposal == proposal)&&(identical(other.recipient, recipient) || other.recipient == recipient)&&(identical(other.shadowConsent, shadowConsent) || other.shadowConsent == shadowConsent)&&(identical(other.policyBlocked, policyBlocked) || other.policyBlocked == policyBlocked)&&(identical(other.policyReason, policyReason) || other.policyReason == policyReason)&&(identical(other.thread, thread) || other.thread == thread));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,proposal,recipient,shadowConsent,policyBlocked,policyReason,thread);
}

@override
String toString() {
    return 'ThreadProposalCardEntity(proposal: $proposal, recipient: $recipient, shadowConsent: $shadowConsent, policyBlocked: $policyBlocked, policyReason: $policyReason, thread: $thread)';
}


}

/// @nodoc
abstract mixin class _$ThreadProposalCardEntityCopyWith<$Res> implements $ThreadProposalCardEntityCopyWith<$Res> {
  factory _$ThreadProposalCardEntityCopyWith(_ThreadProposalCardEntity value, $Res Function(_ThreadProposalCardEntity) _then) = __$ThreadProposalCardEntityCopyWithImpl;
@override @useResult
$Res call({
 ThreadProposalEntity proposal, ThreadUserSummary recipient, String shadowConsent, bool policyBlocked, String? policyReason, ThreadEntity? thread
});


@override $ThreadProposalEntityCopyWith<$Res> get proposal;@override $ThreadUserSummaryCopyWith<$Res> get recipient;@override $ThreadEntityCopyWith<$Res>? get thread;

}
/// @nodoc
class __$ThreadProposalCardEntityCopyWithImpl<$Res>
    implements _$ThreadProposalCardEntityCopyWith<$Res> {
  __$ThreadProposalCardEntityCopyWithImpl(this._self, this._then);

  final _ThreadProposalCardEntity _self;
  final $Res Function(_ThreadProposalCardEntity) _then;

/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? proposal = null,Object? recipient = null,Object? shadowConsent = null,Object? policyBlocked = null,Object? policyReason = freezed,Object? thread = freezed,}) {
  return _then(_ThreadProposalCardEntity(
proposal: null == proposal ? _self.proposal : proposal // ignore: cast_nullable_to_non_nullable
as ThreadProposalEntity,recipient: null == recipient ? _self.recipient : recipient // ignore: cast_nullable_to_non_nullable
as ThreadUserSummary,shadowConsent: null == shadowConsent ? _self.shadowConsent : shadowConsent // ignore: cast_nullable_to_non_nullable
as String,policyBlocked: null == policyBlocked ? _self.policyBlocked : policyBlocked // ignore: cast_nullable_to_non_nullable
as bool,policyReason: freezed == policyReason ? _self.policyReason : policyReason // ignore: cast_nullable_to_non_nullable
as String?,thread: freezed == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity?,
  ));
}

/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadProposalEntityCopyWith<$Res> get proposal {

  return $ThreadProposalEntityCopyWith<$Res>(_self.proposal, (value) {
    return _then(_self.copyWith(proposal: value));
  });
}/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadUserSummaryCopyWith<$Res> get recipient {

  return $ThreadUserSummaryCopyWith<$Res>(_self.recipient, (value) {
    return _then(_self.copyWith(recipient: value));
  });
}/// Create a copy of ThreadProposalCardEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res>? get thread {
    if (_self.thread == null) {
    return null;
  }

  return $ThreadEntityCopyWith<$Res>(_self.thread!, (value) {
    return _then(_self.copyWith(thread: value));
  });
}
}


/// @nodoc
mixin _$ThreadProposalSendResult {

 ThreadProposalEntity get proposal; ThreadEntity get thread; ThreadMessageEntity get message;
/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadProposalSendResultCopyWith<ThreadProposalSendResult> get copyWith => _$ThreadProposalSendResultCopyWithImpl<ThreadProposalSendResult>(this as ThreadProposalSendResult, _$identity);

  /// Serializes this ThreadProposalSendResult to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadProposalSendResult;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadProposalSendResult&&(identical(other.proposal, _this.proposal) || other.proposal == _this.proposal)&&(identical(other.thread, _this.thread) || other.thread == _this.thread)&&(identical(other.message, _this.message) || other.message == _this.message));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadProposalSendResult;
  return Object.hash(runtimeType,_this.proposal,_this.thread,_this.message);
}

@override
String toString() {
  final _this = this as ThreadProposalSendResult;
  return 'ThreadProposalSendResult(proposal: ${_this.proposal}, thread: ${_this.thread}, message: ${_this.message})';
}


}

/// @nodoc
abstract mixin class $ThreadProposalSendResultCopyWith<$Res>  {
  factory $ThreadProposalSendResultCopyWith(ThreadProposalSendResult value, $Res Function(ThreadProposalSendResult) _then) = _$ThreadProposalSendResultCopyWithImpl;
@useResult
$Res call({
 ThreadProposalEntity proposal, ThreadEntity thread, ThreadMessageEntity message
});


$ThreadProposalEntityCopyWith<$Res> get proposal;$ThreadEntityCopyWith<$Res> get thread;$ThreadMessageEntityCopyWith<$Res> get message;

}
/// @nodoc
class _$ThreadProposalSendResultCopyWithImpl<$Res>
    implements $ThreadProposalSendResultCopyWith<$Res> {
  _$ThreadProposalSendResultCopyWithImpl(this._self, this._then);

  final ThreadProposalSendResult _self;
  final $Res Function(ThreadProposalSendResult) _then;

/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? proposal = null,Object? thread = null,Object? message = null,}) {
  return _then(ThreadProposalSendResult(
proposal: null == proposal ? _self.proposal : proposal // ignore: cast_nullable_to_non_nullable
as ThreadProposalEntity,thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessageEntity,
  ));
}
/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadProposalEntityCopyWith<$Res> get proposal {

  return $ThreadProposalEntityCopyWith<$Res>(_self.proposal, (value) {
    return _then(_self.copyWith(proposal: value));
  });
}/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {

  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageEntityCopyWith<$Res> get message {

  return $ThreadMessageEntityCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadProposalSendResult].
extension ThreadProposalSendResultPatterns on ThreadProposalSendResult {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadProposalSendResult value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadProposalSendResult() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadProposalSendResult value)  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalSendResult():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadProposalSendResult value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadProposalSendResult() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadProposalEntity proposal,  ThreadEntity thread,  ThreadMessageEntity message)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadProposalSendResult() when $default != null:
return $default(_that.proposal,_that.thread,_that.message);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadProposalEntity proposal,  ThreadEntity thread,  ThreadMessageEntity message)  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalSendResult():
return $default(_that.proposal,_that.thread,_that.message);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadProposalEntity proposal,  ThreadEntity thread,  ThreadMessageEntity message)?  $default,) {final _that = this;
switch (_that) {
case _ThreadProposalSendResult() when $default != null:
return $default(_that.proposal,_that.thread,_that.message);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadProposalSendResult implements ThreadProposalSendResult {
  const _ThreadProposalSendResult({required this.proposal, required this.thread, required this.message});
  factory _ThreadProposalSendResult.fromJson(Map<String, dynamic> json) => _$ThreadProposalSendResultFromJson(json);

@override final  ThreadProposalEntity proposal;
@override final  ThreadEntity thread;
@override final  ThreadMessageEntity message;

/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadProposalSendResultCopyWith<_ThreadProposalSendResult> get copyWith => __$ThreadProposalSendResultCopyWithImpl<_ThreadProposalSendResult>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadProposalSendResultToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadProposalSendResult&&(identical(other.proposal, proposal) || other.proposal == proposal)&&(identical(other.thread, thread) || other.thread == thread)&&(identical(other.message, message) || other.message == message));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,proposal,thread,message);
}

@override
String toString() {
    return 'ThreadProposalSendResult(proposal: $proposal, thread: $thread, message: $message)';
}


}

/// @nodoc
abstract mixin class _$ThreadProposalSendResultCopyWith<$Res> implements $ThreadProposalSendResultCopyWith<$Res> {
  factory _$ThreadProposalSendResultCopyWith(_ThreadProposalSendResult value, $Res Function(_ThreadProposalSendResult) _then) = __$ThreadProposalSendResultCopyWithImpl;
@override @useResult
$Res call({
 ThreadProposalEntity proposal, ThreadEntity thread, ThreadMessageEntity message
});


@override $ThreadProposalEntityCopyWith<$Res> get proposal;@override $ThreadEntityCopyWith<$Res> get thread;@override $ThreadMessageEntityCopyWith<$Res> get message;

}
/// @nodoc
class __$ThreadProposalSendResultCopyWithImpl<$Res>
    implements _$ThreadProposalSendResultCopyWith<$Res> {
  __$ThreadProposalSendResultCopyWithImpl(this._self, this._then);

  final _ThreadProposalSendResult _self;
  final $Res Function(_ThreadProposalSendResult) _then;

/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? proposal = null,Object? thread = null,Object? message = null,}) {
  return _then(_ThreadProposalSendResult(
proposal: null == proposal ? _self.proposal : proposal // ignore: cast_nullable_to_non_nullable
as ThreadProposalEntity,thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessageEntity,
  ));
}

/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadProposalEntityCopyWith<$Res> get proposal {

  return $ThreadProposalEntityCopyWith<$Res>(_self.proposal, (value) {
    return _then(_self.copyWith(proposal: value));
  });
}/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {

  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}/// Create a copy of ThreadProposalSendResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageEntityCopyWith<$Res> get message {

  return $ThreadMessageEntityCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}
}


/// @nodoc
mixin _$ThreadDetailEntity {

 ThreadEntity get thread; List<ThreadParticipantEntity> get participants; List<ThreadUserSummary> get users; List<ThreadShadow> get shadows; List<ThreadProposalCardEntity> get proposals;
/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadDetailEntityCopyWith<ThreadDetailEntity> get copyWith => _$ThreadDetailEntityCopyWithImpl<ThreadDetailEntity>(this as ThreadDetailEntity, _$identity);

  /// Serializes this ThreadDetailEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadDetailEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadDetailEntity&&(identical(other.thread, _this.thread) || other.thread == _this.thread)&&const DeepCollectionEquality().equals(other.participants, _this.participants)&&const DeepCollectionEquality().equals(other.users, _this.users)&&const DeepCollectionEquality().equals(other.shadows, _this.shadows)&&const DeepCollectionEquality().equals(other.proposals, _this.proposals));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadDetailEntity;
  return Object.hash(runtimeType,_this.thread,const DeepCollectionEquality().hash(_this.participants),const DeepCollectionEquality().hash(_this.users),const DeepCollectionEquality().hash(_this.shadows),const DeepCollectionEquality().hash(_this.proposals));
}

@override
String toString() {
  final _this = this as ThreadDetailEntity;
  return 'ThreadDetailEntity(thread: ${_this.thread}, participants: ${_this.participants}, users: ${_this.users}, shadows: ${_this.shadows}, proposals: ${_this.proposals})';
}


}

/// @nodoc
abstract mixin class $ThreadDetailEntityCopyWith<$Res>  {
  factory $ThreadDetailEntityCopyWith(ThreadDetailEntity value, $Res Function(ThreadDetailEntity) _then) = _$ThreadDetailEntityCopyWithImpl;
@useResult
$Res call({
 ThreadEntity thread, List<ThreadParticipantEntity> participants, List<ThreadUserSummary> users, List<ThreadShadow> shadows, List<ThreadProposalCardEntity> proposals
});


$ThreadEntityCopyWith<$Res> get thread;

}
/// @nodoc
class _$ThreadDetailEntityCopyWithImpl<$Res>
    implements $ThreadDetailEntityCopyWith<$Res> {
  _$ThreadDetailEntityCopyWithImpl(this._self, this._then);

  final ThreadDetailEntity _self;
  final $Res Function(ThreadDetailEntity) _then;

/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? thread = null,Object? participants = null,Object? users = null,Object? shadows = null,Object? proposals = null,}) {
  return _then(ThreadDetailEntity(
thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,participants: null == participants ? _self.participants : participants // ignore: cast_nullable_to_non_nullable
as List<ThreadParticipantEntity>,users: null == users ? _self.users : users // ignore: cast_nullable_to_non_nullable
as List<ThreadUserSummary>,shadows: null == shadows ? _self.shadows : shadows // ignore: cast_nullable_to_non_nullable
as List<ThreadShadow>,proposals: null == proposals ? _self.proposals : proposals // ignore: cast_nullable_to_non_nullable
as List<ThreadProposalCardEntity>,
  ));
}
/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {

  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadDetailEntity].
extension ThreadDetailEntityPatterns on ThreadDetailEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadDetailEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadDetailEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadDetailEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadDetailEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadDetailEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadDetailEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadEntity thread,  List<ThreadParticipantEntity> participants,  List<ThreadUserSummary> users,  List<ThreadShadow> shadows,  List<ThreadProposalCardEntity> proposals)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadDetailEntity() when $default != null:
return $default(_that.thread,_that.participants,_that.users,_that.shadows,_that.proposals);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadEntity thread,  List<ThreadParticipantEntity> participants,  List<ThreadUserSummary> users,  List<ThreadShadow> shadows,  List<ThreadProposalCardEntity> proposals)  $default,) {final _that = this;
switch (_that) {
case _ThreadDetailEntity():
return $default(_that.thread,_that.participants,_that.users,_that.shadows,_that.proposals);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadEntity thread,  List<ThreadParticipantEntity> participants,  List<ThreadUserSummary> users,  List<ThreadShadow> shadows,  List<ThreadProposalCardEntity> proposals)?  $default,) {final _that = this;
switch (_that) {
case _ThreadDetailEntity() when $default != null:
return $default(_that.thread,_that.participants,_that.users,_that.shadows,_that.proposals);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadDetailEntity implements ThreadDetailEntity {
  const _ThreadDetailEntity({required this.thread, required  List<ThreadParticipantEntity> participants, required  List<ThreadUserSummary> users, required  List<ThreadShadow> shadows,  List<ThreadProposalCardEntity> proposals = const <ThreadProposalCardEntity>[]}): _participants = participants,_users = users,_shadows = shadows,_proposals = proposals;
  factory _ThreadDetailEntity.fromJson(Map<String, dynamic> json) => _$ThreadDetailEntityFromJson(json);

@override final  ThreadEntity thread;
 final  List<ThreadParticipantEntity> _participants;
@override List<ThreadParticipantEntity> get participants {
  if (_participants is EqualUnmodifiableListView) return _participants;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_participants);
}

 final  List<ThreadUserSummary> _users;
@override List<ThreadUserSummary> get users {
  if (_users is EqualUnmodifiableListView) return _users;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_users);
}

 final  List<ThreadShadow> _shadows;
@override List<ThreadShadow> get shadows {
  if (_shadows is EqualUnmodifiableListView) return _shadows;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_shadows);
}

 final  List<ThreadProposalCardEntity> _proposals;
@override@JsonKey() List<ThreadProposalCardEntity> get proposals {
  if (_proposals is EqualUnmodifiableListView) return _proposals;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_proposals);
}


/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadDetailEntityCopyWith<_ThreadDetailEntity> get copyWith => __$ThreadDetailEntityCopyWithImpl<_ThreadDetailEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadDetailEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadDetailEntity&&(identical(other.thread, thread) || other.thread == thread)&&const DeepCollectionEquality().equals(other.participants, _participants)&&const DeepCollectionEquality().equals(other.users, _users)&&const DeepCollectionEquality().equals(other.shadows, _shadows)&&const DeepCollectionEquality().equals(other.proposals, _proposals));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,thread,const DeepCollectionEquality().hash(_participants),const DeepCollectionEquality().hash(_users),const DeepCollectionEquality().hash(_shadows),const DeepCollectionEquality().hash(_proposals));
}

@override
String toString() {
    return 'ThreadDetailEntity(thread: $thread, participants: $participants, users: $users, shadows: $shadows, proposals: $proposals)';
}


}

/// @nodoc
abstract mixin class _$ThreadDetailEntityCopyWith<$Res> implements $ThreadDetailEntityCopyWith<$Res> {
  factory _$ThreadDetailEntityCopyWith(_ThreadDetailEntity value, $Res Function(_ThreadDetailEntity) _then) = __$ThreadDetailEntityCopyWithImpl;
@override @useResult
$Res call({
 ThreadEntity thread, List<ThreadParticipantEntity> participants, List<ThreadUserSummary> users, List<ThreadShadow> shadows, List<ThreadProposalCardEntity> proposals
});


@override $ThreadEntityCopyWith<$Res> get thread;

}
/// @nodoc
class __$ThreadDetailEntityCopyWithImpl<$Res>
    implements _$ThreadDetailEntityCopyWith<$Res> {
  __$ThreadDetailEntityCopyWithImpl(this._self, this._then);

  final _ThreadDetailEntity _self;
  final $Res Function(_ThreadDetailEntity) _then;

/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? thread = null,Object? participants = null,Object? users = null,Object? shadows = null,Object? proposals = null,}) {
  return _then(_ThreadDetailEntity(
thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,participants: null == participants ? _self._participants : participants // ignore: cast_nullable_to_non_nullable
as List<ThreadParticipantEntity>,users: null == users ? _self._users : users // ignore: cast_nullable_to_non_nullable
as List<ThreadUserSummary>,shadows: null == shadows ? _self._shadows : shadows // ignore: cast_nullable_to_non_nullable
as List<ThreadShadow>,proposals: null == proposals ? _self._proposals : proposals // ignore: cast_nullable_to_non_nullable
as List<ThreadProposalCardEntity>,
  ));
}

/// Create a copy of ThreadDetailEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {

  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}
}


/// @nodoc
mixin _$ThreadMessageEntity {

 String get id; String get threadId; String get senderType; String? get senderUserId; String? get senderShadowId; String get body; String get disclosureLabel; String get status; String? get memoryOutcome; DateTime get createdAt;
/// Create a copy of ThreadMessageEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadMessageEntityCopyWith<ThreadMessageEntity> get copyWith => _$ThreadMessageEntityCopyWithImpl<ThreadMessageEntity>(this as ThreadMessageEntity, _$identity);

  /// Serializes this ThreadMessageEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadMessageEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadMessageEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.senderType, _this.senderType) || other.senderType == _this.senderType)&&(identical(other.senderUserId, _this.senderUserId) || other.senderUserId == _this.senderUserId)&&(identical(other.senderShadowId, _this.senderShadowId) || other.senderShadowId == _this.senderShadowId)&&(identical(other.body, _this.body) || other.body == _this.body)&&(identical(other.disclosureLabel, _this.disclosureLabel) || other.disclosureLabel == _this.disclosureLabel)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.memoryOutcome, _this.memoryOutcome) || other.memoryOutcome == _this.memoryOutcome)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadMessageEntity;
  return Object.hash(runtimeType,_this.id,_this.threadId,_this.senderType,_this.senderUserId,_this.senderShadowId,_this.body,_this.disclosureLabel,_this.status,_this.memoryOutcome,_this.createdAt);
}

@override
String toString() {
  final _this = this as ThreadMessageEntity;
  return 'ThreadMessageEntity(id: ${_this.id}, threadId: ${_this.threadId}, senderType: ${_this.senderType}, senderUserId: ${_this.senderUserId}, senderShadowId: ${_this.senderShadowId}, body: ${_this.body}, disclosureLabel: ${_this.disclosureLabel}, status: ${_this.status}, memoryOutcome: ${_this.memoryOutcome}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $ThreadMessageEntityCopyWith<$Res>  {
  factory $ThreadMessageEntityCopyWith(ThreadMessageEntity value, $Res Function(ThreadMessageEntity) _then) = _$ThreadMessageEntityCopyWithImpl;
@useResult
$Res call({
 String id, String threadId, String senderType, String? senderUserId, String? senderShadowId, String body, String disclosureLabel, String status, String? memoryOutcome, DateTime createdAt
});




}
/// @nodoc
class _$ThreadMessageEntityCopyWithImpl<$Res>
    implements $ThreadMessageEntityCopyWith<$Res> {
  _$ThreadMessageEntityCopyWithImpl(this._self, this._then);

  final ThreadMessageEntity _self;
  final $Res Function(ThreadMessageEntity) _then;

/// Create a copy of ThreadMessageEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? threadId = null,Object? senderType = null,Object? senderUserId = freezed,Object? senderShadowId = freezed,Object? body = null,Object? disclosureLabel = null,Object? status = null,Object? memoryOutcome = freezed,Object? createdAt = null,}) {
  return _then(ThreadMessageEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,senderType: null == senderType ? _self.senderType : senderType // ignore: cast_nullable_to_non_nullable
as String,senderUserId: freezed == senderUserId ? _self.senderUserId : senderUserId // ignore: cast_nullable_to_non_nullable
as String?,senderShadowId: freezed == senderShadowId ? _self.senderShadowId : senderShadowId // ignore: cast_nullable_to_non_nullable
as String?,body: null == body ? _self.body : body // ignore: cast_nullable_to_non_nullable
as String,disclosureLabel: null == disclosureLabel ? _self.disclosureLabel : disclosureLabel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,memoryOutcome: freezed == memoryOutcome ? _self.memoryOutcome : memoryOutcome // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadMessageEntity].
extension ThreadMessageEntityPatterns on ThreadMessageEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadMessageEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadMessageEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadMessageEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadMessageEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  String? memoryOutcome,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadMessageEntity() when $default != null:
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.memoryOutcome,_that.createdAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  String? memoryOutcome,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageEntity():
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.memoryOutcome,_that.createdAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  String? memoryOutcome,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageEntity() when $default != null:
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.memoryOutcome,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadMessageEntity implements ThreadMessageEntity {
  const _ThreadMessageEntity({required this.id, required this.threadId, required this.senderType, this.senderUserId, this.senderShadowId, required this.body, required this.disclosureLabel, required this.status, this.memoryOutcome, required this.createdAt});
  factory _ThreadMessageEntity.fromJson(Map<String, dynamic> json) => _$ThreadMessageEntityFromJson(json);

@override final  String id;
@override final  String threadId;
@override final  String senderType;
@override final  String? senderUserId;
@override final  String? senderShadowId;
@override final  String body;
@override final  String disclosureLabel;
@override final  String status;
@override final  String? memoryOutcome;
@override final  DateTime createdAt;

/// Create a copy of ThreadMessageEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadMessageEntityCopyWith<_ThreadMessageEntity> get copyWith => __$ThreadMessageEntityCopyWithImpl<_ThreadMessageEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadMessageEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadMessageEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.senderType, senderType) || other.senderType == senderType)&&(identical(other.senderUserId, senderUserId) || other.senderUserId == senderUserId)&&(identical(other.senderShadowId, senderShadowId) || other.senderShadowId == senderShadowId)&&(identical(other.body, body) || other.body == body)&&(identical(other.disclosureLabel, disclosureLabel) || other.disclosureLabel == disclosureLabel)&&(identical(other.status, status) || other.status == status)&&(identical(other.memoryOutcome, memoryOutcome) || other.memoryOutcome == memoryOutcome)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,threadId,senderType,senderUserId,senderShadowId,body,disclosureLabel,status,memoryOutcome,createdAt);
}

@override
String toString() {
    return 'ThreadMessageEntity(id: $id, threadId: $threadId, senderType: $senderType, senderUserId: $senderUserId, senderShadowId: $senderShadowId, body: $body, disclosureLabel: $disclosureLabel, status: $status, memoryOutcome: $memoryOutcome, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadMessageEntityCopyWith<$Res> implements $ThreadMessageEntityCopyWith<$Res> {
  factory _$ThreadMessageEntityCopyWith(_ThreadMessageEntity value, $Res Function(_ThreadMessageEntity) _then) = __$ThreadMessageEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String threadId, String senderType, String? senderUserId, String? senderShadowId, String body, String disclosureLabel, String status, String? memoryOutcome, DateTime createdAt
});




}
/// @nodoc
class __$ThreadMessageEntityCopyWithImpl<$Res>
    implements _$ThreadMessageEntityCopyWith<$Res> {
  __$ThreadMessageEntityCopyWithImpl(this._self, this._then);

  final _ThreadMessageEntity _self;
  final $Res Function(_ThreadMessageEntity) _then;

/// Create a copy of ThreadMessageEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? threadId = null,Object? senderType = null,Object? senderUserId = freezed,Object? senderShadowId = freezed,Object? body = null,Object? disclosureLabel = null,Object? status = null,Object? memoryOutcome = freezed,Object? createdAt = null,}) {
  return _then(_ThreadMessageEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,senderType: null == senderType ? _self.senderType : senderType // ignore: cast_nullable_to_non_nullable
as String,senderUserId: freezed == senderUserId ? _self.senderUserId : senderUserId // ignore: cast_nullable_to_non_nullable
as String?,senderShadowId: freezed == senderShadowId ? _self.senderShadowId : senderShadowId // ignore: cast_nullable_to_non_nullable
as String?,body: null == body ? _self.body : body // ignore: cast_nullable_to_non_nullable
as String,disclosureLabel: null == disclosureLabel ? _self.disclosureLabel : disclosureLabel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,memoryOutcome: freezed == memoryOutcome ? _self.memoryOutcome : memoryOutcome // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadMessageHold {

 String get id; String get messageId; String get category; double? get severity; String get reason; String get status; DateTime? get reviewedAt; DateTime get createdAt;
/// Create a copy of ThreadMessageHold
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadMessageHoldCopyWith<ThreadMessageHold> get copyWith => _$ThreadMessageHoldCopyWithImpl<ThreadMessageHold>(this as ThreadMessageHold, _$identity);

  /// Serializes this ThreadMessageHold to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadMessageHold;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadMessageHold&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.messageId, _this.messageId) || other.messageId == _this.messageId)&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.severity, _this.severity) || other.severity == _this.severity)&&(identical(other.reason, _this.reason) || other.reason == _this.reason)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.reviewedAt, _this.reviewedAt) || other.reviewedAt == _this.reviewedAt)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadMessageHold;
  return Object.hash(runtimeType,_this.id,_this.messageId,_this.category,_this.severity,_this.reason,_this.status,_this.reviewedAt,_this.createdAt);
}

@override
String toString() {
  final _this = this as ThreadMessageHold;
  return 'ThreadMessageHold(id: ${_this.id}, messageId: ${_this.messageId}, category: ${_this.category}, severity: ${_this.severity}, reason: ${_this.reason}, status: ${_this.status}, reviewedAt: ${_this.reviewedAt}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $ThreadMessageHoldCopyWith<$Res>  {
  factory $ThreadMessageHoldCopyWith(ThreadMessageHold value, $Res Function(ThreadMessageHold) _then) = _$ThreadMessageHoldCopyWithImpl;
@useResult
$Res call({
 String id, String messageId, String category, double? severity, String reason, String status, DateTime? reviewedAt, DateTime createdAt
});




}
/// @nodoc
class _$ThreadMessageHoldCopyWithImpl<$Res>
    implements $ThreadMessageHoldCopyWith<$Res> {
  _$ThreadMessageHoldCopyWithImpl(this._self, this._then);

  final ThreadMessageHold _self;
  final $Res Function(ThreadMessageHold) _then;

/// Create a copy of ThreadMessageHold
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? messageId = null,Object? category = null,Object? severity = freezed,Object? reason = null,Object? status = null,Object? reviewedAt = freezed,Object? createdAt = null,}) {
  return _then(ThreadMessageHold(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,messageId: null == messageId ? _self.messageId : messageId // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,severity: freezed == severity ? _self.severity : severity // ignore: cast_nullable_to_non_nullable
as double?,reason: null == reason ? _self.reason : reason // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,reviewedAt: freezed == reviewedAt ? _self.reviewedAt : reviewedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadMessageHold].
extension ThreadMessageHoldPatterns on ThreadMessageHold {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadMessageHold value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadMessageHold() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadMessageHold value)  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageHold():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadMessageHold value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageHold() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String messageId,  String category,  double? severity,  String reason,  String status,  DateTime? reviewedAt,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadMessageHold() when $default != null:
return $default(_that.id,_that.messageId,_that.category,_that.severity,_that.reason,_that.status,_that.reviewedAt,_that.createdAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String messageId,  String category,  double? severity,  String reason,  String status,  DateTime? reviewedAt,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageHold():
return $default(_that.id,_that.messageId,_that.category,_that.severity,_that.reason,_that.status,_that.reviewedAt,_that.createdAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String messageId,  String category,  double? severity,  String reason,  String status,  DateTime? reviewedAt,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageHold() when $default != null:
return $default(_that.id,_that.messageId,_that.category,_that.severity,_that.reason,_that.status,_that.reviewedAt,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadMessageHold implements ThreadMessageHold {
  const _ThreadMessageHold({required this.id, required this.messageId, required this.category, this.severity, required this.reason, required this.status, this.reviewedAt, required this.createdAt});
  factory _ThreadMessageHold.fromJson(Map<String, dynamic> json) => _$ThreadMessageHoldFromJson(json);

@override final  String id;
@override final  String messageId;
@override final  String category;
@override final  double? severity;
@override final  String reason;
@override final  String status;
@override final  DateTime? reviewedAt;
@override final  DateTime createdAt;

/// Create a copy of ThreadMessageHold
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadMessageHoldCopyWith<_ThreadMessageHold> get copyWith => __$ThreadMessageHoldCopyWithImpl<_ThreadMessageHold>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadMessageHoldToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadMessageHold&&(identical(other.id, id) || other.id == id)&&(identical(other.messageId, messageId) || other.messageId == messageId)&&(identical(other.category, category) || other.category == category)&&(identical(other.severity, severity) || other.severity == severity)&&(identical(other.reason, reason) || other.reason == reason)&&(identical(other.status, status) || other.status == status)&&(identical(other.reviewedAt, reviewedAt) || other.reviewedAt == reviewedAt)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,messageId,category,severity,reason,status,reviewedAt,createdAt);
}

@override
String toString() {
    return 'ThreadMessageHold(id: $id, messageId: $messageId, category: $category, severity: $severity, reason: $reason, status: $status, reviewedAt: $reviewedAt, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadMessageHoldCopyWith<$Res> implements $ThreadMessageHoldCopyWith<$Res> {
  factory _$ThreadMessageHoldCopyWith(_ThreadMessageHold value, $Res Function(_ThreadMessageHold) _then) = __$ThreadMessageHoldCopyWithImpl;
@override @useResult
$Res call({
 String id, String messageId, String category, double? severity, String reason, String status, DateTime? reviewedAt, DateTime createdAt
});




}
/// @nodoc
class __$ThreadMessageHoldCopyWithImpl<$Res>
    implements _$ThreadMessageHoldCopyWith<$Res> {
  __$ThreadMessageHoldCopyWithImpl(this._self, this._then);

  final _ThreadMessageHold _self;
  final $Res Function(_ThreadMessageHold) _then;

/// Create a copy of ThreadMessageHold
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? messageId = null,Object? category = null,Object? severity = freezed,Object? reason = null,Object? status = null,Object? reviewedAt = freezed,Object? createdAt = null,}) {
  return _then(_ThreadMessageHold(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,messageId: null == messageId ? _self.messageId : messageId // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,severity: freezed == severity ? _self.severity : severity // ignore: cast_nullable_to_non_nullable
as double?,reason: null == reason ? _self.reason : reason // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,reviewedAt: freezed == reviewedAt ? _self.reviewedAt : reviewedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadMessageItem {

 ThreadMessageEntity get message; ThreadMessageHold? get hold;
/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadMessageItemCopyWith<ThreadMessageItem> get copyWith => _$ThreadMessageItemCopyWithImpl<ThreadMessageItem>(this as ThreadMessageItem, _$identity);

  /// Serializes this ThreadMessageItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadMessageItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadMessageItem&&(identical(other.message, _this.message) || other.message == _this.message)&&(identical(other.hold, _this.hold) || other.hold == _this.hold));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadMessageItem;
  return Object.hash(runtimeType,_this.message,_this.hold);
}

@override
String toString() {
  final _this = this as ThreadMessageItem;
  return 'ThreadMessageItem(message: ${_this.message}, hold: ${_this.hold})';
}


}

/// @nodoc
abstract mixin class $ThreadMessageItemCopyWith<$Res>  {
  factory $ThreadMessageItemCopyWith(ThreadMessageItem value, $Res Function(ThreadMessageItem) _then) = _$ThreadMessageItemCopyWithImpl;
@useResult
$Res call({
 ThreadMessageEntity message, ThreadMessageHold? hold
});


$ThreadMessageEntityCopyWith<$Res> get message;$ThreadMessageHoldCopyWith<$Res>? get hold;

}
/// @nodoc
class _$ThreadMessageItemCopyWithImpl<$Res>
    implements $ThreadMessageItemCopyWith<$Res> {
  _$ThreadMessageItemCopyWithImpl(this._self, this._then);

  final ThreadMessageItem _self;
  final $Res Function(ThreadMessageItem) _then;

/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? message = null,Object? hold = freezed,}) {
  return _then(ThreadMessageItem(
message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessageEntity,hold: freezed == hold ? _self.hold : hold // ignore: cast_nullable_to_non_nullable
as ThreadMessageHold?,
  ));
}
/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageEntityCopyWith<$Res> get message {

  return $ThreadMessageEntityCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageHoldCopyWith<$Res>? get hold {
    if (_self.hold == null) {
    return null;
  }

  return $ThreadMessageHoldCopyWith<$Res>(_self.hold!, (value) {
    return _then(_self.copyWith(hold: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadMessageItem].
extension ThreadMessageItemPatterns on ThreadMessageItem {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadMessageItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadMessageItem() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadMessageItem value)  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageItem():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadMessageItem value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadMessageItem() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadMessageEntity message,  ThreadMessageHold? hold)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadMessageItem() when $default != null:
return $default(_that.message,_that.hold);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadMessageEntity message,  ThreadMessageHold? hold)  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageItem():
return $default(_that.message,_that.hold);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadMessageEntity message,  ThreadMessageHold? hold)?  $default,) {final _that = this;
switch (_that) {
case _ThreadMessageItem() when $default != null:
return $default(_that.message,_that.hold);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadMessageItem implements ThreadMessageItem {
  const _ThreadMessageItem({required this.message, this.hold});
  factory _ThreadMessageItem.fromJson(Map<String, dynamic> json) => _$ThreadMessageItemFromJson(json);

@override final  ThreadMessageEntity message;
@override final  ThreadMessageHold? hold;

/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadMessageItemCopyWith<_ThreadMessageItem> get copyWith => __$ThreadMessageItemCopyWithImpl<_ThreadMessageItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadMessageItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadMessageItem&&(identical(other.message, message) || other.message == message)&&(identical(other.hold, hold) || other.hold == hold));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,message,hold);
}

@override
String toString() {
    return 'ThreadMessageItem(message: $message, hold: $hold)';
}


}

/// @nodoc
abstract mixin class _$ThreadMessageItemCopyWith<$Res> implements $ThreadMessageItemCopyWith<$Res> {
  factory _$ThreadMessageItemCopyWith(_ThreadMessageItem value, $Res Function(_ThreadMessageItem) _then) = __$ThreadMessageItemCopyWithImpl;
@override @useResult
$Res call({
 ThreadMessageEntity message, ThreadMessageHold? hold
});


@override $ThreadMessageEntityCopyWith<$Res> get message;@override $ThreadMessageHoldCopyWith<$Res>? get hold;

}
/// @nodoc
class __$ThreadMessageItemCopyWithImpl<$Res>
    implements _$ThreadMessageItemCopyWith<$Res> {
  __$ThreadMessageItemCopyWithImpl(this._self, this._then);

  final _ThreadMessageItem _self;
  final $Res Function(_ThreadMessageItem) _then;

/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? message = null,Object? hold = freezed,}) {
  return _then(_ThreadMessageItem(
message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessageEntity,hold: freezed == hold ? _self.hold : hold // ignore: cast_nullable_to_non_nullable
as ThreadMessageHold?,
  ));
}

/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageEntityCopyWith<$Res> get message {

  return $ThreadMessageEntityCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}/// Create a copy of ThreadMessageItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageHoldCopyWith<$Res>? get hold {
    if (_self.hold == null) {
    return null;
  }

  return $ThreadMessageHoldCopyWith<$Res>(_self.hold!, (value) {
    return _then(_self.copyWith(hold: value));
  });
}
}


/// @nodoc
mixin _$ThreadMessagePage {

 List<ThreadMessageItem> get items; String? get nextCursor;
/// Create a copy of ThreadMessagePage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadMessagePageCopyWith<ThreadMessagePage> get copyWith => _$ThreadMessagePageCopyWithImpl<ThreadMessagePage>(this as ThreadMessagePage, _$identity);

  /// Serializes this ThreadMessagePage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadMessagePage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadMessagePage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadMessagePage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ThreadMessagePage;
  return 'ThreadMessagePage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ThreadMessagePageCopyWith<$Res>  {
  factory $ThreadMessagePageCopyWith(ThreadMessagePage value, $Res Function(ThreadMessagePage) _then) = _$ThreadMessagePageCopyWithImpl;
@useResult
$Res call({
 List<ThreadMessageItem> items, String? nextCursor
});




}
/// @nodoc
class _$ThreadMessagePageCopyWithImpl<$Res>
    implements $ThreadMessagePageCopyWith<$Res> {
  _$ThreadMessagePageCopyWithImpl(this._self, this._then);

  final ThreadMessagePage _self;
  final $Res Function(ThreadMessagePage) _then;

/// Create a copy of ThreadMessagePage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ThreadMessagePage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadMessageItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadMessagePage].
extension ThreadMessagePagePatterns on ThreadMessagePage {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadMessagePage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadMessagePage() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadMessagePage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadMessagePage():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadMessagePage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadMessagePage() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ThreadMessageItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadMessagePage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ThreadMessageItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ThreadMessagePage():
return $default(_that.items,_that.nextCursor);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ThreadMessageItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ThreadMessagePage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadMessagePage implements ThreadMessagePage {
  const _ThreadMessagePage({required  List<ThreadMessageItem> items, this.nextCursor}): _items = items;
  factory _ThreadMessagePage.fromJson(Map<String, dynamic> json) => _$ThreadMessagePageFromJson(json);

 final  List<ThreadMessageItem> _items;
@override List<ThreadMessageItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ThreadMessagePage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadMessagePageCopyWith<_ThreadMessagePage> get copyWith => __$ThreadMessagePageCopyWithImpl<_ThreadMessagePage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadMessagePageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadMessagePage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ThreadMessagePage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ThreadMessagePageCopyWith<$Res> implements $ThreadMessagePageCopyWith<$Res> {
  factory _$ThreadMessagePageCopyWith(_ThreadMessagePage value, $Res Function(_ThreadMessagePage) _then) = __$ThreadMessagePageCopyWithImpl;
@override @useResult
$Res call({
 List<ThreadMessageItem> items, String? nextCursor
});




}
/// @nodoc
class __$ThreadMessagePageCopyWithImpl<$Res>
    implements _$ThreadMessagePageCopyWith<$Res> {
  __$ThreadMessagePageCopyWithImpl(this._self, this._then);

  final _ThreadMessagePage _self;
  final $Res Function(_ThreadMessagePage) _then;

/// Create a copy of ThreadMessagePage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ThreadMessagePage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadMessageItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$ThreadApproval {

 String get id; String get actionId; String get ownerUserId; String get status; String? get note; DateTime get createdAt; DateTime get expiresAt; DateTime? get decidedAt;
/// Create a copy of ThreadApproval
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadApprovalCopyWith<ThreadApproval> get copyWith => _$ThreadApprovalCopyWithImpl<ThreadApproval>(this as ThreadApproval, _$identity);

  /// Serializes this ThreadApproval to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadApproval;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadApproval&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.actionId, _this.actionId) || other.actionId == _this.actionId)&&(identical(other.ownerUserId, _this.ownerUserId) || other.ownerUserId == _this.ownerUserId)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.note, _this.note) || other.note == _this.note)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt)&&(identical(other.decidedAt, _this.decidedAt) || other.decidedAt == _this.decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadApproval;
  return Object.hash(runtimeType,_this.id,_this.actionId,_this.ownerUserId,_this.status,_this.note,_this.createdAt,_this.expiresAt,_this.decidedAt);
}

@override
String toString() {
  final _this = this as ThreadApproval;
  return 'ThreadApproval(id: ${_this.id}, actionId: ${_this.actionId}, ownerUserId: ${_this.ownerUserId}, status: ${_this.status}, note: ${_this.note}, createdAt: ${_this.createdAt}, expiresAt: ${_this.expiresAt}, decidedAt: ${_this.decidedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadApprovalCopyWith<$Res>  {
  factory $ThreadApprovalCopyWith(ThreadApproval value, $Res Function(ThreadApproval) _then) = _$ThreadApprovalCopyWithImpl;
@useResult
$Res call({
 String id, String actionId, String ownerUserId, String status, String? note, DateTime createdAt, DateTime expiresAt, DateTime? decidedAt
});




}
/// @nodoc
class _$ThreadApprovalCopyWithImpl<$Res>
    implements $ThreadApprovalCopyWith<$Res> {
  _$ThreadApprovalCopyWithImpl(this._self, this._then);

  final ThreadApproval _self;
  final $Res Function(ThreadApproval) _then;

/// Create a copy of ThreadApproval
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? actionId = null,Object? ownerUserId = null,Object? status = null,Object? note = freezed,Object? createdAt = null,Object? expiresAt = null,Object? decidedAt = freezed,}) {
  return _then(ThreadApproval(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,actionId: null == actionId ? _self.actionId : actionId // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,note: freezed == note ? _self.note : note // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,decidedAt: freezed == decidedAt ? _self.decidedAt : decidedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadApproval].
extension ThreadApprovalPatterns on ThreadApproval {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadApproval value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadApproval() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadApproval value)  $default,){
final _that = this;
switch (_that) {
case _ThreadApproval():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadApproval value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadApproval() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String actionId,  String ownerUserId,  String status,  String? note,  DateTime createdAt,  DateTime expiresAt,  DateTime? decidedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadApproval() when $default != null:
return $default(_that.id,_that.actionId,_that.ownerUserId,_that.status,_that.note,_that.createdAt,_that.expiresAt,_that.decidedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String actionId,  String ownerUserId,  String status,  String? note,  DateTime createdAt,  DateTime expiresAt,  DateTime? decidedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadApproval():
return $default(_that.id,_that.actionId,_that.ownerUserId,_that.status,_that.note,_that.createdAt,_that.expiresAt,_that.decidedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String actionId,  String ownerUserId,  String status,  String? note,  DateTime createdAt,  DateTime expiresAt,  DateTime? decidedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadApproval() when $default != null:
return $default(_that.id,_that.actionId,_that.ownerUserId,_that.status,_that.note,_that.createdAt,_that.expiresAt,_that.decidedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadApproval implements ThreadApproval {
  const _ThreadApproval({required this.id, required this.actionId, required this.ownerUserId, required this.status, this.note, required this.createdAt, required this.expiresAt, this.decidedAt});
  factory _ThreadApproval.fromJson(Map<String, dynamic> json) => _$ThreadApprovalFromJson(json);

@override final  String id;
@override final  String actionId;
@override final  String ownerUserId;
@override final  String status;
@override final  String? note;
@override final  DateTime createdAt;
@override final  DateTime expiresAt;
@override final  DateTime? decidedAt;

/// Create a copy of ThreadApproval
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadApprovalCopyWith<_ThreadApproval> get copyWith => __$ThreadApprovalCopyWithImpl<_ThreadApproval>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadApprovalToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadApproval&&(identical(other.id, id) || other.id == id)&&(identical(other.actionId, actionId) || other.actionId == actionId)&&(identical(other.ownerUserId, ownerUserId) || other.ownerUserId == ownerUserId)&&(identical(other.status, status) || other.status == status)&&(identical(other.note, note) || other.note == note)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt)&&(identical(other.decidedAt, decidedAt) || other.decidedAt == decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,actionId,ownerUserId,status,note,createdAt,expiresAt,decidedAt);
}

@override
String toString() {
    return 'ThreadApproval(id: $id, actionId: $actionId, ownerUserId: $ownerUserId, status: $status, note: $note, createdAt: $createdAt, expiresAt: $expiresAt, decidedAt: $decidedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadApprovalCopyWith<$Res> implements $ThreadApprovalCopyWith<$Res> {
  factory _$ThreadApprovalCopyWith(_ThreadApproval value, $Res Function(_ThreadApproval) _then) = __$ThreadApprovalCopyWithImpl;
@override @useResult
$Res call({
 String id, String actionId, String ownerUserId, String status, String? note, DateTime createdAt, DateTime expiresAt, DateTime? decidedAt
});




}
/// @nodoc
class __$ThreadApprovalCopyWithImpl<$Res>
    implements _$ThreadApprovalCopyWith<$Res> {
  __$ThreadApprovalCopyWithImpl(this._self, this._then);

  final _ThreadApproval _self;
  final $Res Function(_ThreadApproval) _then;

/// Create a copy of ThreadApproval
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? actionId = null,Object? ownerUserId = null,Object? status = null,Object? note = freezed,Object? createdAt = null,Object? expiresAt = null,Object? decidedAt = freezed,}) {
  return _then(_ThreadApproval(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,actionId: null == actionId ? _self.actionId : actionId // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,note: freezed == note ? _self.note : note // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,decidedAt: freezed == decidedAt ? _self.decidedAt : decidedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}


/// @nodoc
mixin _$ThreadAction {

 String get id; String get threadId; String get actorShadowId; String get ownerUserId; String get category; String get targetService; String get description; String get riskLevel; String get status; bool get reversible; int get costCents; String? get externalReference; DateTime get createdAt; DateTime? get executedAt;
/// Create a copy of ThreadAction
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<ThreadAction> get copyWith => _$ThreadActionCopyWithImpl<ThreadAction>(this as ThreadAction, _$identity);

  /// Serializes this ThreadAction to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadAction;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadAction&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.actorShadowId, _this.actorShadowId) || other.actorShadowId == _this.actorShadowId)&&(identical(other.ownerUserId, _this.ownerUserId) || other.ownerUserId == _this.ownerUserId)&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.targetService, _this.targetService) || other.targetService == _this.targetService)&&(identical(other.description, _this.description) || other.description == _this.description)&&(identical(other.riskLevel, _this.riskLevel) || other.riskLevel == _this.riskLevel)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.reversible, _this.reversible) || other.reversible == _this.reversible)&&(identical(other.costCents, _this.costCents) || other.costCents == _this.costCents)&&(identical(other.externalReference, _this.externalReference) || other.externalReference == _this.externalReference)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.executedAt, _this.executedAt) || other.executedAt == _this.executedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadAction;
  return Object.hash(runtimeType,_this.id,_this.threadId,_this.actorShadowId,_this.ownerUserId,_this.category,_this.targetService,_this.description,_this.riskLevel,_this.status,_this.reversible,_this.costCents,_this.externalReference,_this.createdAt,_this.executedAt);
}

@override
String toString() {
  final _this = this as ThreadAction;
  return 'ThreadAction(id: ${_this.id}, threadId: ${_this.threadId}, actorShadowId: ${_this.actorShadowId}, ownerUserId: ${_this.ownerUserId}, category: ${_this.category}, targetService: ${_this.targetService}, description: ${_this.description}, riskLevel: ${_this.riskLevel}, status: ${_this.status}, reversible: ${_this.reversible}, costCents: ${_this.costCents}, externalReference: ${_this.externalReference}, createdAt: ${_this.createdAt}, executedAt: ${_this.executedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadActionCopyWith<$Res>  {
  factory $ThreadActionCopyWith(ThreadAction value, $Res Function(ThreadAction) _then) = _$ThreadActionCopyWithImpl;
@useResult
$Res call({
 String id, String threadId, String actorShadowId, String ownerUserId, String category, String targetService, String description, String riskLevel, String status, bool reversible, int costCents, String? externalReference, DateTime createdAt, DateTime? executedAt
});




}
/// @nodoc
class _$ThreadActionCopyWithImpl<$Res>
    implements $ThreadActionCopyWith<$Res> {
  _$ThreadActionCopyWithImpl(this._self, this._then);

  final ThreadAction _self;
  final $Res Function(ThreadAction) _then;

/// Create a copy of ThreadAction
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? threadId = null,Object? actorShadowId = null,Object? ownerUserId = null,Object? category = null,Object? targetService = null,Object? description = null,Object? riskLevel = null,Object? status = null,Object? reversible = null,Object? costCents = null,Object? externalReference = freezed,Object? createdAt = null,Object? executedAt = freezed,}) {
  return _then(ThreadAction(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,actorShadowId: null == actorShadowId ? _self.actorShadowId : actorShadowId // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,targetService: null == targetService ? _self.targetService : targetService // ignore: cast_nullable_to_non_nullable
as String,description: null == description ? _self.description : description // ignore: cast_nullable_to_non_nullable
as String,riskLevel: null == riskLevel ? _self.riskLevel : riskLevel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,reversible: null == reversible ? _self.reversible : reversible // ignore: cast_nullable_to_non_nullable
as bool,costCents: null == costCents ? _self.costCents : costCents // ignore: cast_nullable_to_non_nullable
as int,externalReference: freezed == externalReference ? _self.externalReference : externalReference // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,executedAt: freezed == executedAt ? _self.executedAt : executedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadAction].
extension ThreadActionPatterns on ThreadAction {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadAction value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadAction() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadAction value)  $default,){
final _that = this;
switch (_that) {
case _ThreadAction():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadAction value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadAction() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String threadId,  String actorShadowId,  String ownerUserId,  String category,  String targetService,  String description,  String riskLevel,  String status,  bool reversible,  int costCents,  String? externalReference,  DateTime createdAt,  DateTime? executedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadAction() when $default != null:
return $default(_that.id,_that.threadId,_that.actorShadowId,_that.ownerUserId,_that.category,_that.targetService,_that.description,_that.riskLevel,_that.status,_that.reversible,_that.costCents,_that.externalReference,_that.createdAt,_that.executedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String threadId,  String actorShadowId,  String ownerUserId,  String category,  String targetService,  String description,  String riskLevel,  String status,  bool reversible,  int costCents,  String? externalReference,  DateTime createdAt,  DateTime? executedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadAction():
return $default(_that.id,_that.threadId,_that.actorShadowId,_that.ownerUserId,_that.category,_that.targetService,_that.description,_that.riskLevel,_that.status,_that.reversible,_that.costCents,_that.externalReference,_that.createdAt,_that.executedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String threadId,  String actorShadowId,  String ownerUserId,  String category,  String targetService,  String description,  String riskLevel,  String status,  bool reversible,  int costCents,  String? externalReference,  DateTime createdAt,  DateTime? executedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadAction() when $default != null:
return $default(_that.id,_that.threadId,_that.actorShadowId,_that.ownerUserId,_that.category,_that.targetService,_that.description,_that.riskLevel,_that.status,_that.reversible,_that.costCents,_that.externalReference,_that.createdAt,_that.executedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadAction implements ThreadAction {
  const _ThreadAction({required this.id, required this.threadId, required this.actorShadowId, required this.ownerUserId, required this.category, required this.targetService, required this.description, required this.riskLevel, required this.status, required this.reversible, required this.costCents, this.externalReference, required this.createdAt, this.executedAt});
  factory _ThreadAction.fromJson(Map<String, dynamic> json) => _$ThreadActionFromJson(json);

@override final  String id;
@override final  String threadId;
@override final  String actorShadowId;
@override final  String ownerUserId;
@override final  String category;
@override final  String targetService;
@override final  String description;
@override final  String riskLevel;
@override final  String status;
@override final  bool reversible;
@override final  int costCents;
@override final  String? externalReference;
@override final  DateTime createdAt;
@override final  DateTime? executedAt;

/// Create a copy of ThreadAction
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadActionCopyWith<_ThreadAction> get copyWith => __$ThreadActionCopyWithImpl<_ThreadAction>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadActionToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadAction&&(identical(other.id, id) || other.id == id)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.actorShadowId, actorShadowId) || other.actorShadowId == actorShadowId)&&(identical(other.ownerUserId, ownerUserId) || other.ownerUserId == ownerUserId)&&(identical(other.category, category) || other.category == category)&&(identical(other.targetService, targetService) || other.targetService == targetService)&&(identical(other.description, description) || other.description == description)&&(identical(other.riskLevel, riskLevel) || other.riskLevel == riskLevel)&&(identical(other.status, status) || other.status == status)&&(identical(other.reversible, reversible) || other.reversible == reversible)&&(identical(other.costCents, costCents) || other.costCents == costCents)&&(identical(other.externalReference, externalReference) || other.externalReference == externalReference)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.executedAt, executedAt) || other.executedAt == executedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,threadId,actorShadowId,ownerUserId,category,targetService,description,riskLevel,status,reversible,costCents,externalReference,createdAt,executedAt);
}

@override
String toString() {
    return 'ThreadAction(id: $id, threadId: $threadId, actorShadowId: $actorShadowId, ownerUserId: $ownerUserId, category: $category, targetService: $targetService, description: $description, riskLevel: $riskLevel, status: $status, reversible: $reversible, costCents: $costCents, externalReference: $externalReference, createdAt: $createdAt, executedAt: $executedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadActionCopyWith<$Res> implements $ThreadActionCopyWith<$Res> {
  factory _$ThreadActionCopyWith(_ThreadAction value, $Res Function(_ThreadAction) _then) = __$ThreadActionCopyWithImpl;
@override @useResult
$Res call({
 String id, String threadId, String actorShadowId, String ownerUserId, String category, String targetService, String description, String riskLevel, String status, bool reversible, int costCents, String? externalReference, DateTime createdAt, DateTime? executedAt
});




}
/// @nodoc
class __$ThreadActionCopyWithImpl<$Res>
    implements _$ThreadActionCopyWith<$Res> {
  __$ThreadActionCopyWithImpl(this._self, this._then);

  final _ThreadAction _self;
  final $Res Function(_ThreadAction) _then;

/// Create a copy of ThreadAction
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? threadId = null,Object? actorShadowId = null,Object? ownerUserId = null,Object? category = null,Object? targetService = null,Object? description = null,Object? riskLevel = null,Object? status = null,Object? reversible = null,Object? costCents = null,Object? externalReference = freezed,Object? createdAt = null,Object? executedAt = freezed,}) {
  return _then(_ThreadAction(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,actorShadowId: null == actorShadowId ? _self.actorShadowId : actorShadowId // ignore: cast_nullable_to_non_nullable
as String,ownerUserId: null == ownerUserId ? _self.ownerUserId : ownerUserId // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,targetService: null == targetService ? _self.targetService : targetService // ignore: cast_nullable_to_non_nullable
as String,description: null == description ? _self.description : description // ignore: cast_nullable_to_non_nullable
as String,riskLevel: null == riskLevel ? _self.riskLevel : riskLevel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,reversible: null == reversible ? _self.reversible : reversible // ignore: cast_nullable_to_non_nullable
as bool,costCents: null == costCents ? _self.costCents : costCents // ignore: cast_nullable_to_non_nullable
as int,externalReference: freezed == externalReference ? _self.externalReference : externalReference // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,executedAt: freezed == executedAt ? _self.executedAt : executedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}


/// @nodoc
mixin _$ThreadApprovalListItem {

 ThreadApproval get approval; ThreadAction get action;
/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadApprovalListItemCopyWith<ThreadApprovalListItem> get copyWith => _$ThreadApprovalListItemCopyWithImpl<ThreadApprovalListItem>(this as ThreadApprovalListItem, _$identity);

  /// Serializes this ThreadApprovalListItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadApprovalListItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadApprovalListItem&&(identical(other.approval, _this.approval) || other.approval == _this.approval)&&(identical(other.action, _this.action) || other.action == _this.action));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadApprovalListItem;
  return Object.hash(runtimeType,_this.approval,_this.action);
}

@override
String toString() {
  final _this = this as ThreadApprovalListItem;
  return 'ThreadApprovalListItem(approval: ${_this.approval}, action: ${_this.action})';
}


}

/// @nodoc
abstract mixin class $ThreadApprovalListItemCopyWith<$Res>  {
  factory $ThreadApprovalListItemCopyWith(ThreadApprovalListItem value, $Res Function(ThreadApprovalListItem) _then) = _$ThreadApprovalListItemCopyWithImpl;
@useResult
$Res call({
 ThreadApproval approval, ThreadAction action
});


$ThreadApprovalCopyWith<$Res> get approval;$ThreadActionCopyWith<$Res> get action;

}
/// @nodoc
class _$ThreadApprovalListItemCopyWithImpl<$Res>
    implements $ThreadApprovalListItemCopyWith<$Res> {
  _$ThreadApprovalListItemCopyWithImpl(this._self, this._then);

  final ThreadApprovalListItem _self;
  final $Res Function(ThreadApprovalListItem) _then;

/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? approval = null,Object? action = null,}) {
  return _then(ThreadApprovalListItem(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ThreadApproval,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ThreadAction,
  ));
}
/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadApprovalCopyWith<$Res> get approval {

  return $ThreadApprovalCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res> get action {

  return $ThreadActionCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadApprovalListItem].
extension ThreadApprovalListItemPatterns on ThreadApprovalListItem {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadApprovalListItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadApprovalListItem() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadApprovalListItem value)  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalListItem():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadApprovalListItem value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalListItem() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadApproval approval,  ThreadAction action)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadApprovalListItem() when $default != null:
return $default(_that.approval,_that.action);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadApproval approval,  ThreadAction action)  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalListItem():
return $default(_that.approval,_that.action);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadApproval approval,  ThreadAction action)?  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalListItem() when $default != null:
return $default(_that.approval,_that.action);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadApprovalListItem implements ThreadApprovalListItem {
  const _ThreadApprovalListItem({required this.approval, required this.action});
  factory _ThreadApprovalListItem.fromJson(Map<String, dynamic> json) => _$ThreadApprovalListItemFromJson(json);

@override final  ThreadApproval approval;
@override final  ThreadAction action;

/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadApprovalListItemCopyWith<_ThreadApprovalListItem> get copyWith => __$ThreadApprovalListItemCopyWithImpl<_ThreadApprovalListItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadApprovalListItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadApprovalListItem&&(identical(other.approval, approval) || other.approval == approval)&&(identical(other.action, action) || other.action == action));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,approval,action);
}

@override
String toString() {
    return 'ThreadApprovalListItem(approval: $approval, action: $action)';
}


}

/// @nodoc
abstract mixin class _$ThreadApprovalListItemCopyWith<$Res> implements $ThreadApprovalListItemCopyWith<$Res> {
  factory _$ThreadApprovalListItemCopyWith(_ThreadApprovalListItem value, $Res Function(_ThreadApprovalListItem) _then) = __$ThreadApprovalListItemCopyWithImpl;
@override @useResult
$Res call({
 ThreadApproval approval, ThreadAction action
});


@override $ThreadApprovalCopyWith<$Res> get approval;@override $ThreadActionCopyWith<$Res> get action;

}
/// @nodoc
class __$ThreadApprovalListItemCopyWithImpl<$Res>
    implements _$ThreadApprovalListItemCopyWith<$Res> {
  __$ThreadApprovalListItemCopyWithImpl(this._self, this._then);

  final _ThreadApprovalListItem _self;
  final $Res Function(_ThreadApprovalListItem) _then;

/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? approval = null,Object? action = null,}) {
  return _then(_ThreadApprovalListItem(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ThreadApproval,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ThreadAction,
  ));
}

/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadApprovalCopyWith<$Res> get approval {

  return $ThreadApprovalCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ThreadApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res> get action {

  return $ThreadActionCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}
}


/// @nodoc
mixin _$ThreadApprovalPage {

 List<ThreadApprovalListItem> get items; String? get nextCursor;
/// Create a copy of ThreadApprovalPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadApprovalPageCopyWith<ThreadApprovalPage> get copyWith => _$ThreadApprovalPageCopyWithImpl<ThreadApprovalPage>(this as ThreadApprovalPage, _$identity);

  /// Serializes this ThreadApprovalPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadApprovalPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadApprovalPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadApprovalPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ThreadApprovalPage;
  return 'ThreadApprovalPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ThreadApprovalPageCopyWith<$Res>  {
  factory $ThreadApprovalPageCopyWith(ThreadApprovalPage value, $Res Function(ThreadApprovalPage) _then) = _$ThreadApprovalPageCopyWithImpl;
@useResult
$Res call({
 List<ThreadApprovalListItem> items, String? nextCursor
});




}
/// @nodoc
class _$ThreadApprovalPageCopyWithImpl<$Res>
    implements $ThreadApprovalPageCopyWith<$Res> {
  _$ThreadApprovalPageCopyWithImpl(this._self, this._then);

  final ThreadApprovalPage _self;
  final $Res Function(ThreadApprovalPage) _then;

/// Create a copy of ThreadApprovalPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ThreadApprovalPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadApprovalListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadApprovalPage].
extension ThreadApprovalPagePatterns on ThreadApprovalPage {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadApprovalPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadApprovalPage() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadApprovalPage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalPage():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadApprovalPage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalPage() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ThreadApprovalListItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadApprovalPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ThreadApprovalListItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalPage():
return $default(_that.items,_that.nextCursor);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ThreadApprovalListItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadApprovalPage implements ThreadApprovalPage {
  const _ThreadApprovalPage({required  List<ThreadApprovalListItem> items, this.nextCursor}): _items = items;
  factory _ThreadApprovalPage.fromJson(Map<String, dynamic> json) => _$ThreadApprovalPageFromJson(json);

 final  List<ThreadApprovalListItem> _items;
@override List<ThreadApprovalListItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ThreadApprovalPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadApprovalPageCopyWith<_ThreadApprovalPage> get copyWith => __$ThreadApprovalPageCopyWithImpl<_ThreadApprovalPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadApprovalPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadApprovalPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ThreadApprovalPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ThreadApprovalPageCopyWith<$Res> implements $ThreadApprovalPageCopyWith<$Res> {
  factory _$ThreadApprovalPageCopyWith(_ThreadApprovalPage value, $Res Function(_ThreadApprovalPage) _then) = __$ThreadApprovalPageCopyWithImpl;
@override @useResult
$Res call({
 List<ThreadApprovalListItem> items, String? nextCursor
});




}
/// @nodoc
class __$ThreadApprovalPageCopyWithImpl<$Res>
    implements _$ThreadApprovalPageCopyWith<$Res> {
  __$ThreadApprovalPageCopyWithImpl(this._self, this._then);

  final _ThreadApprovalPage _self;
  final $Res Function(_ThreadApprovalPage) _then;

/// Create a copy of ThreadApprovalPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ThreadApprovalPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadApprovalListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$ThreadApprovalDecision {

 ThreadApproval get approval; ThreadAction get action; ThreadAction? get previousAction;
/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadApprovalDecisionCopyWith<ThreadApprovalDecision> get copyWith => _$ThreadApprovalDecisionCopyWithImpl<ThreadApprovalDecision>(this as ThreadApprovalDecision, _$identity);

  /// Serializes this ThreadApprovalDecision to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadApprovalDecision;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadApprovalDecision&&(identical(other.approval, _this.approval) || other.approval == _this.approval)&&(identical(other.action, _this.action) || other.action == _this.action)&&(identical(other.previousAction, _this.previousAction) || other.previousAction == _this.previousAction));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadApprovalDecision;
  return Object.hash(runtimeType,_this.approval,_this.action,_this.previousAction);
}

@override
String toString() {
  final _this = this as ThreadApprovalDecision;
  return 'ThreadApprovalDecision(approval: ${_this.approval}, action: ${_this.action}, previousAction: ${_this.previousAction})';
}


}

/// @nodoc
abstract mixin class $ThreadApprovalDecisionCopyWith<$Res>  {
  factory $ThreadApprovalDecisionCopyWith(ThreadApprovalDecision value, $Res Function(ThreadApprovalDecision) _then) = _$ThreadApprovalDecisionCopyWithImpl;
@useResult
$Res call({
 ThreadApproval approval, ThreadAction action, ThreadAction? previousAction
});


$ThreadApprovalCopyWith<$Res> get approval;$ThreadActionCopyWith<$Res> get action;$ThreadActionCopyWith<$Res>? get previousAction;

}
/// @nodoc
class _$ThreadApprovalDecisionCopyWithImpl<$Res>
    implements $ThreadApprovalDecisionCopyWith<$Res> {
  _$ThreadApprovalDecisionCopyWithImpl(this._self, this._then);

  final ThreadApprovalDecision _self;
  final $Res Function(ThreadApprovalDecision) _then;

/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? approval = null,Object? action = null,Object? previousAction = freezed,}) {
  return _then(ThreadApprovalDecision(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ThreadApproval,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ThreadAction,previousAction: freezed == previousAction ? _self.previousAction : previousAction // ignore: cast_nullable_to_non_nullable
as ThreadAction?,
  ));
}
/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadApprovalCopyWith<$Res> get approval {

  return $ThreadApprovalCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res> get action {

  return $ThreadActionCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res>? get previousAction {
    if (_self.previousAction == null) {
    return null;
  }

  return $ThreadActionCopyWith<$Res>(_self.previousAction!, (value) {
    return _then(_self.copyWith(previousAction: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadApprovalDecision].
extension ThreadApprovalDecisionPatterns on ThreadApprovalDecision {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadApprovalDecision value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadApprovalDecision() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadApprovalDecision value)  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalDecision():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadApprovalDecision value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadApprovalDecision() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadApproval approval,  ThreadAction action,  ThreadAction? previousAction)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadApprovalDecision() when $default != null:
return $default(_that.approval,_that.action,_that.previousAction);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadApproval approval,  ThreadAction action,  ThreadAction? previousAction)  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalDecision():
return $default(_that.approval,_that.action,_that.previousAction);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadApproval approval,  ThreadAction action,  ThreadAction? previousAction)?  $default,) {final _that = this;
switch (_that) {
case _ThreadApprovalDecision() when $default != null:
return $default(_that.approval,_that.action,_that.previousAction);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadApprovalDecision implements ThreadApprovalDecision {
  const _ThreadApprovalDecision({required this.approval, required this.action, this.previousAction});
  factory _ThreadApprovalDecision.fromJson(Map<String, dynamic> json) => _$ThreadApprovalDecisionFromJson(json);

@override final  ThreadApproval approval;
@override final  ThreadAction action;
@override final  ThreadAction? previousAction;

/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadApprovalDecisionCopyWith<_ThreadApprovalDecision> get copyWith => __$ThreadApprovalDecisionCopyWithImpl<_ThreadApprovalDecision>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadApprovalDecisionToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadApprovalDecision&&(identical(other.approval, approval) || other.approval == approval)&&(identical(other.action, action) || other.action == action)&&(identical(other.previousAction, previousAction) || other.previousAction == previousAction));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,approval,action,previousAction);
}

@override
String toString() {
    return 'ThreadApprovalDecision(approval: $approval, action: $action, previousAction: $previousAction)';
}


}

/// @nodoc
abstract mixin class _$ThreadApprovalDecisionCopyWith<$Res> implements $ThreadApprovalDecisionCopyWith<$Res> {
  factory _$ThreadApprovalDecisionCopyWith(_ThreadApprovalDecision value, $Res Function(_ThreadApprovalDecision) _then) = __$ThreadApprovalDecisionCopyWithImpl;
@override @useResult
$Res call({
 ThreadApproval approval, ThreadAction action, ThreadAction? previousAction
});


@override $ThreadApprovalCopyWith<$Res> get approval;@override $ThreadActionCopyWith<$Res> get action;@override $ThreadActionCopyWith<$Res>? get previousAction;

}
/// @nodoc
class __$ThreadApprovalDecisionCopyWithImpl<$Res>
    implements _$ThreadApprovalDecisionCopyWith<$Res> {
  __$ThreadApprovalDecisionCopyWithImpl(this._self, this._then);

  final _ThreadApprovalDecision _self;
  final $Res Function(_ThreadApprovalDecision) _then;

/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? approval = null,Object? action = null,Object? previousAction = freezed,}) {
  return _then(_ThreadApprovalDecision(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ThreadApproval,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ThreadAction,previousAction: freezed == previousAction ? _self.previousAction : previousAction // ignore: cast_nullable_to_non_nullable
as ThreadAction?,
  ));
}

/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadApprovalCopyWith<$Res> get approval {

  return $ThreadApprovalCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res> get action {

  return $ThreadActionCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}/// Create a copy of ThreadApprovalDecision
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadActionCopyWith<$Res>? get previousAction {
    if (_self.previousAction == null) {
    return null;
  }

  return $ThreadActionCopyWith<$Res>(_self.previousAction!, (value) {
    return _then(_self.copyWith(previousAction: value));
  });
}
}


/// @nodoc
mixin _$ThreadFriendship {

 String get id; String get requesterId; String get addresseeId; String get status; String get shadowConsent; DateTime get createdAt; DateTime? get respondedAt;
/// Create a copy of ThreadFriendship
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadFriendshipCopyWith<ThreadFriendship> get copyWith => _$ThreadFriendshipCopyWithImpl<ThreadFriendship>(this as ThreadFriendship, _$identity);

  /// Serializes this ThreadFriendship to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadFriendship;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadFriendship&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.requesterId, _this.requesterId) || other.requesterId == _this.requesterId)&&(identical(other.addresseeId, _this.addresseeId) || other.addresseeId == _this.addresseeId)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.shadowConsent, _this.shadowConsent) || other.shadowConsent == _this.shadowConsent)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.respondedAt, _this.respondedAt) || other.respondedAt == _this.respondedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadFriendship;
  return Object.hash(runtimeType,_this.id,_this.requesterId,_this.addresseeId,_this.status,_this.shadowConsent,_this.createdAt,_this.respondedAt);
}

@override
String toString() {
  final _this = this as ThreadFriendship;
  return 'ThreadFriendship(id: ${_this.id}, requesterId: ${_this.requesterId}, addresseeId: ${_this.addresseeId}, status: ${_this.status}, shadowConsent: ${_this.shadowConsent}, createdAt: ${_this.createdAt}, respondedAt: ${_this.respondedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadFriendshipCopyWith<$Res>  {
  factory $ThreadFriendshipCopyWith(ThreadFriendship value, $Res Function(ThreadFriendship) _then) = _$ThreadFriendshipCopyWithImpl;
@useResult
$Res call({
 String id, String requesterId, String addresseeId, String status, String shadowConsent, DateTime createdAt, DateTime? respondedAt
});




}
/// @nodoc
class _$ThreadFriendshipCopyWithImpl<$Res>
    implements $ThreadFriendshipCopyWith<$Res> {
  _$ThreadFriendshipCopyWithImpl(this._self, this._then);

  final ThreadFriendship _self;
  final $Res Function(ThreadFriendship) _then;

/// Create a copy of ThreadFriendship
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? requesterId = null,Object? addresseeId = null,Object? status = null,Object? shadowConsent = null,Object? createdAt = null,Object? respondedAt = freezed,}) {
  return _then(ThreadFriendship(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,requesterId: null == requesterId ? _self.requesterId : requesterId // ignore: cast_nullable_to_non_nullable
as String,addresseeId: null == addresseeId ? _self.addresseeId : addresseeId // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,shadowConsent: null == shadowConsent ? _self.shadowConsent : shadowConsent // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,respondedAt: freezed == respondedAt ? _self.respondedAt : respondedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadFriendship].
extension ThreadFriendshipPatterns on ThreadFriendship {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadFriendship value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadFriendship() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadFriendship value)  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendship():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadFriendship value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendship() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String requesterId,  String addresseeId,  String status,  String shadowConsent,  DateTime createdAt,  DateTime? respondedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadFriendship() when $default != null:
return $default(_that.id,_that.requesterId,_that.addresseeId,_that.status,_that.shadowConsent,_that.createdAt,_that.respondedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String requesterId,  String addresseeId,  String status,  String shadowConsent,  DateTime createdAt,  DateTime? respondedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendship():
return $default(_that.id,_that.requesterId,_that.addresseeId,_that.status,_that.shadowConsent,_that.createdAt,_that.respondedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String requesterId,  String addresseeId,  String status,  String shadowConsent,  DateTime createdAt,  DateTime? respondedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendship() when $default != null:
return $default(_that.id,_that.requesterId,_that.addresseeId,_that.status,_that.shadowConsent,_that.createdAt,_that.respondedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadFriendship implements ThreadFriendship {
  const _ThreadFriendship({required this.id, required this.requesterId, required this.addresseeId, required this.status, required this.shadowConsent, required this.createdAt, this.respondedAt});
  factory _ThreadFriendship.fromJson(Map<String, dynamic> json) => _$ThreadFriendshipFromJson(json);

@override final  String id;
@override final  String requesterId;
@override final  String addresseeId;
@override final  String status;
@override final  String shadowConsent;
@override final  DateTime createdAt;
@override final  DateTime? respondedAt;

/// Create a copy of ThreadFriendship
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadFriendshipCopyWith<_ThreadFriendship> get copyWith => __$ThreadFriendshipCopyWithImpl<_ThreadFriendship>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadFriendshipToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadFriendship&&(identical(other.id, id) || other.id == id)&&(identical(other.requesterId, requesterId) || other.requesterId == requesterId)&&(identical(other.addresseeId, addresseeId) || other.addresseeId == addresseeId)&&(identical(other.status, status) || other.status == status)&&(identical(other.shadowConsent, shadowConsent) || other.shadowConsent == shadowConsent)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.respondedAt, respondedAt) || other.respondedAt == respondedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,requesterId,addresseeId,status,shadowConsent,createdAt,respondedAt);
}

@override
String toString() {
    return 'ThreadFriendship(id: $id, requesterId: $requesterId, addresseeId: $addresseeId, status: $status, shadowConsent: $shadowConsent, createdAt: $createdAt, respondedAt: $respondedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadFriendshipCopyWith<$Res> implements $ThreadFriendshipCopyWith<$Res> {
  factory _$ThreadFriendshipCopyWith(_ThreadFriendship value, $Res Function(_ThreadFriendship) _then) = __$ThreadFriendshipCopyWithImpl;
@override @useResult
$Res call({
 String id, String requesterId, String addresseeId, String status, String shadowConsent, DateTime createdAt, DateTime? respondedAt
});




}
/// @nodoc
class __$ThreadFriendshipCopyWithImpl<$Res>
    implements _$ThreadFriendshipCopyWith<$Res> {
  __$ThreadFriendshipCopyWithImpl(this._self, this._then);

  final _ThreadFriendship _self;
  final $Res Function(_ThreadFriendship) _then;

/// Create a copy of ThreadFriendship
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? requesterId = null,Object? addresseeId = null,Object? status = null,Object? shadowConsent = null,Object? createdAt = null,Object? respondedAt = freezed,}) {
  return _then(_ThreadFriendship(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,requesterId: null == requesterId ? _self.requesterId : requesterId // ignore: cast_nullable_to_non_nullable
as String,addresseeId: null == addresseeId ? _self.addresseeId : addresseeId // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,shadowConsent: null == shadowConsent ? _self.shadowConsent : shadowConsent // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,respondedAt: freezed == respondedAt ? _self.respondedAt : respondedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}


/// @nodoc
mixin _$ThreadFriendshipItem {

 ThreadFriendship get friendship; ThreadUserSummary get counterpart;
/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadFriendshipItemCopyWith<ThreadFriendshipItem> get copyWith => _$ThreadFriendshipItemCopyWithImpl<ThreadFriendshipItem>(this as ThreadFriendshipItem, _$identity);

  /// Serializes this ThreadFriendshipItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadFriendshipItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadFriendshipItem&&(identical(other.friendship, _this.friendship) || other.friendship == _this.friendship)&&(identical(other.counterpart, _this.counterpart) || other.counterpart == _this.counterpart));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadFriendshipItem;
  return Object.hash(runtimeType,_this.friendship,_this.counterpart);
}

@override
String toString() {
  final _this = this as ThreadFriendshipItem;
  return 'ThreadFriendshipItem(friendship: ${_this.friendship}, counterpart: ${_this.counterpart})';
}


}

/// @nodoc
abstract mixin class $ThreadFriendshipItemCopyWith<$Res>  {
  factory $ThreadFriendshipItemCopyWith(ThreadFriendshipItem value, $Res Function(ThreadFriendshipItem) _then) = _$ThreadFriendshipItemCopyWithImpl;
@useResult
$Res call({
 ThreadFriendship friendship, ThreadUserSummary counterpart
});


$ThreadFriendshipCopyWith<$Res> get friendship;$ThreadUserSummaryCopyWith<$Res> get counterpart;

}
/// @nodoc
class _$ThreadFriendshipItemCopyWithImpl<$Res>
    implements $ThreadFriendshipItemCopyWith<$Res> {
  _$ThreadFriendshipItemCopyWithImpl(this._self, this._then);

  final ThreadFriendshipItem _self;
  final $Res Function(ThreadFriendshipItem) _then;

/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? friendship = null,Object? counterpart = null,}) {
  return _then(ThreadFriendshipItem(
friendship: null == friendship ? _self.friendship : friendship // ignore: cast_nullable_to_non_nullable
as ThreadFriendship,counterpart: null == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as ThreadUserSummary,
  ));
}
/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadFriendshipCopyWith<$Res> get friendship {

  return $ThreadFriendshipCopyWith<$Res>(_self.friendship, (value) {
    return _then(_self.copyWith(friendship: value));
  });
}/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadUserSummaryCopyWith<$Res> get counterpart {

  return $ThreadUserSummaryCopyWith<$Res>(_self.counterpart, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadFriendshipItem].
extension ThreadFriendshipItemPatterns on ThreadFriendshipItem {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadFriendshipItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadFriendshipItem() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadFriendshipItem value)  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendshipItem():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadFriendshipItem value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendshipItem() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadFriendship friendship,  ThreadUserSummary counterpart)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadFriendshipItem() when $default != null:
return $default(_that.friendship,_that.counterpart);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadFriendship friendship,  ThreadUserSummary counterpart)  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendshipItem():
return $default(_that.friendship,_that.counterpart);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadFriendship friendship,  ThreadUserSummary counterpart)?  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendshipItem() when $default != null:
return $default(_that.friendship,_that.counterpart);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadFriendshipItem implements ThreadFriendshipItem {
  const _ThreadFriendshipItem({required this.friendship, required this.counterpart});
  factory _ThreadFriendshipItem.fromJson(Map<String, dynamic> json) => _$ThreadFriendshipItemFromJson(json);

@override final  ThreadFriendship friendship;
@override final  ThreadUserSummary counterpart;

/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadFriendshipItemCopyWith<_ThreadFriendshipItem> get copyWith => __$ThreadFriendshipItemCopyWithImpl<_ThreadFriendshipItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadFriendshipItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadFriendshipItem&&(identical(other.friendship, friendship) || other.friendship == friendship)&&(identical(other.counterpart, counterpart) || other.counterpart == counterpart));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,friendship,counterpart);
}

@override
String toString() {
    return 'ThreadFriendshipItem(friendship: $friendship, counterpart: $counterpart)';
}


}

/// @nodoc
abstract mixin class _$ThreadFriendshipItemCopyWith<$Res> implements $ThreadFriendshipItemCopyWith<$Res> {
  factory _$ThreadFriendshipItemCopyWith(_ThreadFriendshipItem value, $Res Function(_ThreadFriendshipItem) _then) = __$ThreadFriendshipItemCopyWithImpl;
@override @useResult
$Res call({
 ThreadFriendship friendship, ThreadUserSummary counterpart
});


@override $ThreadFriendshipCopyWith<$Res> get friendship;@override $ThreadUserSummaryCopyWith<$Res> get counterpart;

}
/// @nodoc
class __$ThreadFriendshipItemCopyWithImpl<$Res>
    implements _$ThreadFriendshipItemCopyWith<$Res> {
  __$ThreadFriendshipItemCopyWithImpl(this._self, this._then);

  final _ThreadFriendshipItem _self;
  final $Res Function(_ThreadFriendshipItem) _then;

/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? friendship = null,Object? counterpart = null,}) {
  return _then(_ThreadFriendshipItem(
friendship: null == friendship ? _self.friendship : friendship // ignore: cast_nullable_to_non_nullable
as ThreadFriendship,counterpart: null == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as ThreadUserSummary,
  ));
}

/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadFriendshipCopyWith<$Res> get friendship {

  return $ThreadFriendshipCopyWith<$Res>(_self.friendship, (value) {
    return _then(_self.copyWith(friendship: value));
  });
}/// Create a copy of ThreadFriendshipItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadUserSummaryCopyWith<$Res> get counterpart {

  return $ThreadUserSummaryCopyWith<$Res>(_self.counterpart, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}
}


/// @nodoc
mixin _$ThreadFriendshipPage {

 List<ThreadFriendshipItem> get items; String? get nextCursor;
/// Create a copy of ThreadFriendshipPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadFriendshipPageCopyWith<ThreadFriendshipPage> get copyWith => _$ThreadFriendshipPageCopyWithImpl<ThreadFriendshipPage>(this as ThreadFriendshipPage, _$identity);

  /// Serializes this ThreadFriendshipPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadFriendshipPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadFriendshipPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadFriendshipPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ThreadFriendshipPage;
  return 'ThreadFriendshipPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ThreadFriendshipPageCopyWith<$Res>  {
  factory $ThreadFriendshipPageCopyWith(ThreadFriendshipPage value, $Res Function(ThreadFriendshipPage) _then) = _$ThreadFriendshipPageCopyWithImpl;
@useResult
$Res call({
 List<ThreadFriendshipItem> items, String? nextCursor
});




}
/// @nodoc
class _$ThreadFriendshipPageCopyWithImpl<$Res>
    implements $ThreadFriendshipPageCopyWith<$Res> {
  _$ThreadFriendshipPageCopyWithImpl(this._self, this._then);

  final ThreadFriendshipPage _self;
  final $Res Function(ThreadFriendshipPage) _then;

/// Create a copy of ThreadFriendshipPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ThreadFriendshipPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadFriendshipItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadFriendshipPage].
extension ThreadFriendshipPagePatterns on ThreadFriendshipPage {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadFriendshipPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadFriendshipPage() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadFriendshipPage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendshipPage():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadFriendshipPage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadFriendshipPage() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ThreadFriendshipItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadFriendshipPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ThreadFriendshipItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendshipPage():
return $default(_that.items,_that.nextCursor);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ThreadFriendshipItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ThreadFriendshipPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadFriendshipPage implements ThreadFriendshipPage {
  const _ThreadFriendshipPage({required  List<ThreadFriendshipItem> items, this.nextCursor}): _items = items;
  factory _ThreadFriendshipPage.fromJson(Map<String, dynamic> json) => _$ThreadFriendshipPageFromJson(json);

 final  List<ThreadFriendshipItem> _items;
@override List<ThreadFriendshipItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ThreadFriendshipPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadFriendshipPageCopyWith<_ThreadFriendshipPage> get copyWith => __$ThreadFriendshipPageCopyWithImpl<_ThreadFriendshipPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadFriendshipPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadFriendshipPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ThreadFriendshipPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ThreadFriendshipPageCopyWith<$Res> implements $ThreadFriendshipPageCopyWith<$Res> {
  factory _$ThreadFriendshipPageCopyWith(_ThreadFriendshipPage value, $Res Function(_ThreadFriendshipPage) _then) = __$ThreadFriendshipPageCopyWithImpl;
@override @useResult
$Res call({
 List<ThreadFriendshipItem> items, String? nextCursor
});




}
/// @nodoc
class __$ThreadFriendshipPageCopyWithImpl<$Res>
    implements _$ThreadFriendshipPageCopyWith<$Res> {
  __$ThreadFriendshipPageCopyWithImpl(this._self, this._then);

  final _ThreadFriendshipPage _self;
  final $Res Function(_ThreadFriendshipPage) _then;

/// Create a copy of ThreadFriendshipPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ThreadFriendshipPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadFriendshipItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$ThreadReportEntity {

 String get id; String? get reporterUserId; String? get reporterRef; String get source; String get category; String get detail; String get status; String? get holdId; String? get threadId; String? get messageId; DateTime get createdAt; DateTime? get resolvedAt;
/// Create a copy of ThreadReportEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadReportEntityCopyWith<ThreadReportEntity> get copyWith => _$ThreadReportEntityCopyWithImpl<ThreadReportEntity>(this as ThreadReportEntity, _$identity);

  /// Serializes this ThreadReportEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadReportEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadReportEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.reporterUserId, _this.reporterUserId) || other.reporterUserId == _this.reporterUserId)&&(identical(other.reporterRef, _this.reporterRef) || other.reporterRef == _this.reporterRef)&&(identical(other.source, _this.source) || other.source == _this.source)&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.detail, _this.detail) || other.detail == _this.detail)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.holdId, _this.holdId) || other.holdId == _this.holdId)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.messageId, _this.messageId) || other.messageId == _this.messageId)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.resolvedAt, _this.resolvedAt) || other.resolvedAt == _this.resolvedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadReportEntity;
  return Object.hash(runtimeType,_this.id,_this.reporterUserId,_this.reporterRef,_this.source,_this.category,_this.detail,_this.status,_this.holdId,_this.threadId,_this.messageId,_this.createdAt,_this.resolvedAt);
}

@override
String toString() {
  final _this = this as ThreadReportEntity;
  return 'ThreadReportEntity(id: ${_this.id}, reporterUserId: ${_this.reporterUserId}, reporterRef: ${_this.reporterRef}, source: ${_this.source}, category: ${_this.category}, detail: ${_this.detail}, status: ${_this.status}, holdId: ${_this.holdId}, threadId: ${_this.threadId}, messageId: ${_this.messageId}, createdAt: ${_this.createdAt}, resolvedAt: ${_this.resolvedAt})';
}


}

/// @nodoc
abstract mixin class $ThreadReportEntityCopyWith<$Res>  {
  factory $ThreadReportEntityCopyWith(ThreadReportEntity value, $Res Function(ThreadReportEntity) _then) = _$ThreadReportEntityCopyWithImpl;
@useResult
$Res call({
 String id, String? reporterUserId, String? reporterRef, String source, String category, String detail, String status, String? holdId, String? threadId, String? messageId, DateTime createdAt, DateTime? resolvedAt
});




}
/// @nodoc
class _$ThreadReportEntityCopyWithImpl<$Res>
    implements $ThreadReportEntityCopyWith<$Res> {
  _$ThreadReportEntityCopyWithImpl(this._self, this._then);

  final ThreadReportEntity _self;
  final $Res Function(ThreadReportEntity) _then;

/// Create a copy of ThreadReportEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? reporterUserId = freezed,Object? reporterRef = freezed,Object? source = null,Object? category = null,Object? detail = null,Object? status = null,Object? holdId = freezed,Object? threadId = freezed,Object? messageId = freezed,Object? createdAt = null,Object? resolvedAt = freezed,}) {
  return _then(ThreadReportEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,reporterUserId: freezed == reporterUserId ? _self.reporterUserId : reporterUserId // ignore: cast_nullable_to_non_nullable
as String?,reporterRef: freezed == reporterRef ? _self.reporterRef : reporterRef // ignore: cast_nullable_to_non_nullable
as String?,source: null == source ? _self.source : source // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,detail: null == detail ? _self.detail : detail // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,holdId: freezed == holdId ? _self.holdId : holdId // ignore: cast_nullable_to_non_nullable
as String?,threadId: freezed == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String?,messageId: freezed == messageId ? _self.messageId : messageId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,resolvedAt: freezed == resolvedAt ? _self.resolvedAt : resolvedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadReportEntity].
extension ThreadReportEntityPatterns on ThreadReportEntity {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadReportEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadReportEntity() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadReportEntity value)  $default,){
final _that = this;
switch (_that) {
case _ThreadReportEntity():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadReportEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadReportEntity() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String? reporterUserId,  String? reporterRef,  String source,  String category,  String detail,  String status,  String? holdId,  String? threadId,  String? messageId,  DateTime createdAt,  DateTime? resolvedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadReportEntity() when $default != null:
return $default(_that.id,_that.reporterUserId,_that.reporterRef,_that.source,_that.category,_that.detail,_that.status,_that.holdId,_that.threadId,_that.messageId,_that.createdAt,_that.resolvedAt);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String? reporterUserId,  String? reporterRef,  String source,  String category,  String detail,  String status,  String? holdId,  String? threadId,  String? messageId,  DateTime createdAt,  DateTime? resolvedAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadReportEntity():
return $default(_that.id,_that.reporterUserId,_that.reporterRef,_that.source,_that.category,_that.detail,_that.status,_that.holdId,_that.threadId,_that.messageId,_that.createdAt,_that.resolvedAt);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String? reporterUserId,  String? reporterRef,  String source,  String category,  String detail,  String status,  String? holdId,  String? threadId,  String? messageId,  DateTime createdAt,  DateTime? resolvedAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadReportEntity() when $default != null:
return $default(_that.id,_that.reporterUserId,_that.reporterRef,_that.source,_that.category,_that.detail,_that.status,_that.holdId,_that.threadId,_that.messageId,_that.createdAt,_that.resolvedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadReportEntity implements ThreadReportEntity {
  const _ThreadReportEntity({required this.id, this.reporterUserId, this.reporterRef, required this.source, required this.category, required this.detail, required this.status, this.holdId, this.threadId, this.messageId, required this.createdAt, this.resolvedAt});
  factory _ThreadReportEntity.fromJson(Map<String, dynamic> json) => _$ThreadReportEntityFromJson(json);

@override final  String id;
@override final  String? reporterUserId;
@override final  String? reporterRef;
@override final  String source;
@override final  String category;
@override final  String detail;
@override final  String status;
@override final  String? holdId;
@override final  String? threadId;
@override final  String? messageId;
@override final  DateTime createdAt;
@override final  DateTime? resolvedAt;

/// Create a copy of ThreadReportEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadReportEntityCopyWith<_ThreadReportEntity> get copyWith => __$ThreadReportEntityCopyWithImpl<_ThreadReportEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadReportEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadReportEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.reporterUserId, reporterUserId) || other.reporterUserId == reporterUserId)&&(identical(other.reporterRef, reporterRef) || other.reporterRef == reporterRef)&&(identical(other.source, source) || other.source == source)&&(identical(other.category, category) || other.category == category)&&(identical(other.detail, detail) || other.detail == detail)&&(identical(other.status, status) || other.status == status)&&(identical(other.holdId, holdId) || other.holdId == holdId)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.messageId, messageId) || other.messageId == messageId)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.resolvedAt, resolvedAt) || other.resolvedAt == resolvedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,reporterUserId,reporterRef,source,category,detail,status,holdId,threadId,messageId,createdAt,resolvedAt);
}

@override
String toString() {
    return 'ThreadReportEntity(id: $id, reporterUserId: $reporterUserId, reporterRef: $reporterRef, source: $source, category: $category, detail: $detail, status: $status, holdId: $holdId, threadId: $threadId, messageId: $messageId, createdAt: $createdAt, resolvedAt: $resolvedAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadReportEntityCopyWith<$Res> implements $ThreadReportEntityCopyWith<$Res> {
  factory _$ThreadReportEntityCopyWith(_ThreadReportEntity value, $Res Function(_ThreadReportEntity) _then) = __$ThreadReportEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String? reporterUserId, String? reporterRef, String source, String category, String detail, String status, String? holdId, String? threadId, String? messageId, DateTime createdAt, DateTime? resolvedAt
});




}
/// @nodoc
class __$ThreadReportEntityCopyWithImpl<$Res>
    implements _$ThreadReportEntityCopyWith<$Res> {
  __$ThreadReportEntityCopyWithImpl(this._self, this._then);

  final _ThreadReportEntity _self;
  final $Res Function(_ThreadReportEntity) _then;

/// Create a copy of ThreadReportEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? reporterUserId = freezed,Object? reporterRef = freezed,Object? source = null,Object? category = null,Object? detail = null,Object? status = null,Object? holdId = freezed,Object? threadId = freezed,Object? messageId = freezed,Object? createdAt = null,Object? resolvedAt = freezed,}) {
  return _then(_ThreadReportEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,reporterUserId: freezed == reporterUserId ? _self.reporterUserId : reporterUserId // ignore: cast_nullable_to_non_nullable
as String?,reporterRef: freezed == reporterRef ? _self.reporterRef : reporterRef // ignore: cast_nullable_to_non_nullable
as String?,source: null == source ? _self.source : source // ignore: cast_nullable_to_non_nullable
as String,category: null == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String,detail: null == detail ? _self.detail : detail // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,holdId: freezed == holdId ? _self.holdId : holdId // ignore: cast_nullable_to_non_nullable
as String?,threadId: freezed == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String?,messageId: freezed == messageId ? _self.messageId : messageId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,resolvedAt: freezed == resolvedAt ? _self.resolvedAt : resolvedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}

// dart format on
