from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

from .pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="监管机构公开信息自动化汇总")
    parser.add_argument("--db", dest="db_path", default=Path("data/regulatory.db"), type=Path, help="SQLite 文件路径")
    parser.add_argument(
        "--since",
        dest="since",
        type=lambda s: date.fromisoformat(s),
        default=date.today() - timedelta(days=1),
        help="拉取起始日期（包含），默认昨天",
    )
    parser.add_argument(
        "--report",
        dest="report_path",
        default=None,
        type=Path,
        help="输出日报路径，默认 reports/YYYY-MM-DD.md",
    )
    parser.add_argument(
        "--target-date",
        dest="target_date",
        type=lambda s: date.fromisoformat(s),
        default=date.today(),
        help="生成日报的日期，默认今天",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    report_path = args.report_path or Path("reports") / f"report-{args.target_date.isoformat()}.md"

    pipeline = Pipeline(args.db_path)
    pipeline.collect(since=args.since)
    pipeline.render_report(target_date=args.target_date, output_path=report_path)


if __name__ == "__main__":
    main()
