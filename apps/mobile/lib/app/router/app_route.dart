/// The navigation destinations the mobile core declares.
///
/// Feature modules contribute routes under these names; a path is never
/// repeated at a call site. Additional destination paths belong to the feature
/// that owns the screen (see `feature_module.dart`).
enum AppRoute {
  welcome(path: '/welcome', name: 'welcome'),
  age(path: '/age', name: 'age'),
  signUp(path: '/sign-up', name: 'sign-up'),
  profile(path: '/onboarding/profile', name: 'profile'),
  shadowIntro(path: '/onboarding/shadow', name: 'shadow-introduction'),
  home(path: '/home', name: 'home'),
  conversations(path: '/threads', name: 'conversations'),
  friends(path: '/friends', name: 'friends'),
  activity(path: '/activity', name: 'activity');

  const AppRoute({required this.path, required this.name});

  final String path;
  final String name;
}

/// Routes a signed-out visitor may open (Screen 1 and the invite consent path).
const publicRoutePaths = <String>{'/welcome', '/age', '/sign-up', '/invite'};
