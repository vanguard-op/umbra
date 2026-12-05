"""Notifications: owner preferences, quiet hours, and delivery dispatch.

Implements the ``/v1/notification-preference`` paths of C-001 (Screen 18), the
invite email FEAT-003 and Flow 2 need, and the push/email dispatch abstraction the
Notification Service consumes (``docs/Umbra/architecture.md``). Quiet hours are
evaluated before a non-urgent delivery; an approval prompt is urgent because
NFR-004 fixes its visibility budget.

Digest building is FEAT-012 and is not part of this module: the preference carries
``digestHour`` so the digest worker can read it, but nothing here schedules or
builds a digest.
"""
