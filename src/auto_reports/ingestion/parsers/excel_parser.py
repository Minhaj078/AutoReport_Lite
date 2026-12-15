
from pathlib import Path
from typing import Any, Iterator

from openpyxl import load_workbook

from auto_reports.ingestion.parsers.base import BaseParser


class ExcelParser(BaseParser):

    FIELD_MAPPING = {
        "order_id": ["order_id", "order id", "orderid", "id", "order no"],
        "order_date": ["order_date", "order date", "date", "sales date"],
        "sku": ["sku", "itemcode", "item code", "product code"],
        "product": ["product", "itemname", "item name", "product name"],
        "region": ["region", "city", "sales region"],
        "quantity": ["quantity", "qty", "units", "units sold"],
        "unit_price": [
        "unit_price",
        "unit price",
        "unit price (inr)",
        "price",
        "rate"
]
    }

    def parse(self, file_path: Path) -> Iterator[dict[str, Any]]:

        workbook = load_workbook(
            filename=file_path,
            read_only=True,
            data_only=True
        )

        try:
            # For Kaveri, read the Orders sheet, not Returns.
            if "Orders" in workbook.sheetnames:
                worksheets = [workbook["Orders"]]
            else:
                worksheets = workbook.worksheets

            for worksheet in worksheets:

                rows = worksheet.iter_rows(values_only=True)

                header_mapping = None
                header_row_number = None

                # Search the first 15 rows for the actual header
                for row_number, row in enumerate(rows, start=1):

                    headers = {
                        self._clean_header(value): index
                        for index, value in enumerate(row)
                        if value is not None
                    }

                    mapping = {}

                    for standard_name, aliases in self.FIELD_MAPPING.items():
                        column_index = next(
                            (
                                headers[alias]
                                for alias in aliases
                                if alias in headers
                            ),
                            None
                        )

                        if column_index is not None:
                            mapping[standard_name] = column_index

                    if len(mapping) == len(self.FIELD_MAPPING):
                        header_mapping = mapping
                        header_row_number = row_number  # ADD THIS LINE
                        break

                    if row_number >= 15:
                        break

                if header_mapping is None:
                    raise ValueError(
                        f"Could not find valid sales headers in "
                        f"sheet: {worksheet.title}"
                    )

                # Read the remaining data rows
                for row_number, row in enumerate(
                    rows,
                    start=header_row_number + 1
                ):

                    if not row or all(value is None for value in row):
                        continue

                    values = {
                        field: (
                            row[index]
                            if index < len(row)
                            else None
                        )
                        for field, index in header_mapping.items()
                    }

                    # Ignore a summary/footer row, not a sales record
                    if any(
                        isinstance(value, str)
                        and value.strip().upper() == "TOTAL"
                        for value in values.values()
                    ):
                        continue

                    values["_source_row"] = row_number
                    values["_source_sheet"] = worksheet.title
                    yield values

        finally:
            workbook.close()

    @staticmethod
    def _clean_header(value: Any) -> str:
        if value is None:
            return ""

        return " ".join(str(value).strip().lower().split())
