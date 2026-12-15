
from openpyxl import load_workbook
from pathlib import Path

file_path = Path("data/raw/northwind_2026-03_sales.xlsx")

workbook = load_workbook(
    file_path,
    read_only=True,
    data_only=True
)

for worksheet in workbook.worksheets:

    print(f"\nSheet: {worksheet.title}")

    for row_number, row in enumerate(
        worksheet.iter_rows(values_only=True),
        start=1
    ):
        print(f"Row {row_number}: {row}")

        if row_number == 15:
            break

workbook.close()
