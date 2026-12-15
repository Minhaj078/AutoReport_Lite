from fastapi import FastAPI

from auto_reports.api.routes import health, datasets
from auto_reports.api.routes import kpis
from auto_reports.api.routes import reports
app = FastAPI(
    title="AutoReports Lite API",
    description="Sales data ingestion and automated reporting",
    version="1.0.0"
)

app.include_router(health.router)
app.include_router(datasets.router)
app.include_router(kpis.router)
app.include_router(reports.router)