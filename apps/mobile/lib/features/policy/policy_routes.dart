/// The Screen 12 and 13 destinations (FEAT-005).
///
/// Policy is a root drill-down under Settings, so its app bar and back action
/// own the whole screen instead of sitting inside the signed-in tab shell.
abstract final class PolicyRoutes {
  static const policy = '/settings/policy';
  static String rule(String id) => '$policy/${Uri.encodeComponent(id)}';
  static const newRule = '$policy/new';

  static const policyName = 'policy';
  static const editorName = 'policy-rule-editor';
  static const newRuleName = 'policy-rule-new';
}
