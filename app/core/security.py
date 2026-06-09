"""
Security utilities for token validation and authentication.
"""
import os
import hashlib
import secrets
from typing import Optional
import logging

from app.core.config import settings
from app.core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)


def verify_harbor_token(token: str) -> bool:
    """
    Verify Harbor webhook token.
    
    Args:
        token: Token to verify
        
    Returns:
        True if token is valid
        
    Raises:
        AuthenticationException: If token is invalid or not configured
    """
    expected_token = settings.HARBOR_TOKEN
    
    if not expected_token:
        logger.warning("HARBOR_TOKEN not configured in environment")
        raise AuthenticationException("Token not configured on server")
    
    if not token:
        raise AuthenticationException("Missing token")
    
    # Use constant-time comparison to prevent timing attacks
    if not secrets.compare_digest(token, expected_token):
        logger.warning("Invalid Harbor token received")
        raise AuthenticationException("Invalid token")
    
    return True


def hash_token(token: str) -> str:
    """
    Hash a token for logging purposes.
    Only logs first 4 and last 4 characters.
    
    Args:
        token: Token to hash
        
    Returns:
        Masked token string
    """
    if not token or len(token) < 12:
        return "***MASKED***"
    return f"{token[:4]}...{token[-4:]}"


def generate_api_key() -> str:
    """
    Generate a secure API key.
    
    Returns:
        Generated API key
    """
    return secrets.token_urlsafe(32)


def is_valid_source_ip(ip: str, allowed_ips: Optional[list] = None) -> bool:
    """
    Check if an IP address is allowed.
    
    Args:
        ip: IP address to check
        allowed_ips: List of allowed IPs (if None, all IPs are allowed)
        
    Returns:
        True if IP is allowed
    """
    if not allowed_ips:
        return True
    
    return ip in allowed_ips
