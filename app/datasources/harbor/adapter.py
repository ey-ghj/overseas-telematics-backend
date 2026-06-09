"""
Harbor data source adapter for collecting and processing Harbor data.
"""
import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
from pathlib import Path

from app.datasources.base import BaseDataSource
from app.core.config import settings
from app.core.exceptions import DataSourceException

logger = logging.getLogger(__name__)


class HarborAdapter(BaseDataSource):
    """
    Adapter for Harbor data source.
    
    Supports:
    - Webhook receiving (POST with JSON payload)
    - File reading (latest.json)
    """
    
    @property
    def source_code(self) -> str:
        return "harbor"
    
    @property
    def source_name(self) -> str:
        return "Harbor Data Source"
    
    @property
    def source_type(self) -> str:
        return "webhook"
    
    @property
    def description(self) -> str:
        return "Collects OJ/EBRO activation, DAU, and online metrics from Harbor"
    
    async def collect(self, file_path: str = None, webhook_data: dict = None) -> Dict[str, Any]:
        """
        Collect data from Harbor.
        
        Args:
            file_path: Path to latest.json file (optional)
            webhook_data: Data from webhook POST (optional)
            
        Returns:
            Raw Harbor data dictionary
            
        Raises:
            DataSourceException: If collection fails
        """
        if webhook_data:
            logger.info(f"Received Harbor webhook data")
            return webhook_data
        
        if file_path is None:
            file_path = settings.HARBOR_LATEST_JSON_PATH
        
        try:
            path = Path(file_path)
            if not path.exists():
                raise DataSourceException(
                    source_code=self.source_code,
                    message=f"Harbor data file not found: {file_path}"
                )
            
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Read Harbor data from {file_path}")
            return data
            
        except json.JSONDecodeError as e:
            raise DataSourceException(
                source_code=self.source_code,
                message=f"Failed to parse Harbor JSON: {e}"
            )
        except Exception as e:
            raise DataSourceException(
                source_code=self.source_code,
                message=f"Failed to read Harbor data: {e}"
            )
    
    def validate(self, data: Dict[str, Any]) -> bool:
        """
        Validate Harbor data structure.
        
        Required fields:
        - source: Data source identifier
        - type: Data type
        - send_time: Timestamp
        - data: Nested data object
        
        Required data fields:
        - oj_total_activation: OJ cumulative activations
        - oj_dau: OJ daily active users
        - ebro_dau: EBRO daily active users
        """
        required_fields = ['source', 'type', 'send_time', 'data']
        for field in required_fields:
            if field not in data:
                logger.warning(f"Harbor data missing required field: {field}")
                return False
        
        if not isinstance(data['data'], dict):
            logger.warning("Harbor data 'data' field is not a dictionary")
            return False
        
        required_data_fields = ['oj_total_activation', 'oj_dau', 'ebro_dau']
        for field in required_data_fields:
            if field not in data['data']:
                logger.warning(f"Harbor data missing required data field: {field}")
                return False
        
        return True
    
    def get_validation_error(self, data: Dict[str, Any]) -> Optional[str]:
        """Get detailed validation error message."""
        required_fields = ['source', 'type', 'send_time', 'data']
        missing = [f for f in required_fields if f not in data]
        if missing:
            return f"Missing required fields: {missing}"
        
        if 'data' not in data or not isinstance(data['data'], dict):
            return "Missing or invalid 'data' field"
        
        required_data_fields = ['oj_total_activation', 'oj_dau', 'ebro_dau']
        missing_data = [f for f in required_data_fields if f not in data['data']]
        if missing_data:
            return f"Missing required data fields: {missing_data}"
        
        return None
    
    def parse(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse Harbor data into structured metrics.
        
        Returns list of metric dictionaries with:
        - metric_name
        - metric_value
        - market
        - brand
        - collected_at
        - extra_data (optional)
        """
        metrics = []
        data = raw_data.get('data', {})
        send_time = raw_data.get('send_time')
        
        # Parse send_time to datetime
        if send_time:
            try:
                collected_at = datetime.fromisoformat(send_time.replace('Z', '+00:00'))
            except (ValueError, TypeError):
                collected_at = datetime.utcnow()
        else:
            collected_at = datetime.utcnow()
        
        # OJ Total Activation
        if 'oj_total_activation' in data:
            metrics.append({
                'metric_name': 'total_activation',
                'metric_value': float(data['oj_total_activation']),
                'market': 'EU',
                'brand': 'OJ',
                'collected_at': collected_at,
            })
        
        # OJ DAU
        if 'oj_dau' in data:
            metrics.append({
                'metric_name': 'dau',
                'metric_value': float(data['oj_dau']),
                'market': 'EU',
                'brand': 'OJ',
                'collected_at': collected_at,
            })
        
        # EBRO DAU
        if 'ebro_dau' in data:
            metrics.append({
                'metric_name': 'dau',
                'metric_value': float(data['ebro_dau']),
                'market': 'EU',
                'brand': 'EBRO',
                'collected_at': collected_at,
            })
        
        # OJ Peak Online (optional)
        if 'oj_peak_online' in data:
            metrics.append({
                'metric_name': 'peak_online',
                'metric_value': float(data['oj_peak_online']),
                'market': 'EU',
                'brand': 'OJ',
                'collected_at': collected_at,
            })
        
        # OJ Peak Time (optional)
        if 'oj_peak_time' in data:
            metrics.append({
                'metric_name': 'peak_time',
                'metric_value': data['oj_peak_time'],  # String, not number
                'market': 'EU',
                'brand': 'OJ',
                'collected_at': collected_at,
            })
        
        logger.info(f"Parsed {len(metrics)} metrics from Harbor data")
        return metrics
    
    def normalize(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize parsed metric to standard format.
        """
        return {
            'metric_name': parsed_data['metric_name'],
            'metric_value': parsed_data['metric_value'],
            'metric_unit': self._get_metric_unit(parsed_data['metric_name']),
            'market': parsed_data.get('market', 'EU'),
            'brand': parsed_data.get('brand', 'UNKNOWN'),
            'collected_at': parsed_data.get('collected_at', datetime.utcnow()),
            'source_code': self.source_code,
        }
    
    def _get_metric_unit(self, metric_name: str) -> str:
        """Get unit for metric."""
        units = {
            'total_activation': 'count',
            'dau': 'count',
            'peak_online': 'count',
            'peak_time': 'datetime',
        }
        return units.get(metric_name, 'count')
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Harbor data source health."""
        status = "healthy"
        message = "Harbor data source is operational"
        
        # Check if data file exists (if file-based)
        file_path = Path(settings.HARBOR_LATEST_JSON_PATH)
        if file_path.exists():
            # Check file age
            mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            age_minutes = (datetime.utcnow() - mtime).total_seconds() / 60
            
            if age_minutes > 30:
                status = "warning"
                message = f"Harbor data file is {age_minutes:.1f} minutes old"
        else:
            status = "warning"
            message = f"Harbor data file not found at {file_path}"
        
        return {
            'source_code': self.source_code,
            'status': status,
            'last_check': datetime.utcnow(),
            'message': message,
        }
