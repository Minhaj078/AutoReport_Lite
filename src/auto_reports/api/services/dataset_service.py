
import hashlib
import logging
from pathlib import Path

from auto_reports.database.connection import get_connection
from auto_reports.ingestion.processor import IngestionProcessor
from auto_reports.api.services.progress import update_progress

logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")


class DatasetService:

    def create_dataset(self, client_id, filename, file_path):

        file_hash = hashlib.sha256(
            file_path.read_bytes()
        ).hexdigest()

        with get_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO datasets (
                        client_id,
                        file_name,
                        file_hash,
                        status
                    )
                    VALUES (%s, %s, %s, 'pending')

                    ON CONFLICT (client_id, file_hash)
                    DO NOTHING

                    RETURNING dataset_id
                    """,
                    (client_id, filename, file_hash)
                )

                result = cursor.fetchone()

                if result is None:
                    cursor.execute(
                        """
                        SELECT dataset_id
                        FROM datasets
                        WHERE client_id = %s
                        AND file_hash = %s
                        """,
                        (client_id, file_hash)
                    )

                    existing = cursor.fetchone()

                    return {
                        "dataset_id": existing[0],
                        "duplicate": True
                    }

                return {
                    "dataset_id": result[0],
                    "duplicate": False
                }

    def process_dataset(self, dataset_id, client_id, file_path):

        try:
            update_progress(
            dataset_id,
            10,
            "processing",
            "Starting file processing"
        )
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE datasets
                        SET status = 'processing'
                        WHERE dataset_id = %s
                        AND client_id = %s
                        """,
                        (dataset_id, client_id)
                    )

            processor = IngestionProcessor()

            result = processor.process_files(
                [file_path]
            )[0]
            update_progress(
            dataset_id,
            50,
            "processing",
            "File validation completed"
        )

            if result["file_error"]:
                raise ValueError(
                    "File processing failed"
                )

            records = result["valid_records"]
            update_progress(
            dataset_id,
            80,
            "processing",
            "Saving sales records"
        )

            # Insert all valid rows and update dataset
            # within one database transaction.
            with get_connection() as conn:
                with conn.cursor() as cursor:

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

                    cursor.execute(
                        """
                        UPDATE datasets
                        SET
                            status = 'completed',
                            valid_rows = %s,
                            invalid_rows = %s,
                            processed_at = CURRENT_TIMESTAMP
                        WHERE dataset_id = %s
                        AND client_id = %s
                        """,
                        (
                            result["valid_count"],
                            result["invalid_count"],
                            dataset_id,
                            client_id
                        )
                    )
                    update_progress(
                    dataset_id,
                    100,
                    "completed",
                    "Processing completed"
                )

        except Exception:
            logger.exception(
                "Dataset processing failed: %s",
                dataset_id
            )

            update_progress(
            dataset_id,
            100,
            "failed",
            "Dataset processing failed"
        )

            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE datasets
                        SET status = 'failed',
                            processed_at = CURRENT_TIMESTAMP
                        WHERE dataset_id = %s
                        AND client_id = %s
                        """,
                        (dataset_id, client_id)
                    )

        finally:
            Path(file_path).unlink(missing_ok=True)
