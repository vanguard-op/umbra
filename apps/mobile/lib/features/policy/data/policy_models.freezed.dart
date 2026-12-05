// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'policy_models.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$PolicyRule {

 String get id; String get userId; String get scopeType; String? get scopeId; String get actionCategory; String get decision; int? get spendLimitCents; String? get quietStart; String? get quietEnd; int? get approvalWindowMinutes; DateTime get createdAt; DateTime get updatedAt;
/// Create a copy of PolicyRule
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$PolicyRuleCopyWith<PolicyRule> get copyWith => _$PolicyRuleCopyWithImpl<PolicyRule>(this as PolicyRule, _$identity);

  /// Serializes this PolicyRule to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as PolicyRule;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is PolicyRule&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.userId, _this.userId) || other.userId == _this.userId)&&(identical(other.scopeType, _this.scopeType) || other.scopeType == _this.scopeType)&&(identical(other.scopeId, _this.scopeId) || other.scopeId == _this.scopeId)&&(identical(other.actionCategory, _this.actionCategory) || other.actionCategory == _this.actionCategory)&&(identical(other.decision, _this.decision) || other.decision == _this.decision)&&(identical(other.spendLimitCents, _this.spendLimitCents) || other.spendLimitCents == _this.spendLimitCents)&&(identical(other.quietStart, _this.quietStart) || other.quietStart == _this.quietStart)&&(identical(other.quietEnd, _this.quietEnd) || other.quietEnd == _this.quietEnd)&&(identical(other.approvalWindowMinutes, _this.approvalWindowMinutes) || other.approvalWindowMinutes == _this.approvalWindowMinutes)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.updatedAt, _this.updatedAt) || other.updatedAt == _this.updatedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as PolicyRule;
  return Object.hash(runtimeType,_this.id,_this.userId,_this.scopeType,_this.scopeId,_this.actionCategory,_this.decision,_this.spendLimitCents,_this.quietStart,_this.quietEnd,_this.approvalWindowMinutes,_this.createdAt,_this.updatedAt);
}

@override
String toString() {
  final _this = this as PolicyRule;
  return 'PolicyRule(id: ${_this.id}, userId: ${_this.userId}, scopeType: ${_this.scopeType}, scopeId: ${_this.scopeId}, actionCategory: ${_this.actionCategory}, decision: ${_this.decision}, spendLimitCents: ${_this.spendLimitCents}, quietStart: ${_this.quietStart}, quietEnd: ${_this.quietEnd}, approvalWindowMinutes: ${_this.approvalWindowMinutes}, createdAt: ${_this.createdAt}, updatedAt: ${_this.updatedAt})';
}


}

/// @nodoc
abstract mixin class $PolicyRuleCopyWith<$Res>  {
  factory $PolicyRuleCopyWith(PolicyRule value, $Res Function(PolicyRule) _then) = _$PolicyRuleCopyWithImpl;
@useResult
$Res call({
 String id, String userId, String scopeType, String? scopeId, String actionCategory, String decision, int? spendLimitCents, String? quietStart, String? quietEnd, int? approvalWindowMinutes, DateTime createdAt, DateTime updatedAt
});




}
/// @nodoc
class _$PolicyRuleCopyWithImpl<$Res>
    implements $PolicyRuleCopyWith<$Res> {
  _$PolicyRuleCopyWithImpl(this._self, this._then);

  final PolicyRule _self;
  final $Res Function(PolicyRule) _then;

/// Create a copy of PolicyRule
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? userId = null,Object? scopeType = null,Object? scopeId = freezed,Object? actionCategory = null,Object? decision = null,Object? spendLimitCents = freezed,Object? quietStart = freezed,Object? quietEnd = freezed,Object? approvalWindowMinutes = freezed,Object? createdAt = null,Object? updatedAt = null,}) {
  return _then(PolicyRule(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,scopeType: null == scopeType ? _self.scopeType : scopeType // ignore: cast_nullable_to_non_nullable
as String,scopeId: freezed == scopeId ? _self.scopeId : scopeId // ignore: cast_nullable_to_non_nullable
as String?,actionCategory: null == actionCategory ? _self.actionCategory : actionCategory // ignore: cast_nullable_to_non_nullable
as String,decision: null == decision ? _self.decision : decision // ignore: cast_nullable_to_non_nullable
as String,spendLimitCents: freezed == spendLimitCents ? _self.spendLimitCents : spendLimitCents // ignore: cast_nullable_to_non_nullable
as int?,quietStart: freezed == quietStart ? _self.quietStart : quietStart // ignore: cast_nullable_to_non_nullable
as String?,quietEnd: freezed == quietEnd ? _self.quietEnd : quietEnd // ignore: cast_nullable_to_non_nullable
as String?,approvalWindowMinutes: freezed == approvalWindowMinutes ? _self.approvalWindowMinutes : approvalWindowMinutes // ignore: cast_nullable_to_non_nullable
as int?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,updatedAt: null == updatedAt ? _self.updatedAt : updatedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [PolicyRule].
extension PolicyRulePatterns on PolicyRule {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _PolicyRule value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _PolicyRule() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _PolicyRule value)  $default,){
final _that = this;
switch (_that) {
case _PolicyRule():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _PolicyRule value)?  $default,){
final _that = this;
switch (_that) {
case _PolicyRule() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String userId,  String scopeType,  String? scopeId,  String actionCategory,  String decision,  int? spendLimitCents,  String? quietStart,  String? quietEnd,  int? approvalWindowMinutes,  DateTime createdAt,  DateTime updatedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _PolicyRule() when $default != null:
return $default(_that.id,_that.userId,_that.scopeType,_that.scopeId,_that.actionCategory,_that.decision,_that.spendLimitCents,_that.quietStart,_that.quietEnd,_that.approvalWindowMinutes,_that.createdAt,_that.updatedAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String userId,  String scopeType,  String? scopeId,  String actionCategory,  String decision,  int? spendLimitCents,  String? quietStart,  String? quietEnd,  int? approvalWindowMinutes,  DateTime createdAt,  DateTime updatedAt)  $default,) {final _that = this;
switch (_that) {
case _PolicyRule():
return $default(_that.id,_that.userId,_that.scopeType,_that.scopeId,_that.actionCategory,_that.decision,_that.spendLimitCents,_that.quietStart,_that.quietEnd,_that.approvalWindowMinutes,_that.createdAt,_that.updatedAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String userId,  String scopeType,  String? scopeId,  String actionCategory,  String decision,  int? spendLimitCents,  String? quietStart,  String? quietEnd,  int? approvalWindowMinutes,  DateTime createdAt,  DateTime updatedAt)?  $default,) {final _that = this;
switch (_that) {
case _PolicyRule() when $default != null:
return $default(_that.id,_that.userId,_that.scopeType,_that.scopeId,_that.actionCategory,_that.decision,_that.spendLimitCents,_that.quietStart,_that.quietEnd,_that.approvalWindowMinutes,_that.createdAt,_that.updatedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _PolicyRule implements PolicyRule {
  const _PolicyRule({required this.id, required this.userId, required this.scopeType, this.scopeId, required this.actionCategory, required this.decision, this.spendLimitCents, this.quietStart, this.quietEnd, this.approvalWindowMinutes, required this.createdAt, required this.updatedAt});
  factory _PolicyRule.fromJson(Map<String, dynamic> json) => _$PolicyRuleFromJson(json);

@override final  String id;
@override final  String userId;
@override final  String scopeType;
@override final  String? scopeId;
@override final  String actionCategory;
@override final  String decision;
@override final  int? spendLimitCents;
@override final  String? quietStart;
@override final  String? quietEnd;
@override final  int? approvalWindowMinutes;
@override final  DateTime createdAt;
@override final  DateTime updatedAt;

/// Create a copy of PolicyRule
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$PolicyRuleCopyWith<_PolicyRule> get copyWith => __$PolicyRuleCopyWithImpl<_PolicyRule>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$PolicyRuleToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _PolicyRule&&(identical(other.id, id) || other.id == id)&&(identical(other.userId, userId) || other.userId == userId)&&(identical(other.scopeType, scopeType) || other.scopeType == scopeType)&&(identical(other.scopeId, scopeId) || other.scopeId == scopeId)&&(identical(other.actionCategory, actionCategory) || other.actionCategory == actionCategory)&&(identical(other.decision, decision) || other.decision == decision)&&(identical(other.spendLimitCents, spendLimitCents) || other.spendLimitCents == spendLimitCents)&&(identical(other.quietStart, quietStart) || other.quietStart == quietStart)&&(identical(other.quietEnd, quietEnd) || other.quietEnd == quietEnd)&&(identical(other.approvalWindowMinutes, approvalWindowMinutes) || other.approvalWindowMinutes == approvalWindowMinutes)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.updatedAt, updatedAt) || other.updatedAt == updatedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,userId,scopeType,scopeId,actionCategory,decision,spendLimitCents,quietStart,quietEnd,approvalWindowMinutes,createdAt,updatedAt);
}

@override
String toString() {
    return 'PolicyRule(id: $id, userId: $userId, scopeType: $scopeType, scopeId: $scopeId, actionCategory: $actionCategory, decision: $decision, spendLimitCents: $spendLimitCents, quietStart: $quietStart, quietEnd: $quietEnd, approvalWindowMinutes: $approvalWindowMinutes, createdAt: $createdAt, updatedAt: $updatedAt)';
}


}

/// @nodoc
abstract mixin class _$PolicyRuleCopyWith<$Res> implements $PolicyRuleCopyWith<$Res> {
  factory _$PolicyRuleCopyWith(_PolicyRule value, $Res Function(_PolicyRule) _then) = __$PolicyRuleCopyWithImpl;
@override @useResult
$Res call({
 String id, String userId, String scopeType, String? scopeId, String actionCategory, String decision, int? spendLimitCents, String? quietStart, String? quietEnd, int? approvalWindowMinutes, DateTime createdAt, DateTime updatedAt
});




}
/// @nodoc
class __$PolicyRuleCopyWithImpl<$Res>
    implements _$PolicyRuleCopyWith<$Res> {
  __$PolicyRuleCopyWithImpl(this._self, this._then);

  final _PolicyRule _self;
  final $Res Function(_PolicyRule) _then;

/// Create a copy of PolicyRule
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? userId = null,Object? scopeType = null,Object? scopeId = freezed,Object? actionCategory = null,Object? decision = null,Object? spendLimitCents = freezed,Object? quietStart = freezed,Object? quietEnd = freezed,Object? approvalWindowMinutes = freezed,Object? createdAt = null,Object? updatedAt = null,}) {
  return _then(_PolicyRule(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,scopeType: null == scopeType ? _self.scopeType : scopeType // ignore: cast_nullable_to_non_nullable
as String,scopeId: freezed == scopeId ? _self.scopeId : scopeId // ignore: cast_nullable_to_non_nullable
as String?,actionCategory: null == actionCategory ? _self.actionCategory : actionCategory // ignore: cast_nullable_to_non_nullable
as String,decision: null == decision ? _self.decision : decision // ignore: cast_nullable_to_non_nullable
as String,spendLimitCents: freezed == spendLimitCents ? _self.spendLimitCents : spendLimitCents // ignore: cast_nullable_to_non_nullable
as int?,quietStart: freezed == quietStart ? _self.quietStart : quietStart // ignore: cast_nullable_to_non_nullable
as String?,quietEnd: freezed == quietEnd ? _self.quietEnd : quietEnd // ignore: cast_nullable_to_non_nullable
as String?,approvalWindowMinutes: freezed == approvalWindowMinutes ? _self.approvalWindowMinutes : approvalWindowMinutes // ignore: cast_nullable_to_non_nullable
as int?,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,updatedAt: null == updatedAt ? _self.updatedAt : updatedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$PolicyRulePage {

 List<PolicyRule> get items; String? get nextCursor;
/// Create a copy of PolicyRulePage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$PolicyRulePageCopyWith<PolicyRulePage> get copyWith => _$PolicyRulePageCopyWithImpl<PolicyRulePage>(this as PolicyRulePage, _$identity);

  /// Serializes this PolicyRulePage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as PolicyRulePage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is PolicyRulePage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as PolicyRulePage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as PolicyRulePage;
  return 'PolicyRulePage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $PolicyRulePageCopyWith<$Res>  {
  factory $PolicyRulePageCopyWith(PolicyRulePage value, $Res Function(PolicyRulePage) _then) = _$PolicyRulePageCopyWithImpl;
@useResult
$Res call({
 List<PolicyRule> items, String? nextCursor
});




}
/// @nodoc
class _$PolicyRulePageCopyWithImpl<$Res>
    implements $PolicyRulePageCopyWith<$Res> {
  _$PolicyRulePageCopyWithImpl(this._self, this._then);

  final PolicyRulePage _self;
  final $Res Function(PolicyRulePage) _then;

/// Create a copy of PolicyRulePage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(PolicyRulePage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<PolicyRule>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [PolicyRulePage].
extension PolicyRulePagePatterns on PolicyRulePage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _PolicyRulePage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _PolicyRulePage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _PolicyRulePage value)  $default,){
final _that = this;
switch (_that) {
case _PolicyRulePage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _PolicyRulePage value)?  $default,){
final _that = this;
switch (_that) {
case _PolicyRulePage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<PolicyRule> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _PolicyRulePage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<PolicyRule> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _PolicyRulePage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<PolicyRule> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _PolicyRulePage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _PolicyRulePage implements PolicyRulePage {
  const _PolicyRulePage({required  List<PolicyRule> items, this.nextCursor}): _items = items;
  factory _PolicyRulePage.fromJson(Map<String, dynamic> json) => _$PolicyRulePageFromJson(json);

 final  List<PolicyRule> _items;
@override List<PolicyRule> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of PolicyRulePage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$PolicyRulePageCopyWith<_PolicyRulePage> get copyWith => __$PolicyRulePageCopyWithImpl<_PolicyRulePage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$PolicyRulePageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _PolicyRulePage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'PolicyRulePage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$PolicyRulePageCopyWith<$Res> implements $PolicyRulePageCopyWith<$Res> {
  factory _$PolicyRulePageCopyWith(_PolicyRulePage value, $Res Function(_PolicyRulePage) _then) = __$PolicyRulePageCopyWithImpl;
@override @useResult
$Res call({
 List<PolicyRule> items, String? nextCursor
});




}
/// @nodoc
class __$PolicyRulePageCopyWithImpl<$Res>
    implements _$PolicyRulePageCopyWith<$Res> {
  __$PolicyRulePageCopyWithImpl(this._self, this._then);

  final _PolicyRulePage _self;
  final $Res Function(_PolicyRulePage) _then;

/// Create a copy of PolicyRulePage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_PolicyRulePage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<PolicyRule>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}

// dart format on
