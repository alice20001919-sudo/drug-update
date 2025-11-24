from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, Optional


@dataclass
class RegulatoryRecord:
    """A normalized record coming from a regulatory source."""

    source: str
    source_id: str
    title: str
    url: str
    event_date: date
    region: str
    status: str
    summary: str
    product_name: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    def as_row(self) -> Dict[str, Any]:
        """Convert record to a dict suitable for SQLite insertion."""
        return {
            "source": self.source,
            "source_id": self.source_id,
            "title": self.title,
            "url": self.url,
            "event_date": self.event_date.isoformat(),
            "region": self.region,
            "status": self.status,
            "summary": self.summary,
            "product_name": self.product_name,
            "raw": self.raw,
        }
