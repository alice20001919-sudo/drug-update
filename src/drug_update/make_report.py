from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from docx import Document

from .database import Database
from .reporter import STATUS_LABELS


REGION_TABLE_HEADERS = [
    "日期",
    "药品名称",
    "企业",
    "适应症",
    "动作",
    "国家/地区",
    "来源链接",
]


@dataclass
class ReportRow:
    event_date: str
    product_name: str
    company: str
    indication: str
    status: str
    region: str
    url: str


def _row_value(row: Any, key: str) -> Any:
    if isinstance(row, Mapping):
        return row.get(key)
    try:
        return row[key]
    except Exception:
        return None


def _parse_raw(raw_value: Any) -> Mapping[str, Any]:
    if raw_value is None:
        return {}
    if isinstance(raw_value, Mapping):
        return raw_value
    if isinstance(raw_value, (bytes, bytearray)):
        try:
            return json.loads(raw_value.decode("utf-8"))
        except Exception:
            return {}
    if isinstance(raw_value, str):
        try:
            return json.loads(raw_value)
        except Exception:
            return {}
    return {}


def _extract_first(raw: Mapping[str, Any], keys: Iterable[str]) -> Optional[str]:
    for key in keys:
        value = raw.get(key)
        if value:
            return str(value)
    return None


def _normalize_rows(rows: Iterable[Mapping[str, Any]]) -> List[ReportRow]:
    normalized: List[ReportRow] = []
    for row in rows:
        raw_data = _parse_raw(_row_value(row, "raw"))
        company = _extract_first(raw_data, ["company", "sponsor", "applicant", "holder", "manufacturer"]) or "—"
        indication = _extract_first(raw_data, ["indication", "disease", "condition"]) or _row_value(row, "summary") or "—"
        status_value = _row_value(row, "status")
        status_label = STATUS_LABELS.get(status_value, status_value or "—")
        normalized.append(
            ReportRow(
                event_date=_row_value(row, "event_date") or "",
                product_name=_row_value(row, "product_name")
                or _row_value(row, "title")
                or "—",
                company=company,
                indication=indication,
                status=status_label,
                region=_row_value(row, "region") or "",
                url=_row_value(row, "url") or "",
            )
        )
    return normalized


def generate_report(db_path: Path, since: date, target_date: date, output_path: Path) -> Path:
    db = Database(db_path)
    records = db.records_between(since.isoformat(), target_date.isoformat())
    report_rows = _normalize_rows(records)

    document = Document()
    document.add_heading(f"{target_date.isoformat()} 多国药监日报", level=0)
    document.add_paragraph(f"检索范围：{since.isoformat()} 至 {target_date.isoformat()}")

    if not report_rows:
        document.add_paragraph("在该时间范围内未检索到新的记录。")
    else:
        grouped: Dict[str, List[ReportRow]] = defaultdict(list)
        for row in report_rows:
            grouped[row.region].append(row)

        for region in sorted(grouped.keys()):
            document.add_heading(region, level=1)
            region_rows = grouped[region]
            table = document.add_table(rows=len(region_rows) + 1, cols=len(REGION_TABLE_HEADERS))
            header_cells = table.rows[0].cells
            for idx, header in enumerate(REGION_TABLE_HEADERS):
                header_cells[idx].text = header

            for idx, row in enumerate(region_rows, start=1):
                cells = table.rows[idx].cells
                cells[0].text = row.event_date
                cells[1].text = row.product_name
                cells[2].text = row.company
                cells[3].text = row.indication
                cells[4].text = row.status
                cells[5].text = row.region
                cells[6].text = row.url

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_path)
    return output_path


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="生成多国药监 Word 日报")
    parser.add_argument("--db", required=True, help="SQLite 数据库路径，例如 data/regulatory.db")
    parser.add_argument("--since", required=True, help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--target-date", required=True, help="结束日期/目标日期 (YYYY-MM-DD)")
    parser.add_argument(
        "--out",
        help="输出 Word 报告路径，默认 reports/reg_report_YYYY-MM-DD.docx",
    )
    return parser


def main():
    parser = _build_arg_parser()
    args = parser.parse_args()

    since = date.fromisoformat(args.since)
    target_date = date.fromisoformat(args.target_date)
    if target_date < since:
        raise SystemExit("target-date 不能早于 since")

    output_path = Path(
        args.out
        or Path("reports")
        / f"reg_report_{target_date.isoformat()}.docx"
    )

    generate_report(Path(args.db), since, target_date, output_path)


if __name__ == "__main__":
    main()
