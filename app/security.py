"""Password hashing and JWT access tokens.

Passwords are hashed with PBKDF2-HMAC-SHA256. Access tokens are standard
JSON Web Tokens signed with HS256 using the PyJWT library.
"""
import base64
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status

# The signing key must come from the environment. There is deliberately no
# default, so a deployment without SECRET_KEY fails at startup instead of
# signing tokens with a value that is published in the repository.
SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set in the environment")

TOKEN_ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=12)
PBKDF2_ITERATIONS = 310_000


# Store a salted password hash, never the original password.
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return base64.b64encode(salt + password_hash).decode()


# Recompute the hash with the stored salt and compare in constant time.
def verify_password(password: str, encoded: str) -> bool:
    try:
        saved_value = base64.b64decode(encoded.encode())
        salt = saved_value[:16]
        expected_hash = saved_value[16:]
        actual_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(actual_hash, expected_hash)
    except (ValueError, TypeError):
        return False


# Create a signed token for one user. "sub" holds the user ID and "exp" the expiry time.
# JWT payloads are signed, not encrypted, so never put secrets in them.
def create_access_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + TOKEN_LIFETIME,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=TOKEN_ALGORITHM)


# Verify the signature and expiry, then return the user ID. Any failure becomes a 401.
def read_access_token(token: str) -> str:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )
    return payload["sub"]
