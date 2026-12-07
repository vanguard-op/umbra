"""Local 2x load verification support (NFR-001, NFR-003; #373).

The modules here boot provider and vault doubles at the process boundary so the
load harness can run on one host without a live third party. They are test
support, not product code: the measured path is the real gateway, shadow
runtime, model gateway, and connector.
"""
