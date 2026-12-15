
from pathlib import Path

from auto_reports.ingestion.processor import IngestionProcessor
from auto_reports.database.sales_repository import SalesRepository


files = [
    Path("data/raw/northwind_2026-01_sales.csv"),
    Path("data/raw/northwind_2026-02_sales.json"),
    Path("data/raw/northwind_2026-03_sales.xlsx"),
    Path("data/raw/kaveri_2026-01_sales.csv"),
    Path("data/raw/kaveri_2026-02_sales.xlsx"),
    Path("data/raw/kaveri_2026-03_sales.json"),
]

processor = IngestionProcessor()
repository = SalesRepository()

# Create a lookup: filename -> original file path
file_lookup = {
    file.name: file
    for file in files
}

results = processor.process_files(files, max_workers=3)

client_mapping = {
    "northwind": "Northwind Retail",
    "kaveri": "Kaveri Foods"
}

for result in results:

    filename = Path(result["file"]).name

    # Recover the original path inside data/raw
    file_path = file_lookup[filename]

    prefix = filename.split("_")[0].lower()
    client_name = client_mapping[prefix]

    output = repository.save_sales(
        client_name=client_name,
        file_path=file_path,
        result=result
    )

    print(f"{filename} -> {output}")
