from __future__ import annotations

import logging
from datetime import date
from typing import Iterable, List, Optional

import requests

from ..classifier import StatusClassifier
from ..models import RegulatoryRecord
from ..utils import parse_date, keep_since

LOGGER = logging.getLogger(__name__)
BASE_URL = "https://api.fda.gov/drug/drugsfda.json"


def _parse_submission_date(item: dict) -> Optional[date]:
    submissions = item.get("submissions", [])
    for submission in submissions:
        value = submission.get("submission_status_date") or submission.get("submission_filing_date")
        if value:
            parsed = parse_date(value)
            if parsed:
                return parsed
    return None


def _extract_product_name(item: dict) -> Optional[str]:
    products = item.get("products", [])
    if products:
        names = {p.get("brand_name") or p.get("generic_name") for p in products if p.get("brand_name") or p.get("generic_name")}
        names = {n for n in names if n}
        return "/".join(sorted(names)) if names else None
    return None


class FDASource:
    """Use the openFDA Drugs@FDA endpoint to capture approvals and filings."""

    name = "FDA Drugs@FDA"
    region = "美国"

    def __init__(self, session: Optional[requests.Session] = None) -> None:
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", "drug-update-tracker/1.0")

    def _build_params(self, since: Optional[date]) -> dict:
        params = {"limit": 100}
        if since:
            today = date.today().isoformat()
            params["search"] = f"submission_submission_status_date:[{since.isoformat()}+TO+{today}]"
        else:
            params["sort"] = "submission_submission_status_date:desc"
        return params

    def fetch(self, since: Optional[date] = None) -> Iterable[RegulatoryRecord]:
        params = self._build_params(since)
        try:
            response = self.session.get(BASE_URL, params=params, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            LOGGER.warning("FDA fetch failed: %s", exc)
            return []

        payload = response.json()
        results: List[dict] = payload.get("results", [])
        records: List[RegulatoryRecord] = []
        for item in results:
            source_id = item.get("application_number") or item.get("id")
            title = f"{item.get('application_type', 'Application')} {source_id}"
            event_date = _parse_submission_date(item) or date.today()
            status = StatusClassifier.detect_status(item.get("application_type", "") + " " + title, default="approval")
            summary = item.get("applicant") or item.get("sponsor_name") or "FDA 数据未提供申请方"
            product_name = _extract_product_name(item)
            records.append(
                RegulatoryRecord(
                    source=self.name,
                    source_id=str(source_id),
                    title=title,
                    url=f"https://api.fda.gov/drug/drugsfda.json?search=application_number:{source_id}",
                    event_date=event_date,
                    region=self.region,
                    status=status,
                    summary=summary,
                    product_name=product_name,
                    raw=item,
                )
            )
        return list(keep_since(records, since))
