"""Notifications: owner preferences, digests, quiet hours, and delivery dispatch.

Implements the ``/v1/notification-preference`` and ``/v1/digests`` paths of C-001
(Screens 18 and 27), the invite email FEAT-003 and Flow 2 need, and the push/email
dispatch abstraction the Notification Service consumes
(``docs/Umbra/architecture.md``). Quiet hours are evaluated before a non-urgent
delivery; an approval prompt is urgent because NFR-004 fixes its visibility budget.

The digest read and retry live here; the builder and its scheduled trigger are a
separate FEAT-012 implementation. A retry publishes one rebuild job per failed
digest and never builds a digest in this process.
"""
