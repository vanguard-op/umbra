"""Umbra asynchronous workers: safety, notification, analytics, and deletion jobs.

The package ships one process entrypoint (``python -m workers``) that runs the
topics named by ``WORKER_QUEUES``. The shared modules in this package own the
queue loop, the safe configuration, bounded retries and dead-lettering, effect
idempotency, the database scope, structured logging, and metrics. Job behavior
lives under :mod:`workers.jobs`.
"""

__all__: list[str] = []
