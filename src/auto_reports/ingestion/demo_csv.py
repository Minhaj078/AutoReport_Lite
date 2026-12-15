
import csv

file_path = "data/raw/northwind_2026-01_sales.csv"

with open(file_path, "r", encoding="utf-8", newline="") as file:

    reader = csv.DictReader(file)

    for row in reader:
        print(row)
