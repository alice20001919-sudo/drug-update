from __future__ import annotations

import logging
from datetime import date
from typing import Iterable, List, Optional

import requests
from bs4 import BeautifulSoup

from ..classifier import StatusClassifier
from ..models import RegulatoryRecord
from ..utils import keep_since, parse_date

LOGGER = logging.getLogger(__name__)
NMPA_URL = "https://www.nmpa.gov.cn/yaopin/ypjgdt/index.html"


class NMPASource:
    name = "NMPA 药品监管动态"
    region = "中国"

    def __init__(self, session: Optional[requests.Session] = None) -> None:
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", "drug-update-tracker/1.0")

    def fetch(self, since: Optional[date] = None) -> Iterable[RegulatoryRecord]:
        try:
            response = self.session.get(NMPA_URL, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            LOGGER.warning("NMPA fetch failed: %s", exc)
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        items = soup.select("div.list ul li")
        records: List[RegulatoryRecord] = []
        for item in items:
            link = item.find("a")
            date_span = item.find("span")
            if not link:
                continue
            title = link.get_text(strip=True)
            url = link.get("href")
            if url and url.startswith("/"):
                url = f"https://www.nmpa.gov.cn{url}"
            published = parse_date(date_span.get_text()) if date_span else None
            event_date = published or date.today()
            records.append(
                RegulatoryRecord(
                    source=self.name,
                    source_id=url or title,
                    title=title,
                    url=url or NMPA_URL,
                    event_date=event_date,
                    region=self.region,
                    status=StatusClassifier.detect_status(title, default="update"),
                    summary=title,
                    product_name=None,
                    raw={"html": str(item)},
                )
            )
        return list(keep_since(records, since))
