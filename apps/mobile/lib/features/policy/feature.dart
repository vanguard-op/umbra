import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'controllers/rule_editor_controller.dart';
import 'policy_routes.dart';
import 'presentation/policy_rule_editor_screen.dart';
import 'presentation/policy_screen.dart';

/// Screens 12 and 13: Policy and the Rule Editor (FEAT-005, EVT-027).
///
/// Both are root drill-downs under Settings. The editor route accepts the
/// literal `new` for a fresh rule, matching the route Screen 13 declares for an
/// existing identifier.
final featureModule = FeatureModule(
  id: 'policy',
  rootRoutes: [
    GoRoute(
      path: PolicyRoutes.policy,
      name: PolicyRoutes.policyName,
      builder: (context, state) => const PolicyScreen(),
      routes: [
        GoRoute(
          path: 'new',
          name: PolicyRoutes.newRuleName,
          builder: (context, state) => const PolicyRuleEditorScreen(
            ruleId: RuleEditorController.newRuleId,
          ),
        ),
        GoRoute(
          path: ':ruleId',
          name: PolicyRoutes.editorName,
          builder: (context, state) => PolicyRuleEditorScreen(
            ruleId: state.pathParameters['ruleId'] ?? '',
          ),
        ),
      ],
    ),
  ],
);
