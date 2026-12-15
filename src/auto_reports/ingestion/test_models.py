
from auto_reports.ingestion.models import SalesRecord

# Valid sales record
data = {
    "order_id": "NO-020001",
    "order_date": "2026-02-08",
    "sku": "NW-311",
    "product": "LED bulb pack",
    "region": "East",
    "quantity": "6",
    "unit_price": "399"
}

record = SalesRecord.model_validate(data)

print("Validated Record:")
print(record)

print("\nDictionary:")
print(record.model_dump())

print("\nRevenue:")
print(record.quantity * record.unit_price)
