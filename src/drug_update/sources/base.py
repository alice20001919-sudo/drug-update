from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Iterable, Optional

from ..models import RegulatoryRecord


class RegulatorySource(ABC):
    """Base class for any regulatory information provider."""

    name: str
    region: str

    @abstractmethod
    def fetch(self, since: Optional[date] = None) -> Iterable[RegulatoryRecord]:
        """Return an iterable of RegulatoryRecord since the provided date."""

    def __str__(self) -> str:
        return self.name
