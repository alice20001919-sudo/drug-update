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
PMDA_URL = "https://www.pmda.go.jp/english/review-services/reviews/approved-information/drugs/0001.html"


class PMDASource:
    name = "PMDA Approved Drugs"
    region = "日本"

    def __init__(self, session: Optional[requests.Session] = None) -> None:
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", "drug-update-tracker/1.0")

    def fetch(self, since: Optional[date] = None) -> Iterable[RegulatoryRecord]:
        try:
            response = self.session.get(PMDA_URL, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            LOGGER.warning("PMDA fetch failed: %s", exc)
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        tables = soup.find_all("table")
        if not tables:
            LOGGER.warning("PMDA page structure changed; no tables found")
            return []

        records: List[RegulatoryRecord] = []
        for row in tables[0].find_all("tr"):
            cells = [c.get_text(strip=True) for c in row.find_all("td")]
            if len(cells) < 3:
                continue
            approval_date = parse_date(cells[0])
            product_name = cells[1]
            title = cells[2]
            if not approval_date:
                continue
            records.append(
                RegulatoryRecord(
                    source=self.name,
                    source_id=f"{product_name}-{approval_date.isoformat()}",
                    title=title or product_name,
                    url=PMDA_URL,
                    event_date=approval_date,
                    region=self.region,
                    status=StatusClassifier.detect_status(title or product_name, default="approval"),
                    summary=f"{product_name} 在日本 PMDA 公布的批准信息",
                    product_name=product_name,
                    raw={"cells": cells},
                )
            )
        return list(keep_since(records, since))
