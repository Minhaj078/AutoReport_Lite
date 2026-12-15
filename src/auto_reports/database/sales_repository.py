
from pathlib import Path
import hashlib

from auto_reports.database.connection import get_connection


class SalesRepository:

    def get_client_id(self, client_name):
        """Find the client ID using its name."""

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
                    raise ValueError(
                        f"Client not found: {client_name}"
                    )

                return result[0]

    def calculate_file_hash(self, file_path):
        """Generate a unique SHA-256 hash for a file."""

        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:
            for chunk in iter(
                lambda: file.read(8192), b""
            ):
                sha256.update(chunk)

        return sha256.hexdigest()

    def save_sales(self, client_name, file_path, result):
        """Save dataset and its valid sales records."""

        if result["file_error"]:
            raise ValueError(
                "Cannot save a file that failed processing."
            )

        client_id = self.get_client_id(client_name)

        file_path = Path(file_path)
        file_hash = self.calculate_file_hash(file_path)

        records = result["valid_records"]

        with get_connection() as conn:
            with conn.cursor() as cursor:

                # Register dataset or detect duplicate.
                cursor.execute(
                    """
                    INSERT INTO datasets (
                        client_id,
                        file_name,
                        file_hash,
                        status,
                        valid_rows,
                        invalid_rows,
                        processed_at
                    )
                    VALUES (%s, %s, %s, 'completed', %s, %s,
                            CURRENT_TIMESTAMP)
                    ON CONFLICT (client_id, file_hash)
                    DO NOTHING
                    RETURNING dataset_id
                    """,
                    (
                        client_id,
                        file_path.name,
                        file_hash,
                        result["valid_count"],
                        result["invalid_count"]
                    )
                )

                dataset = cursor.fetchone()

                if dataset is None:
                    return {
                        "status": "duplicate",
                        "inserted": 0
                    }

                dataset_id = dataset[0]

                # Insert valid sales records.
                for record in records:
                    cursor.execute(
                        """
                        INSERT INTO sales (
                            client_id,
                            dataset_id,
                            order_id,
                            order_date,
                            sku,
                            product,
                            region,
                            quantity,
                            unit_price
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                        """,
                        (
                            client_id,
                            dataset_id,
                            record.order_id,
                            record.order_date,
                            record.sku,
                            record.product,
                            record.region,
                            record.quantity,
                            record.unit_price
                        )
                    )

        return {
            "status": "success",
            "inserted": len(records),
            "dataset_id": dataset_id
        }
