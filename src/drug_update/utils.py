from __future__ import annotations

from datetime import datetime, date
from typing import Iterable, Optional


def parse_date(value: str) -> Optional[date]:
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%d %b %Y",
        "%B %d, %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except (ValueError, AttributeError):
            continue
    return None


def keep_since(records: Iterable, since: Optional[date]):
    if since is None:
        yield from records
    else:
        for record in records:
            if record.event_date >= since:
                yield record
