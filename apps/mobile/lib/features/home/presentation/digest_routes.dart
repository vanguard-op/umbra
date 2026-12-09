/// Screen 27's destination (FEAT-012).
///
/// The digest is a root drill-down from Home so the back action returns to the
/// card that opened it, and an earlier digest is the same route with the digest
/// identifier in its query.
abstract final class DigestRoutes {
  static const digest = '/digest';
  static const name = 'digest';

  static String forDigest(String digestId) =>
      '$digest?digest=${Uri.encodeComponent(digestId)}';
}
