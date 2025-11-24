from datetime import date

from docx import Document

from drug_update.database import Database
from drug_update.make_report import REGION_TABLE_HEADERS, generate_report
from drug_update.models import RegulatoryRecord


def test_generate_report_with_data(tmp_path):
    db_path = tmp_path / "reg.db"
    db = Database(db_path)

    records = [
        RegulatoryRecord(
            source="fda",
            source_id="1",
            title="Drug A",  # fallback for name
            url="http://example.com/a",
            event_date=date(2024, 6, 2),
            region="FDA",
            status="approval",
            summary="用于罕见病",
            product_name="药品A",
            raw={"company": "ACME", "indication": "罕见病"},
        ),
        RegulatoryRecord(
            source="ema",
            source_id="2",
            title="Drug B",
            url="http://example.com/b",
            event_date=date(2024, 6, 1),
            region="EMA",
            status="submission",
            summary="用药提示",
            product_name=None,
            raw={},
        ),
    ]
    db.upsert_records(records)

    output = tmp_path / "report.docx"
    generate_report(db_path, date(2024, 6, 1), date(2024, 6, 2), output)

    assert output.exists()
    doc = Document(output)

    texts = [p.text for p in doc.paragraphs]
    assert any("2024-06-02 多国药监日报" in t for t in texts)
    assert any("检索范围：2024-06-01 至 2024-06-02" in t for t in texts)

    assert len(doc.tables) == 2
    headers = [cell.text for cell in doc.tables[0].rows[0].cells]
    assert headers == REGION_TABLE_HEADERS

    # Validate one data row sample
    first_region_cells = [cell.text for cell in doc.tables[0].rows[1].cells]
    assert first_region_cells[0] == "2024-06-02"
    assert first_region_cells[1] == "药品A"
    assert first_region_cells[2] == "ACME"
    assert first_region_cells[3] == "罕见病"
    assert first_region_cells[4] == "批准"


def test_generate_report_empty(tmp_path):
    db_path = tmp_path / "empty.db"
    db = Database(db_path)

    output = tmp_path / "empty.docx"
    generate_report(db_path, date(2024, 6, 1), date(2024, 6, 2), output)

    doc = Document(output)
    texts = [p.text for p in doc.paragraphs]
    assert any("未检索到新的记录" in t for t in texts)
