from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Optional

from .database import Database
from .reporter import ReportBuilder
from .sources.ema import EMASource
from .sources.fda import FDASource
from .sources.nmpa import NMPASource
from .sources.pmda import PMDASource

LOGGER = logging.getLogger(__name__)


class Pipeline:
    def __init__(self, db_path: Path):
        self.db = Database(Path(db_path))
        self.sources = [FDASource(), EMASource(), PMDASource(), NMPASource()]

    def collect(self, since: Optional[date] = None) -> int:
        """Fetch data from all sources, store into SQLite, and return number of rows processed."""
        total = 0
        for source in self.sources:
            LOGGER.info("Fetching from %s", source)
            records = list(source.fetch(since))
            if not records:
                LOGGER.info("No records from %s", source)
                continue
            inserted = self.db.upsert_records(records)
            LOGGER.info("Stored %s records from %s", inserted, source)
            total += inserted
        return total

    def render_report(self, target_date: date, output_path: Path) -> Path:
        builder = ReportBuilder(self.db)
        content = builder.build_for_date(target_date)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        LOGGER.info("Report saved to %s", output_path)
        return output_path
