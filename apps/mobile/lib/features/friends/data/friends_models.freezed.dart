// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'friends_models.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$FriendshipEntity {

 String get id; String get requesterId; String get addresseeId; String get status; String get shadowConsent; DateTime get createdAt; DateTime? get respondedAt;
/// Create a copy of FriendshipEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendshipEntityCopyWith<FriendshipEntity> get copyWith => _$FriendshipEntityCopyWithImpl<FriendshipEntity>(this as FriendshipEntity, _$identity);

  /// Serializes this FriendshipEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendshipEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendshipEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.requesterId, _this.requesterId) || other.requesterId == _this.requesterId)&&(identical(other.addresseeId, _this.addresseeId) || other.addresseeId == _this.addresseeId)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.shadowConsent, _this.shadowConsent) || other.shadowConsent == _this.shadowConsent)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.respondedAt, _this.respondedAt) || other.respondedAt == _this.respondedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendshipEntity;
  return Object.hash(runtimeType,_this.id,_this.requesterId,_this.addresseeId,_this.status,_this.shadowConsent,_this.createdAt,_this.respondedAt);
}

@override
String toString() {
  final _this = this as FriendshipEntity;
  return 'FriendshipEntity(id: ${_this.id}, requesterId: ${_this.requesterId}, addresseeId: ${_this.addresseeId}, status: ${_this.status}, shadowConsent: ${_this.shadowConsent}, createdAt: ${_this.createdAt}, respondedAt: ${_this.respondedAt})';
}


}

/// @nodoc
abstract mixin class $FriendshipEntityCopyWith<$Res>  {
  factory $FriendshipEntityCopyWith(FriendshipEntity value, $Res Function(FriendshipEntity) _then) = _$FriendshipEntityCopyWithImpl;
@useResult
$Res call({
 String id, String requesterId, String addresseeId, String status, String shadowConsent, DateTime createdAt, DateTime? respondedAt
});




}
/// @nodoc
class _$FriendshipEntityCopyWithImpl<$Res>
    implements $FriendshipEntityCopyWith<$Res> {
  _$FriendshipEntityCopyWithImpl(this._self, this._then);

  final FriendshipEntity _self;
  final $Res Function(FriendshipEntity) _then;

/// Create a copy of FriendshipEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? requesterId = null,Object? addresseeId = null,Object? status = null,Object? shadowConsent = null,Object? createdAt = null,Object? respondedAt = freezed,}) {
  return _then(FriendshipEntity(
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


/// Adds pattern-matching-related methods to [FriendshipEntity].
extension FriendshipEntityPatterns on FriendshipEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendshipEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendshipEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendshipEntity value)  $default,){
final _that = this;
switch (_that) {
case _FriendshipEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendshipEntity value)?  $default,){
final _that = this;
switch (_that) {
case _FriendshipEntity() when $default != null:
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
case _FriendshipEntity() when $default != null:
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
case _FriendshipEntity():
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
case _FriendshipEntity() when $default != null:
return $default(_that.id,_that.requesterId,_that.addresseeId,_that.status,_that.shadowConsent,_that.createdAt,_that.respondedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendshipEntity implements FriendshipEntity {
  const _FriendshipEntity({required this.id, required this.requesterId, required this.addresseeId, required this.status, required this.shadowConsent, required this.createdAt, this.respondedAt});
  factory _FriendshipEntity.fromJson(Map<String, dynamic> json) => _$FriendshipEntityFromJson(json);

@override final  String id;
@override final  String requesterId;
@override final  String addresseeId;
@override final  String status;
@override final  String shadowConsent;
@override final  DateTime createdAt;
@override final  DateTime? respondedAt;

/// Create a copy of FriendshipEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendshipEntityCopyWith<_FriendshipEntity> get copyWith => __$FriendshipEntityCopyWithImpl<_FriendshipEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendshipEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendshipEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.requesterId, requesterId) || other.requesterId == requesterId)&&(identical(other.addresseeId, addresseeId) || other.addresseeId == addresseeId)&&(identical(other.status, status) || other.status == status)&&(identical(other.shadowConsent, shadowConsent) || other.shadowConsent == shadowConsent)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.respondedAt, respondedAt) || other.respondedAt == respondedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,requesterId,addresseeId,status,shadowConsent,createdAt,respondedAt);
}

@override
String toString() {
    return 'FriendshipEntity(id: $id, requesterId: $requesterId, addresseeId: $addresseeId, status: $status, shadowConsent: $shadowConsent, createdAt: $createdAt, respondedAt: $respondedAt)';
}


}

/// @nodoc
abstract mixin class _$FriendshipEntityCopyWith<$Res> implements $FriendshipEntityCopyWith<$Res> {
  factory _$FriendshipEntityCopyWith(_FriendshipEntity value, $Res Function(_FriendshipEntity) _then) = __$FriendshipEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String requesterId, String addresseeId, String status, String shadowConsent, DateTime createdAt, DateTime? respondedAt
});




}
/// @nodoc
class __$FriendshipEntityCopyWithImpl<$Res>
    implements _$FriendshipEntityCopyWith<$Res> {
  __$FriendshipEntityCopyWithImpl(this._self, this._then);

  final _FriendshipEntity _self;
  final $Res Function(_FriendshipEntity) _then;

/// Create a copy of FriendshipEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? requesterId = null,Object? addresseeId = null,Object? status = null,Object? shadowConsent = null,Object? createdAt = null,Object? respondedAt = freezed,}) {
  return _then(_FriendshipEntity(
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
mixin _$FriendUserSummary {

 String get id; String get displayName;
/// Create a copy of FriendUserSummary
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendUserSummaryCopyWith<FriendUserSummary> get copyWith => _$FriendUserSummaryCopyWithImpl<FriendUserSummary>(this as FriendUserSummary, _$identity);

  /// Serializes this FriendUserSummary to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendUserSummary;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendUserSummary&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.displayName, _this.displayName) || other.displayName == _this.displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendUserSummary;
  return Object.hash(runtimeType,_this.id,_this.displayName);
}

@override
String toString() {
  final _this = this as FriendUserSummary;
  return 'FriendUserSummary(id: ${_this.id}, displayName: ${_this.displayName})';
}


}

/// @nodoc
abstract mixin class $FriendUserSummaryCopyWith<$Res>  {
  factory $FriendUserSummaryCopyWith(FriendUserSummary value, $Res Function(FriendUserSummary) _then) = _$FriendUserSummaryCopyWithImpl;
@useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class _$FriendUserSummaryCopyWithImpl<$Res>
    implements $FriendUserSummaryCopyWith<$Res> {
  _$FriendUserSummaryCopyWithImpl(this._self, this._then);

  final FriendUserSummary _self;
  final $Res Function(FriendUserSummary) _then;

/// Create a copy of FriendUserSummary
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(FriendUserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendUserSummary].
extension FriendUserSummaryPatterns on FriendUserSummary {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendUserSummary value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendUserSummary() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendUserSummary value)  $default,){
final _that = this;
switch (_that) {
case _FriendUserSummary():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendUserSummary value)?  $default,){
final _that = this;
switch (_that) {
case _FriendUserSummary() when $default != null:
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
case _FriendUserSummary() when $default != null:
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
case _FriendUserSummary():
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
case _FriendUserSummary() when $default != null:
return $default(_that.id,_that.displayName);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendUserSummary implements FriendUserSummary {
  const _FriendUserSummary({required this.id, required this.displayName});
  factory _FriendUserSummary.fromJson(Map<String, dynamic> json) => _$FriendUserSummaryFromJson(json);

@override final  String id;
@override final  String displayName;

/// Create a copy of FriendUserSummary
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendUserSummaryCopyWith<_FriendUserSummary> get copyWith => __$FriendUserSummaryCopyWithImpl<_FriendUserSummary>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendUserSummaryToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendUserSummary&&(identical(other.id, id) || other.id == id)&&(identical(other.displayName, displayName) || other.displayName == displayName));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,displayName);
}

@override
String toString() {
    return 'FriendUserSummary(id: $id, displayName: $displayName)';
}


}

/// @nodoc
abstract mixin class _$FriendUserSummaryCopyWith<$Res> implements $FriendUserSummaryCopyWith<$Res> {
  factory _$FriendUserSummaryCopyWith(_FriendUserSummary value, $Res Function(_FriendUserSummary) _then) = __$FriendUserSummaryCopyWithImpl;
@override @useResult
$Res call({
 String id, String displayName
});




}
/// @nodoc
class __$FriendUserSummaryCopyWithImpl<$Res>
    implements _$FriendUserSummaryCopyWith<$Res> {
  __$FriendUserSummaryCopyWithImpl(this._self, this._then);

  final _FriendUserSummary _self;
  final $Res Function(_FriendUserSummary) _then;

/// Create a copy of FriendUserSummary
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? displayName = null,}) {
  return _then(_FriendUserSummary(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,displayName: null == displayName ? _self.displayName : displayName // ignore: cast_nullable_to_non_nullable
as String,
  ));
}


}


/// @nodoc
mixin _$FriendshipListItem {

 FriendshipEntity get friendship; FriendUserSummary get counterpart;
/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendshipListItemCopyWith<FriendshipListItem> get copyWith => _$FriendshipListItemCopyWithImpl<FriendshipListItem>(this as FriendshipListItem, _$identity);

  /// Serializes this FriendshipListItem to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendshipListItem;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendshipListItem&&(identical(other.friendship, _this.friendship) || other.friendship == _this.friendship)&&(identical(other.counterpart, _this.counterpart) || other.counterpart == _this.counterpart));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendshipListItem;
  return Object.hash(runtimeType,_this.friendship,_this.counterpart);
}

@override
String toString() {
  final _this = this as FriendshipListItem;
  return 'FriendshipListItem(friendship: ${_this.friendship}, counterpart: ${_this.counterpart})';
}


}

/// @nodoc
abstract mixin class $FriendshipListItemCopyWith<$Res>  {
  factory $FriendshipListItemCopyWith(FriendshipListItem value, $Res Function(FriendshipListItem) _then) = _$FriendshipListItemCopyWithImpl;
@useResult
$Res call({
 FriendshipEntity friendship, FriendUserSummary counterpart
});


$FriendshipEntityCopyWith<$Res> get friendship;$FriendUserSummaryCopyWith<$Res> get counterpart;

}
/// @nodoc
class _$FriendshipListItemCopyWithImpl<$Res>
    implements $FriendshipListItemCopyWith<$Res> {
  _$FriendshipListItemCopyWithImpl(this._self, this._then);

  final FriendshipListItem _self;
  final $Res Function(FriendshipListItem) _then;

/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? friendship = null,Object? counterpart = null,}) {
  return _then(FriendshipListItem(
friendship: null == friendship ? _self.friendship : friendship // ignore: cast_nullable_to_non_nullable
as FriendshipEntity,counterpart: null == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as FriendUserSummary,
  ));
}
/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$FriendshipEntityCopyWith<$Res> get friendship {
  
  return $FriendshipEntityCopyWith<$Res>(_self.friendship, (value) {
    return _then(_self.copyWith(friendship: value));
  });
}/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$FriendUserSummaryCopyWith<$Res> get counterpart {
  
  return $FriendUserSummaryCopyWith<$Res>(_self.counterpart, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}
}


/// Adds pattern-matching-related methods to [FriendshipListItem].
extension FriendshipListItemPatterns on FriendshipListItem {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendshipListItem value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendshipListItem() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendshipListItem value)  $default,){
final _that = this;
switch (_that) {
case _FriendshipListItem():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendshipListItem value)?  $default,){
final _that = this;
switch (_that) {
case _FriendshipListItem() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( FriendshipEntity friendship,  FriendUserSummary counterpart)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendshipListItem() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( FriendshipEntity friendship,  FriendUserSummary counterpart)  $default,) {final _that = this;
switch (_that) {
case _FriendshipListItem():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( FriendshipEntity friendship,  FriendUserSummary counterpart)?  $default,) {final _that = this;
switch (_that) {
case _FriendshipListItem() when $default != null:
return $default(_that.friendship,_that.counterpart);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendshipListItem implements FriendshipListItem {
  const _FriendshipListItem({required this.friendship, required this.counterpart});
  factory _FriendshipListItem.fromJson(Map<String, dynamic> json) => _$FriendshipListItemFromJson(json);

@override final  FriendshipEntity friendship;
@override final  FriendUserSummary counterpart;

/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendshipListItemCopyWith<_FriendshipListItem> get copyWith => __$FriendshipListItemCopyWithImpl<_FriendshipListItem>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendshipListItemToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendshipListItem&&(identical(other.friendship, friendship) || other.friendship == friendship)&&(identical(other.counterpart, counterpart) || other.counterpart == counterpart));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,friendship,counterpart);
}

@override
String toString() {
    return 'FriendshipListItem(friendship: $friendship, counterpart: $counterpart)';
}


}

/// @nodoc
abstract mixin class _$FriendshipListItemCopyWith<$Res> implements $FriendshipListItemCopyWith<$Res> {
  factory _$FriendshipListItemCopyWith(_FriendshipListItem value, $Res Function(_FriendshipListItem) _then) = __$FriendshipListItemCopyWithImpl;
@override @useResult
$Res call({
 FriendshipEntity friendship, FriendUserSummary counterpart
});


@override $FriendshipEntityCopyWith<$Res> get friendship;@override $FriendUserSummaryCopyWith<$Res> get counterpart;

}
/// @nodoc
class __$FriendshipListItemCopyWithImpl<$Res>
    implements _$FriendshipListItemCopyWith<$Res> {
  __$FriendshipListItemCopyWithImpl(this._self, this._then);

  final _FriendshipListItem _self;
  final $Res Function(_FriendshipListItem) _then;

/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? friendship = null,Object? counterpart = null,}) {
  return _then(_FriendshipListItem(
friendship: null == friendship ? _self.friendship : friendship // ignore: cast_nullable_to_non_nullable
as FriendshipEntity,counterpart: null == counterpart ? _self.counterpart : counterpart // ignore: cast_nullable_to_non_nullable
as FriendUserSummary,
  ));
}

/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$FriendshipEntityCopyWith<$Res> get friendship {
  
  return $FriendshipEntityCopyWith<$Res>(_self.friendship, (value) {
    return _then(_self.copyWith(friendship: value));
  });
}/// Create a copy of FriendshipListItem
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$FriendUserSummaryCopyWith<$Res> get counterpart {
  
  return $FriendUserSummaryCopyWith<$Res>(_self.counterpart, (value) {
    return _then(_self.copyWith(counterpart: value));
  });
}
}


/// @nodoc
mixin _$FriendshipPage {

 List<FriendshipListItem> get items; String? get nextCursor;
/// Create a copy of FriendshipPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendshipPageCopyWith<FriendshipPage> get copyWith => _$FriendshipPageCopyWithImpl<FriendshipPage>(this as FriendshipPage, _$identity);

  /// Serializes this FriendshipPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendshipPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendshipPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendshipPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as FriendshipPage;
  return 'FriendshipPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $FriendshipPageCopyWith<$Res>  {
  factory $FriendshipPageCopyWith(FriendshipPage value, $Res Function(FriendshipPage) _then) = _$FriendshipPageCopyWithImpl;
@useResult
$Res call({
 List<FriendshipListItem> items, String? nextCursor
});




}
/// @nodoc
class _$FriendshipPageCopyWithImpl<$Res>
    implements $FriendshipPageCopyWith<$Res> {
  _$FriendshipPageCopyWithImpl(this._self, this._then);

  final FriendshipPage _self;
  final $Res Function(FriendshipPage) _then;

/// Create a copy of FriendshipPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(FriendshipPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<FriendshipListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendshipPage].
extension FriendshipPagePatterns on FriendshipPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendshipPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendshipPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendshipPage value)  $default,){
final _that = this;
switch (_that) {
case _FriendshipPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendshipPage value)?  $default,){
final _that = this;
switch (_that) {
case _FriendshipPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<FriendshipListItem> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendshipPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<FriendshipListItem> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _FriendshipPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<FriendshipListItem> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _FriendshipPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendshipPage implements FriendshipPage {
  const _FriendshipPage({required  List<FriendshipListItem> items, this.nextCursor}): _items = items;
  factory _FriendshipPage.fromJson(Map<String, dynamic> json) => _$FriendshipPageFromJson(json);

 final  List<FriendshipListItem> _items;
@override List<FriendshipListItem> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of FriendshipPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendshipPageCopyWith<_FriendshipPage> get copyWith => __$FriendshipPageCopyWithImpl<_FriendshipPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendshipPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendshipPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'FriendshipPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$FriendshipPageCopyWith<$Res> implements $FriendshipPageCopyWith<$Res> {
  factory _$FriendshipPageCopyWith(_FriendshipPage value, $Res Function(_FriendshipPage) _then) = __$FriendshipPageCopyWithImpl;
@override @useResult
$Res call({
 List<FriendshipListItem> items, String? nextCursor
});




}
/// @nodoc
class __$FriendshipPageCopyWithImpl<$Res>
    implements _$FriendshipPageCopyWith<$Res> {
  __$FriendshipPageCopyWithImpl(this._self, this._then);

  final _FriendshipPage _self;
  final $Res Function(_FriendshipPage) _then;

/// Create a copy of FriendshipPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_FriendshipPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<FriendshipListItem>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$FriendGroupEntity {

 String get id; String get ownerId; String get name; DateTime get createdAt;
/// Create a copy of FriendGroupEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendGroupEntityCopyWith<FriendGroupEntity> get copyWith => _$FriendGroupEntityCopyWithImpl<FriendGroupEntity>(this as FriendGroupEntity, _$identity);

  /// Serializes this FriendGroupEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendGroupEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendGroupEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.ownerId, _this.ownerId) || other.ownerId == _this.ownerId)&&(identical(other.name, _this.name) || other.name == _this.name)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendGroupEntity;
  return Object.hash(runtimeType,_this.id,_this.ownerId,_this.name,_this.createdAt);
}

@override
String toString() {
  final _this = this as FriendGroupEntity;
  return 'FriendGroupEntity(id: ${_this.id}, ownerId: ${_this.ownerId}, name: ${_this.name}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $FriendGroupEntityCopyWith<$Res>  {
  factory $FriendGroupEntityCopyWith(FriendGroupEntity value, $Res Function(FriendGroupEntity) _then) = _$FriendGroupEntityCopyWithImpl;
@useResult
$Res call({
 String id, String ownerId, String name, DateTime createdAt
});




}
/// @nodoc
class _$FriendGroupEntityCopyWithImpl<$Res>
    implements $FriendGroupEntityCopyWith<$Res> {
  _$FriendGroupEntityCopyWithImpl(this._self, this._then);

  final FriendGroupEntity _self;
  final $Res Function(FriendGroupEntity) _then;

/// Create a copy of FriendGroupEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? ownerId = null,Object? name = null,Object? createdAt = null,}) {
  return _then(FriendGroupEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerId: null == ownerId ? _self.ownerId : ownerId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendGroupEntity].
extension FriendGroupEntityPatterns on FriendGroupEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendGroupEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendGroupEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendGroupEntity value)  $default,){
final _that = this;
switch (_that) {
case _FriendGroupEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendGroupEntity value)?  $default,){
final _that = this;
switch (_that) {
case _FriendGroupEntity() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String ownerId,  String name,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendGroupEntity() when $default != null:
return $default(_that.id,_that.ownerId,_that.name,_that.createdAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String ownerId,  String name,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _FriendGroupEntity():
return $default(_that.id,_that.ownerId,_that.name,_that.createdAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String ownerId,  String name,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _FriendGroupEntity() when $default != null:
return $default(_that.id,_that.ownerId,_that.name,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendGroupEntity implements FriendGroupEntity {
  const _FriendGroupEntity({required this.id, required this.ownerId, required this.name, required this.createdAt});
  factory _FriendGroupEntity.fromJson(Map<String, dynamic> json) => _$FriendGroupEntityFromJson(json);

@override final  String id;
@override final  String ownerId;
@override final  String name;
@override final  DateTime createdAt;

/// Create a copy of FriendGroupEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendGroupEntityCopyWith<_FriendGroupEntity> get copyWith => __$FriendGroupEntityCopyWithImpl<_FriendGroupEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendGroupEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendGroupEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.ownerId, ownerId) || other.ownerId == ownerId)&&(identical(other.name, name) || other.name == name)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,ownerId,name,createdAt);
}

@override
String toString() {
    return 'FriendGroupEntity(id: $id, ownerId: $ownerId, name: $name, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$FriendGroupEntityCopyWith<$Res> implements $FriendGroupEntityCopyWith<$Res> {
  factory _$FriendGroupEntityCopyWith(_FriendGroupEntity value, $Res Function(_FriendGroupEntity) _then) = __$FriendGroupEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String ownerId, String name, DateTime createdAt
});




}
/// @nodoc
class __$FriendGroupEntityCopyWithImpl<$Res>
    implements _$FriendGroupEntityCopyWith<$Res> {
  __$FriendGroupEntityCopyWithImpl(this._self, this._then);

  final _FriendGroupEntity _self;
  final $Res Function(_FriendGroupEntity) _then;

/// Create a copy of FriendGroupEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? ownerId = null,Object? name = null,Object? createdAt = null,}) {
  return _then(_FriendGroupEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerId: null == ownerId ? _self.ownerId : ownerId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$FriendGroupPage {

 List<FriendGroupEntity> get items; String? get nextCursor;
/// Create a copy of FriendGroupPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendGroupPageCopyWith<FriendGroupPage> get copyWith => _$FriendGroupPageCopyWithImpl<FriendGroupPage>(this as FriendGroupPage, _$identity);

  /// Serializes this FriendGroupPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendGroupPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendGroupPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendGroupPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as FriendGroupPage;
  return 'FriendGroupPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $FriendGroupPageCopyWith<$Res>  {
  factory $FriendGroupPageCopyWith(FriendGroupPage value, $Res Function(FriendGroupPage) _then) = _$FriendGroupPageCopyWithImpl;
@useResult
$Res call({
 List<FriendGroupEntity> items, String? nextCursor
});




}
/// @nodoc
class _$FriendGroupPageCopyWithImpl<$Res>
    implements $FriendGroupPageCopyWith<$Res> {
  _$FriendGroupPageCopyWithImpl(this._self, this._then);

  final FriendGroupPage _self;
  final $Res Function(FriendGroupPage) _then;

/// Create a copy of FriendGroupPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(FriendGroupPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<FriendGroupEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendGroupPage].
extension FriendGroupPagePatterns on FriendGroupPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendGroupPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendGroupPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendGroupPage value)  $default,){
final _that = this;
switch (_that) {
case _FriendGroupPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendGroupPage value)?  $default,){
final _that = this;
switch (_that) {
case _FriendGroupPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<FriendGroupEntity> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendGroupPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<FriendGroupEntity> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _FriendGroupPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<FriendGroupEntity> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _FriendGroupPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendGroupPage implements FriendGroupPage {
  const _FriendGroupPage({required  List<FriendGroupEntity> items, this.nextCursor}): _items = items;
  factory _FriendGroupPage.fromJson(Map<String, dynamic> json) => _$FriendGroupPageFromJson(json);

 final  List<FriendGroupEntity> _items;
@override List<FriendGroupEntity> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of FriendGroupPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendGroupPageCopyWith<_FriendGroupPage> get copyWith => __$FriendGroupPageCopyWithImpl<_FriendGroupPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendGroupPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendGroupPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'FriendGroupPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$FriendGroupPageCopyWith<$Res> implements $FriendGroupPageCopyWith<$Res> {
  factory _$FriendGroupPageCopyWith(_FriendGroupPage value, $Res Function(_FriendGroupPage) _then) = __$FriendGroupPageCopyWithImpl;
@override @useResult
$Res call({
 List<FriendGroupEntity> items, String? nextCursor
});




}
/// @nodoc
class __$FriendGroupPageCopyWithImpl<$Res>
    implements _$FriendGroupPageCopyWith<$Res> {
  __$FriendGroupPageCopyWithImpl(this._self, this._then);

  final _FriendGroupPage _self;
  final $Res Function(_FriendGroupPage) _then;

/// Create a copy of FriendGroupPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_FriendGroupPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<FriendGroupEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$FriendGroupMemberEntity {

 String get id; String get groupId; String get userId; DateTime get addedAt;
/// Create a copy of FriendGroupMemberEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendGroupMemberEntityCopyWith<FriendGroupMemberEntity> get copyWith => _$FriendGroupMemberEntityCopyWithImpl<FriendGroupMemberEntity>(this as FriendGroupMemberEntity, _$identity);

  /// Serializes this FriendGroupMemberEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendGroupMemberEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendGroupMemberEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.groupId, _this.groupId) || other.groupId == _this.groupId)&&(identical(other.userId, _this.userId) || other.userId == _this.userId)&&(identical(other.addedAt, _this.addedAt) || other.addedAt == _this.addedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendGroupMemberEntity;
  return Object.hash(runtimeType,_this.id,_this.groupId,_this.userId,_this.addedAt);
}

@override
String toString() {
  final _this = this as FriendGroupMemberEntity;
  return 'FriendGroupMemberEntity(id: ${_this.id}, groupId: ${_this.groupId}, userId: ${_this.userId}, addedAt: ${_this.addedAt})';
}


}

/// @nodoc
abstract mixin class $FriendGroupMemberEntityCopyWith<$Res>  {
  factory $FriendGroupMemberEntityCopyWith(FriendGroupMemberEntity value, $Res Function(FriendGroupMemberEntity) _then) = _$FriendGroupMemberEntityCopyWithImpl;
@useResult
$Res call({
 String id, String groupId, String userId, DateTime addedAt
});




}
/// @nodoc
class _$FriendGroupMemberEntityCopyWithImpl<$Res>
    implements $FriendGroupMemberEntityCopyWith<$Res> {
  _$FriendGroupMemberEntityCopyWithImpl(this._self, this._then);

  final FriendGroupMemberEntity _self;
  final $Res Function(FriendGroupMemberEntity) _then;

/// Create a copy of FriendGroupMemberEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? groupId = null,Object? userId = null,Object? addedAt = null,}) {
  return _then(FriendGroupMemberEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,groupId: null == groupId ? _self.groupId : groupId // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,addedAt: null == addedAt ? _self.addedAt : addedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendGroupMemberEntity].
extension FriendGroupMemberEntityPatterns on FriendGroupMemberEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendGroupMemberEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendGroupMemberEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendGroupMemberEntity value)  $default,){
final _that = this;
switch (_that) {
case _FriendGroupMemberEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendGroupMemberEntity value)?  $default,){
final _that = this;
switch (_that) {
case _FriendGroupMemberEntity() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String groupId,  String userId,  DateTime addedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendGroupMemberEntity() when $default != null:
return $default(_that.id,_that.groupId,_that.userId,_that.addedAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String groupId,  String userId,  DateTime addedAt)  $default,) {final _that = this;
switch (_that) {
case _FriendGroupMemberEntity():
return $default(_that.id,_that.groupId,_that.userId,_that.addedAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String groupId,  String userId,  DateTime addedAt)?  $default,) {final _that = this;
switch (_that) {
case _FriendGroupMemberEntity() when $default != null:
return $default(_that.id,_that.groupId,_that.userId,_that.addedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendGroupMemberEntity implements FriendGroupMemberEntity {
  const _FriendGroupMemberEntity({required this.id, required this.groupId, required this.userId, required this.addedAt});
  factory _FriendGroupMemberEntity.fromJson(Map<String, dynamic> json) => _$FriendGroupMemberEntityFromJson(json);

@override final  String id;
@override final  String groupId;
@override final  String userId;
@override final  DateTime addedAt;

/// Create a copy of FriendGroupMemberEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendGroupMemberEntityCopyWith<_FriendGroupMemberEntity> get copyWith => __$FriendGroupMemberEntityCopyWithImpl<_FriendGroupMemberEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendGroupMemberEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendGroupMemberEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.groupId, groupId) || other.groupId == groupId)&&(identical(other.userId, userId) || other.userId == userId)&&(identical(other.addedAt, addedAt) || other.addedAt == addedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,groupId,userId,addedAt);
}

@override
String toString() {
    return 'FriendGroupMemberEntity(id: $id, groupId: $groupId, userId: $userId, addedAt: $addedAt)';
}


}

/// @nodoc
abstract mixin class _$FriendGroupMemberEntityCopyWith<$Res> implements $FriendGroupMemberEntityCopyWith<$Res> {
  factory _$FriendGroupMemberEntityCopyWith(_FriendGroupMemberEntity value, $Res Function(_FriendGroupMemberEntity) _then) = __$FriendGroupMemberEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String groupId, String userId, DateTime addedAt
});




}
/// @nodoc
class __$FriendGroupMemberEntityCopyWithImpl<$Res>
    implements _$FriendGroupMemberEntityCopyWith<$Res> {
  __$FriendGroupMemberEntityCopyWithImpl(this._self, this._then);

  final _FriendGroupMemberEntity _self;
  final $Res Function(_FriendGroupMemberEntity) _then;

/// Create a copy of FriendGroupMemberEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? groupId = null,Object? userId = null,Object? addedAt = null,}) {
  return _then(_FriendGroupMemberEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,groupId: null == groupId ? _self.groupId : groupId // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,addedAt: null == addedAt ? _self.addedAt : addedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$FriendGroupMemberPage {

 List<FriendGroupMemberEntity> get items; String? get nextCursor;
/// Create a copy of FriendGroupMemberPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$FriendGroupMemberPageCopyWith<FriendGroupMemberPage> get copyWith => _$FriendGroupMemberPageCopyWithImpl<FriendGroupMemberPage>(this as FriendGroupMemberPage, _$identity);

  /// Serializes this FriendGroupMemberPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as FriendGroupMemberPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is FriendGroupMemberPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as FriendGroupMemberPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as FriendGroupMemberPage;
  return 'FriendGroupMemberPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $FriendGroupMemberPageCopyWith<$Res>  {
  factory $FriendGroupMemberPageCopyWith(FriendGroupMemberPage value, $Res Function(FriendGroupMemberPage) _then) = _$FriendGroupMemberPageCopyWithImpl;
@useResult
$Res call({
 List<FriendGroupMemberEntity> items, String? nextCursor
});




}
/// @nodoc
class _$FriendGroupMemberPageCopyWithImpl<$Res>
    implements $FriendGroupMemberPageCopyWith<$Res> {
  _$FriendGroupMemberPageCopyWithImpl(this._self, this._then);

  final FriendGroupMemberPage _self;
  final $Res Function(FriendGroupMemberPage) _then;

/// Create a copy of FriendGroupMemberPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(FriendGroupMemberPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<FriendGroupMemberEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [FriendGroupMemberPage].
extension FriendGroupMemberPagePatterns on FriendGroupMemberPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _FriendGroupMemberPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _FriendGroupMemberPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _FriendGroupMemberPage value)  $default,){
final _that = this;
switch (_that) {
case _FriendGroupMemberPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _FriendGroupMemberPage value)?  $default,){
final _that = this;
switch (_that) {
case _FriendGroupMemberPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<FriendGroupMemberEntity> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _FriendGroupMemberPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<FriendGroupMemberEntity> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _FriendGroupMemberPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<FriendGroupMemberEntity> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _FriendGroupMemberPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _FriendGroupMemberPage implements FriendGroupMemberPage {
  const _FriendGroupMemberPage({required  List<FriendGroupMemberEntity> items, this.nextCursor}): _items = items;
  factory _FriendGroupMemberPage.fromJson(Map<String, dynamic> json) => _$FriendGroupMemberPageFromJson(json);

 final  List<FriendGroupMemberEntity> _items;
@override List<FriendGroupMemberEntity> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of FriendGroupMemberPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$FriendGroupMemberPageCopyWith<_FriendGroupMemberPage> get copyWith => __$FriendGroupMemberPageCopyWithImpl<_FriendGroupMemberPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$FriendGroupMemberPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _FriendGroupMemberPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'FriendGroupMemberPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$FriendGroupMemberPageCopyWith<$Res> implements $FriendGroupMemberPageCopyWith<$Res> {
  factory _$FriendGroupMemberPageCopyWith(_FriendGroupMemberPage value, $Res Function(_FriendGroupMemberPage) _then) = __$FriendGroupMemberPageCopyWithImpl;
@override @useResult
$Res call({
 List<FriendGroupMemberEntity> items, String? nextCursor
});




}
/// @nodoc
class __$FriendGroupMemberPageCopyWithImpl<$Res>
    implements _$FriendGroupMemberPageCopyWith<$Res> {
  __$FriendGroupMemberPageCopyWithImpl(this._self, this._then);

  final _FriendGroupMemberPage _self;
  final $Res Function(_FriendGroupMemberPage) _then;

/// Create a copy of FriendGroupMemberPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_FriendGroupMemberPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<FriendGroupMemberEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$InviteEntity {

 String get id; String get ownerId; String? get invitedEmail; String get status; String? get friendshipId; DateTime get createdAt; DateTime get expiresAt; DateTime? get resolvedAt;
/// Create a copy of InviteEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$InviteEntityCopyWith<InviteEntity> get copyWith => _$InviteEntityCopyWithImpl<InviteEntity>(this as InviteEntity, _$identity);

  /// Serializes this InviteEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as InviteEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is InviteEntity&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.ownerId, _this.ownerId) || other.ownerId == _this.ownerId)&&(identical(other.invitedEmail, _this.invitedEmail) || other.invitedEmail == _this.invitedEmail)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.friendshipId, _this.friendshipId) || other.friendshipId == _this.friendshipId)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt)&&(identical(other.resolvedAt, _this.resolvedAt) || other.resolvedAt == _this.resolvedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as InviteEntity;
  return Object.hash(runtimeType,_this.id,_this.ownerId,_this.invitedEmail,_this.status,_this.friendshipId,_this.createdAt,_this.expiresAt,_this.resolvedAt);
}

@override
String toString() {
  final _this = this as InviteEntity;
  return 'InviteEntity(id: ${_this.id}, ownerId: ${_this.ownerId}, invitedEmail: ${_this.invitedEmail}, status: ${_this.status}, friendshipId: ${_this.friendshipId}, createdAt: ${_this.createdAt}, expiresAt: ${_this.expiresAt}, resolvedAt: ${_this.resolvedAt})';
}


}

/// @nodoc
abstract mixin class $InviteEntityCopyWith<$Res>  {
  factory $InviteEntityCopyWith(InviteEntity value, $Res Function(InviteEntity) _then) = _$InviteEntityCopyWithImpl;
@useResult
$Res call({
 String id, String ownerId, String? invitedEmail, String status, String? friendshipId, DateTime createdAt, DateTime expiresAt, DateTime? resolvedAt
});




}
/// @nodoc
class _$InviteEntityCopyWithImpl<$Res>
    implements $InviteEntityCopyWith<$Res> {
  _$InviteEntityCopyWithImpl(this._self, this._then);

  final InviteEntity _self;
  final $Res Function(InviteEntity) _then;

/// Create a copy of InviteEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? ownerId = null,Object? invitedEmail = freezed,Object? status = null,Object? friendshipId = freezed,Object? createdAt = null,Object? expiresAt = null,Object? resolvedAt = freezed,}) {
  return _then(InviteEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerId: null == ownerId ? _self.ownerId : ownerId // ignore: cast_nullable_to_non_nullable
as String,invitedEmail: freezed == invitedEmail ? _self.invitedEmail : invitedEmail // ignore: cast_nullable_to_non_nullable
as String?,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,friendshipId: freezed == friendshipId ? _self.friendshipId : friendshipId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,resolvedAt: freezed == resolvedAt ? _self.resolvedAt : resolvedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}

}


/// Adds pattern-matching-related methods to [InviteEntity].
extension InviteEntityPatterns on InviteEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _InviteEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _InviteEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _InviteEntity value)  $default,){
final _that = this;
switch (_that) {
case _InviteEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _InviteEntity value)?  $default,){
final _that = this;
switch (_that) {
case _InviteEntity() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String ownerId,  String? invitedEmail,  String status,  String? friendshipId,  DateTime createdAt,  DateTime expiresAt,  DateTime? resolvedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _InviteEntity() when $default != null:
return $default(_that.id,_that.ownerId,_that.invitedEmail,_that.status,_that.friendshipId,_that.createdAt,_that.expiresAt,_that.resolvedAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String ownerId,  String? invitedEmail,  String status,  String? friendshipId,  DateTime createdAt,  DateTime expiresAt,  DateTime? resolvedAt)  $default,) {final _that = this;
switch (_that) {
case _InviteEntity():
return $default(_that.id,_that.ownerId,_that.invitedEmail,_that.status,_that.friendshipId,_that.createdAt,_that.expiresAt,_that.resolvedAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String ownerId,  String? invitedEmail,  String status,  String? friendshipId,  DateTime createdAt,  DateTime expiresAt,  DateTime? resolvedAt)?  $default,) {final _that = this;
switch (_that) {
case _InviteEntity() when $default != null:
return $default(_that.id,_that.ownerId,_that.invitedEmail,_that.status,_that.friendshipId,_that.createdAt,_that.expiresAt,_that.resolvedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _InviteEntity implements InviteEntity {
  const _InviteEntity({required this.id, required this.ownerId, this.invitedEmail, required this.status, this.friendshipId, required this.createdAt, required this.expiresAt, this.resolvedAt});
  factory _InviteEntity.fromJson(Map<String, dynamic> json) => _$InviteEntityFromJson(json);

@override final  String id;
@override final  String ownerId;
@override final  String? invitedEmail;
@override final  String status;
@override final  String? friendshipId;
@override final  DateTime createdAt;
@override final  DateTime expiresAt;
@override final  DateTime? resolvedAt;

/// Create a copy of InviteEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$InviteEntityCopyWith<_InviteEntity> get copyWith => __$InviteEntityCopyWithImpl<_InviteEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$InviteEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _InviteEntity&&(identical(other.id, id) || other.id == id)&&(identical(other.ownerId, ownerId) || other.ownerId == ownerId)&&(identical(other.invitedEmail, invitedEmail) || other.invitedEmail == invitedEmail)&&(identical(other.status, status) || other.status == status)&&(identical(other.friendshipId, friendshipId) || other.friendshipId == friendshipId)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt)&&(identical(other.resolvedAt, resolvedAt) || other.resolvedAt == resolvedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,ownerId,invitedEmail,status,friendshipId,createdAt,expiresAt,resolvedAt);
}

@override
String toString() {
    return 'InviteEntity(id: $id, ownerId: $ownerId, invitedEmail: $invitedEmail, status: $status, friendshipId: $friendshipId, createdAt: $createdAt, expiresAt: $expiresAt, resolvedAt: $resolvedAt)';
}


}

/// @nodoc
abstract mixin class _$InviteEntityCopyWith<$Res> implements $InviteEntityCopyWith<$Res> {
  factory _$InviteEntityCopyWith(_InviteEntity value, $Res Function(_InviteEntity) _then) = __$InviteEntityCopyWithImpl;
@override @useResult
$Res call({
 String id, String ownerId, String? invitedEmail, String status, String? friendshipId, DateTime createdAt, DateTime expiresAt, DateTime? resolvedAt
});




}
/// @nodoc
class __$InviteEntityCopyWithImpl<$Res>
    implements _$InviteEntityCopyWith<$Res> {
  __$InviteEntityCopyWithImpl(this._self, this._then);

  final _InviteEntity _self;
  final $Res Function(_InviteEntity) _then;

/// Create a copy of InviteEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? ownerId = null,Object? invitedEmail = freezed,Object? status = null,Object? friendshipId = freezed,Object? createdAt = null,Object? expiresAt = null,Object? resolvedAt = freezed,}) {
  return _then(_InviteEntity(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,ownerId: null == ownerId ? _self.ownerId : ownerId // ignore: cast_nullable_to_non_nullable
as String,invitedEmail: freezed == invitedEmail ? _self.invitedEmail : invitedEmail // ignore: cast_nullable_to_non_nullable
as String?,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,friendshipId: freezed == friendshipId ? _self.friendshipId : friendshipId // ignore: cast_nullable_to_non_nullable
as String?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,resolvedAt: freezed == resolvedAt ? _self.resolvedAt : resolvedAt // ignore: cast_nullable_to_non_nullable
as DateTime?,
  ));
}


}


/// @nodoc
mixin _$InvitePage {

 List<InviteEntity> get items; String? get nextCursor;
/// Create a copy of InvitePage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$InvitePageCopyWith<InvitePage> get copyWith => _$InvitePageCopyWithImpl<InvitePage>(this as InvitePage, _$identity);

  /// Serializes this InvitePage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as InvitePage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is InvitePage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as InvitePage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as InvitePage;
  return 'InvitePage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $InvitePageCopyWith<$Res>  {
  factory $InvitePageCopyWith(InvitePage value, $Res Function(InvitePage) _then) = _$InvitePageCopyWithImpl;
@useResult
$Res call({
 List<InviteEntity> items, String? nextCursor
});




}
/// @nodoc
class _$InvitePageCopyWithImpl<$Res>
    implements $InvitePageCopyWith<$Res> {
  _$InvitePageCopyWithImpl(this._self, this._then);

  final InvitePage _self;
  final $Res Function(InvitePage) _then;

/// Create a copy of InvitePage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(InvitePage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<InviteEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [InvitePage].
extension InvitePagePatterns on InvitePage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _InvitePage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _InvitePage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _InvitePage value)  $default,){
final _that = this;
switch (_that) {
case _InvitePage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _InvitePage value)?  $default,){
final _that = this;
switch (_that) {
case _InvitePage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<InviteEntity> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _InvitePage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<InviteEntity> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _InvitePage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<InviteEntity> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _InvitePage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _InvitePage implements InvitePage {
  const _InvitePage({required  List<InviteEntity> items, this.nextCursor}): _items = items;
  factory _InvitePage.fromJson(Map<String, dynamic> json) => _$InvitePageFromJson(json);

 final  List<InviteEntity> _items;
@override List<InviteEntity> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of InvitePage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$InvitePageCopyWith<_InvitePage> get copyWith => __$InvitePageCopyWithImpl<_InvitePage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$InvitePageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _InvitePage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'InvitePage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$InvitePageCopyWith<$Res> implements $InvitePageCopyWith<$Res> {
  factory _$InvitePageCopyWith(_InvitePage value, $Res Function(_InvitePage) _then) = __$InvitePageCopyWithImpl;
@override @useResult
$Res call({
 List<InviteEntity> items, String? nextCursor
});




}
/// @nodoc
class __$InvitePageCopyWithImpl<$Res>
    implements _$InvitePageCopyWith<$Res> {
  __$InvitePageCopyWithImpl(this._self, this._then);

  final _InvitePage _self;
  final $Res Function(_InvitePage) _then;

/// Create a copy of InvitePage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_InvitePage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<InviteEntity>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$InviteLinkEntity {

 InviteEntity get invite; String get token;
/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$InviteLinkEntityCopyWith<InviteLinkEntity> get copyWith => _$InviteLinkEntityCopyWithImpl<InviteLinkEntity>(this as InviteLinkEntity, _$identity);

  /// Serializes this InviteLinkEntity to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as InviteLinkEntity;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is InviteLinkEntity&&(identical(other.invite, _this.invite) || other.invite == _this.invite)&&(identical(other.token, _this.token) || other.token == _this.token));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as InviteLinkEntity;
  return Object.hash(runtimeType,_this.invite,_this.token);
}

@override
String toString() {
  final _this = this as InviteLinkEntity;
  return 'InviteLinkEntity(invite: ${_this.invite}, token: ${_this.token})';
}


}

/// @nodoc
abstract mixin class $InviteLinkEntityCopyWith<$Res>  {
  factory $InviteLinkEntityCopyWith(InviteLinkEntity value, $Res Function(InviteLinkEntity) _then) = _$InviteLinkEntityCopyWithImpl;
@useResult
$Res call({
 InviteEntity invite, String token
});


$InviteEntityCopyWith<$Res> get invite;

}
/// @nodoc
class _$InviteLinkEntityCopyWithImpl<$Res>
    implements $InviteLinkEntityCopyWith<$Res> {
  _$InviteLinkEntityCopyWithImpl(this._self, this._then);

  final InviteLinkEntity _self;
  final $Res Function(InviteLinkEntity) _then;

/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? invite = null,Object? token = null,}) {
  return _then(InviteLinkEntity(
invite: null == invite ? _self.invite : invite // ignore: cast_nullable_to_non_nullable
as InviteEntity,token: null == token ? _self.token : token // ignore: cast_nullable_to_non_nullable
as String,
  ));
}
/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$InviteEntityCopyWith<$Res> get invite {
  
  return $InviteEntityCopyWith<$Res>(_self.invite, (value) {
    return _then(_self.copyWith(invite: value));
  });
}
}


/// Adds pattern-matching-related methods to [InviteLinkEntity].
extension InviteLinkEntityPatterns on InviteLinkEntity {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _InviteLinkEntity value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _InviteLinkEntity() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _InviteLinkEntity value)  $default,){
final _that = this;
switch (_that) {
case _InviteLinkEntity():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _InviteLinkEntity value)?  $default,){
final _that = this;
switch (_that) {
case _InviteLinkEntity() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( InviteEntity invite,  String token)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _InviteLinkEntity() when $default != null:
return $default(_that.invite,_that.token);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( InviteEntity invite,  String token)  $default,) {final _that = this;
switch (_that) {
case _InviteLinkEntity():
return $default(_that.invite,_that.token);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( InviteEntity invite,  String token)?  $default,) {final _that = this;
switch (_that) {
case _InviteLinkEntity() when $default != null:
return $default(_that.invite,_that.token);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _InviteLinkEntity implements InviteLinkEntity {
  const _InviteLinkEntity({required this.invite, required this.token});
  factory _InviteLinkEntity.fromJson(Map<String, dynamic> json) => _$InviteLinkEntityFromJson(json);

@override final  InviteEntity invite;
@override final  String token;

/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$InviteLinkEntityCopyWith<_InviteLinkEntity> get copyWith => __$InviteLinkEntityCopyWithImpl<_InviteLinkEntity>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$InviteLinkEntityToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _InviteLinkEntity&&(identical(other.invite, invite) || other.invite == invite)&&(identical(other.token, token) || other.token == token));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,invite,token);
}

@override
String toString() {
    return 'InviteLinkEntity(invite: $invite, token: $token)';
}


}

/// @nodoc
abstract mixin class _$InviteLinkEntityCopyWith<$Res> implements $InviteLinkEntityCopyWith<$Res> {
  factory _$InviteLinkEntityCopyWith(_InviteLinkEntity value, $Res Function(_InviteLinkEntity) _then) = __$InviteLinkEntityCopyWithImpl;
@override @useResult
$Res call({
 InviteEntity invite, String token
});


@override $InviteEntityCopyWith<$Res> get invite;

}
/// @nodoc
class __$InviteLinkEntityCopyWithImpl<$Res>
    implements _$InviteLinkEntityCopyWith<$Res> {
  __$InviteLinkEntityCopyWithImpl(this._self, this._then);

  final _InviteLinkEntity _self;
  final $Res Function(_InviteLinkEntity) _then;

/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? invite = null,Object? token = null,}) {
  return _then(_InviteLinkEntity(
invite: null == invite ? _self.invite : invite // ignore: cast_nullable_to_non_nullable
as InviteEntity,token: null == token ? _self.token : token // ignore: cast_nullable_to_non_nullable
as String,
  ));
}

/// Create a copy of InviteLinkEntity
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$InviteEntityCopyWith<$Res> get invite {
  
  return $InviteEntityCopyWith<$Res>(_self.invite, (value) {
    return _then(_self.copyWith(invite: value));
  });
}
}

// dart format on
