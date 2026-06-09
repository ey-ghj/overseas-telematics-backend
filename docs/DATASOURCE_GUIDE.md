# 数据源接入指南

## 概述

本文档说明如何新增自定义数据源适配器。

## 数据源类型

支持的数据源类型：

| 类型 | 说明 | 示例 |
|------|------|------|
| webhook | 接收外部推送 | Harbor Webhook |
| file | 读取文件 | JSON文件 |
| api | 调用外部API | REST API |
| script | 执行脚本 | Shell脚本 |
| database | 数据库查询 | PostgreSQL |

## 创建新数据源

### 1. 创建适配器文件

在 `app/datasources/` 下创建新目录：

```
app/datasources/
├── my_source/
│   ├── __init__.py
│   └── adapter.py
```

### 2. 实现适配器类

```python
# app/datasources/my_source/adapter.py
from typing import Dict, Any, List
from datetime import datetime
import logging

from app.datasources.base import BaseDataSource
from app.core.exceptions import DataSourceException

logger = logging.getLogger(__name__)


class MySourceAdapter(BaseDataSource):
    """My custom data source adapter."""
    
    @property
    def source_code(self) -> str:
        return "my_source"
    
    @property
    def source_name(self) -> str:
        return "My Data Source"
    
    @property
    def source_type(self) -> str:
        return "api"  # or webhook, file, script, database
    
    @property
    def description(self) -> str:
        return "Description of my data source"
    
    async def collect(self, *args, **kwargs) -> Dict[str, Any]:
        """
        Collect data from the source.
        
        Returns:
            Raw data dictionary
        """
        try:
            # Implement data collection logic
            # Example: call external API
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get("https://api.example.com/data")
                return response.json()
                
        except Exception as e:
            raise DataSourceException(
                source_code=self.source_code,
                message=f"Failed to collect data: {e}"
            )
    
    def validate(self, data: Dict[str, Any]) -> bool:
        """
        Validate collected data.
        
        Args:
            data: Raw data to validate
            
        Returns:
            True if valid
        """
        # Define required fields
        required_fields = ["timestamp", "metrics"]
        
        for field in required_fields:
            if field not in data:
                logger.warning(f"Missing required field: {field}")
                return False
        
        return True
    
    def get_validation_error(self, data: Dict[str, Any]) -> str:
        """Get detailed validation error."""
        required_fields = ["timestamp", "metrics"]
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return f"Missing required fields: {missing}"
        
        return None
    
    def parse(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse raw data into structured metrics.
        
        Returns:
            List of metric dictionaries
        """
        metrics = []
        
        # Example: parse metrics from raw data
        for item in raw_data.get("metrics", []):
            metrics.append({
                "metric_name": item.get("name"),
                "metric_value": float(item.get("value", 0)),
                "market": item.get("market", "EU"),
                "brand": item.get("brand", "UNKNOWN"),
                "collected_at": datetime.utcnow(),
            })
        
        return metrics
    
    def normalize(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize parsed data to standard format.
        """
        return {
            "metric_name": parsed_data["metric_name"],
            "metric_value": parsed_data["metric_value"],
            "metric_unit": self._get_unit(parsed_data["metric_name"]),
            "market": parsed_data.get("market", "EU"),
            "brand": parsed_data.get("brand", "UNKNOWN"),
            "collected_at": parsed_data.get("collected_at", datetime.utcnow()),
            "source_code": self.source_code,
        }
    
    def _get_unit(self, metric_name: str) -> str:
        """Get unit for metric."""
        units = {
            "activation": "count",
            "dau": "count",
            "online": "count",
        }
        return units.get(metric_name, "count")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check data source health."""
        try:
            # Implement health check
            data = await self.collect()
            return {
                "source_code": self.source_code,
                "status": "healthy",
                "last_check": datetime.utcnow(),
            }
        except Exception as e:
            return {
                "source_code": self.source_code,
                "status": "unhealthy",
                "last_check": datetime.utcnow(),
                "message": str(e),
            }
```

### 3. 注册数据源

在 `app/main.py` 中注册：

```python
from app.datasources.my_source.adapter import MySourceAdapter

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ... existing code ...
    
    # Register data sources
    from app.datasources.registry import DataSourceRegistry
    registry = DataSourceRegistry()
    registry.register(HarborAdapter())
    registry.register(MySourceAdapter())  # Add your adapter
    
    # ... rest of code ...
```

### 4. 创建收集接口 (Webhook类型)

如果是 Webhook 类型，添加 API 端点：

```python
# app/api/v1/collector.py

@router.post("/my-source")
async def receive_my_source_webhook(
    request: Request,
    db: AsyncSession = Depends(get_async_session),
    x_auth_token: str = Header(default=None),
):
    """Receive data from my source via webhook."""
    # Get adapter
    adapter = registry.get("my_source")
    if not adapter:
        raise ValidationException(message="Data source not registered")
    
    # Get payload
    raw_body = await request.body()
    payload = json.loads(raw_body)
    
    # Validate
    if not adapter.validate(payload):
        raise ValidationException(message="Validation failed")
    
    # Process and save
    # ... implementation ...
```

### 5. 创建定时任务 (File/API类型)

如果是定时采集类型：

```python
# app/jobs/collect_my_source_job.py

async def collect_my_source_data():
    """Collect data from my source."""
    async with async_session_factory() as db:
        try:
            adapter = registry.get("my_source")
            raw_data = await adapter.collect()
            
            # Validate, parse, save...
            
        except Exception as e:
            logger.error(f"Failed: {e}")
```

然后在 `app/jobs/scheduler.py` 中添加：

```python
from app.jobs.collect_my_source_job import collect_my_source_data

# Add job
sched.add_job(
    collect_my_source_data,
    trigger=IntervalTrigger(minutes=5),
    id='collect_my_source',
    name='Collect My Source Data',
    replace_existing=True,
)
```

## 配置管理

### 环境变量

在 `.env` 中添加：

```ini
# My Source Configuration
MY_SOURCE_API_URL=https://api.example.com
MY_SOURCE_API_KEY=your-api-key
MY_SOURCE_ENABLED=true
```

### 配置类

更新 `app/core/config.py`：

```python
class Settings(BaseSettings):
    # ... existing settings ...
    
    # My Source
    MY_SOURCE_API_URL: str = ""
    MY_SOURCE_API_KEY: str = ""
    MY_SOURCE_ENABLED: bool = True
```

## 测试

### 单元测试

```python
# tests/test_datasources/test_my_source.py

import pytest
from app.datasources.my_source.adapter import MySourceAdapter

@pytest.mark.asyncio
async def test_collect():
    adapter = MySourceAdapter()
    data = await adapter.collect()
    assert data is not None

def test_validate():
    adapter = MySourceAdapter()
    valid_data = {"timestamp": "2024-01-01", "metrics": []}
    assert adapter.validate(valid_data) is True

def test_parse():
    adapter = MySourceAdapter()
    raw_data = {
        "metrics": [
            {"name": "dau", "value": 100, "market": "EU"}
        ]
    }
    parsed = adapter.parse(raw_data)
    assert len(parsed) == 1
    assert parsed[0]["metric_name"] == "dau"
```

### 集成测试

```bash
# 测试 Webhook
curl -X POST http://localhost:8000/api/v1/collector/my-source \
  -H "Content-Type: application/json" \
  -H "X-Auth-Token: test-token" \
  -d '{"timestamp": "2024-01-01", "metrics": [{"name": "dau", "value": 100}]}'
```

## 最佳实践

1. **错误处理**: 始终使用 `DataSourceException` 抛出错误
2. **日志记录**: 在关键步骤添加日志
3. **数据验证**: 严格验证输入数据
4. **幂等性**: 确保重复调用不会产生副作用
5. **超时处理**: 为外部调用设置合理超时
