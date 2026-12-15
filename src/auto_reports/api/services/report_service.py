
import csv
import json
import uuid

from pathlib import Path
from datetime import datetime, timezone

from openpyxl import Workbook

from auto_reports.database.connection import get_connection


class ReportService:

    def __init__(self):
        self.report_dir = Path("data/reports")
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(self, client_id, report_type, filters=None):

        filters = filters or {}

        if report_type not in ("csv", "xlsx"):
            raise ValueError("Report type must be csv or xlsx")

        report_id = None
        output_path = None

        try:
            # 1. Create report history record
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO report_runs
                        (client_id, report_type, status, parameters)
                        VALUES (%s, %s, 'pending', %s)
                        RETURNING report_id
                        """,
                        (client_id, report_type, json.dumps(filters))
                    )
                    report_id = cursor.fetchone()[0]

            # 2. Fetch client sales with optional filters
            query = """
                SELECT
                    order_id,
                    order_date,
                    sku,
                    product,
                    region,
                    quantity,
                    unit_price,
                    quantity * unit_price AS total_revenue
                FROM sales
                WHERE client_id = %s
            """

            params = [client_id]

            if filters.get("start_date"):
                query += " AND order_date >= %s"
                params.append(filters["start_date"])

            if filters.get("end_date"):
                query += " AND order_date <= %s"
                params.append(filters["end_date"])

            if filters.get("region"):
                query += " AND LOWER(TRIM(region)) = LOWER(TRIM(%s))"
                params.append(filters["region"])

            query += " ORDER BY order_date, order_id"

            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, tuple(params))
                    columns = [col.name for col in cursor.description]
                    rows = cursor.fetchall()

            # 3. Generate output filename
            extension = "csv" if report_type == "csv" else "xlsx"
            filename = f"report_{report_id}_{uuid.uuid4().hex[:8]}.{extension}"
            output_path = self.report_dir / filename

            # 4. Generate CSV or Excel
            if report_type == "csv":
                with open(output_path, "w", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerow(columns)
                    writer.writerows(rows)

            else:
                workbook = Workbook()
                sheet = workbook.active
                sheet.title = "Sales Report"
                sheet.append(columns)

                for row in rows:
                    sheet.append(list(row))

                workbook.save(output_path)

            # 5. Update report status
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE report_runs
                        SET status = 'completed',
                            output_file = %s,
                            completed_at = CURRENT_TIMESTAMP
                        WHERE report_id = %s
                          AND client_id = %s
                        """,
                        (str(output_path), report_id, client_id)
                    )

            return {
                "report_id": report_id,
                "status": "completed",
                "report_type": report_type,
                "records": len(rows),
                "output_file": str(output_path)
            }

        except Exception:
            if output_path and output_path.exists():
                output_path.unlink()

            if report_id is not None:
                with get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            """
                            UPDATE report_runs
                            SET status = 'failed',
                                completed_at = CURRENT_TIMESTAMP
                            WHERE report_id = %s
                              AND client_id = %s
                            """,
                            (report_id, client_id)
                        )

            raise
