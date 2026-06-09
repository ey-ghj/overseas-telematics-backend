"""
Data collector API endpoints for receiving data from external sources.
"""
from fastapi import APIRouter, Depends, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
import logging
import json

from app.core.database import get_async_session
from app.core.response import success_response, error_response
from app.core.security import verify_harbor_token, hash_token
from app.core.exceptions import AuthenticationException, ValidationException
from app.models import RawPayload, MetricSnapshot, DataSource
from app.datasources.registry import registry

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/harbor")
async def receive_harbor_webhook(
    request: Request,
    db: AsyncSession = Depends(get_async_session),
    x_harbor_token: str = Header(default=None, alias="X-Harbor-Token"),
):
    """
    Receive Harbor data via webhook.
    
    Headers:
        X-Harbor-Token: Authentication token
        
    Body:
        JSON payload with Harbor data
        
    Returns:
        Success/error response
    """
    # Get client IP
    client_ip = request.client.host if request.client else None
    
    # Get raw body
    try:
        raw_body = await request.body()
        payload = json.loads(raw_body)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON payload: {e}")
        raise ValidationException(message="Invalid JSON payload")
    
    # Validate token
    token = x_harbor_token or payload.get("token")
    if token:
        try:
            verify_harbor_token(token)
            logger.info(f"Valid token received from {client_ip}: {hash_token(token)}")
        except AuthenticationException as e:
            logger.warning(f"Invalid token from {client_ip}")
            raise e
    
    # Get Harbor adapter
    adapter = registry.get("harbor")
    if not adapter:
        raise ValidationException(message="Harbor data source not registered")
    
    # Validate payload
    if not adapter.validate(payload):
        error_msg = adapter.get_validation_error(payload)
        logger.warning(f"Harbor validation failed: {error_msg}")
        
        # Save invalid payload for debugging
        raw = RawPayload(
            source_code="harbor",
            source_type="webhook",
            payload_json=payload,
            source_ip=client_ip,
            is_valid=False,
            validation_error=error_msg,
        )
        db.add(raw)
        await db.commit()
        
        raise ValidationException(message=f"Validation failed: {error_msg}")
    
    # Save valid payload
    raw = RawPayload(
        source_code="harbor",
        source_type="webhook",
        payload_json=payload,
        source_ip=client_ip,
        is_valid=True,
    )
    db.add(raw)
    await db.flush()  # Get the ID
    
    # Parse and save metrics
    parsed_metrics = adapter.parse(payload)
    for parsed in parsed_metrics:
        normalized = adapter.normalize(parsed)
        
        metric = MetricSnapshot(
            market=normalized['market'],
            brand=normalized['brand'],
            metric_name=normalized['metric_name'],
            metric_value=normalized['metric_value'],
            metric_unit=normalized.get('metric_unit'),
            collected_at=normalized.get('collected_at', datetime.utcnow()),
            source_code=normalized['source_code'],
            raw_payload_id=raw.id,
        )
        db.add(metric)
    
    # Update data source status
    ds_result = await db.execute(
        select(DataSource).where(DataSource.code == "harbor")
    )
    data_source = ds_result.scalar_one_or_none()
    if data_source:
        data_source.last_success_at = datetime.utcnow()
        data_source.last_error_message = None
    
    await db.commit()
    
    logger.info(f"Harbor webhook received: {len(parsed_metrics)} metrics saved")
    
    return success_response(
        data={
            "received": True,
            "metrics_count": len(parsed_metrics),
            "raw_payload_id": raw.id,
        },
        source="harbor",
    )


@router.post("/test")
async def test_collector(
    request: Request,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Test endpoint for collector (development only).
    
    Disabled in production.
    """
    from app.core.config import settings
    
    if settings.is_production:
        raise ValidationException(message="Test endpoint disabled in production")
    
    # Get raw body
    try:
        raw_body = await request.body()
        payload = json.loads(raw_body)
    except json.JSONDecodeError as e:
        raise ValidationException(message=f"Invalid JSON: {e}")
    
    return success_response(
        data={
            "received": True,
            "payload": payload,
            "message": "Test endpoint - data not saved",
        },
        source="test",
    )
