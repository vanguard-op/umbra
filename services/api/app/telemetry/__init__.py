"""Structured logging and the analytics event emitter for the gateway.

``logging`` builds the redacted JSON logger the process uses everywhere.
``jobs`` publishes internal worker envelopes, and ``events`` carries a product
event to the analytics topic with the taxonomy envelope the worker validates.
"""
