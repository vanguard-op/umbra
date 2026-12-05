// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'memory_models.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$ShadowMemory {

 String get id; String get shadowId; String get kind; String get content; String? get sourceThreadId; String? get sourceMessageId; double get confidence; String get status; DateTime get createdAt; DateTime get updatedAt;
/// Create a copy of ShadowMemory
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ShadowMemoryCopyWith<ShadowMemory> get copyWith => _$ShadowMemoryCopyWithImpl<ShadowMemory>(this as ShadowMemory, _$identity);

  /// Serializes this ShadowMemory to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ShadowMemory;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ShadowMemory&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.shadowId, _this.shadowId) || other.shadowId == _this.shadowId)&&(identical(other.kind, _this.kind) || other.kind == _this.kind)&&(identical(other.content, _this.content) || other.content == _this.content)&&(identical(other.sourceThreadId, _this.sourceThreadId) || other.sourceThreadId == _this.sourceThreadId)&&(identical(other.sourceMessageId, _this.sourceMessageId) || other.sourceMessageId == _this.sourceMessageId)&&(identical(other.confidence, _this.confidence) || other.confidence == _this.confidence)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt)&&(identical(other.updatedAt, _this.updatedAt) || other.updatedAt == _this.updatedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ShadowMemory;
  return Object.hash(runtimeType,_this.id,_this.shadowId,_this.kind,_this.content,_this.sourceThreadId,_this.sourceMessageId,_this.confidence,_this.status,_this.createdAt,_this.updatedAt);
}

@override
String toString() {
  final _this = this as ShadowMemory;
  return 'ShadowMemory(id: ${_this.id}, shadowId: ${_this.shadowId}, kind: ${_this.kind}, content: ${_this.content}, sourceThreadId: ${_this.sourceThreadId}, sourceMessageId: ${_this.sourceMessageId}, confidence: ${_this.confidence}, status: ${_this.status}, createdAt: ${_this.createdAt}, updatedAt: ${_this.updatedAt})';
}


}

/// @nodoc
abstract mixin class $ShadowMemoryCopyWith<$Res>  {
  factory $ShadowMemoryCopyWith(ShadowMemory value, $Res Function(ShadowMemory) _then) = _$ShadowMemoryCopyWithImpl;
@useResult
$Res call({
 String id, String shadowId, String kind, String content, String? sourceThreadId, String? sourceMessageId, double confidence, String status, DateTime createdAt, DateTime updatedAt
});




}
/// @nodoc
class _$ShadowMemoryCopyWithImpl<$Res>
    implements $ShadowMemoryCopyWith<$Res> {
  _$ShadowMemoryCopyWithImpl(this._self, this._then);

  final ShadowMemory _self;
  final $Res Function(ShadowMemory) _then;

/// Create a copy of ShadowMemory
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? shadowId = null,Object? kind = null,Object? content = null,Object? sourceThreadId = freezed,Object? sourceMessageId = freezed,Object? confidence = null,Object? status = null,Object? createdAt = null,Object? updatedAt = null,}) {
  return _then(ShadowMemory(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,shadowId: null == shadowId ? _self.shadowId : shadowId // ignore: cast_nullable_to_non_nullable
as String,kind: null == kind ? _self.kind : kind // ignore: cast_nullable_to_non_nullable
as String,content: null == content ? _self.content : content // ignore: cast_nullable_to_non_nullable
as String,sourceThreadId: freezed == sourceThreadId ? _self.sourceThreadId : sourceThreadId // ignore: cast_nullable_to_non_nullable
as String?,sourceMessageId: freezed == sourceMessageId ? _self.sourceMessageId : sourceMessageId // ignore: cast_nullable_to_non_nullable
as String?,confidence: null == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,updatedAt: null == updatedAt ? _self.updatedAt : updatedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [ShadowMemory].
extension ShadowMemoryPatterns on ShadowMemory {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ShadowMemory value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ShadowMemory() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ShadowMemory value)  $default,){
final _that = this;
switch (_that) {
case _ShadowMemory():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ShadowMemory value)?  $default,){
final _that = this;
switch (_that) {
case _ShadowMemory() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String shadowId,  String kind,  String content,  String? sourceThreadId,  String? sourceMessageId,  double confidence,  String status,  DateTime createdAt,  DateTime updatedAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ShadowMemory() when $default != null:
return $default(_that.id,_that.shadowId,_that.kind,_that.content,_that.sourceThreadId,_that.sourceMessageId,_that.confidence,_that.status,_that.createdAt,_that.updatedAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String shadowId,  String kind,  String content,  String? sourceThreadId,  String? sourceMessageId,  double confidence,  String status,  DateTime createdAt,  DateTime updatedAt)  $default,) {final _that = this;
switch (_that) {
case _ShadowMemory():
return $default(_that.id,_that.shadowId,_that.kind,_that.content,_that.sourceThreadId,_that.sourceMessageId,_that.confidence,_that.status,_that.createdAt,_that.updatedAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String shadowId,  String kind,  String content,  String? sourceThreadId,  String? sourceMessageId,  double confidence,  String status,  DateTime createdAt,  DateTime updatedAt)?  $default,) {final _that = this;
switch (_that) {
case _ShadowMemory() when $default != null:
return $default(_that.id,_that.shadowId,_that.kind,_that.content,_that.sourceThreadId,_that.sourceMessageId,_that.confidence,_that.status,_that.createdAt,_that.updatedAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ShadowMemory implements ShadowMemory {
  const _ShadowMemory({required this.id, required this.shadowId, required this.kind, required this.content, this.sourceThreadId, this.sourceMessageId, required this.confidence, required this.status, required this.createdAt, required this.updatedAt});
  factory _ShadowMemory.fromJson(Map<String, dynamic> json) => _$ShadowMemoryFromJson(json);

@override final  String id;
@override final  String shadowId;
@override final  String kind;
@override final  String content;
@override final  String? sourceThreadId;
@override final  String? sourceMessageId;
@override final  double confidence;
@override final  String status;
@override final  DateTime createdAt;
@override final  DateTime updatedAt;

/// Create a copy of ShadowMemory
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ShadowMemoryCopyWith<_ShadowMemory> get copyWith => __$ShadowMemoryCopyWithImpl<_ShadowMemory>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ShadowMemoryToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ShadowMemory&&(identical(other.id, id) || other.id == id)&&(identical(other.shadowId, shadowId) || other.shadowId == shadowId)&&(identical(other.kind, kind) || other.kind == kind)&&(identical(other.content, content) || other.content == content)&&(identical(other.sourceThreadId, sourceThreadId) || other.sourceThreadId == sourceThreadId)&&(identical(other.sourceMessageId, sourceMessageId) || other.sourceMessageId == sourceMessageId)&&(identical(other.confidence, confidence) || other.confidence == confidence)&&(identical(other.status, status) || other.status == status)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt)&&(identical(other.updatedAt, updatedAt) || other.updatedAt == updatedAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,shadowId,kind,content,sourceThreadId,sourceMessageId,confidence,status,createdAt,updatedAt);
}

@override
String toString() {
    return 'ShadowMemory(id: $id, shadowId: $shadowId, kind: $kind, content: $content, sourceThreadId: $sourceThreadId, sourceMessageId: $sourceMessageId, confidence: $confidence, status: $status, createdAt: $createdAt, updatedAt: $updatedAt)';
}


}

/// @nodoc
abstract mixin class _$ShadowMemoryCopyWith<$Res> implements $ShadowMemoryCopyWith<$Res> {
  factory _$ShadowMemoryCopyWith(_ShadowMemory value, $Res Function(_ShadowMemory) _then) = __$ShadowMemoryCopyWithImpl;
@override @useResult
$Res call({
 String id, String shadowId, String kind, String content, String? sourceThreadId, String? sourceMessageId, double confidence, String status, DateTime createdAt, DateTime updatedAt
});




}
/// @nodoc
class __$ShadowMemoryCopyWithImpl<$Res>
    implements _$ShadowMemoryCopyWith<$Res> {
  __$ShadowMemoryCopyWithImpl(this._self, this._then);

  final _ShadowMemory _self;
  final $Res Function(_ShadowMemory) _then;

/// Create a copy of ShadowMemory
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? shadowId = null,Object? kind = null,Object? content = null,Object? sourceThreadId = freezed,Object? sourceMessageId = freezed,Object? confidence = null,Object? status = null,Object? createdAt = null,Object? updatedAt = null,}) {
  return _then(_ShadowMemory(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,shadowId: null == shadowId ? _self.shadowId : shadowId // ignore: cast_nullable_to_non_nullable
as String,kind: null == kind ? _self.kind : kind // ignore: cast_nullable_to_non_nullable
as String,content: null == content ? _self.content : content // ignore: cast_nullable_to_non_nullable
as String,sourceThreadId: freezed == sourceThreadId ? _self.sourceThreadId : sourceThreadId // ignore: cast_nullable_to_non_nullable
as String?,sourceMessageId: freezed == sourceMessageId ? _self.sourceMessageId : sourceMessageId // ignore: cast_nullable_to_non_nullable
as String?,confidence: null == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,updatedAt: null == updatedAt ? _self.updatedAt : updatedAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ShadowMemoryPage {

 List<ShadowMemory> get items; String? get nextCursor;
/// Create a copy of ShadowMemoryPage
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ShadowMemoryPageCopyWith<ShadowMemoryPage> get copyWith => _$ShadowMemoryPageCopyWithImpl<ShadowMemoryPage>(this as ShadowMemoryPage, _$identity);

  /// Serializes this ShadowMemoryPage to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ShadowMemoryPage;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ShadowMemoryPage&&const DeepCollectionEquality().equals(other.items, _this.items)&&(identical(other.nextCursor, _this.nextCursor) || other.nextCursor == _this.nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ShadowMemoryPage;
  return Object.hash(runtimeType,const DeepCollectionEquality().hash(_this.items),_this.nextCursor);
}

@override
String toString() {
  final _this = this as ShadowMemoryPage;
  return 'ShadowMemoryPage(items: ${_this.items}, nextCursor: ${_this.nextCursor})';
}


}

/// @nodoc
abstract mixin class $ShadowMemoryPageCopyWith<$Res>  {
  factory $ShadowMemoryPageCopyWith(ShadowMemoryPage value, $Res Function(ShadowMemoryPage) _then) = _$ShadowMemoryPageCopyWithImpl;
@useResult
$Res call({
 List<ShadowMemory> items, String? nextCursor
});




}
/// @nodoc
class _$ShadowMemoryPageCopyWithImpl<$Res>
    implements $ShadowMemoryPageCopyWith<$Res> {
  _$ShadowMemoryPageCopyWithImpl(this._self, this._then);

  final ShadowMemoryPage _self;
  final $Res Function(ShadowMemoryPage) _then;

/// Create a copy of ShadowMemoryPage
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(ShadowMemoryPage(
items: null == items ? _self.items : items // ignore: cast_nullable_to_non_nullable
as List<ShadowMemory>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ShadowMemoryPage].
extension ShadowMemoryPagePatterns on ShadowMemoryPage {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ShadowMemoryPage value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ShadowMemoryPage() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ShadowMemoryPage value)  $default,){
final _that = this;
switch (_that) {
case _ShadowMemoryPage():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ShadowMemoryPage value)?  $default,){
final _that = this;
switch (_that) {
case _ShadowMemoryPage() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( List<ShadowMemory> items,  String? nextCursor)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ShadowMemoryPage() when $default != null:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( List<ShadowMemory> items,  String? nextCursor)  $default,) {final _that = this;
switch (_that) {
case _ShadowMemoryPage():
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( List<ShadowMemory> items,  String? nextCursor)?  $default,) {final _that = this;
switch (_that) {
case _ShadowMemoryPage() when $default != null:
return $default(_that.items,_that.nextCursor);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ShadowMemoryPage implements ShadowMemoryPage {
  const _ShadowMemoryPage({required  List<ShadowMemory> items, this.nextCursor}): _items = items;
  factory _ShadowMemoryPage.fromJson(Map<String, dynamic> json) => _$ShadowMemoryPageFromJson(json);

 final  List<ShadowMemory> _items;
@override List<ShadowMemory> get items {
  if (_items is EqualUnmodifiableListView) return _items;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_items);
}

@override final  String? nextCursor;

/// Create a copy of ShadowMemoryPage
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ShadowMemoryPageCopyWith<_ShadowMemoryPage> get copyWith => __$ShadowMemoryPageCopyWithImpl<_ShadowMemoryPage>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ShadowMemoryPageToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ShadowMemoryPage&&const DeepCollectionEquality().equals(other.items, _items)&&(identical(other.nextCursor, nextCursor) || other.nextCursor == nextCursor));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,const DeepCollectionEquality().hash(_items),nextCursor);
}

@override
String toString() {
    return 'ShadowMemoryPage(items: $items, nextCursor: $nextCursor)';
}


}

/// @nodoc
abstract mixin class _$ShadowMemoryPageCopyWith<$Res> implements $ShadowMemoryPageCopyWith<$Res> {
  factory _$ShadowMemoryPageCopyWith(_ShadowMemoryPage value, $Res Function(_ShadowMemoryPage) _then) = __$ShadowMemoryPageCopyWithImpl;
@override @useResult
$Res call({
 List<ShadowMemory> items, String? nextCursor
});




}
/// @nodoc
class __$ShadowMemoryPageCopyWithImpl<$Res>
    implements _$ShadowMemoryPageCopyWith<$Res> {
  __$ShadowMemoryPageCopyWithImpl(this._self, this._then);

  final _ShadowMemoryPage _self;
  final $Res Function(_ShadowMemoryPage) _then;

/// Create a copy of ShadowMemoryPage
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? items = null,Object? nextCursor = freezed,}) {
  return _then(_ShadowMemoryPage(
items: null == items ? _self._items : items // ignore: cast_nullable_to_non_nullable
as List<ShadowMemory>,nextCursor: freezed == nextCursor ? _self.nextCursor : nextCursor // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}

// dart format on
