import base64
import hashlib
import hmac
import os
import time

from fastapi import HTTPException, status

# In production, set SECRET_KEY in the environment.
SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "development-only-change-this-secret",
)


# Store a salted password hash, never the original password.
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    password_bytes = password.encode()

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password_bytes,
        salt,
        310_000,
    )

    saved_value = salt + password_hash
    return base64.b64encode(saved_value).decode()


def verify_password(password: str, encoded: str) -> bool:
    try:
        saved_value = base64.b64decode(encoded.encode())
        salt = saved_value[:16]
        expected_hash = saved_value[16:]

        password_bytes = password.encode()
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password_bytes,
            salt,
            310_000,
        )

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, TypeError):
        return False


# Create a signed token that expires after 12 hours.
def create_access_token(user_id: str) -> str:
    expiration_time = int(time.time()) + 60 * 60 * 12
    payload_text = f"{user_id}:{expiration_time}"

    payload = base64.urlsafe_b64encode(
        payload_text.encode()
    ).decode().rstrip("=")

    signature = hmac.new(
        SECRET_KEY.encode(),
        payload.encode(),
        hashlib.sha256,
    ).digest()

    encoded_signature = base64.urlsafe_b64encode(
        signature
    ).decode().rstrip("=")

    return f"{payload}.{encoded_signature}"


# Verify the token signature and expiry, then return its user ID.
def read_access_token(token: str) -> str:
    try:
        payload, encoded_signature = token.split(".", 1)

        signature_padding = "=" * (-len(encoded_signature) % 4)
        signature_text = encoded_signature + signature_padding
        signature = base64.urlsafe_b64decode(signature_text)

        expected_signature = hmac.new(
            SECRET_KEY.encode(),
            payload.encode(),
            hashlib.sha256,
        ).digest()

        if not hmac.compare_digest(signature, expected_signature):
            raise ValueError

        payload_padding = "=" * (-len(payload) % 4)
        payload_text = payload + payload_padding
        decoded_payload = base64.urlsafe_b64decode(payload_text).decode()

        user_id, expiration_time = decoded_payload.rsplit(":", 1)

        if int(expiration_time) < int(time.time()):
            raise ValueError

        return user_id

    except (ValueError, TypeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )
