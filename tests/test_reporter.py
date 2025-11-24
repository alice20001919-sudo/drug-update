from datetime import date

from drug_update.database import Database
from drug_update.models import RegulatoryRecord
from drug_update.reporter import ReportBuilder


def test_report_contains_grouped_regions(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    records = [
        RegulatoryRecord(
            source="FDA",
            source_id="APP-1",
            title="Drug A Approval",
            url="https://example.com/a",
            event_date=date(2024, 1, 1),
            region="美国",
            status="approval",
            summary="APP-1 approved",
            product_name="DrugA",
        ),
        RegulatoryRecord(
            source="EMA",
            source_id="PR-1",
            title="Submission B",
            url="https://example.com/b",
            event_date=date(2024, 1, 1),
            region="欧盟",
            status="submission",
            summary="Submitted",
            product_name="DrugB",
        ),
    ]
    db.upsert_records(records)

    builder = ReportBuilder(db)
    report = builder.build_for_date(date(2024, 1, 1))

    assert "## 美国" in report
    assert "## 欧盟" in report
    assert "[批准] DrugA" in report
    assert "[申报] DrugB" in report


def test_upsert_deduplicates(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    record = RegulatoryRecord(
        source="FDA",
        source_id="APP-1",
        title="Drug A Approval",
        url="https://example.com/a",
        event_date=date(2024, 1, 1),
        region="美国",
        status="approval",
        summary="APP-1 approved",
        product_name="DrugA",
    )
    first = db.upsert_records([record])
    second = db.upsert_records([record])
    assert first == 1
    # Upsert should not create duplicates and should still report the attempt
    assert second == 1
    rows = db.list_by_date("2024-01-01")
    assert len(rows) == 1
