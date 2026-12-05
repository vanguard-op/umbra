"""Topic-to-handler registry.

One function handles one topic. Startup validates that every configured topic has
an entry, so a topic without a handler fails boot rather than dropping jobs
(``services/workers/AGENTS.md``).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping

from workers.envelope import Envelope
from workers.retry import TerminalJobError

Handler = Callable[[Envelope], Awaitable[None]]


class HandlerRegistry:
    """Resolve a topic to its handler and guard boot-time completeness."""

    def __init__(self, handlers: Mapping[str, Handler]) -> None:
        if not handlers:
            raise ValueError("the handler registry must not be empty")
        for topic, handler in handlers.items():
            if not topic.strip():
                raise ValueError("every handler needs a non-blank topic")
            if not callable(handler):
                raise TypeError(f"handler for {topic!r} is not callable")
        self._handlers = dict(handlers)

    def validate(self, topics: Iterable[str]) -> None:
        """Fail boot when a configured topic has no handler."""
        missing = [topic for topic in topics if topic not in self._handlers]
        if missing:
            raise ValueError(f"no handler registered for topics: {', '.join(missing)}")

    def resolve(self, topic: str) -> Handler:
        """Return the handler for ``topic`` or fail the job as terminal."""
        handler = self._handlers.get(topic)
        if handler is None:
            raise TerminalJobError(f"unknown topic: {topic}")
        return handler

    @property
    def topics(self) -> tuple[str, ...]:
        return tuple(self._handlers)


__all__ = ["Handler", "HandlerRegistry"]
