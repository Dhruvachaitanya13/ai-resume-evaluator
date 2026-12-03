"""Score a résumé against a job description and explain the gaps."""

__version__ = "2.0.0"

from .scoring import Evaluation, evaluate

__all__ = ["Evaluation", "__version__", "evaluate"]
