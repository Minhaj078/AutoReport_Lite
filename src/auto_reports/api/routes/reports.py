
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from auto_reports.api.dependencies import get_current_client
from auto_reports.api.services.report_service import ReportService
from auto_reports.database.connection import get_connection


router = APIRouter(prefix="/reports", tags=["Reports"])

report_service = ReportService()


class ReportRequest(BaseModel):
    report_type: Literal["csv", "xlsx"] = "csv"
    start_date: date | None = None
    end_date: date | None = None
    region: str | None = None


# 1. Generate a report
@router.post("")
def generate_report(
    request: ReportRequest,
    client=Depends(get_current_client)
):
    if request.start_date and request.end_date:
        if request.start_date > request.end_date:
            raise HTTPException(
                status_code=422,
                detail="start_date cannot be after end_date"
            )

    filters = {
        "start_date": (
            request.start_date.isoformat()
            if request.start_date else None
        ),
        "end_date": (
            request.end_date.isoformat()
            if request.end_date else None
        ),
        "region": request.region
    }

    try:
        result = report_service.generate_report(
            client_id=client["client_id"],
            report_type=request.report_type,
            filters=filters
        )

        return {
            "message": "Report generated successfully",
            "client": client["client_name"],
            "report_id": result["report_id"],
            "status": result["status"],
            "report_type": result["report_type"],
            "records": result["records"]
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Report generation failed"
        )


# 2. Get report history
@router.get("")
def get_report_history(
    client=Depends(get_current_client)
):
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        report_id,
                        report_type,
                        status,
                        parameters,
                        created_at,
                        completed_at
                    FROM report_runs
                    WHERE client_id = %s
                    ORDER BY created_at DESC
                    """,
                    (client["client_id"],)
                )

                rows = cursor.fetchall()

        reports = []

        for row in rows:
            reports.append({
                "report_id": row[0],
                "report_type": row[1],
                "status": row[2],
                "parameters": row[3],
                "created_at": row[4],
                "completed_at": row[5]
            })

        return {
            "client": client["client_name"],
            "total_reports": len(reports),
            "reports": reports
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not fetch report history"
        )


# 3. Download a report
@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    client=Depends(get_current_client)
):
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT report_type, status, output_file
                    FROM report_runs
                    WHERE report_id = %s
                      AND client_id = %s
                    """,
                    (report_id, client["client_id"])
                )

                report = cursor.fetchone()

        if report is None:
            raise HTTPException(
                status_code=404,
                detail="Report not found"
            )

        report_type, status, output_file = report

        if status != "completed" or not output_file:
            raise HTTPException(
                status_code=409,
                detail="Report is not ready for download"
            )

        file_path = Path(output_file).resolve()
        report_directory = Path("data/reports").resolve()

        # Prevent access to files outside the reports directory
        if not file_path.is_relative_to(report_directory):
            raise HTTPException(
                status_code=404,
                detail="Report file not found"
            )

        if not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Report file not found"
            )

        extension = "csv" if report_type == "csv" else "xlsx"

        return FileResponse(
            path=file_path,
            filename=f"report_{report_id}.{extension}",
            media_type=(
                "text/csv"
                if extension == "csv"
                else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not download report"
        )
