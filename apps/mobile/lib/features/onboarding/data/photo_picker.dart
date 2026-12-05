import 'dart:typed_data';

import 'package:image_picker/image_picker.dart';

/// A profile photo selected on the device, ready for the C-001 multipart
/// upload (Screen 4, NFR-038).
class PickedProfilePhoto {
  const PickedProfilePhoto({
    required this.bytes,
    required this.filename,
    required this.contentType,
  });

  final Uint8List bytes;
  final String filename;
  final String contentType;

  int get byteLength => bytes.lengthInBytes;
}

/// The file type is outside JPEG, PNG, or WebP (NFR-038, Screen 4).
class PhotoUnsupportedType implements Exception {
  const PhotoUnsupportedType(this.filename);

  final String filename;
}

/// The file exceeds the 5 MB C-001 limit (NFR-038, Screen 4).
class PhotoTooLarge implements Exception {
  const PhotoTooLarge(this.byteLength);

  final int byteLength;
}

/// The user dismissed the system picker.
class PhotoPickCancelled implements Exception {
  const PhotoPickCancelled();
}

/// The picker seam so widget tests never open the platform gallery.
abstract class ProfilePhotoPicker {
  Future<PickedProfilePhoto?> pick();
}

/// The platform image picker with the C-001 type and size checks applied before
/// any upload is attempted.
class DeviceProfilePhotoPicker implements ProfilePhotoPicker {
  DeviceProfilePhotoPicker({ImagePicker? picker})
    : _picker = picker ?? ImagePicker();

  static const maxBytes = 5 * 1024 * 1024;
  static const supportedTypes = {'image/jpeg', 'image/png', 'image/webp'};

  final ImagePicker _picker;

  @override
  Future<PickedProfilePhoto?> pick() async {
    final file = await _picker.pickImage(
      source: ImageSource.gallery,
      maxWidth: 2400,
      maxHeight: 2400,
      imageQuality: 92,
      requestFullMetadata: false,
    );
    if (file == null) {
      throw const PhotoPickCancelled();
    }

    final filename = file.name.isEmpty ? 'profile-photo' : file.name;
    final contentType = file.mimeType ?? _mimeFromName(filename);
    if (contentType == null || !supportedTypes.contains(contentType)) {
      throw PhotoUnsupportedType(filename);
    }

    final bytes = await file.readAsBytes();
    if (bytes.lengthInBytes > maxBytes) {
      throw PhotoTooLarge(bytes.lengthInBytes);
    }

    return PickedProfilePhoto(
      bytes: bytes,
      filename: filename,
      contentType: contentType,
    );
  }

  static String? _mimeFromName(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) {
      return 'image/jpeg';
    }
    if (lower.endsWith('.png')) {
      return 'image/png';
    }
    if (lower.endsWith('.webp')) {
      return 'image/webp';
    }
    return null;
  }
}
