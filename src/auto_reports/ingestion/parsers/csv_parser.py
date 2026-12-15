
import csv

from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from auto_reports.ingestion.parsers.base import BaseParser


class CSVParser(BaseParser):

    FIELD_MAPPING = {
        "order_id": ["order_id", "orderid"],
        "order_date": ["order_date", "date"],
        "sku": ["sku", "itemcode"],
        "product": ["product", "itemname"],
        "region": ["region", "city"],
        "quantity": ["quantity", "qty", "units"],
        "unit_price": ["unit_price", "price", "rate"]
    }

    def parse(self, file_path: Path) -> Iterator[dict[str, Any]]:

        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            # Detect delimiter
            sample = file.read(2048)

            try:
                dialect = csv.Sniffer().sniff(
                    sample,
                    delimiters=",;\t|"
                )
                delimiter = dialect.delimiter

            except csv.Error:
                delimiter = ","

            file.seek(0)

            reader = csv.DictReader(
                file,
                delimiter=delimiter
            )

            # Normalize column headers
            headers = {
                header.strip().lower(): header
                for header in (reader.fieldnames or [])
                if header
            }

            # Check required columns
            column_mapping = {}

            for standard_name, aliases in self.FIELD_MAPPING.items():

                original_column = next(
                    (
                        headers[alias]
                        for alias in aliases
                        if alias in headers
                    ),
                    None
                )

                if original_column is None:
                    raise ValueError(
                        f"Missing required column: {standard_name}"
                    )

                column_mapping[standard_name] = original_column

            # Read records one by one
            for row in reader:

                normalized = {}

                for standard_name, original_column in column_mapping.items():

                    value = row.get(original_column)

                    if isinstance(value, str):
                        value = value.strip()

                    normalized[standard_name] = value

                # Normalize date
                normalized["order_date"] = self._normalize_date(
                    normalized["order_date"]
                )

                # Normalize monetary value
                normalized["unit_price"] = self._normalize_price(
                    normalized["unit_price"]
                )

                normalized["_source_row"] = reader.line_num
                yield normalized

    @staticmethod
    def _normalize_date(value: str) -> str:

        formats = [
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d/%m/%Y"
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except (ValueError, TypeError):
                continue

        # Keep invalid value for Pydantic to reject later
        return value

    @staticmethod
    def _normalize_price(value: str) -> str:

        if value is None:
            return value

        # Kaveri uses decimal comma, e.g. 210,00
        return value.replace(",", ".")
