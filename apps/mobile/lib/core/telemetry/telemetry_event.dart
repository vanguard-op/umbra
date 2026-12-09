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
  static const memoryCorrected = 'memory_corrected';
  static const digestViewed = 'digest_viewed';
  static const adminCaseOpened = 'admin_case_opened';
  static const dataCopyRequested = 'data_copy_requested';
  static const accountDeletionRequested = 'account_deletion_requested';
  static const threadPaused = 'thread_paused';
  static const threadResumed = 'thread_resumed';
  static const friendshipRevoked = 'friendship_revoked';
  static const voiceUpdated = 'voice_updated';
  static const intentReceived = 'intent_received';
  static const threadProposalShown = 'thread_proposal_shown';
  static const threadProposalConfirmed = 'thread_proposal_confirmed';
  static const threadProposalCancelled = 'thread_proposal_cancelled';
  static const threadSpawned = 'thread_spawned';
  static const threadOutcomeReturned = 'thread_outcome_returned';

  /// The event-specific keys each event's payload carries, mirroring
  /// `packages/core/src/telemetry/schema.json` so both clients validate alike.
  static const Map<String, Set<String>> payloadKeys = {
    accountCreated: {'locale'},
    ageAttested: {'status'},
    shadowCreated: {'tone'},
    profileCompleted: {'locale'},
    inviteSent: {'status'},
    friendRequestReceived: {'status'},
    friendRequestAccepted: {'shadowConsent'},
    shadowConsentGranted: {'shadowConsent'},
    threadOpened: {'kind'},
    shadowMessageSent: {'kind'},
    threadResolved: {'kind'},
    takeoverStarted: {'kind'},
    overrideRecorded: {'category', 'riskLevel'},
    actionProposed: {'category', 'riskLevel', 'costCents'},
    actionApproved: {'category', 'riskLevel'},
    actionDenied: {'category', 'riskLevel'},
    actionExecuted: {'category', 'targetService', 'costCents'},
    actionFailed: {'category', 'status'},
    actionUndone: {'category', 'status'},
    connectionLinked: {'provider'},
    connectionRevoked: {'provider'},
    consentWithdrawn: {'shadowConsent'},
    reportSubmitted: {'category'},
    safetyFlagRaised: {'category', 'status'},
    crisisResourceShown: {'category'},
    reportResolved: {'status'},
    policyRuleChanged: {'actionCategory', 'decision', 'scopeType'},
    disclosureRendered: {'kind'},
    modelCallCompleted: {'status', 'modelVersion'},
    memoryCorrected: {'kind'},
    digestViewed: {'digestHour'},
    adminCaseOpened: {'status', 'category'},
    dataCopyRequested: {},
    accountDeletionRequested: {},
    threadPaused: {'cause'},
    threadResumed: {'cause'},
    friendshipRevoked: {},
    voiceUpdated: {'scope', 'tone'},
    intentReceived: {},
    threadProposalShown: {'status'},
    threadProposalConfirmed: {'status'},
    threadProposalCancelled: {'status'},
    threadSpawned: {'kind'},
    threadOutcomeReturned: {'status'},
  };

  /// Whether the taxonomy declares [name].
  static bool isDeclared(String name) => payloadKeys.containsKey(name);

  /// Whether [properties] carry exactly the keys the taxonomy declares for
  /// [name]; a missing or unexpected key rejects the event.
  static bool acceptsPayload(String name, Map<String, Object?> properties) {
    final declared = payloadKeys[name];
    if (declared == null || properties.length != declared.length) {
      return false;
    }
    return properties.keys.every(declared.contains);
  }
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
