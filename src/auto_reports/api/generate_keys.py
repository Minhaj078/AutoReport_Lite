
import hashlib
import secrets

from auto_reports.database.connection import get_connection


clients = [
    "Northwind Retail",
    "Kaveri Foods"
]

with get_connection() as conn:
    with conn.cursor() as cursor:

        for client_name in clients:

            # Generate a secure random API key
            api_key = secrets.token_urlsafe(32)

            # Store only its SHA-256 hash
            api_key_hash = hashlib.sha256(
                api_key.encode()
            ).hexdigest()

            cursor.execute(
                """
                UPDATE clients
                SET api_key_hash = %s
                WHERE client_name = %s
                """,
                (api_key_hash, client_name)
            )

            if cursor.rowcount != 1:
                raise ValueError(
                    f"Client not found: {client_name}"
                )

            print(f"\n{client_name}")
            print(f"API KEY: {api_key}")

print("\nAPI keys generated successfully.")
