"""
Data source registry for managing data source adapters.
"""
from typing import Dict, List, Optional, Type
import logging

from app.datasources.base import BaseDataSource

logger = logging.getLogger(__name__)


class DataSourceRegistry:
    """
    Singleton registry for data source adapters.
    
    Manages registration, retrieval, and listing of data sources.
    """
    
    _instance = None
    _sources: Dict[str, BaseDataSource] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def register(self, source: BaseDataSource) -> None:
        """
        Register a data source adapter.
        
        Args:
            source: Data source adapter instance
            
        Raises:
            ValueError: If source with same code already exists
        """
        if source.source_code in self._sources:
            logger.warning(f"Overwriting existing data source: {source.source_code}")
        
        self._sources[source.source_code] = source
        logger.info(f"Registered data source: {source.source_code} ({source.source_name})")
    
    def unregister(self, source_code: str) -> bool:
        """
        Unregister a data source.
        
        Args:
            source_code: Code of data source to unregister
            
        Returns:
            True if unregistered, False if not found
        """
        if source_code in self._sources:
            del self._sources[source_code]
            logger.info(f"Unregistered data source: {source_code}")
            return True
        return False
    
    def get(self, source_code: str) -> Optional[BaseDataSource]:
        """
        Get a data source by code.
        
        Args:
            source_code: Data source code
            
        Returns:
            Data source adapter or None if not found
        """
        return self._sources.get(source_code)
    
    def list(self) -> List[BaseDataSource]:
        """
        List all registered data sources.
        
        Returns:
            List of data source adapters
        """
        return list(self._sources.values())
    
    def list_codes(self) -> List[str]:
        """
        List all registered data source codes.
        
        Returns:
            List of data source codes
        """
        return list(self._sources.keys())
    
    def list_by_type(self, source_type: str) -> List[BaseDataSource]:
        """
        List data sources by type.
        
        Args:
            source_type: Type to filter by (webhook/file/api/script/database)
            
        Returns:
            List of matching data source adapters
        """
        return [
            source for source in self._sources.values()
            if source.source_type == source_type
        ]
    
    def exists(self, source_code: str) -> bool:
        """
        Check if a data source is registered.
        
        Args:
            source_code: Data source code to check
            
        Returns:
            True if registered
        """
        return source_code in self._sources
    
    def clear(self) -> None:
        """Clear all registered data sources."""
        self._sources.clear()
        logger.info("Cleared all data sources from registry")


# Global registry instance
registry = DataSourceRegistry()
