
from fastapi import Header, HTTPException, status

from auto_reports.database.connection import get_connection
from auto_reports.api.security import hash_api_key


def get_current_client(
    x_api_key: str = Header(..., alias="X-API-Key")
):
    """Authenticate API key and return its client."""

    api_key_hash = hash_api_key(x_api_key)

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT client_id, client_name
                FROM clients
                WHERE api_key_hash = %s
                """,
                (api_key_hash,)
            )

            client = cursor.fetchone()

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    return {
        "client_id": client[0],
        "client_name": client[1]
    }
