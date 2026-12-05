"""Safety gate, abuse reports, and the C-005 classification boundary.

FEAT-010 owns the recipient report; FEAT-011 owns the pre-delivery classification
the Shadow Runtime calls through C-005. The module owns the ``reports`` table and
nothing else: it never writes a thread, message, account, or audit row.
"""
