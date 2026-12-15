
from pathlib import Path

from auto_reports.ingestion.processor import IngestionProcessor


processor = IngestionProcessor()

files = [
    Path("data/raw/northwind_2026-01_sales.csv"),
    Path("data/raw/northwind_2026-02_sales.json"),
    Path("data/raw/northwind_2026-03_sales.xlsx"),
    Path("data/raw/kaveri_2026-01_sales.csv"),
    Path("data/raw/kaveri_2026-02_sales.xlsx"),
    Path("data/raw/kaveri_2026-03_sales.json")
]

print("\n========== FILE PROCESSING SUMMARY ==========\n")

results = processor.process_files(files, max_workers=3)

for result in results:
    print(
        f"{result['file']} | "
        f"Valid: {result['valid_count']} | "
        f"Invalid: {result['invalid_count']}"
    )


print("\nResult keys:")
print(results[0].keys())

print("\nResult data types:")
print({
    key: type(value).__name__
    for key, value in results[0].items()
})

print("\n=============================================")
