
from pprint import pprint

from auto_reports.database.kpi_repository import KPIRepository


repository = KPIRepository()

# Test Northwind
client_id = repository.get_client_id("Northwind Retail")

print("\n========== MONTHLY REVENUE ==========")
pprint(repository.monthly_revenue(client_id))

print("\n========== TOP 5 PRODUCTS ==========")
pprint(repository.top_products(client_id, 5))

print("\n========== REVENUE BY REGION ==========")
pprint(repository.revenue_by_region(client_id))

print("\n========== MONTHLY GROWTH ==========")
pprint(repository.monthly_growth(client_id))

print("\n========== AVERAGE ORDER VALUE ==========")
pprint(repository.average_order_value(client_id))
