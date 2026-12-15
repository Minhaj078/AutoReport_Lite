
from auto_reports.database.connection import get_connection


class Reconciliation:

    def check_sales_counts(self):

        query = """
            WITH dataset_counts AS (

                SELECT
                    d.dataset_id,
                    d.client_id,
                    d.valid_rows,

                    COUNT(s.sale_id) AS actual_sales

                FROM datasets d

                LEFT JOIN sales s
                    ON d.dataset_id = s.dataset_id

                WHERE d.file_hash NOT LIKE 'demo\\_%'

                GROUP BY
                    d.dataset_id,
                    d.client_id,
                    d.valid_rows
            )

            SELECT
                c.client_name,

                SUM(dc.valid_rows) AS expected_sales,

                SUM(dc.actual_sales) AS actual_sales,

                SUM(dc.valid_rows)
                    - SUM(dc.actual_sales) AS difference

            FROM clients c

            JOIN dataset_counts dc
                ON c.client_id = dc.client_id

            GROUP BY c.client_id, c.client_name

            ORDER BY c.client_name;
        """

        with get_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(query)

                rows = cursor.fetchall()

                for row in rows:

                    print({
                        "client": row[0],
                        "expected": row[1],
                        "actual": row[2],
                        "difference": row[3],
                        "status": (
                            "MATCH"
                            if row[3] == 0
                            else "MISMATCH"
                        )
                    })
