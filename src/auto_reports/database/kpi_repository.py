
from auto_reports.database.connection import get_connection


class KPIRepository:

    def get_client_id(self, client_name):
        """Get client ID using client name."""

        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT client_id
                    FROM clients
                    WHERE LOWER(client_name) = LOWER(%s)
                    """,
                    (client_name,)
                )

                result = cursor.fetchone()

                if result is None:
                    raise ValueError("Client not found")

                return result[0]

    def _execute_query(self, query, params):
        """Execute query and return dictionary results."""

        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)

                columns = [
                    column.name
                    for column in cursor.description
                ]

                rows = cursor.fetchall()

                return [
                    dict(zip(columns, row))
                    for row in rows
                ]

    # Shared filters for all KPI queries
    def _build_filters(
        self,
        client_id,
        start_date=None,
        end_date=None,
        region=None
    ):

        conditions = ["client_id = %s"]
        params = [client_id]

        if start_date is not None:
            conditions.append("order_date >= %s")
            params.append(start_date)

        if end_date is not None:
            conditions.append("order_date <= %s")
            params.append(end_date)

        if region is not None:
            conditions.append(
                "LOWER(TRIM(region)) = LOWER(TRIM(%s))"
            )
            params.append(region)

        return " AND ".join(conditions), params

    # 1. Monthly Revenue
    def monthly_revenue(
        self, client_id,
        start_date=None,
        end_date=None,
        region=None
    ):

        where, params = self._build_filters(
            client_id, start_date, end_date, region
        )

        query = f"""
            SELECT
                TO_CHAR(
                    DATE_TRUNC('month', order_date),
                    'YYYY-MM'
                ) AS month,
                SUM(quantity * unit_price) AS revenue

            FROM sales

            WHERE {where}

            GROUP BY DATE_TRUNC('month', order_date)
            ORDER BY DATE_TRUNC('month', order_date);
        """

        return self._execute_query(query, params)

    # 2. Top N Products
    def top_products(
        self, client_id,
        top_n=5,
        start_date=None,
        end_date=None,
        region=None
    ):

        if top_n < 1 or top_n > 100:
            raise ValueError("top_n must be between 1 and 100")

        where, params = self._build_filters(
            client_id, start_date, end_date, region
        )

        query = f"""
            SELECT
                product,
                SUM(quantity) AS total_quantity,
                SUM(quantity * unit_price) AS revenue

            FROM sales

            WHERE {where}

            GROUP BY product
            ORDER BY revenue DESC
            LIMIT %s;
        """

        params.append(top_n)

        return self._execute_query(query, params)

    # 3. Revenue by Region
    def revenue_by_region(
        self, client_id,
        start_date=None,
        end_date=None,
        region=None
    ):

        where, params = self._build_filters(
            client_id, start_date, end_date, region
        )

        query = f"""
            SELECT
                INITCAP(LOWER(TRIM(region))) AS region,
                SUM(quantity * unit_price) AS revenue

            FROM sales

            WHERE {where}

            GROUP BY LOWER(TRIM(region))
            ORDER BY revenue DESC;
        """

        return self._execute_query(query, params)

    # 4. Monthly Growth
    def monthly_growth(
        self, client_id,
        start_date=None,
        end_date=None,
        region=None
    ):

        where, params = self._build_filters(
            client_id, start_date, end_date, region
        )

        query = f"""
            WITH monthly_revenue AS (

                SELECT
                    DATE_TRUNC('month', order_date) AS month,
                    SUM(quantity * unit_price) AS revenue

                FROM sales

                WHERE {where}

                GROUP BY DATE_TRUNC('month', order_date)
            ),

            growth_data AS (

                SELECT
                    month,
                    revenue,

                    LAG(revenue) OVER (
                        ORDER BY month
                    ) AS previous_revenue

                FROM monthly_revenue
            )

            SELECT
                TO_CHAR(month, 'YYYY-MM') AS month,
                revenue,
                previous_revenue,

                ROUND(
                    (
                        (revenue - previous_revenue)
                        / NULLIF(previous_revenue, 0)
                    ) * 100,
                    2
                ) AS growth_percentage

            FROM growth_data
            ORDER BY month;
        """

        return self._execute_query(query, params)

    # 5. Average Order Value
    def average_order_value(
        self, client_id,
        start_date=None,
        end_date=None,
        region=None
    ):

        where, params = self._build_filters(
            client_id, start_date, end_date, region
        )

        query = f"""
            SELECT
                SUM(quantity * unit_price)
                / NULLIF(COUNT(DISTINCT order_id), 0)
                AS average_order_value

            FROM sales

            WHERE {where};
        """

        return self._execute_query(query, params)
