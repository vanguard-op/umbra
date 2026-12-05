"""Conversation module: threads, participants, messages, disclosure, and takeover.

Implements the thread and message paths of C-001, the C-003 turn dispatch the
Conversation Service makes to the Shadow Runtime, and the C-005 thread-context
read the runtime calls back for (FEAT-004, FEAT-009). The module owns the
conversation tables; the gateway mounts ``router`` under ``/v1`` and
``internal_router`` at the application root.
"""
