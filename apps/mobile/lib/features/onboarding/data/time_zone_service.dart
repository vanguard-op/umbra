import 'package:flutter_timezone/flutter_timezone.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

/// The device time zone and the IANA identifiers Profile Setup offers
/// (Screen 4, `docs/Umbra/schema.md` User.timeZone).
abstract class TimeZoneService {
  /// The device's IANA identifier, or null when the platform cannot report
  /// one. Profile Setup then preselects `Etc/UTC` (Screen 4 Time zone Default).
  Future<String?> deviceTimeZone();

  /// Every IANA identifier the picker can offer, sorted.
  List<String> zones();
}

/// The platform implementation backed by `flutter_timezone` and the IANA
/// database.
class DeviceTimeZoneService implements TimeZoneService {
  DeviceTimeZoneService() {
    if (!tz.timeZoneDatabase.isInitialized) {
      tz_data.initializeTimeZones();
    }
  }

  @override
  Future<String?> deviceTimeZone() async {
    try {
      final info = await FlutterTimezone.getLocalTimezone();
      final identifier = info.identifier.trim();
      return identifier.isEmpty ? null : identifier;
    } catch (_) {
      return null;
    }
  }

  @override
  List<String> zones() {
    final names = tz.timeZoneDatabase.locations.keys.toList()..sort();
    if (!names.contains(utc)) {
      names.insert(0, utc);
    }
    return names;
  }

  static const utc = 'Etc/UTC';
}
