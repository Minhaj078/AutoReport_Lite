
import hashlib


def hash_api_key(api_key: str) -> str:
    """Convert API key into SHA-256 hash."""

    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()
