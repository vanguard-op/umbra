// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'home_models.dart';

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
mixin _$UserSummary {

 String get id; String get displayName;
/// Create a copy of UserSummary
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$UserSummaryCopyWith<UserSummary> get copyWith => _$UserSummaryCopyWithImpl<UserSummary>(this as UserSummary, _$identity);

  /// Serializes this UserSummary to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as UserSummary;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is UserSummary&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.displayName, _this.displayName) || other.displayName == _this.displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as UserSummary;
  return Object.hash(runtimeType,_this.id,_this.displayName);
}

@override
String toString() {
  final _this = this as UserSummary;
  return 'UserSummary(id: ${_this.id}, displayName: ${_this.displayName})';
}


}

/// @nodoc
abstract mixin class $UserSummaryCopyWith<$Res>  {
  factory $UserSummaryCopyWith(UserSummary value, $Res Function(UserSummary) _then) = _$UserSummaryCopyWithImpl;
@useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class _$UserSummaryCopyWithImpl<$Res>
    implements $UserSummaryCopyWith<$Res> {
  _$UserSummaryCopyWithImpl(this._self, this._then);

  final UserSummary _self;
  final $Res Function(UserSummary) _then;

/// Create a copy of UserSummary
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(UserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}

}


/// Adds pattern-matching-related methods to [UserSummary].
extension UserSummaryPatterns on UserSummary {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _UserSummary value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _UserSummary() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _UserSummary value)  $default,){
final _that = this;
switch (_that) {
case _UserSummary():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _UserSummary value)?  $default,){
final _that = this;
switch (_that) {
case _UserSummary() when $default != null:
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
case _UserSummary() when $default != null:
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
case _UserSummary():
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
case _UserSummary() when $default != null:
return $default(_that.id,_that.displayName);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _UserSummary implements UserSummary {
  const _UserSummary({required this.id, required this.displayName});
  factory _UserSummary.fromJson(Map<String, dynamic> json) => _$UserSummaryFromJson(json);

@override final  String id;
@override final  String displayName;

/// Create a copy of UserSummary
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$UserSummaryCopyWith<_UserSummary> get copyWith => __$UserSummaryCopyWithImpl<_UserSummary>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$UserSummaryToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _UserSummary&&(identical(other.id, id) || other.id == id)&&(identical(other.displayName, displayName) || other.displayName == displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,displayName);
}

@override
String toString() {
    return 'UserSummary(id: $id, displayName: $displayName)';
}


}

/// @nodoc
abstract mixin class _$UserSummaryCopyWith<$Res> implements $UserSummaryCopyWith<$Res> {
  factory _$UserSummaryCopyWith(_UserSummary value, $Res Function(_UserSummary) _then) = __$UserSummaryCopyWithImpl;
@override @useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class __$UserSummaryCopyWithImpl<$Res>
    implements _$UserSummaryCopyWith<$Res> {
  __$UserSummaryCopyWithImpl(this._self, this._then);

  final _UserSummary _self;
  final $Res Function(_UserSummary) _then;

/// Create a copy of UserSummary
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(_UserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}


}


/// @nodoc
mixin _$ThreadMessage {

 String get id; String get threadId; String get senderType; String? get senderUserId; String? get senderShadowId; String get body; String get disclosureLabel; String get status; DateTime get createdAt;
/// Create a copy of ThreadMessage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadMessageCopyWith<ThreadMessage> get copyWith => _$ThreadMessageCopyWithImpl<ThreadMessage>(this as ThreadMessage, _$identity);

  /// Serializes this ThreadMessage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadMessage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadMessage&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.senderType, _this.senderType) || other.senderType == _this.senderType)&&(identical(other.senderUserId, _this.senderUserId) || other.senderUserId == _this.senderUserId)&&(identical(other.senderShadowId, _this.senderShadowId) || other.senderShadowId == _this.senderShadowId)&&(identical(other.body, _this.body) || other.body == _this.body)&&(identical(other.disclosureLabel, _this.disclosureLabel) || other.disclosureLabel == _this.disclosureLabel)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadMessage;
  return Object.hash(runtimeType,_this.id,_this.threadId,_this.senderType,_this.senderUserId,_this.senderShadowId,_this.body,_this.disclosureLabel,_this.status,_this.createdAt);
}

@override
String toString() {
  final _this = this as ThreadMessage;
  return 'ThreadMessage(id: ${_this.id}, threadId: ${_this.threadId}, senderType: ${_this.senderType}, senderUserId: ${_this.senderUserId}, senderShadowId: ${_this.senderShadowId}, body: ${_this.body}, disclosureLabel: ${_this.disclosureLabel}, status: ${_this.status}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $ThreadMessageCopyWith<$Res>  {
  factory $ThreadMessageCopyWith(ThreadMessage value, $Res Function(ThreadMessage) _then) = _$ThreadMessageCopyWithImpl;
@useResult
$Res call({
 String id, String threadId, String senderType, String? senderUserId, String? senderShadowId, String body, String disclosureLabel, String status, DateTime createdAt
});




}
/// @nodoc
class _$ThreadMessageCopyWithImpl<$Res>
    implements $ThreadMessageCopyWith<$Res> {
  _$ThreadMessageCopyWithImpl(this._self, this._then);

  final ThreadMessage _self;
  final $Res Function(ThreadMessage) _then;

/// Create a copy of ThreadMessage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? threadId = null,Object? senderType = null,Object? senderUserId = freezed,Object? senderShadowId = freezed,Object? body = null,Object? disclosureLabel = null,Object? status = null,Object? createdAt = null,}) {
  return _then(ThreadMessage(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,senderType: null == senderType ? _self.senderType : senderType // ignore: cast_nullable_to_non_nullable
as String,senderUserId: freezed == senderUserId ? _self.senderUserId : senderUserId // ignore: cast_nullable_to_non_nullable
as String?,senderShadowId: freezed == senderShadowId ? _self.senderShadowId : senderShadowId // ignore: cast_nullable_to_non_nullable
as String?,body: null == body ? _self.body : body // ignore: cast_nullable_to_non_nullable
as String,disclosureLabel: null == disclosureLabel ? _self.disclosureLabel : disclosureLabel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadMessage].
extension ThreadMessagePatterns on ThreadMessage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadMessage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadMessage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadMessage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadMessage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadMessage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadMessage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadMessage() when $default != null:
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.createdAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _ThreadMessage():
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.createdAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String threadId,  String senderType,  String? senderUserId,  String? senderShadowId,  String body,  String disclosureLabel,  String status,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _ThreadMessage() when $default != null:
return $default(_that.id,_that.threadId,_that.senderType,_that.senderUserId,_that.senderShadowId,_that.body,_that.disclosureLabel,_that.status,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadMessage implements ThreadMessage {
  const _ThreadMessage({required this.id, required this.threadId, required this.senderType, this.senderUserId, this.senderShadowId, required this.body, required this.disclosureLabel, required this.status, required this.createdAt});
  factory _ThreadMessage.fromJson(Map<String, dynamic> json) => _$ThreadMessageFromJson(json);

@override final  String id;
@override final  String threadId;
@override final  String senderType;
@override final  String? senderUserId;
@override final  String? senderShadowId;
@override final  String body;
@override final  String disclosureLabel;
@override final  String status;
@override final  DateTime createdAt;

/// Create a copy of ThreadMessage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadMessageCopyWith<_ThreadMessage> get copyWith => __$ThreadMessageCopyWithImpl<_ThreadMessage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadMessageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadMessage&&(identical(other.id, id) || other.id == id)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.senderType, senderType) || other.senderType == senderType)&&(identical(other.senderUserId, senderUserId) || other.senderUserId == senderUserId)&&(identical(other.senderShadowId, senderShadowId) || other.senderShadowId == senderShadowId)&&(identical(other.body, body) || other.body == body)&&(identical(other.disclosureLabel, disclosureLabel) || other.disclosureLabel == disclosureLabel)&&(identical(other.status, status) || other.status == status)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,threadId,senderType,senderUserId,senderShadowId,body,disclosureLabel,status,createdAt);
}

@override
String toString() {
    return 'ThreadMessage(id: $id, threadId: $threadId, senderType: $senderType, senderUserId: $senderUserId, senderShadowId: $senderShadowId, body: $body, disclosureLabel: $disclosureLabel, status: $status, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$ThreadMessageCopyWith<$Res> implements $ThreadMessageCopyWith<$Res> {
  factory _$ThreadMessageCopyWith(_ThreadMessage value, $Res Function(_ThreadMessage) _then) = __$ThreadMessageCopyWithImpl;
@override @useResult
$Res call({
 String id, String threadId, String senderType, String? senderUserId, String? senderShadowId, String body, String disclosureLabel, String status, DateTime createdAt
});




}
/// @nodoc
class __$ThreadMessageCopyWithImpl<$Res>
    implements _$ThreadMessageCopyWith<$Res> {
  __$ThreadMessageCopyWithImpl(this._self, this._then);

  final _ThreadMessage _self;
  final $Res Function(_ThreadMessage) _then;

/// Create a copy of ThreadMessage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? threadId = null,Object? senderType = null,Object? senderUserId = freezed,Object? senderShadowId = freezed,Object? body = null,Object? disclosureLabel = null,Object? status = null,Object? createdAt = null,}) {
  return _then(_ThreadMessage(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,threadId: null == threadId ? _self.threadId : threadId // ignore: cast_nullable_to_non_nullable
as String,senderType: null == senderType ? _self.senderType : senderType // ignore: cast_nullable_to_non_nullable
as String,senderUserId: freezed == senderUserId ? _self.senderUserId : senderUserId // ignore: cast_nullable_to_non_nullable
as String?,senderShadowId: freezed == senderShadowId ? _self.senderShadowId : senderShadowId // ignore: cast_nullable_to_non_nullable
as String?,body: null == body ? _self.body : body // ignore: cast_nullable_to_non_nullable
as String,disclosureLabel: null == disclosureLabel ? _self.disclosureLabel : disclosureLabel // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadLastMessage {

 ThreadMessage get message;
/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadLastMessageCopyWith<ThreadLastMessage> get copyWith => _$ThreadLastMessageCopyWithImpl<ThreadLastMessage>(this as ThreadLastMessage, _$identity);

  /// Serializes this ThreadLastMessage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadLastMessage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadLastMessage&&(identical(other.message, _this.message) || other.message == _this.message));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadLastMessage;
  return Object.hash(runtimeType,_this.message);
}

@override
String toString() {
  final _this = this as ThreadLastMessage;
  return 'ThreadLastMessage(message: ${_this.message})';
}


}

/// @nodoc
abstract mixin class $ThreadLastMessageCopyWith<$Res>  {
  factory $ThreadLastMessageCopyWith(ThreadLastMessage value, $Res Function(ThreadLastMessage) _then) = _$ThreadLastMessageCopyWithImpl;
@useResult
$Res call({
 ThreadMessage message
});


$ThreadMessageCopyWith<$Res> get message;

}
/// @nodoc
class _$ThreadLastMessageCopyWithImpl<$Res>
    implements $ThreadLastMessageCopyWith<$Res> {
  _$ThreadLastMessageCopyWithImpl(this._self, this._then);

  final ThreadLastMessage _self;
  final $Res Function(ThreadLastMessage) _then;

/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? message = null,}) {
  return _then(ThreadLastMessage(
message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessage,
  ));
}
/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageCopyWith<$Res> get message {
  
  return $ThreadMessageCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadLastMessage].
extension ThreadLastMessagePatterns on ThreadLastMessage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadLastMessage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadLastMessage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadLastMessage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadLastMessage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadLastMessage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadLastMessage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadMessage message)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadLastMessage() when $default != null:
return $default(_that.message);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadMessage message)  $default,) {final _that = this;
switch (_that) {
case _ThreadLastMessage():
return $default(_that.message);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadMessage message)?  $default,) {final _that = this;
switch (_that) {
case _ThreadLastMessage() when $default != null:
return $default(_that.message);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadLastMessage implements ThreadLastMessage {
  const _ThreadLastMessage({required this.message});
  factory _ThreadLastMessage.fromJson(Map<String, dynamic> json) => _$ThreadLastMessageFromJson(json);

@override final  ThreadMessage message;

/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadLastMessageCopyWith<_ThreadLastMessage> get copyWith => __$ThreadLastMessageCopyWithImpl<_ThreadLastMessage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadLastMessageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadLastMessage&&(identical(other.message, message) || other.message == message));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,message);
}

@override
String toString() {
    return 'ThreadLastMessage(message: $message)';
}


}

/// @nodoc
abstract mixin class _$ThreadLastMessageCopyWith<$Res> implements $ThreadLastMessageCopyWith<$Res> {
  factory _$ThreadLastMessageCopyWith(_ThreadLastMessage value, $Res Function(_ThreadLastMessage) _then) = __$ThreadLastMessageCopyWithImpl;
@override @useResult
$Res call({
 ThreadMessage message
});


@override $ThreadMessageCopyWith<$Res> get message;

}
/// @nodoc
class __$ThreadLastMessageCopyWithImpl<$Res>
    implements _$ThreadLastMessageCopyWith<$Res> {
  __$ThreadLastMessageCopyWithImpl(this._self, this._then);

  final _ThreadLastMessage _self;
  final $Res Function(_ThreadLastMessage) _then;

/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? message = null,}) {
  return _then(_ThreadLastMessage(
message: null == message ? _self.message : message // ignore: cast_nullable_to_non_nullable
as ThreadMessage,
  ));
}

/// Create a copy of ThreadLastMessage
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadMessageCopyWith<$Res> get message {
  
  return $ThreadMessageCopyWith<$Res>(_self.message, (value) {
    return _then(_self.copyWith(message: value));
  });
}
}


/// @nodoc
mixin _$PendingDecision {

 String get approvalId; String get actionDescription; String get actionCategory; int get costCents; String? get currency; DateTime get expiresAt;
/// Create a copy of PendingDecision
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$PendingDecisionCopyWith<PendingDecision> get copyWith => _$PendingDecisionCopyWithImpl<PendingDecision>(this as PendingDecision, _$identity);

  /// Serializes this PendingDecision to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as PendingDecision;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is PendingDecision&&(identical(other.approvalId, _this.approvalId) || other.approvalId == _this.approvalId)&&(identical(other.actionDescription, _this.actionDescription) || other.actionDescription == _this.actionDescription)&&(identical(other.actionCategory, _this.actionCategory) || other.actionCategory == _this.actionCategory)&&(identical(other.costCents, _this.costCents) || other.costCents == _this.costCents)&&(identical(other.currency, _this.currency) || other.currency == _this.currency)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as PendingDecision;
  return Object.hash(runtimeType,_this.approvalId,_this.actionDescription,_this.actionCategory,_this.costCents,_this.currency,_this.expiresAt);
}

@override
String toString() {
  final _this = this as PendingDecision;
  return 'PendingDecision(approvalId: ${_this.approvalId}, actionDescription: ${_this.actionDescription}, actionCategory: ${_this.actionCategory}, costCents: ${_this.costCents}, currency: ${_this.currency}, expiresAt: ${_this.expiresAt})';
}


}

/// @nodoc
abstract mixin class $PendingDecisionCopyWith<$Res>  {
  factory $PendingDecisionCopyWith(PendingDecision value, $Res Function(PendingDecision) _then) = _$PendingDecisionCopyWithImpl;
@useResult
$Res call({
 String approvalId, String actionDescription, String actionCategory, int costCents, String? currency, DateTime expiresAt
});




}
/// @nodoc
class _$PendingDecisionCopyWithImpl<$Res>
    implements $PendingDecisionCopyWith<$Res> {
  _$PendingDecisionCopyWithImpl(this._self, this._then);

  final PendingDecision _self;
  final $Res Function(PendingDecision) _then;

/// Create a copy of PendingDecision
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? approvalId = null,Object? actionDescription = null,Object? actionCategory = null,Object? costCents = null,Object? currency = freezed,Object? expiresAt = null,}) {
  return _then(PendingDecision(
approvalId: null == approvalId ? _self.approvalId : approvalId // ignore: cast_nullable_to_non_nullable
as String,actionDescription: null == actionDescription ? _self.actionDescription : actionDescription // ignore: cast_nullable_to_non_nullable
as String,actionCategory: null == actionCategory ? _self.actionCategory : actionCategory // ignore: cast_nullable_to_non_nullable
as String,costCents: null == costCents ? _self.costCents : costCents // ignore: cast_nullable_to_non_nullable
as int,currency: freezed == currency ? _self.currency : currency // ignore: cast_nullable_to_non_nullable
as String?,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [PendingDecision].
extension PendingDecisionPatterns on PendingDecision {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _PendingDecision value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _PendingDecision() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _PendingDecision value)  $default,){
final _that = this;
switch (_that) {
case _PendingDecision():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _PendingDecision value)?  $default,){
final _that = this;
switch (_that) {
case _PendingDecision() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String approvalId,  String actionDescription,  String actionCategory,  int costCents,  String? currency,  DateTime expiresAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _PendingDecision() when $default != null:
return $default(_that.approvalId,_that.actionDescription,_that.actionCategory,_that.costCents,_that.currency,_that.expiresAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String approvalId,  String actionDescription,  String actionCategory,  int costCents,  String? currency,  DateTime expiresAt)  $default,) {final _that = this;
switch (_that) {
case _PendingDecision():
return $default(_that.approvalId,_that.actionDescription,_that.actionCategory,_that.costCents,_that.currency,_that.expiresAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String approvalId,  String actionDescription,  String actionCategory,  int costCents,  String? currency,  DateTime expiresAt)?  $default,) {final _that = this;
switch (_that) {
case _PendingDecision() when $default != null:
return $default(_that.approvalId,_that.actionDescription,_that.actionCategory,_that.costCents,_that.currency,_that.expiresAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _PendingDecision implements PendingDecision {
  const _PendingDecision({required this.approvalId, required this.actionDescription, required this.actionCategory, required this.costCents, this.currency, required this.expiresAt});
  factory _PendingDecision.fromJson(Map<String, dynamic> json) => _$PendingDecisionFromJson(json);

@override final  String approvalId;
@override final  String actionDescription;
@override final  String actionCategory;
@override final  int costCents;
@override final  String? currency;
@override final  DateTime expiresAt;

/// Create a copy of PendingDecision
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$PendingDecisionCopyWith<_PendingDecision> get copyWith => __$PendingDecisionCopyWithImpl<_PendingDecision>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$PendingDecisionToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _PendingDecision&&(identical(other.approvalId, approvalId) || other.approvalId == approvalId)&&(identical(other.actionDescription, actionDescription) || other.actionDescription == actionDescription)&&(identical(other.actionCategory, actionCategory) || other.actionCategory == actionCategory)&&(identical(other.costCents, costCents) || other.costCents == costCents)&&(identical(other.currency, currency) || other.currency == currency)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,approvalId,actionDescription,actionCategory,costCents,currency,expiresAt);
}

@override
String toString() {
    return 'PendingDecision(approvalId: $approvalId, actionDescription: $actionDescription, actionCategory: $actionCategory, costCents: $costCents, currency: $currency, expiresAt: $expiresAt)';
}


}

/// @nodoc
abstract mixin class _$PendingDecisionCopyWith<$Res> implements $PendingDecisionCopyWith<$Res> {
  factory _$PendingDecisionCopyWith(_PendingDecision value, $Res Function(_PendingDecision) _then) = __$PendingDecisionCopyWithImpl;
@override @useResult
$Res call({
 String approvalId, String actionDescription, String actionCategory, int costCents, String? currency, DateTime expiresAt
});




}
/// @nodoc
class __$PendingDecisionCopyWithImpl<$Res>
    implements _$PendingDecisionCopyWith<$Res> {
  __$PendingDecisionCopyWithImpl(this._self, this._then);

  final _PendingDecision _self;
  final $Res Function(_PendingDecision) _then;

/// Create a copy of PendingDecision
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? approvalId = null,Object? actionDescription = null,Object? actionCategory = null,Object? costCents = null,Object? currency = freezed,Object? expiresAt = null,}) {
  return _then(_PendingDecision(
approvalId: null == approvalId ? _self.approvalId : approvalId // ignore: cast_nullable_to_non_nullable
as String,actionDescription: null == actionDescription ? _self.actionDescription : actionDescription // ignore: cast_nullable_to_non_nullable
as String,actionCategory: null == actionCategory ? _self.actionCategory : actionCategory // ignore: cast_nullable_to_non_nullable
as String,costCents: null == costCents ? _self.costCents : costCents // ignore: cast_nullable_to_non_nullable
as int,currency: freezed == currency ? _self.currency : currency // ignore: cast_nullable_to_non_nullable
as String?,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ThreadListItem {

 ThreadEntity get thread; UserSummary? get counterpart; ThreadLastMessage? get lastMessage; bool get waitingForOwner;@JsonKey(required: true) PendingDecision? get pendingDecision; String? get title;
/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadListItemCopyWith<ThreadListItem> get copyWith => _$ThreadListItemCopyWithImpl<ThreadListItem>(this as ThreadListItem, _$identity);

  /// Serializes this ThreadListItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadListItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadListItem&&(identical(other.thread, _this.thread) || other.thread == _this.thread)&&(identical(other.counterpart, _this.counterpart) || other.counterpart == _this.counterpart)&&(identical(other.lastMessage, _this.lastMessage) || other.lastMessage == _this.lastMessage)&&(identical(other.waitingForOwner, _this.waitingForOwner) || other.waitingForOwner == _this.waitingForOwner)&&(identical(other.pendingDecision, _this.pendingDecision) || other.pendingDecision == _this.pendingDecision)&&(identical(other.title, _this.title) || other.title == _this.title));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadListItem;
  return Object.hash(runtimeType,_this.thread,_this.counterpart,_this.lastMessage,_this.waitingForOwner,_this.pendingDecision,_this.title);
}

@override
String toString() {
  final _this = this as ThreadListItem;
  return 'ThreadListItem(thread: ${_this.thread}, counterpart: ${_this.counterpart}, lastMessage: ${_this.lastMessage}, waitingForOwner: ${_this.waitingForOwner}, pendingDecision: ${_this.pendingDecision}, title: ${_this.title})';
}


}

/// @nodoc
abstract mixin class $ThreadListItemCopyWith<$Res>  {
  factory $ThreadListItemCopyWith(ThreadListItem value, $Res Function(ThreadListItem) _then) = _$ThreadListItemCopyWithImpl;
@useResult
$Res call({
 ThreadEntity thread, UserSummary? counterpart, ThreadLastMessage? lastMessage, bool waitingForOwner,@JsonKey(required: true) PendingDecision? pendingDecision, String? title
});


$ThreadEntityCopyWith<$Res> get thread;$UserSummaryCopyWith<$Res>? get counterpart;$ThreadLastMessageCopyWith<$Res>? get lastMessage;$PendingDecisionCopyWith<$Res>? get pendingDecision;

}
/// @nodoc
class _$ThreadListItemCopyWithImpl<$Res>
    implements $ThreadListItemCopyWith<$Res> {
  _$ThreadListItemCopyWithImpl(this._self, this._then);

  final ThreadListItem _self;
  final $Res Function(ThreadListItem) _then;

/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? thread = null,Object? counterpart = freezed,Object? lastMessage = freezed,Object? waitingForOwner = null,Object? pendingDecision = freezed,Object? title = freezed,}) {
  return _then(ThreadListItem(
thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,counterpart: freezed == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as UserSummary?,lastMessage: freezed == lastMessage ? _self.lastMessage : lastMessage // ignore: cast_nullable_to_non_nullable
as ThreadLastMessage?,waitingForOwner: null == waitingForOwner ? _self.waitingForOwner : waitingForOwner // ignore: cast_nullable_to_non_nullable
as bool,pendingDecision: freezed == pendingDecision ? _self.pendingDecision : pendingDecision // ignore: cast_nullable_to_non_nullable
as PendingDecision?,title: freezed == title ? _self.title : title // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}
/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {
  
  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$UserSummaryCopyWith<$Res>? get counterpart {
    if (_self.counterpart == null) {
    return null;
  }

  return $UserSummaryCopyWith<$Res>(_self.counterpart!, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadLastMessageCopyWith<$Res>? get lastMessage {
    if (_self.lastMessage == null) {
    return null;
  }

  return $ThreadLastMessageCopyWith<$Res>(_self.lastMessage!, (value) {
    return _then(_self.copyWith(lastMessage: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$PendingDecisionCopyWith<$Res>? get pendingDecision {
    if (_self.pendingDecision == null) {
    return null;
  }

  return $PendingDecisionCopyWith<$Res>(_self.pendingDecision!, (value) {
    return _then(_self.copyWith(pendingDecision: value));
  });
}
}


/// Adds pattern-matching-related methods to [ThreadListItem].
extension ThreadListItemPatterns on ThreadListItem {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadListItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadListItem() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadListItem value)  $default,){
final _that = this;
switch (_that) {
case _ThreadListItem():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadListItem value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadListItem() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ThreadEntity thread,  UserSummary? counterpart,  ThreadLastMessage? lastMessage,  bool waitingForOwner, @JsonKey(required: true)  PendingDecision? pendingDecision,  String? title)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadListItem() when $default != null:
return $default(_that.thread,_that.counterpart,_that.lastMessage,_that.waitingForOwner,_that.pendingDecision,_that.title);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ThreadEntity thread,  UserSummary? counterpart,  ThreadLastMessage? lastMessage,  bool waitingForOwner, @JsonKey(required: true)  PendingDecision? pendingDecision,  String? title)  $default,) {final _that = this;
switch (_that) {
case _ThreadListItem():
return $default(_that.thread,_that.counterpart,_that.lastMessage,_that.waitingForOwner,_that.pendingDecision,_that.title);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ThreadEntity thread,  UserSummary? counterpart,  ThreadLastMessage? lastMessage,  bool waitingForOwner, @JsonKey(required: true)  PendingDecision? pendingDecision,  String? title)?  $default,) {final _that = this;
switch (_that) {
case _ThreadListItem() when $default != null:
return $default(_that.thread,_that.counterpart,_that.lastMessage,_that.waitingForOwner,_that.pendingDecision,_that.title);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadListItem implements ThreadListItem {
  const _ThreadListItem({required this.thread, this.counterpart, this.lastMessage, required this.waitingForOwner, @JsonKey(required: true) required this.pendingDecision, this.title});
  factory _ThreadListItem.fromJson(Map<String, dynamic> json) => _$ThreadListItemFromJson(json);

@override final  ThreadEntity thread;
@override final  UserSummary? counterpart;
@override final  ThreadLastMessage? lastMessage;
@override final  bool waitingForOwner;
@override@JsonKey(required: true) final  PendingDecision? pendingDecision;
@override final  String? title;

/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadListItemCopyWith<_ThreadListItem> get copyWith => __$ThreadListItemCopyWithImpl<_ThreadListItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadListItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadListItem&&(identical(other.thread, thread) || other.thread == thread)&&(identical(other.counterpart, counterpart) || other.counterpart == counterpart)&&(identical(other.lastMessage, lastMessage) || other.lastMessage == lastMessage)&&(identical(other.waitingForOwner, waitingForOwner) || other.waitingForOwner == waitingForOwner)&&(identical(other.pendingDecision, pendingDecision) || other.pendingDecision == pendingDecision)&&(identical(other.title, title) || other.title == title));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,thread,counterpart,lastMessage,waitingForOwner,pendingDecision,title);
}

@override
String toString() {
    return 'ThreadListItem(thread: $thread, counterpart: $counterpart, lastMessage: $lastMessage, waitingForOwner: $waitingForOwner, pendingDecision: $pendingDecision, title: $title)';
}


}

/// @nodoc
abstract mixin class _$ThreadListItemCopyWith<$Res> implements $ThreadListItemCopyWith<$Res> {
  factory _$ThreadListItemCopyWith(_ThreadListItem value, $Res Function(_ThreadListItem) _then) = __$ThreadListItemCopyWithImpl;
@override @useResult
$Res call({
 ThreadEntity thread, UserSummary? counterpart, ThreadLastMessage? lastMessage, bool waitingForOwner,@JsonKey(required: true) PendingDecision? pendingDecision, String? title
});


@override $ThreadEntityCopyWith<$Res> get thread;@override $UserSummaryCopyWith<$Res>? get counterpart;@override $ThreadLastMessageCopyWith<$Res>? get lastMessage;@override $PendingDecisionCopyWith<$Res>? get pendingDecision;

}
/// @nodoc
class __$ThreadListItemCopyWithImpl<$Res>
    implements _$ThreadListItemCopyWith<$Res> {
  __$ThreadListItemCopyWithImpl(this._self, this._then);

  final _ThreadListItem _self;
  final $Res Function(_ThreadListItem) _then;

/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? thread = null,Object? counterpart = freezed,Object? lastMessage = freezed,Object? waitingForOwner = null,Object? pendingDecision = freezed,Object? title = freezed,}) {
  return _then(_ThreadListItem(
thread: null == thread ? _self.thread : thread // ignore: cast_nullable_to_non_nullable
as ThreadEntity,counterpart: freezed == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as UserSummary?,lastMessage: freezed == lastMessage ? _self.lastMessage : lastMessage // ignore: cast_nullable_to_non_nullable
as ThreadLastMessage?,waitingForOwner: null == waitingForOwner ? _self.waitingForOwner : waitingForOwner // ignore: cast_nullable_to_non_nullable
as bool,pendingDecision: freezed == pendingDecision ? _self.pendingDecision : pendingDecision // ignore: cast_nullable_to_non_nullable
as PendingDecision?,title: freezed == title ? _self.title : title // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadEntityCopyWith<$Res> get thread {
  
  return $ThreadEntityCopyWith<$Res>(_self.thread, (value) {
    return _then(_self.copyWith(thread: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$UserSummaryCopyWith<$Res>? get counterpart {
    if (_self.counterpart == null) {
    return null;
  }

  return $UserSummaryCopyWith<$Res>(_self.counterpart!, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ThreadLastMessageCopyWith<$Res>? get lastMessage {
    if (_self.lastMessage == null) {
    return null;
  }

  return $ThreadLastMessageCopyWith<$Res>(_self.lastMessage!, (value) {
    return _then(_self.copyWith(lastMessage: value));
  });
}/// Create a copy of ThreadListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$PendingDecisionCopyWith<$Res>? get pendingDecision {
    if (_self.pendingDecision == null) {
    return null;
  }

  return $PendingDecisionCopyWith<$Res>(_self.pendingDecision!, (value) {
    return _then(_self.copyWith(pendingDecision: value));
  });
}
}


/// @nodoc
mixin _$ThreadPage {

 List<ThreadListItem> get items; String? get nextCursor;
/// Create a copy of ThreadPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ThreadPageCopyWith<ThreadPage> get copyWith => _$ThreadPageCopyWithImpl<ThreadPage>(this as ThreadPage, _$identity);

  /// Serializes this ThreadPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ThreadPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ThreadPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ThreadPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ThreadPage;
  return 'ThreadPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ThreadPageCopyWith<$Res>  {
  factory $ThreadPageCopyWith(ThreadPage value, $Res Function(ThreadPage) _then) = _$ThreadPageCopyWithImpl;
@useResult
$Res call({
 List<ThreadListItem> items, String? nextCursor
});




}
/// @nodoc
class _$ThreadPageCopyWithImpl<$Res>
    implements $ThreadPageCopyWith<$Res> {
  _$ThreadPageCopyWithImpl(this._self, this._then);

  final ThreadPage _self;
  final $Res Function(ThreadPage) _then;

/// Create a copy of ThreadPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ThreadPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ThreadPage].
extension ThreadPagePatterns on ThreadPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ThreadPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ThreadPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ThreadPage value)  $default,){
final _that = this;
switch (_that) {
case _ThreadPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ThreadPage value)?  $default,){
final _that = this;
switch (_that) {
case _ThreadPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ThreadListItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ThreadPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ThreadListItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ThreadPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ThreadListItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ThreadPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ThreadPage implements ThreadPage {
  const _ThreadPage({required  List<ThreadListItem> items, this.nextCursor}): _items = items;
  factory _ThreadPage.fromJson(Map<String, dynamic> json) => _$ThreadPageFromJson(json);

 final  List<ThreadListItem> _items;
@override List<ThreadListItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ThreadPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ThreadPageCopyWith<_ThreadPage> get copyWith => __$ThreadPageCopyWithImpl<_ThreadPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ThreadPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ThreadPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ThreadPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ThreadPageCopyWith<$Res> implements $ThreadPageCopyWith<$Res> {
  factory _$ThreadPageCopyWith(_ThreadPage value, $Res Function(_ThreadPage) _then) = __$ThreadPageCopyWithImpl;
@override @useResult
$Res call({
 List<ThreadListItem> items, String? nextCursor
});




}
/// @nodoc
class __$ThreadPageCopyWithImpl<$Res>
    implements _$ThreadPageCopyWith<$Res> {
  __$ThreadPageCopyWithImpl(this._self, this._then);

  final _ThreadPage _self;
  final $Res Function(_ThreadPage) _then;

/// Create a copy of ThreadPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ThreadPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ThreadListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$ApprovalEntity {

 String get id; String get actionId; String get ownerUserId; String get status; String? get note; DateTime get createdAt; DateTime get expiresAt; DateTime? get decidedAt;
/// Create a copy of ApprovalEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ApprovalEntityCopyWith<ApprovalEntity> get copyWith => _$ApprovalEntityCopyWithImpl<ApprovalEntity>(this as ApprovalEntity, _$identity);

  /// Serializes this ApprovalEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ApprovalEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ApprovalEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.actionId, _this.actionId) || other.actionId == _this.actionId)&&(identical(other.ownerUserId, _this.ownerUserId) || other.ownerUserId == _this.ownerUserId)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.note, _this.note) || other.note == _this.note)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt)&&(identical(other.decidedAt, _this.decidedAt) || other.decidedAt == _this.decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ApprovalEntity;
  return Object.hash(runtimeType,_this.id,_this.actionId,_this.ownerUserId,_this.status,_this.note,_this.createdAt,_this.expiresAt,_this.decidedAt);
}

@override
String toString() {
  final _this = this as ApprovalEntity;
  return 'ApprovalEntity(id: ${_this.id}, actionId: ${_this.actionId}, ownerUserId: ${_this.ownerUserId}, status: ${_this.status}, note: ${_this.note}, createdAt: ${_this.createdAt}, expiresAt: ${_this.expiresAt}, decidedAt: ${_this.decidedAt})';
}


}

/// @nodoc
abstract mixin class $ApprovalEntityCopyWith<$Res>  {
  factory $ApprovalEntityCopyWith(ApprovalEntity value, $Res Function(ApprovalEntity) _then) = _$ApprovalEntityCopyWithImpl;
@useResult
$Res call({
 String id, String actionId, String ownerUserId, String status, String? note, DateTime createdAt, DateTime expiresAt, DateTime? decidedAt
});




}
/// @nodoc
class _$ApprovalEntityCopyWithImpl<$Res>
    implements $ApprovalEntityCopyWith<$Res> {
  _$ApprovalEntityCopyWithImpl(this._self, this._then);

  final ApprovalEntity _self;
  final $Res Function(ApprovalEntity) _then;

/// Create a copy of ApprovalEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? actionId = null,Object? ownerUserId = null,Object? status = null,Object? note = freezed,Object? createdAt = null,Object? expiresAt = null,Object? decidedAt = freezed,}) {
  return _then(ApprovalEntity(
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


/// Adds pattern-matching-related methods to [ApprovalEntity].
extension ApprovalEntityPatterns on ApprovalEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ApprovalEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ApprovalEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ApprovalEntity value)  $default,){
final _that = this;
switch (_that) {
case _ApprovalEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ApprovalEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ApprovalEntity() when $default != null:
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
case _ApprovalEntity() when $default != null:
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
case _ApprovalEntity():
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
case _ApprovalEntity() when $default != null:
return $default(_that.id,_that.actionId,_that.ownerUserId,_that.status,_that.note,_that.createdAt,_that.expiresAt,_that.decidedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ApprovalEntity implements ApprovalEntity {
  const _ApprovalEntity({required this.id, required this.actionId, required this.ownerUserId, required this.status, this.note, required this.createdAt, required this.expiresAt, this.decidedAt});
  factory _ApprovalEntity.fromJson(Map<String, dynamic> json) => _$ApprovalEntityFromJson(json);

@override final  String id;
@override final  String actionId;
@override final  String ownerUserId;
@override final  String status;
@override final  String? note;
@override final  DateTime createdAt;
@override final  DateTime expiresAt;
@override final  DateTime? decidedAt;

/// Create a copy of ApprovalEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ApprovalEntityCopyWith<_ApprovalEntity> get copyWith => __$ApprovalEntityCopyWithImpl<_ApprovalEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ApprovalEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ApprovalEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.actionId, actionId) || other.actionId == actionId)&&(identical(other.ownerUserId, ownerUserId) || other.ownerUserId == ownerUserId)&&(identical(other.status, status) || other.status == status)&&(identical(other.note, note) || other.note == note)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt)&&(identical(other.decidedAt, decidedAt) || other.decidedAt == decidedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,actionId,ownerUserId,status,note,createdAt,expiresAt,decidedAt);
}

@override
String toString() {
    return 'ApprovalEntity(id: $id, actionId: $actionId, ownerUserId: $ownerUserId, status: $status, note: $note, createdAt: $createdAt, expiresAt: $expiresAt, decidedAt: $decidedAt)';
}


}

/// @nodoc
abstract mixin class _$ApprovalEntityCopyWith<$Res> implements $ApprovalEntityCopyWith<$Res> {
  factory _$ApprovalEntityCopyWith(_ApprovalEntity value, $Res Function(_ApprovalEntity) _then) = __$ApprovalEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String actionId, String ownerUserId, String status, String? note, DateTime createdAt, DateTime expiresAt, DateTime? decidedAt
});




}
/// @nodoc
class __$ApprovalEntityCopyWithImpl<$Res>
    implements _$ApprovalEntityCopyWith<$Res> {
  __$ApprovalEntityCopyWithImpl(this._self, this._then);

  final _ApprovalEntity _self;
  final $Res Function(_ApprovalEntity) _then;

/// Create a copy of ApprovalEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? actionId = null,Object? ownerUserId = null,Object? status = null,Object? note = freezed,Object? createdAt = null,Object? expiresAt = null,Object? decidedAt = freezed,}) {
  return _then(_ApprovalEntity(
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
mixin _$ActionEntity {

 String get id; String get threadId; String get actorShadowId; String get ownerUserId; String get category; String get targetService; String get description; String get riskLevel; String get status; bool get reversible; int get costCents; String? get externalReference; DateTime get createdAt; DateTime? get executedAt;
/// Create a copy of ActionEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ActionEntityCopyWith<ActionEntity> get copyWith => _$ActionEntityCopyWithImpl<ActionEntity>(this as ActionEntity, _$identity);

  /// Serializes this ActionEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ActionEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ActionEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.threadId, _this.threadId) || other.threadId == _this.threadId)&&(identical(other.actorShadowId, _this.actorShadowId) || other.actorShadowId == _this.actorShadowId)&&(identical(other.ownerUserId, _this.ownerUserId) || other.ownerUserId == _this.ownerUserId)&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.targetService, _this.targetService) || other.targetService == _this.targetService)&&(identical(other.description, _this.description) || other.description == _this.description)&&(identical(other.riskLevel, _this.riskLevel) || other.riskLevel == _this.riskLevel)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.reversible, _this.reversible) || other.reversible == _this.reversible)&&(identical(other.costCents, _this.costCents) || other.costCents == _this.costCents)&&(identical(other.externalReference, _this.externalReference) || other.externalReference == _this.externalReference)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.executedAt, _this.executedAt) || other.executedAt == _this.executedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ActionEntity;
  return Object.hash(runtimeType,_this.id,_this.threadId,_this.actorShadowId,_this.ownerUserId,_this.category,_this.targetService,_this.description,_this.riskLevel,_this.status,_this.reversible,_this.costCents,_this.externalReference,_this.createdAt,_this.executedAt);
}

@override
String toString() {
  final _this = this as ActionEntity;
  return 'ActionEntity(id: ${_this.id}, threadId: ${_this.threadId}, actorShadowId: ${_this.actorShadowId}, ownerUserId: ${_this.ownerUserId}, category: ${_this.category}, targetService: ${_this.targetService}, description: ${_this.description}, riskLevel: ${_this.riskLevel}, status: ${_this.status}, reversible: ${_this.reversible}, costCents: ${_this.costCents}, externalReference: ${_this.externalReference}, createdAt: ${_this.createdAt}, executedAt: ${_this.executedAt})';
}


}

/// @nodoc
abstract mixin class $ActionEntityCopyWith<$Res>  {
  factory $ActionEntityCopyWith(ActionEntity value, $Res Function(ActionEntity) _then) = _$ActionEntityCopyWithImpl;
@useResult
$Res call({
 String id, String threadId, String actorShadowId, String ownerUserId, String category, String targetService, String description, String riskLevel, String status, bool reversible, int costCents, String? externalReference, DateTime createdAt, DateTime? executedAt
});




}
/// @nodoc
class _$ActionEntityCopyWithImpl<$Res>
    implements $ActionEntityCopyWith<$Res> {
  _$ActionEntityCopyWithImpl(this._self, this._then);

  final ActionEntity _self;
  final $Res Function(ActionEntity) _then;

/// Create a copy of ActionEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? threadId = null,Object? actorShadowId = null,Object? ownerUserId = null,Object? category = null,Object? targetService = null,Object? description = null,Object? riskLevel = null,Object? status = null,Object? reversible = null,Object? costCents = null,Object? externalReference = freezed,Object? createdAt = null,Object? executedAt = freezed,}) {
  return _then(ActionEntity(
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


/// Adds pattern-matching-related methods to [ActionEntity].
extension ActionEntityPatterns on ActionEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ActionEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ActionEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ActionEntity value)  $default,){
final _that = this;
switch (_that) {
case _ActionEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ActionEntity value)?  $default,){
final _that = this;
switch (_that) {
case _ActionEntity() when $default != null:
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
case _ActionEntity() when $default != null:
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
case _ActionEntity():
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
case _ActionEntity() when $default != null:
return $default(_that.id,_that.threadId,_that.actorShadowId,_that.ownerUserId,_that.category,_that.targetService,_that.description,_that.riskLevel,_that.status,_that.reversible,_that.costCents,_that.externalReference,_that.createdAt,_that.executedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ActionEntity implements ActionEntity {
  const _ActionEntity({required this.id, required this.threadId, required this.actorShadowId, required this.ownerUserId, required this.category, required this.targetService, required this.description, required this.riskLevel, required this.status, required this.reversible, required this.costCents, this.externalReference, required this.createdAt, this.executedAt});
  factory _ActionEntity.fromJson(Map<String, dynamic> json) => _$ActionEntityFromJson(json);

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

/// Create a copy of ActionEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ActionEntityCopyWith<_ActionEntity> get copyWith => __$ActionEntityCopyWithImpl<_ActionEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ActionEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ActionEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.threadId, threadId) || other.threadId == threadId)&&(identical(other.actorShadowId, actorShadowId) || other.actorShadowId == actorShadowId)&&(identical(other.ownerUserId, ownerUserId) || other.ownerUserId == ownerUserId)&&(identical(other.category, category) || other.category == category)&&(identical(other.targetService, targetService) || other.targetService == targetService)&&(identical(other.description, description) || other.description == description)&&(identical(other.riskLevel, riskLevel) || other.riskLevel == riskLevel)&&(identical(other.status, status) || other.status == status)&&(identical(other.reversible, reversible) || other.reversible == reversible)&&(identical(other.costCents, costCents) || other.costCents == costCents)&&(identical(other.externalReference, externalReference) || other.externalReference == externalReference)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.executedAt, executedAt) || other.executedAt == executedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,threadId,actorShadowId,ownerUserId,category,targetService,description,riskLevel,status,reversible,costCents,externalReference,createdAt,executedAt);
}

@override
String toString() {
    return 'ActionEntity(id: $id, threadId: $threadId, actorShadowId: $actorShadowId, ownerUserId: $ownerUserId, category: $category, targetService: $targetService, description: $description, riskLevel: $riskLevel, status: $status, reversible: $reversible, costCents: $costCents, externalReference: $externalReference, createdAt: $createdAt, executedAt: $executedAt)';
}


}

/// @nodoc
abstract mixin class _$ActionEntityCopyWith<$Res> implements $ActionEntityCopyWith<$Res> {
  factory _$ActionEntityCopyWith(_ActionEntity value, $Res Function(_ActionEntity) _then) = __$ActionEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String threadId, String actorShadowId, String ownerUserId, String category, String targetService, String description, String riskLevel, String status, bool reversible, int costCents, String? externalReference, DateTime createdAt, DateTime? executedAt
});




}
/// @nodoc
class __$ActionEntityCopyWithImpl<$Res>
    implements _$ActionEntityCopyWith<$Res> {
  __$ActionEntityCopyWithImpl(this._self, this._then);

  final _ActionEntity _self;
  final $Res Function(_ActionEntity) _then;

/// Create a copy of ActionEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? threadId = null,Object? actorShadowId = null,Object? ownerUserId = null,Object? category = null,Object? targetService = null,Object? description = null,Object? riskLevel = null,Object? status = null,Object? reversible = null,Object? costCents = null,Object? externalReference = freezed,Object? createdAt = null,Object? executedAt = freezed,}) {
  return _then(_ActionEntity(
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
mixin _$ApprovalListItem {

 ApprovalEntity get approval; ActionEntity get action;
/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ApprovalListItemCopyWith<ApprovalListItem> get copyWith => _$ApprovalListItemCopyWithImpl<ApprovalListItem>(this as ApprovalListItem, _$identity);

  /// Serializes this ApprovalListItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ApprovalListItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ApprovalListItem&&(identical(other.approval, _this.approval) || other.approval == _this.approval)&&(identical(other.action, _this.action) || other.action == _this.action));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ApprovalListItem;
  return Object.hash(runtimeType,_this.approval,_this.action);
}

@override
String toString() {
  final _this = this as ApprovalListItem;
  return 'ApprovalListItem(approval: ${_this.approval}, action: ${_this.action})';
}


}

/// @nodoc
abstract mixin class $ApprovalListItemCopyWith<$Res>  {
  factory $ApprovalListItemCopyWith(ApprovalListItem value, $Res Function(ApprovalListItem) _then) = _$ApprovalListItemCopyWithImpl;
@useResult
$Res call({
 ApprovalEntity approval, ActionEntity action
});


$ApprovalEntityCopyWith<$Res> get approval;$ActionEntityCopyWith<$Res> get action;

}
/// @nodoc
class _$ApprovalListItemCopyWithImpl<$Res>
    implements $ApprovalListItemCopyWith<$Res> {
  _$ApprovalListItemCopyWithImpl(this._self, this._then);

  final ApprovalListItem _self;
  final $Res Function(ApprovalListItem) _then;

/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? approval = null,Object? action = null,}) {
  return _then(ApprovalListItem(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ApprovalEntity,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ActionEntity,
  ));
}
/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ApprovalEntityCopyWith<$Res> get approval {
  
  return $ApprovalEntityCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ActionEntityCopyWith<$Res> get action {
  
  return $ActionEntityCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}
}


/// Adds pattern-matching-related methods to [ApprovalListItem].
extension ApprovalListItemPatterns on ApprovalListItem {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ApprovalListItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ApprovalListItem() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ApprovalListItem value)  $default,){
final _that = this;
switch (_that) {
case _ApprovalListItem():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ApprovalListItem value)?  $default,){
final _that = this;
switch (_that) {
case _ApprovalListItem() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( ApprovalEntity approval,  ActionEntity action)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ApprovalListItem() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( ApprovalEntity approval,  ActionEntity action)  $default,) {final _that = this;
switch (_that) {
case _ApprovalListItem():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( ApprovalEntity approval,  ActionEntity action)?  $default,) {final _that = this;
switch (_that) {
case _ApprovalListItem() when $default != null:
return $default(_that.approval,_that.action);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ApprovalListItem implements ApprovalListItem {
  const _ApprovalListItem({required this.approval, required this.action});
  factory _ApprovalListItem.fromJson(Map<String, dynamic> json) => _$ApprovalListItemFromJson(json);

@override final  ApprovalEntity approval;
@override final  ActionEntity action;

/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ApprovalListItemCopyWith<_ApprovalListItem> get copyWith => __$ApprovalListItemCopyWithImpl<_ApprovalListItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ApprovalListItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ApprovalListItem&&(identical(other.approval, approval) || other.approval == approval)&&(identical(other.action, action) || other.action == action));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,approval,action);
}

@override
String toString() {
    return 'ApprovalListItem(approval: $approval, action: $action)';
}


}

/// @nodoc
abstract mixin class _$ApprovalListItemCopyWith<$Res> implements $ApprovalListItemCopyWith<$Res> {
  factory _$ApprovalListItemCopyWith(_ApprovalListItem value, $Res Function(_ApprovalListItem) _then) = __$ApprovalListItemCopyWithImpl;
@override @useResult
$Res call({
 ApprovalEntity approval, ActionEntity action
});


@override $ApprovalEntityCopyWith<$Res> get approval;@override $ActionEntityCopyWith<$Res> get action;

}
/// @nodoc
class __$ApprovalListItemCopyWithImpl<$Res>
    implements _$ApprovalListItemCopyWith<$Res> {
  __$ApprovalListItemCopyWithImpl(this._self, this._then);

  final _ApprovalListItem _self;
  final $Res Function(_ApprovalListItem) _then;

/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? approval = null,Object? action = null,}) {
  return _then(_ApprovalListItem(
approval: null == approval ? _self.approval : approval // ignore: cast_nullable_to_non_nullable
as ApprovalEntity,action: null == action ? _self.action : action // ignore: cast_nullable_to_non_nullable
as ActionEntity,
  ));
}

/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ApprovalEntityCopyWith<$Res> get approval {
  
  return $ApprovalEntityCopyWith<$Res>(_self.approval, (value) {
    return _then(_self.copyWith(approval: value));
  });
}/// Create a copy of ApprovalListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$ActionEntityCopyWith<$Res> get action {
  
  return $ActionEntityCopyWith<$Res>(_self.action, (value) {
    return _then(_self.copyWith(action: value));
  });
}
}


/// @nodoc
mixin _$ApprovalPage {

 List<ApprovalListItem> get items; String? get nextCursor;
/// Create a copy of ApprovalPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ApprovalPageCopyWith<ApprovalPage> get copyWith => _$ApprovalPageCopyWithImpl<ApprovalPage>(this as ApprovalPage, _$identity);

  /// Serializes this ApprovalPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ApprovalPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ApprovalPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ApprovalPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ApprovalPage;
  return 'ApprovalPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ApprovalPageCopyWith<$Res>  {
  factory $ApprovalPageCopyWith(ApprovalPage value, $Res Function(ApprovalPage) _then) = _$ApprovalPageCopyWithImpl;
@useResult
$Res call({
 List<ApprovalListItem> items, String? nextCursor
});




}
/// @nodoc
class _$ApprovalPageCopyWithImpl<$Res>
    implements $ApprovalPageCopyWith<$Res> {
  _$ApprovalPageCopyWithImpl(this._self, this._then);

  final ApprovalPage _self;
  final $Res Function(ApprovalPage) _then;

/// Create a copy of ApprovalPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ApprovalPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ApprovalListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ApprovalPage].
extension ApprovalPagePatterns on ApprovalPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ApprovalPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ApprovalPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ApprovalPage value)  $default,){
final _that = this;
switch (_that) {
case _ApprovalPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ApprovalPage value)?  $default,){
final _that = this;
switch (_that) {
case _ApprovalPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ApprovalListItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ApprovalPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ApprovalListItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ApprovalPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ApprovalListItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ApprovalPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ApprovalPage implements ApprovalPage {
  const _ApprovalPage({required  List<ApprovalListItem> items, this.nextCursor}): _items = items;
  factory _ApprovalPage.fromJson(Map<String, dynamic> json) => _$ApprovalPageFromJson(json);

 final  List<ApprovalListItem> _items;
@override List<ApprovalListItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ApprovalPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ApprovalPageCopyWith<_ApprovalPage> get copyWith => __$ApprovalPageCopyWithImpl<_ApprovalPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ApprovalPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ApprovalPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ApprovalPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ApprovalPageCopyWith<$Res> implements $ApprovalPageCopyWith<$Res> {
  factory _$ApprovalPageCopyWith(_ApprovalPage value, $Res Function(_ApprovalPage) _then) = __$ApprovalPageCopyWithImpl;
@override @useResult
$Res call({
 List<ApprovalListItem> items, String? nextCursor
});




}
/// @nodoc
class __$ApprovalPageCopyWithImpl<$Res>
    implements _$ApprovalPageCopyWith<$Res> {
  __$ApprovalPageCopyWithImpl(this._self, this._then);

  final _ApprovalPage _self;
  final $Res Function(_ApprovalPage) _then;

/// Create a copy of ApprovalPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ApprovalPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ApprovalListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}

// dart format on
