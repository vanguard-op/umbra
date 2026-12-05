import 'package:go_router/go_router.dart';

import '../../app/router/app_route.dart';
import '../../app/router/feature_module.dart';
import 'presentation/age_attestation_screen.dart';
import 'presentation/create_account_screen.dart';
import 'presentation/profile_setup_screen.dart';
import 'presentation/shadow_introduction_screen.dart';
import 'presentation/welcome_screen.dart';

/// Screens 1-5: the signed-out entry, the age gate, account creation, profile
/// setup, and shadow introduction (FEAT-001, FEAT-013).
final featureModule = FeatureModule(
  id: 'onboarding',
  rootRoutes: [
    GoRoute(
      path: AppRoute.welcome.path,
      name: AppRoute.welcome.name,
      builder: (context, state) => const WelcomeScreen(),
    ),
    GoRoute(
      path: AppRoute.age.path,
      name: AppRoute.age.name,
      builder: (context, state) => const AgeAttestationScreen(),
    ),
    GoRoute(
      path: AppRoute.signUp.path,
      name: AppRoute.signUp.name,
      builder: (context, state) => CreateAccountScreen(
        signIn: state.uri.queryParameters['mode'] == 'sign-in',
      ),
    ),
    GoRoute(
      path: AppRoute.profile.path,
      name: AppRoute.profile.name,
      builder: (context, state) => const ProfileSetupScreen(),
    ),
    GoRoute(
      path: AppRoute.shadowIntro.path,
      name: AppRoute.shadowIntro.name,
      builder: (context, state) => const ShadowIntroductionScreen(),
    ),
  ],
);
