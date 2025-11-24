from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Iterable, List, Optional

import feedparser

from ..classifier import StatusClassifier
from ..models import RegulatoryRecord
from ..utils import keep_since

LOGGER = logging.getLogger(__name__)
RSS_URL = "https://www.ema.europa.eu/en/news-events/press-releases/rss"


class EMASource:
    name = "EMA Press Releases"
    region = "欧盟"

    def fetch(self, since: Optional[date] = None) -> Iterable[RegulatoryRecord]:
        try:
            feed = feedparser.parse(RSS_URL)
        except Exception as exc:  # pragma: no cover - defensive
            LOGGER.warning("EMA feed parse failed: %s", exc)
            return []

        records: List[RegulatoryRecord] = []
        for entry in feed.entries:
            published = entry.get("published_parsed") or entry.get("updated_parsed")
            event_date = datetime(*published[:6]).date() if published else date.today()
            title = entry.get("title", "EMA 发布")
            link = entry.get("link", RSS_URL)
            summary = entry.get("summary", "")
            status = StatusClassifier.detect_status(title + " " + summary, default="update")
            records.append(
                RegulatoryRecord(
                    source=self.name,
                    source_id=link,
                    title=title,
                    url=link,
                    event_date=event_date,
                    region=self.region,
                    status=status,
                    summary=summary,
                    product_name=None,
                    raw=entry,
                )
            )
        return list(keep_since(records, since))
