// GENERATED FILE - DO NOT EDIT.
// Source: lib/features/*/feature.dart through feature_manifest_generator.dart.
// ignore_for_file: prefer_const_constructors

import 'feature_module.dart';
import '../../features/activity/feature.dart' as activity;
import '../../features/connections/feature.dart' as connections;
import '../../features/friends/feature.dart' as friends;
import '../../features/home/feature.dart' as home;
import '../../features/memory/feature.dart' as memory;
import '../../features/onboarding/feature.dart' as onboarding;
import '../../features/policy/feature.dart' as policy;
import '../../features/settings/feature.dart' as settings;
import '../../features/threads/feature.dart' as threads;

/// Every feature module the core router composes, in folder order.
final appFeatureModules = <FeatureModule>[
  activity.featureModule,
  connections.featureModule,
  friends.featureModule,
  home.featureModule,
  memory.featureModule,
  onboarding.featureModule,
  policy.featureModule,
  settings.featureModule,
  threads.featureModule,
];
