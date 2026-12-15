
from pathlib import Path
from decimal import Decimal

import pytest

from auto_reports.ingestion.processor import IngestionProcessor


# Fake parser: lets us test the processor without depending
# on actual CSV, JSON or Excel files.
class FakeParser:

    def __init__(self, records=None, should_fail=False):
        self.records = records or []
        self.should_fail = should_fail

    def parse(self, file_path):

        for record in self.records:
            yield record.copy()

        if self.should_fail:
            raise ValueError("Broken file detected")


@pytest.fixture
def processor():
    return IngestionProcessor()


def valid_record():
    return {
        "order_id": "ORD001",
        "order_date": "2026-01-15",
        "sku": "SKU001",
        "product": "Coffee",
        "region": "Delhi",
        "quantity": 5,
        "unit_price": "250.00"
    }


# TEST 1: Valid record
def test_valid_record(processor, tmp_path):

    processor.parsers[".csv"] = FakeParser([valid_record()])

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["valid_count"] == 1
    assert result["invalid_count"] == 0


# TEST 2: Invalid quantity
def test_invalid_quantity(processor, tmp_path):

    record = valid_record()
    record["quantity"] = -5

    processor.parsers[".csv"] = FakeParser([record])

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["valid_count"] == 0
    assert result["invalid_count"] == 1


# TEST 3: Missing required field
def test_missing_required_field(processor, tmp_path):

    record = valid_record()
    del record["sku"]

    processor.parsers[".csv"] = FakeParser([record])

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["invalid_count"] == 1


# TEST 4: Invalid date
def test_invalid_date(processor, tmp_path):

    record = valid_record()
    record["order_date"] = "2026-02-30"

    processor.parsers[".csv"] = FakeParser([record])

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["invalid_count"] == 1


# TEST 5: Invalid price
def test_invalid_price(processor, tmp_path):

    record = valid_record()
    record["unit_price"] = "abc"

    processor.parsers[".csv"] = FakeParser([record])

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["invalid_count"] == 1


# TEST 6: Unsupported file format
def test_unsupported_file(processor, tmp_path):

    result = processor.process_file(tmp_path / "sales.txt")

    assert result["valid_count"] == 0
    assert result["invalid_count"] == 1
    assert "Unsupported file format" in result["errors"][0]["reason"]


# TEST 7: Broken file
def test_broken_file(processor, tmp_path):

    processor.parsers[".csv"] = FakeParser(
        should_fail=True
    )

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["valid_count"] == 0
    assert result["invalid_count"] == 0
    assert result["file_error"] is True
    assert result["errors"][0]["type"] == "file_error"


# TEST 8: File failure discards partial results
def test_partial_results_discarded_on_failure(processor, tmp_path):

    invalid_record = valid_record()
    invalid_record["quantity"] = -1

    processor.parsers[".csv"] = FakeParser(
        records=[invalid_record],
        should_fail=True
    )

    result = processor.process_file(tmp_path / "northwind.csv")

    assert result["valid_count"] == 0
    assert result["invalid_count"] == 0
    assert len(result["errors"]) == 1
    assert result["errors"][0]["type"] == "file_error"


# TEST 9: Source row and sheet metadata in errors
def test_error_contains_source_metadata(processor, tmp_path):

    record = valid_record()
    record["quantity"] = 0
    record["_source_row"] = 12
    record["_source_sheet"] = "Orders"

    processor.parsers[".xlsx"] = FakeParser([record])

    result = processor.process_file(tmp_path / "northwind.xlsx")

    error = result["errors"][0]

    assert error["row"] == 12
    assert error["sheet"] == "Orders"


# TEST 10: Concurrent processing
def test_process_multiple_files(processor, tmp_path):

    processor.parsers[".csv"] = FakeParser([valid_record()])

    files = [
        tmp_path / "northwind1.csv",
        tmp_path / "northwind2.csv",
        tmp_path / "kaveri1.csv"
    ]

    results = processor.process_files(files, max_workers=2)

    assert len(results) == 3
    assert all(result["valid_count"] == 1 for result in results)


# TEST 11: Invalid worker limit
def test_invalid_max_workers(processor):

    with pytest.raises(ValueError):
        processor.process_files([], max_workers=0)
