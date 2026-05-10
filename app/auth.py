import hashlib
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, WebSocket
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = os.environ.get("JWT_SECRET", "my-agent-default-secret-change-in-production")
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 24

# Default credentials — override via environment variables
DEFAULT_USERNAME = os.environ.get("AUTH_USERNAME", "admin")
DEFAULT_PASSWORD_HASH = hashlib.sha256(
    os.environ.get("AUTH_PASSWORD", "admin123").encode()
).hexdigest()

security_scheme = HTTPBearer(auto_error=False)


def verify_password(password: str) -> bool:
    return hashlib.sha256(password.encode()).hexdigest() == DEFAULT_PASSWORD_HASH


def create_token(username: str) -> str:
    payload = {
        "sub": username,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


def get_token_from_header(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="missing authorization header")
    return credentials.credentials


def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
) -> str:
    """FastAPI dependency — extracts and verifies JWT, returns username."""
    token = None

    if credentials is not None:
        token = credentials.credentials
    else:
        # Also check query param (for WebSocket and direct links)
        token = request.query_params.get("token")

    if not token:
        raise HTTPException(status_code=401, detail="authentication required")

    try:
        payload = decode_token(token)
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid token")


async def require_auth_ws(websocket: WebSocket) -> str:
    """WebSocket auth — reads token from query string, raises on failure."""
    token = websocket.query_params.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="authentication required")

    try:
        payload = decode_token(token)
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid token")
