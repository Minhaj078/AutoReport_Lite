
from pathlib import Path

from auto_reports.ingestion.parsers.excel_parser import ExcelParser


parser = ExcelParser()

files = [
    Path("data/raw/northwind_2026-03_sales.xlsx"),
    Path("data/raw/kaveri_2026-02_sales.xlsx")
]

for file_path in files:

    print(f"\nProcessing: {file_path.name}")

    try:
        records = parser.parse(file_path)

        for index, record in enumerate(records, start=1):
            print(record)

            if index == 3:
                break

    except Exception as error:
        print(f"Error: {error}")
