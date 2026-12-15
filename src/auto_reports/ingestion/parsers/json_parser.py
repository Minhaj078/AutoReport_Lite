
import json
from pathlib import Path
from typing import Any, Iterator

from auto_reports.ingestion.parsers.base import BaseParser


class JSONParser(BaseParser):

    def parse(self, file_path: Path) -> Iterator[dict[str, Any]]:

        with open(file_path, "r", encoding="utf-8-sig") as file:
            data = json.load(file)

        if isinstance(data, dict):
            data = data.get("orders", [data])

        if not isinstance(data, list):
            raise ValueError("JSON must contain a list of records")

        for row_number, row in enumerate(data, start=1):

            if not isinstance(row, dict):
                raise ValueError("Each JSON record must be an object")

            # Northwind uses nested "item"; Kaveri uses flat fields
            item = row.get("item", row.get("product"))

            if isinstance(item, dict):
                sku = item.get("sku")
                product = item.get("name")
            else:
                sku = row.get("sku")
                product = row.get("product")

            price = row.get("price", row.get("unit_price"))

            # Remove currency symbol and thousands separator
            if isinstance(price, str):
                price = price.replace("₹", "").replace(",", "").strip()

            normalized = {
                "order_id": row.get("id", row.get("order_id")),
                "order_date": row.get("date", row.get("order_date")),
                "sku": sku,
                "product": product,
                "region": row.get("region"),
                "quantity": row.get("quantity", row.get("qty")),
                "unit_price": price
            }

            normalized["_source_row"] = row_number
            yield normalized
