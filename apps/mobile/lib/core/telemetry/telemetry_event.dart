/// The product event names `docs/Umbra/analytics.md` declares.
///
/// Feature controllers emit these through the shared telemetry client, never
/// through an ad-hoc transport. The envelope (event id, time, identity, and
/// platform properties) is added by the client.
abstract final class TelemetryEvents {
  static const accountCreated = 'account_created';
  static const ageAttested = 'age_attested';
  static const shadowCreated = 'shadow_created';
  static const profileCompleted = 'profile_completed';
  static const inviteSent = 'invite_sent';
  static const friendRequestReceived = 'friend_request_received';
  static const friendRequestAccepted = 'friend_request_accepted';
  static const shadowConsentGranted = 'shadow_consent_granted';
  static const threadOpened = 'thread_opened';
  static const shadowMessageSent = 'shadow_message_sent';
  static const threadResolved = 'thread_resolved';
  static const takeoverStarted = 'takeover_started';
  static const overrideRecorded = 'override_recorded';
  static const actionProposed = 'action_proposed';
  static const actionApproved = 'action_approved';
  static const actionDenied = 'action_denied';
  static const actionExecuted = 'action_executed';
  static const actionFailed = 'action_failed';
  static const actionUndone = 'action_undone';
  static const connectionLinked = 'connection_linked';
  static const connectionRevoked = 'connection_revoked';
  static const consentWithdrawn = 'consent_withdrawn';
  static const reportSubmitted = 'report_submitted';
  static const safetyFlagRaised = 'safety_flag_raised';
  static const crisisResourceShown = 'crisis_resource_shown';
  static const reportResolved = 'report_resolved';
  static const policyRuleChanged = 'policy_rule_changed';
  static const disclosureRendered = 'disclosure_rendered';
  static const modelCallCompleted = 'model_call_completed';
  static const qualityFeedbackSubmitted = 'quality_feedback_submitted';
  static const digestViewed = 'digest_viewed';
  static const adminCaseOpened = 'admin_case_opened';
}

/// The surfaces whose events the analytics document suppresses.
enum TelemetrySurface {
  /// A normal signed-in product surface; events require privacy consent.
  product,

  /// The age gate; no product event fires from here.
  ageGate,

  /// The invite page; no product event fires from here.
  invite,
}
