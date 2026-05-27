from abc import ABC, abstractmethod

from src.data.schemas import IndicatorSnapshot


class BaseScorer(ABC):
    """Abstract scorer interface. All scorers return (score: float, detail: dict)."""

    @abstractmethod
    def score(self, snapshot: IndicatorSnapshot) -> tuple[float, dict]:
        """Return a score in range 0-100 and a detail dict explaining the breakdown."""
        ...


def clamp_score(val: float) -> float:
    return max(0.0, min(100.0, val))
