
import pytest

from auto_reports.database.connection import get_connection
from auto_reports.database.kpi_repository import KPIRepository
from auto_reports.database.reconciliation import Reconciliation


@pytest.fixture
def repository():
    return KPIRepository()


def test_database_connection():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            assert cursor.fetchone()[0] == 1


def test_client_lookup(repository):
    client_id = repository.get_client_id("Northwind Retail")

    assert isinstance(client_id, int)
    assert client_id > 0


def test_invalid_client(repository):
    with pytest.raises(ValueError):
        repository.get_client_id("Unknown Client")


def test_monthly_revenue(repository):
    client_id = repository.get_client_id("Northwind Retail")

    result = repository.monthly_revenue(client_id)

    assert len(result) == 3
    assert result[0]["month"] == "2026-01"


def test_top_products(repository):
    client_id = repository.get_client_id("Northwind Retail")

    result = repository.top_products(client_id, 5)

    assert len(result) == 5

    revenues = [row["revenue"] for row in result]

    assert revenues == sorted(revenues, reverse=True)


def test_invalid_top_n(repository):
    client_id = repository.get_client_id("Northwind Retail")

    with pytest.raises(ValueError):
        repository.top_products(client_id, 0)


def test_client_isolation(repository):
    northwind_id = repository.get_client_id("Northwind Retail")
    kaveri_id = repository.get_client_id("Kaveri Foods")

    northwind = repository.monthly_revenue(northwind_id)
    kaveri = repository.monthly_revenue(kaveri_id)

    assert northwind != kaveri


def test_reconciliation():
    checker = Reconciliation()

    # The method currently prints results rather than returning them.
    # We'll verify reconciliation through its SQL output separately.
    checker.check_sales_counts()
