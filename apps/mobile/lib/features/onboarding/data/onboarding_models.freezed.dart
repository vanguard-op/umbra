// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'onboarding_models.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$AgeAttestation {

 String get attestationToken; DateTime get expiresAt;
/// Create a copy of AgeAttestation
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$AgeAttestationCopyWith<AgeAttestation> get copyWith => _$AgeAttestationCopyWithImpl<AgeAttestation>(this as AgeAttestation, _$identity);

  /// Serializes this AgeAttestation to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as AgeAttestation;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is AgeAttestation&&(identical(other.attestationToken, _this.attestationToken) || other.attestationToken == _this.attestationToken)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as AgeAttestation;
  return Object.hash(runtimeType,_this.attestationToken,_this.expiresAt);
}

@override
String toString() {
  final _this = this as AgeAttestation;
  return 'AgeAttestation(attestationToken: ${_this.attestationToken}, expiresAt: ${_this.expiresAt})';
}


}

/// @nodoc
abstract mixin class $AgeAttestationCopyWith<$Res>  {
  factory $AgeAttestationCopyWith(AgeAttestation value, $Res Function(AgeAttestation) _then) = _$AgeAttestationCopyWithImpl;
@useResult
$Res call({
 String attestationToken, DateTime expiresAt
});




}
/// @nodoc
class _$AgeAttestationCopyWithImpl<$Res>
    implements $AgeAttestationCopyWith<$Res> {
  _$AgeAttestationCopyWithImpl(this._self, this._then);

  final AgeAttestation _self;
  final $Res Function(AgeAttestation) _then;

/// Create a copy of AgeAttestation
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? attestationToken = null,Object? expiresAt = null,}) {
  return _then(AgeAttestation(
attestationToken: null == attestationToken ? _self.attestationToken : attestationToken // ignore: cast_nullable_to_non_nullable
as String,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [AgeAttestation].
extension AgeAttestationPatterns on AgeAttestation {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _AgeAttestation value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _AgeAttestation() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _AgeAttestation value)  $default,){
final _that = this;
switch (_that) {
case _AgeAttestation():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _AgeAttestation value)?  $default,){
final _that = this;
switch (_that) {
case _AgeAttestation() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String attestationToken,  DateTime expiresAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _AgeAttestation() when $default != null:
return $default(_that.attestationToken,_that.expiresAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String attestationToken,  DateTime expiresAt)  $default,) {final _that = this;
switch (_that) {
case _AgeAttestation():
return $default(_that.attestationToken,_that.expiresAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String attestationToken,  DateTime expiresAt)?  $default,) {final _that = this;
switch (_that) {
case _AgeAttestation() when $default != null:
return $default(_that.attestationToken,_that.expiresAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _AgeAttestation implements AgeAttestation {
  const _AgeAttestation({required this.attestationToken, required this.expiresAt});
  factory _AgeAttestation.fromJson(Map<String, dynamic> json) => _$AgeAttestationFromJson(json);

@override final  String attestationToken;
@override final  DateTime expiresAt;

/// Create a copy of AgeAttestation
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$AgeAttestationCopyWith<_AgeAttestation> get copyWith => __$AgeAttestationCopyWithImpl<_AgeAttestation>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$AgeAttestationToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _AgeAttestation&&(identical(other.attestationToken, attestationToken) || other.attestationToken == attestationToken)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,attestationToken,expiresAt);
}

@override
String toString() {
    return 'AgeAttestation(attestationToken: $attestationToken, expiresAt: $expiresAt)';
}


}

/// @nodoc
abstract mixin class _$AgeAttestationCopyWith<$Res> implements $AgeAttestationCopyWith<$Res> {
  factory _$AgeAttestationCopyWith(_AgeAttestation value, $Res Function(_AgeAttestation) _then) = __$AgeAttestationCopyWithImpl;
@override @useResult
$Res call({
 String attestationToken, DateTime expiresAt
});




}
/// @nodoc
class __$AgeAttestationCopyWithImpl<$Res>
    implements _$AgeAttestationCopyWith<$Res> {
  __$AgeAttestationCopyWithImpl(this._self, this._then);

  final _AgeAttestation _self;
  final $Res Function(_AgeAttestation) _then;

/// Create a copy of AgeAttestation
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? attestationToken = null,Object? expiresAt = null,}) {
  return _then(_AgeAttestation(
attestationToken: null == attestationToken ? _self.attestationToken : attestationToken // ignore: cast_nullable_to_non_nullable
as String,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$AuthChallenge {

 String get challengeId; Map<String, Object?> get publicKey; DateTime get expiresAt;
/// Create a copy of AuthChallenge
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$AuthChallengeCopyWith<AuthChallenge> get copyWith => _$AuthChallengeCopyWithImpl<AuthChallenge>(this as AuthChallenge, _$identity);

  /// Serializes this AuthChallenge to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as AuthChallenge;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is AuthChallenge&&(identical(other.challengeId, _this.challengeId) || other.challengeId == _this.challengeId)&&const DeepCollectionEquality().equals(other.publicKey, _this.publicKey)&&(identical(other.expiresAt, _this.expiresAt) || other.expiresAt == _this.expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as AuthChallenge;
  return Object.hash(runtimeType,_this.challengeId,const DeepCollectionEquality().hash(_this.publicKey),_this.expiresAt);
}

@override
String toString() {
  final _this = this as AuthChallenge;
  return 'AuthChallenge(challengeId: ${_this.challengeId}, publicKey: ${_this.publicKey}, expiresAt: ${_this.expiresAt})';
}


}

/// @nodoc
abstract mixin class $AuthChallengeCopyWith<$Res>  {
  factory $AuthChallengeCopyWith(AuthChallenge value, $Res Function(AuthChallenge) _then) = _$AuthChallengeCopyWithImpl;
@useResult
$Res call({
 String challengeId, Map<String, Object?> publicKey, DateTime expiresAt
});




}
/// @nodoc
class _$AuthChallengeCopyWithImpl<$Res>
    implements $AuthChallengeCopyWith<$Res> {
  _$AuthChallengeCopyWithImpl(this._self, this._then);

  final AuthChallenge _self;
  final $Res Function(AuthChallenge) _then;

/// Create a copy of AuthChallenge
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? challengeId = null,Object? publicKey = null,Object? expiresAt = null,}) {
  return _then(AuthChallenge(
challengeId: null == challengeId ? _self.challengeId : challengeId // ignore: cast_nullable_to_non_nullable
as String,publicKey: null == publicKey ? _self.publicKey : publicKey // ignore: cast_nullable_to_non_nullable
as Map<String, Object?>,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [AuthChallenge].
extension AuthChallengePatterns on AuthChallenge {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _AuthChallenge value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _AuthChallenge() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _AuthChallenge value)  $default,){
final _that = this;
switch (_that) {
case _AuthChallenge():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _AuthChallenge value)?  $default,){
final _that = this;
switch (_that) {
case _AuthChallenge() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String challengeId,  Map<String, Object?> publicKey,  DateTime expiresAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _AuthChallenge() when $default != null:
return $default(_that.challengeId,_that.publicKey,_that.expiresAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String challengeId,  Map<String, Object?> publicKey,  DateTime expiresAt)  $default,) {final _that = this;
switch (_that) {
case _AuthChallenge():
return $default(_that.challengeId,_that.publicKey,_that.expiresAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String challengeId,  Map<String, Object?> publicKey,  DateTime expiresAt)?  $default,) {final _that = this;
switch (_that) {
case _AuthChallenge() when $default != null:
return $default(_that.challengeId,_that.publicKey,_that.expiresAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _AuthChallenge implements AuthChallenge {
  const _AuthChallenge({required this.challengeId, required  Map<String, Object?> publicKey, required this.expiresAt}): _publicKey = publicKey;
  factory _AuthChallenge.fromJson(Map<String, dynamic> json) => _$AuthChallengeFromJson(json);

@override final  String challengeId;
 final  Map<String, Object?> _publicKey;
@override Map<String, Object?> get publicKey {
  if (_publicKey is EqualUnmodifiableMapView) return _publicKey;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableMapView(_publicKey);
}

@override final  DateTime expiresAt;

/// Create a copy of AuthChallenge
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$AuthChallengeCopyWith<_AuthChallenge> get copyWith => __$AuthChallengeCopyWithImpl<_AuthChallenge>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$AuthChallengeToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _AuthChallenge&&(identical(other.challengeId, challengeId) || other.challengeId == challengeId)&&const DeepCollectionEquality().equals(other.publicKey, _publicKey)&&(identical(other.expiresAt, expiresAt) || other.expiresAt == expiresAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,challengeId,const DeepCollectionEquality().hash(_publicKey),expiresAt);
}

@override
String toString() {
    return 'AuthChallenge(challengeId: $challengeId, publicKey: $publicKey, expiresAt: $expiresAt)';
}


}

/// @nodoc
abstract mixin class _$AuthChallengeCopyWith<$Res> implements $AuthChallengeCopyWith<$Res> {
  factory _$AuthChallengeCopyWith(_AuthChallenge value, $Res Function(_AuthChallenge) _then) = __$AuthChallengeCopyWithImpl;
@override @useResult
$Res call({
 String challengeId, Map<String, Object?> publicKey, DateTime expiresAt
});




}
/// @nodoc
class __$AuthChallengeCopyWithImpl<$Res>
    implements _$AuthChallengeCopyWith<$Res> {
  __$AuthChallengeCopyWithImpl(this._self, this._then);

  final _AuthChallenge _self;
  final $Res Function(_AuthChallenge) _then;

/// Create a copy of AuthChallenge
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? challengeId = null,Object? publicKey = null,Object? expiresAt = null,}) {
  return _then(_AuthChallenge(
challengeId: null == challengeId ? _self.challengeId : challengeId // ignore: cast_nullable_to_non_nullable
as String,publicKey: null == publicKey ? _self._publicKey : publicKey // ignore: cast_nullable_to_non_nullable
as Map<String, Object?>,expiresAt: null == expiresAt ? _self.expiresAt : expiresAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$Shadow {

 String get id; String get userId; String get name; String get tone; String get status; String get modelVersion; DateTime get createdAt;
/// Create a copy of Shadow
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ShadowCopyWith<Shadow> get copyWith => _$ShadowCopyWithImpl<Shadow>(this as Shadow, _$identity);

  /// Serializes this Shadow to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as Shadow;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is Shadow&&(identical(other.id, _this.id) || other.id == _this.id)&&(identical(other.userId, _this.userId) || other.userId == _this.userId)&&(identical(other.name, _this.name) || other.name == _this.name)&&(identical(other.tone, _this.tone) || other.tone == _this.tone)&&(identical(other.status, _this.status) || other.status == _this.status)&&(identical(other.modelVersion, _this.modelVersion) || other.modelVersion == _this.modelVersion)&&(identical(other.createdAt, _this.createdAt) || other.createdAt == _this.createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as Shadow;
  return Object.hash(runtimeType,_this.id,_this.userId,_this.name,_this.tone,_this.status,_this.modelVersion,_this.createdAt);
}

@override
String toString() {
  final _this = this as Shadow;
  return 'Shadow(id: ${_this.id}, userId: ${_this.userId}, name: ${_this.name}, tone: ${_this.tone}, status: ${_this.status}, modelVersion: ${_this.modelVersion}, createdAt: ${_this.createdAt})';
}


}

/// @nodoc
abstract mixin class $ShadowCopyWith<$Res>  {
  factory $ShadowCopyWith(Shadow value, $Res Function(Shadow) _then) = _$ShadowCopyWithImpl;
@useResult
$Res call({
 String id, String userId, String name, String tone, String status, String modelVersion, DateTime createdAt
});




}
/// @nodoc
class _$ShadowCopyWithImpl<$Res>
    implements $ShadowCopyWith<$Res> {
  _$ShadowCopyWithImpl(this._self, this._then);

  final Shadow _self;
  final $Res Function(Shadow) _then;

/// Create a copy of Shadow
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? id = null,Object? userId = null,Object? name = null,Object? tone = null,Object? status = null,Object? modelVersion = null,Object? createdAt = null,}) {
  return _then(Shadow(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,tone: null == tone ? _self.tone : tone // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,modelVersion: null == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}

}


/// Adds pattern-matching-related methods to [Shadow].
extension ShadowPatterns on Shadow {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _Shadow value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _Shadow() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _Shadow value)  $default,){
final _that = this;
switch (_that) {
case _Shadow():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _Shadow value)?  $default,){
final _that = this;
switch (_that) {
case _Shadow() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String id,  String userId,  String name,  String tone,  String status,  String modelVersion,  DateTime createdAt)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _Shadow() when $default != null:
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.status,_that.modelVersion,_that.createdAt);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String id,  String userId,  String name,  String tone,  String status,  String modelVersion,  DateTime createdAt)  $default,) {final _that = this;
switch (_that) {
case _Shadow():
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.status,_that.modelVersion,_that.createdAt);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String id,  String userId,  String name,  String tone,  String status,  String modelVersion,  DateTime createdAt)?  $default,) {final _that = this;
switch (_that) {
case _Shadow() when $default != null:
return $default(_that.id,_that.userId,_that.name,_that.tone,_that.status,_that.modelVersion,_that.createdAt);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _Shadow implements Shadow {
  const _Shadow({required this.id, required this.userId, required this.name, required this.tone, required this.status, required this.modelVersion, required this.createdAt});
  factory _Shadow.fromJson(Map<String, dynamic> json) => _$ShadowFromJson(json);

@override final  String id;
@override final  String userId;
@override final  String name;
@override final  String tone;
@override final  String status;
@override final  String modelVersion;
@override final  DateTime createdAt;

/// Create a copy of Shadow
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ShadowCopyWith<_Shadow> get copyWith => __$ShadowCopyWithImpl<_Shadow>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ShadowToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _Shadow&&(identical(other.id, id) || other.id == id)&&(identical(other.userId, userId) || other.userId == userId)&&(identical(other.name, name) || other.name == name)&&(identical(other.tone, tone) || other.tone == tone)&&(identical(other.status, status) || other.status == status)&&(identical(other.modelVersion, modelVersion) || other.modelVersion == modelVersion)&&(identical(other.createdAt, createdAt) || other.createdAt == createdAt));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,id,userId,name,tone,status,modelVersion,createdAt);
}

@override
String toString() {
    return 'Shadow(id: $id, userId: $userId, name: $name, tone: $tone, status: $status, modelVersion: $modelVersion, createdAt: $createdAt)';
}


}

/// @nodoc
abstract mixin class _$ShadowCopyWith<$Res> implements $ShadowCopyWith<$Res> {
  factory _$ShadowCopyWith(_Shadow value, $Res Function(_Shadow) _then) = __$ShadowCopyWithImpl;
@override @useResult
$Res call({
 String id, String userId, String name, String tone, String status, String modelVersion, DateTime createdAt
});




}
/// @nodoc
class __$ShadowCopyWithImpl<$Res>
    implements _$ShadowCopyWith<$Res> {
  __$ShadowCopyWithImpl(this._self, this._then);

  final _Shadow _self;
  final $Res Function(_Shadow) _then;

/// Create a copy of Shadow
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? id = null,Object? userId = null,Object? name = null,Object? tone = null,Object? status = null,Object? modelVersion = null,Object? createdAt = null,}) {
  return _then(_Shadow(
id: null == id ? _self.id : id // ignore: cast_nullable_to_non_nullable
as String,userId: null == userId ? _self.userId : userId // ignore: cast_nullable_to_non_nullable
as String,name: null == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String,tone: null == tone ? _self.tone : tone // ignore: cast_nullable_to_non_nullable
as String,status: null == status ? _self.status : status // ignore: cast_nullable_to_non_nullable
as String,modelVersion: null == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String,createdAt: null == createdAt ? _self.createdAt : createdAt // ignore: cast_nullable_to_non_nullable
as DateTime,
  ));
}


}


/// @nodoc
mixin _$ShadowPreview {

 String get text; bool get generated; String? get modelVersion;
/// Create a copy of ShadowPreview
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$ShadowPreviewCopyWith<ShadowPreview> get copyWith => _$ShadowPreviewCopyWithImpl<ShadowPreview>(this as ShadowPreview, _$identity);

  /// Serializes this ShadowPreview to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as ShadowPreview;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is ShadowPreview&&(identical(other.text, _this.text) || other.text == _this.text)&&(identical(other.generated, _this.generated) || other.generated == _this.generated)&&(identical(other.modelVersion, _this.modelVersion) || other.modelVersion == _this.modelVersion));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as ShadowPreview;
  return Object.hash(runtimeType,_this.text,_this.generated,_this.modelVersion);
}

@override
String toString() {
  final _this = this as ShadowPreview;
  return 'ShadowPreview(text: ${_this.text}, generated: ${_this.generated}, modelVersion: ${_this.modelVersion})';
}


}

/// @nodoc
abstract mixin class $ShadowPreviewCopyWith<$Res>  {
  factory $ShadowPreviewCopyWith(ShadowPreview value, $Res Function(ShadowPreview) _then) = _$ShadowPreviewCopyWithImpl;
@useResult
$Res call({
 String text, bool generated, String? modelVersion
});




}
/// @nodoc
class _$ShadowPreviewCopyWithImpl<$Res>
    implements $ShadowPreviewCopyWith<$Res> {
  _$ShadowPreviewCopyWithImpl(this._self, this._then);

  final ShadowPreview _self;
  final $Res Function(ShadowPreview) _then;

/// Create a copy of ShadowPreview
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? text = null,Object? generated = null,Object? modelVersion = freezed,}) {
  return _then(ShadowPreview(
text: null == text ? _self.text : text // ignore: cast_nullable_to_non_nullable
as String,generated: null == generated ? _self.generated : generated // ignore: cast_nullable_to_non_nullable
as bool,modelVersion: freezed == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [ShadowPreview].
extension ShadowPreviewPatterns on ShadowPreview {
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

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _ShadowPreview value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _ShadowPreview() when $default != null:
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

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _ShadowPreview value)  $default,){
final _that = this;
switch (_that) {
case _ShadowPreview():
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

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _ShadowPreview value)?  $default,){
final _that = this;
switch (_that) {
case _ShadowPreview() when $default != null:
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

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String text,  bool generated,  String? modelVersion)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _ShadowPreview() when $default != null:
return $default(_that.text,_that.generated,_that.modelVersion);case _:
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

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String text,  bool generated,  String? modelVersion)  $default,) {final _that = this;
switch (_that) {
case _ShadowPreview():
return $default(_that.text,_that.generated,_that.modelVersion);case _:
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

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String text,  bool generated,  String? modelVersion)?  $default,) {final _that = this;
switch (_that) {
case _ShadowPreview() when $default != null:
return $default(_that.text,_that.generated,_that.modelVersion);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _ShadowPreview implements ShadowPreview {
  const _ShadowPreview({required this.text, required this.generated, this.modelVersion});
  factory _ShadowPreview.fromJson(Map<String, dynamic> json) => _$ShadowPreviewFromJson(json);

@override final  String text;
@override final  bool generated;
@override final  String? modelVersion;

/// Create a copy of ShadowPreview
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$ShadowPreviewCopyWith<_ShadowPreview> get copyWith => __$ShadowPreviewCopyWithImpl<_ShadowPreview>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$ShadowPreviewToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _ShadowPreview&&(identical(other.text, text) || other.text == text)&&(identical(other.generated, generated) || other.generated == generated)&&(identical(other.modelVersion, modelVersion) || other.modelVersion == modelVersion));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,text,generated,modelVersion);
}

@override
String toString() {
    return 'ShadowPreview(text: $text, generated: $generated, modelVersion: $modelVersion)';
}


}

/// @nodoc
abstract mixin class _$ShadowPreviewCopyWith<$Res> implements $ShadowPreviewCopyWith<$Res> {
  factory _$ShadowPreviewCopyWith(_ShadowPreview value, $Res Function(_ShadowPreview) _then) = __$ShadowPreviewCopyWithImpl;
@override @useResult
$Res call({
 String text, bool generated, String? modelVersion
});




}
/// @nodoc
class __$ShadowPreviewCopyWithImpl<$Res>
    implements _$ShadowPreviewCopyWith<$Res> {
  __$ShadowPreviewCopyWithImpl(this._self, this._then);

  final _ShadowPreview _self;
  final $Res Function(_ShadowPreview) _then;

/// Create a copy of ShadowPreview
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? text = null,Object? generated = null,Object? modelVersion = freezed,}) {
  return _then(_ShadowPreview(
text: null == text ? _self.text : text // ignore: cast_nullable_to_non_nullable
as String,generated: null == generated ? _self.generated : generated // ignore: cast_nullable_to_non_nullable
as bool,modelVersion: freezed == modelVersion ? _self.modelVersion : modelVersion // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}

// dart format on
