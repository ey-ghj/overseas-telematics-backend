"""
Base class for data source adapters.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime


class BaseDataSource(ABC):
    """
    Abstract base class for data source adapters.
    
    All data sources must implement this interface to be registered
    and used by the system.
    """
    
    @property
    @abstractmethod
    def source_code(self) -> str:
        """
        Unique identifier for this data source.
        
        Returns:
            Data source code (e.g., "harbor", "server_check")
        """
        pass
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """
        Human-readable name for this data source.
        
        Returns:
            Data source name (e.g., "Harbor Data Source")
        """
        pass
    
    @property
    @abstractmethod
    def source_type(self) -> str:
        """
        Type of data source.
        
        Returns:
            One of: webhook, file, api, script, database
        """
        pass
    
    @property
    def description(self) -> str:
        """
        Optional description of this data source.
        
        Returns:
            Description string
        """
        return ""
    
    @abstractmethod
    async def collect(self, *args, **kwargs) -> Dict[str, Any]:
        """
        Collect data from the source.
        
        Args:
            *args: Positional arguments specific to the data source
            **kwargs: Keyword arguments specific to the data source
            
        Returns:
            Raw data dictionary
            
        Raises:
            DataSourceException: If collection fails
        """
        pass
    
    @abstractmethod
    def validate(self, data: Dict[str, Any]) -> bool:
        """
        Validate collected data.
        
        Args:
            data: Raw data to validate
            
        Returns:
            True if valid, False otherwise
        """
        pass
    
    @abstractmethod
    def parse(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse raw data into structured format.
        
        Args:
            raw_data: Raw data from collect()
            
        Returns:
            List of parsed data dictionaries
        """
        pass
    
    @abstractmethod
    def normalize(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize parsed data into standard metric format.
        
        Args:
            parsed_data: Single parsed data item from parse()
            
        Returns:
            Normalized metric dictionary with fields:
            - metric_name: str
            - metric_value: float
            - metric_unit: str
            - market: str
            - brand: str
            - collected_at: datetime
            - source_code: str
        """
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check health status of this data source.
        
        Returns:
            Health status dictionary with fields:
            - source_code: str
            - status: str (healthy/unhealthy/unknown)
            - last_check: datetime
            - message: str (optional)
        """
        return {
            "source_code": self.source_code,
            "status": "unknown",
            "last_check": datetime.utcnow(),
            "message": "Health check not implemented",
        }
    
    def get_validation_error(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Get detailed validation error message.
        
        Args:
            data: Data that failed validation
            
        Returns:
            Error message or None
        """
        return None
