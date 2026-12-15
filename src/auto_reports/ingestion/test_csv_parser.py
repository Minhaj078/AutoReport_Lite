
from pathlib import Path

from auto_reports.ingestion.parsers.csv_parser import CSVParser


parser = CSVParser()

files = [
    Path("data/raw/northwind_2026-01_sales.csv"),
    Path("data/raw/kaveri_2026-01_sales.csv")
]

for file_path in files:

    print(f"\nProcessing: {file_path.name}")

    records = parser.parse(file_path)

    for index, record in enumerate(records, start=1):

        print(record)

        if index == 3:
            break
