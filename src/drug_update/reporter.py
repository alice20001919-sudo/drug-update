from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Dict, Iterable, List

from .database import Database

STATUS_LABELS = {
    "approval": "批准",
    "submission": "申报",
    "update": "动态",
}


class ReportBuilder:
    def __init__(self, db: Database):
        self.db = db

    def build_for_date(self, target_date: date) -> str:
        rows = self.db.list_by_date(target_date.isoformat())
        header = [f"# {target_date.isoformat()} 全球药监动态日报", ""]
        if not rows:
            header.append("暂无数据。")
            return "\n".join(header)

        grouped: Dict[str, List] = defaultdict(list)
        for row in rows:
            grouped[row["region"]].append(row)

        body: List[str] = []
        for region in sorted(grouped.keys()):
            body.append(f"## {region}")
            for row in grouped[region]:
                status_label = STATUS_LABELS.get(row["status"], row["status"])
                name = row["product_name"] or row["title"]
                body.append(f"- [{status_label}] {name}（{row['event_date']}）")
                body.append(f"  - 标题：{row['title']}")
                body.append(f"  - 来源：{row['source']} | 链接：{row['url']}")
                if row["summary"]:
                    body.append(f"  - 摘要：{row['summary']}")
            body.append("")

        return "\n".join(header + body)
