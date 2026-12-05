"""Umbra Evaluation Harness (NFR-022 to NFR-025).

The harness runs the judged regression bars before a model or prompt change
ships. It owns the scenario datasets, expected labels, rubric judging, regression
reports, and the release gate; the Shadow Runtime exposes the evaluation hook and
the Model Gateway runs the pinned models.
"""

__version__ = "0.0.0"
