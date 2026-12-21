"""
Security utilities for API key authentication
"""

import logging
import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.api_key import APIKey

logger = logging.getLogger(__name__)

# Tracker API key for sending data
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Admin API key for dashboard and management access
admin_bearer = HTTPBearer(auto_error=False)
ADMIN_API_KEY_MIN_LENGTH = 32


def require_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(admin_bearer),
) -> None:
    """
    Check that the request has a valid admin API key.

    Returns 503 if admin access is not configured.
    Returns 401 if the provided credentials are invalid.
    """

    configured = settings.ADMIN_API_KEY
    if len(configured) < ADMIN_API_KEY_MIN_LENGTH:
        logger.error(
            "ADMIN_API_KEY is unset or shorter than %d characters; refusing admin request",
            ADMIN_API_KEY_MIN_LENGTH,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin access is not configured on this server",
        )

    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode(), configured.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin credentials required",
            headers={"WWW-Authenticate": "Bearer"},
        )


def generate_api_key() -> str:
    """
    Generate a secure random API key
    
    Returns:
        A 64-character hexadecimal API key
    """
    return secrets.token_hex(32)


async def validate_api_key(
    api_key: Optional[str] = Security(api_key_header),
    db: Session = Depends(get_db)
) -> APIKey:
    """
    Validate API key from request header
        
    Returns:
        APIKey model instance if valid
        HTTPException: If API key is invalid or inactive
    """
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is required. Provide X-API-Key header."
        )
    
    # Query API key
    db_api_key = db.query(APIKey).filter(APIKey.key == api_key).first()
    
    if not db_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    if not db_api_key.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key is inactive"
        )
    
    # Update last used timestamp and request count
    db_api_key.last_used_at = datetime.now(timezone.utc)
    db_api_key.request_count += 1
    db.commit()
    
    return db_api_key


def create_api_key(
    db: Session,
    name: str,
    description: Optional[str] = None
) -> APIKey:
    """
    Create a new API key
        
    Returns:
        Created APIKey instance
    """
    
    api_key = APIKey(
        key=generate_api_key(),
        name=name,
        description=description,
        is_active=True
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    return api_key


def revoke_api_key(db: Session, key: str) -> bool:
    """
    Revoke (deactivate) an API key
        
    Returns:
        True if revoked successfully, False if not found
    """
    
    api_key = db.query(APIKey).filter(APIKey.key == key).first()
    
    if not api_key:
        return False
    
    api_key.is_active = False
    db.commit()
    
    return True
