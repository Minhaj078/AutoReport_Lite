
from pathlib import Path

from auto_reports.database.sales_repository import SalesRepository
from auto_reports.ingestion.processor import IngestionProcessor


processor = IngestionProcessor()
repository = SalesRepository()

file_path = Path("data/raw/northwind_2026-01_sales.csv")

result = processor.process_files([file_path])[0]

output = repository.save_sales(
    client_name="Northwind Retail",
    file_path=file_path,
    result=result
)

print(output)
