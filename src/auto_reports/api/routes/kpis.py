
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from auto_reports.api.dependencies import get_current_client
from auto_reports.database.kpi_repository import KPIRepository


router = APIRouter(prefix="/kpis", tags=["KPIs"])

repository = KPIRepository()


@router.get("/{name}")
def get_kpi(
    name: str,
    start_date: date | None = None,
    end_date: date | None = None,
    region: str | None = Query(default=None, min_length=1, max_length=100),
    top_n: int = Query(default=5, ge=1, le=100),
    client=Depends(get_current_client)
):

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date cannot be after end_date"
        )

    client_id = client["client_id"]

    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "region": region
    }

    try:

        if name == "monthly-revenue":
            result = repository.monthly_revenue(
                client_id, **filters
            )

        elif name == "top-products":
            result = repository.top_products(
                client_id,
                top_n=top_n,
                **filters
            )

        elif name == "revenue-by-region":
            result = repository.revenue_by_region(
                client_id, **filters
            )

        elif name == "monthly-growth":
            result = repository.monthly_growth(
                client_id, **filters
            )

        elif name == "average-order-value":
            result = repository.average_order_value(
                client_id, **filters
            )

        else:
            raise HTTPException(
                status_code=404,
                detail="Unknown KPI"
            )

        return {
            "client": client["client_name"],
            "kpi": name,
            "filters": {
                "start_date": start_date,
                "end_date": end_date,
                "region": region,
                "top_n": top_n if name == "top-products" else None
            },
            "data": result
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to calculate KPI"
        )
