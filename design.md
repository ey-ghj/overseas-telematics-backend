# 海外车联网运维看板后端 - 设计文档

## 1. 系统架构设计

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                     前端 Vue3 应用                        │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/REST API
┌─────────────────────┴───────────────────────────────────┐
│                   API Gateway Layer                      │
│  ┌──────────┬──────────┬──────────┬──────────┐         │
│  │Dashboard │Collector │Debug     │Health    │         │
│  └──────────┴──────────┴──────────┴──────────┘         │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────┐
│                   Service Layer                          │
│  ┌──────────┬──────────┬──────────┬──────────┐         │
│  │Dashboard │Metric    │Alert     │DataSource│         │
│  │Service   │Service   │Service   │Service   │         │
│  └──────────┴──────────┴──────────┴──────────┘         │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────┐
│                Data Processing Layer                     │
│  ┌──────────┬──────────┬──────────┬──────────┐         │
│  │Parser    │Normalizer│Calculator│Cache     │         │
│  │          │          │          │Manager   │         │
│  └──────────┴──────────┴──────────┴──────────┘         │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────┐
│              Data Source Adapter Layer                   │
│  ┌──────────┬──────────┬──────────┬──────────┐         │
│  │Harbor    │Server    │Task      │Feedback  │         │
│  │Adapter   │Check     │Status    │          │         │
│  └──────────┴──────────┴──────────┴──────────┘         │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────┐
│                   Database Layer                         │
│  ┌──────────┬──────────┬──────────┬──────────┐         │
│  │raw_      │metric_   │dashboard_│alert_    │         │
│  │payload   │snapshot  │cache     │event     │         │
│  └──────────┴──────────┴──────────┴──────────┘         │
└─────────────────────────────────────────────────────────┘
```

### 1.2 数据流架构

```
真实数据源
   │
   ├─ Harbor Push/Webhook
   ├─ Server Check Script
   ├─ Task Status API
   └─ Feedback System
   │
   ↓
数据采集层 (Collector)
   │ - 数据接收
   │ - Token校验
   │ - 格式校验
   │
   ↓
原始数据缓存 (Raw Payload)
   │ - 完整JSON存储
   │ - 可追溯
   │
   ↓
标准化处理 (Normalizer)
   │ - 字段映射
   │ - 类型转换
   │ - 数据清洗
   │
   ↓
指标快照 (Metric Snapshot)
   │ - 统一指标模型
   │ - 市场/品牌/区域维度
   │
   ↓
看板聚合缓存 (Dashboard Cache)
   │ - Overview聚合
   │ - Trends聚合
   │ - Map聚合
   │ - Alerts聚合
   │
   ↓
统一API (Dashboard API)
   │ - RESTful接口
   │ - 版本管理
   │ - Meta信息
   │
   ↓
前端展示 (Vue3 Dashboard)
```

## 2. 目录结构设计

```
overseas-telematics-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI应用入口
│   │
│   ├── api/                       # API层
│   │   ├── __init__.py
│   │   ├── v1/                    # API版本管理
│   │   │   ├── __init__.py
│   │   │   ├── router.py          # 路由聚合
│   │   │   ├── dashboard.py       # Dashboard API
│   │   │   ├── collector.py       # 数据收集API
│   │   │   ├── datasource.py      # 数据源API
│   │   │   └── health.py          # 健康检查API
│   │   └── dependencies.py        # API依赖注入
│   │
│   ├── core/                      # 核心模块
│   │   ├── __init__.py
│   │   ├── config.py              # 配置管理
│   │   ├── database.py            # 数据库连接
│   │   ├── security.py            # 安全模块
│   │   ├── logging.py             # 日志配置
│   │   ├── response.py            # 统一响应
│   │   └── exceptions.py          # 异常处理
│   │
│   ├── models/                    # 数据库模型
│   │   ├── __init__.py
│   │   ├── base.py                # 基础模型
│   │   ├── data_source.py         # 数据源模型
│   │   ├── raw_payload.py         # 原始数据模型
│   │   ├── metric_snapshot.py     # 指标快照模型
│   │   ├── dashboard_cache.py     # 看板缓存模型
│   │   ├── alert_event.py         # 告警事件模型
│   │   ├── metric_definition.py   # 指标定义模型
│   │   ├── market_definition.py   # 市场定义模型
│   │   └── brand_definition.py    # 品牌定义模型
│   │
│   ├── schemas/                   # Pydantic模式
│   │   ├── __init__.py
│   │   ├── base.py                # 基础模式
│   │   ├── dashboard.py           # Dashboard模式
│   │   ├── harbor.py              # Harbor数据模式
│   │   ├── metric.py              # 指标模式
│   │   └── response.py            # 响应模式
│   │
│   ├── datasources/               # 数据源适配器
│   │   ├── __init__.py
│   │   ├── base.py                # 数据源基类
│   │   ├── registry.py            # 数据源注册表
│   │   ├── harbor/                # Harbor数据源
│   │   │   ├── __init__.py
│   │   │   ├── adapter.py         # Harbor适配器
│   │   │   ├── parser.py          # Harbor解析器
│   │   │   └── validator.py       # Harbor校验器
│   │   ├── server_check/          # 服务器巡检数据源
│   │   │   ├── __init__.py
│   │   │   └── adapter.py
│   │   └── task_status/           # 任务状态数据源
│   │       ├── __init__.py
│   │       └── adapter.py
│   │
│   ├── services/                  # 业务服务层
│   │   ├── __init__.py
│   │   ├── dashboard_service.py   # Dashboard服务
│   │   ├── metric_service.py      # 指标服务
│   │   ├── cache_service.py       # 缓存服务
│   │   ├── alert_service.py       # 告警服务
│   │   └── datasource_service.py  # 数据源服务
│   │
│   ├── jobs/                      # 定时任务
│   │   ├── __init__.py
│   │   ├── scheduler.py           # 调度器
│   │   ├── collect_harbor_job.py  # Harbor采集任务
│   │   ├── refresh_cache_job.py   # 缓存刷新任务
│   │   └── health_check_job.py    # 健康检查任务
│   │
│   └── utils/                     # 工具函数
│       ├── __init__.py
│       ├── datetime_utils.py      # 时间工具
│       ├── json_utils.py          # JSON工具
│       └── trace_utils.py         # 追踪工具
│
├── migrations/                    # 数据库迁移
│   ├── versions/
│   └── env.py
│
├── tests/                         # 测试
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_api/
│   └── test_services/
│
├── scripts/                       # 脚本
│   ├── init_db.py                 # 数据库初始化
│   └── load_initial_data.py       # 加载初始数据
│
├── docs/                          # 文档
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── DATASOURCE_GUIDE.md
│
├── deploy/                        # 部署配置
│   ├── nginx.conf
│   ├── systemd.service
│   └── docker-compose.yml
│
├── .env.example                   # 环境变量示例
├── requirements.txt               # Python依赖
├── alembic.ini                    # Alembic配置
└── README.md                      # 项目说明
```

## 3. 核心设计模式

### 3.1 数据源适配器模式 (Adapter Pattern)

**目的：** 实现数据源可插拔，新增数据源时不需要修改核心代码。

**设计：**

```python
# app/datasources/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseDataSource(ABC):
    """数据源基类"""
    
    @property
    @abstractmethod
    def source_code(self) -> str:
        """数据源编码"""
        pass
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """数据源名称"""
        pass
    
    @property
    @abstractmethod
    def source_type(self) -> str:
        """数据源类型: webhook/file/api/script/database"""
        pass
    
    @abstractmethod
    def collect(self, *args, **kwargs) -> Dict[str, Any]:
        """数据采集方法"""
        pass
    
    @abstractmethod
    def validate(self, data: Dict[str, Any]) -> bool:
        """数据校验方法"""
        pass
    
    @abstractmethod
    def parse(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """数据解析方法"""
        pass
    
    @abstractmethod
    def normalize(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """数据标准化方法"""
        pass
    
    def health_check(self) -> Dict[str, Any]:
        """数据源健康检查"""
        return {
            "source_code": self.source_code,
            "status": "healthy",
            "last_check": datetime.now()
        }
```

**实现示例：**

```python
# app/datasources/harbor/adapter.py
from app.datasources.base import BaseDataSource

class HarborAdapter(BaseDataSource):
    @property
    def source_code(self) -> str:
        return "harbor"
    
    @property
    def source_name(self) -> str:
        return "Harbor Data Source"
    
    @property
    def source_type(self) -> str:
        return "webhook"
    
    def collect(self, file_path: str = None, webhook_data: dict = None):
        """采集Harbor数据"""
        if webhook_data:
            return webhook_data
        elif file_path:
            with open(file_path, 'r') as f:
                return json.load(f)
    
    def validate(self, data: dict) -> bool:
        """校验Harbor数据"""
        required_fields = ['source', 'type', 'send_time', 'data']
        if not all(field in data for field in required_fields):
            return False
        
        data_fields = ['oj_total_activation', 'oj_dau', 'ebro_dau']
        if not all(field in data['data'] for field in data_fields):
            return False
        
        return True
    
    def parse(self, raw_data: dict) -> list:
        """解析Harbor数据"""
        metrics = []
        
        # OJ累计激活量
        metrics.append({
            'metric_name': 'total_activation',
            'metric_value': raw_data['data']['oj_total_activation'],
            'brand': 'OJ',
            'market': 'EU'
        })
        
        # OJ DAU
        metrics.append({
            'metric_name': 'dau',
            'metric_value': raw_data['data']['oj_dau'],
            'brand': 'OJ',
            'market': 'EU'
        })
        
        # EBRO DAU
        metrics.append({
            'metric_name': 'dau',
            'metric_value': raw_data['data']['ebro_dau'],
            'brand': 'EBRO',
            'market': 'EU'
        })
        
        return metrics
    
    def normalize(self, parsed_data: dict) -> dict:
        """标准化指标"""
        return {
            'metric_name': parsed_data['metric_name'],
            'metric_value': parsed_data['metric_value'],
            'metric_unit': self._get_metric_unit(parsed_data['metric_name']),
            'market': parsed_data.get('market', 'EU'),
            'brand': parsed_data.get('brand', 'UNKNOWN'),
            'collected_at': datetime.now(),
            'source_code': self.source_code
        }
```

### 3.2 数据源注册机制

**目的：** 统一管理所有数据源，支持动态注册和查询。

**设计：**

```python
# app/datasources/registry.py
from typing import Dict, Type
from app.datasources.base import BaseDataSource

class DataSourceRegistry:
    """数据源注册表"""
    
    _instance = None
    _sources: Dict[str, BaseDataSource] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def register(cls, source: BaseDataSource):
        """注册数据源"""
        cls._sources[source.source_code] = source
    
    @classmethod
    def get(cls, source_code: str) -> Optional[BaseDataSource]:
        """获取数据源"""
        return cls._sources.get(source_code)
    
    @classmethod
    def list(cls) -> List[BaseDataSource]:
        """列出所有数据源"""
        return list(cls._sources.values())
    
    @classmethod
    def list_by_type(cls, source_type: str) -> List[BaseDataSource]:
        """按类型列出数据源"""
        return [s for s in cls._sources.values() if s.source_type == source_type]

# 注册数据源
registry = DataSourceRegistry()
registry.register(HarborAdapter())
registry.register(ServerCheckAdapter())
registry.register(TaskStatusAdapter())
```

### 3.3 指标标准化模型

**目的：** 统一所有数据源的指标格式，便于聚合和查询。

**数据库设计：**

```sql
-- 指标快照表
CREATE TABLE metric_snapshot (
    id SERIAL PRIMARY KEY,
    market VARCHAR(50) NOT NULL,
    region VARCHAR(50),
    country_code VARCHAR(10),
    country_name VARCHAR(100),
    brand VARCHAR(50) NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(20, 2) NOT NULL,
    metric_unit VARCHAR(20),
    collected_at TIMESTAMP NOT NULL,
    source_code VARCHAR(50) NOT NULL,
    raw_payload_id INTEGER REFERENCES raw_payload(id),
    is_stale BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_metric_name (metric_name),
    INDEX idx_market_brand (market, brand),
    INDEX idx_collected_at (collected_at),
    INDEX idx_source_code (source_code)
);

-- 指标定义表
CREATE TABLE metric_definition (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) UNIQUE NOT NULL,
    metric_display_name VARCHAR(200),
    metric_category VARCHAR(50),
    metric_unit VARCHAR(20),
    value_type VARCHAR(20),
    description TEXT,
    is_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 市场定义表
CREATE TABLE market_definition (
    id SERIAL PRIMARY KEY,
    market_code VARCHAR(20) UNIQUE NOT NULL,
    market_name VARCHAR(100),
    region VARCHAR(50),
    country_code VARCHAR(10),
    country_name VARCHAR(100),
    timezone VARCHAR(50),
    is_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 品牌定义表
CREATE TABLE brand_definition (
    id SERIAL PRIMARY KEY,
    brand_code VARCHAR(20) UNIQUE NOT NULL,
    brand_name VARCHAR(100),
    is_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.4 Dashboard Cache机制

**目的：** 预聚合看板数据，提高API响应速度。

**设计：**

```python
# app/services/cache_service.py
from typing import Dict, Any
import json
from datetime import datetime

class CacheService:
    """缓存服务"""
    
    CACHE_KEYS = [
        'dashboard_overview',
        'dashboard_trends_dau_7d',
        'dashboard_trends_activation_30d',
        'dashboard_map_europe',
        'dashboard_alerts_latest',
        'dashboard_servers_latest',
        'dashboard_tasks_latest',
        'dashboard_datasources_status'
    ]
    
    @staticmethod
    def get(cache_key: str) -> Optional[Dict[str, Any]]:
        """获取缓存"""
        # 从数据库或Redis获取
        pass
    
    @staticmethod
    def set(cache_key: str, data: Dict[str, Any], ttl: int = 300):
        """设置缓存"""
        # 存入数据库或Redis
        pass
    
    @staticmethod
    def refresh_all():
        """刷新所有缓存"""
        for key in CacheService.CACHE_KEYS:
            CacheService.refresh(key)
    
    @staticmethod
    def refresh(cache_key: str):
        """刷新指定缓存"""
        if cache_key == 'dashboard_overview':
            data = DashboardService.calculate_overview()
            CacheService.set(cache_key, data)
        elif cache_key == 'dashboard_trends_dau_7d':
            data = DashboardService.calculate_trends('dau', days=7)
            CacheService.set(cache_key, data)
        # ... 其他缓存
```

### 3.5 API版本管理

**目的：** 保证API向后兼容，支持平滑升级。

**设计：**

```python
# app/api/v1/router.py
from fastapi import APIRouter

api_router = APIRouter()

# 包含各个子路由
api_router.include_router(
    dashboard.router, 
    prefix="/dashboard", 
    tags=["dashboard"]
)
api_router.include_router(
    collector.router, 
    prefix="/collector", 
    tags=["collector"]
)

# app/main.py
from fastapi import FastAPI
from app.api.v1.router import api_router

app = FastAPI(
    title="Overseas Telematics Backend",
    version="1.0.0"
)

# 注册v1 API
app.include_router(api_router, prefix="/api/v1")
```

### 3.6 统一响应格式

**目的：** 保证所有API返回格式一致，便于前端处理。

**设计：**

```python
# app/core/response.py
from typing import Any, Optional
from datetime import datetime
from pydantic import BaseModel

class ResponseMeta(BaseModel):
    """响应元数据"""
    source: Optional[str] = None
    updated_at: Optional[str] = None
    is_stale: bool = False
    trace_id: Optional[str] = None
    data_status: str = "real"
    data_version: str = "v1"

class ApiResponse(BaseModel):
    """统一API响应"""
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None
    meta: ResponseMeta = ResponseMeta()

def success_response(
    data: Any, 
    source: str = None,
    updated_at: str = None,
    trace_id: str = None
) -> ApiResponse:
    """成功响应"""
    return ApiResponse(
        code=0,
        message="success",
        data=data,
        meta=ResponseMeta(
            source=source,
            updated_at=updated_at or datetime.now().isoformat(),
            trace_id=trace_id
        )
    )

def error_response(
    code: int, 
    message: str, 
    trace_id: str = None
) -> ApiResponse:
    """错误响应"""
    return ApiResponse(
        code=code,
        message=message,
        data=None,
        meta=ResponseMeta(trace_id=trace_id)
    )
```

## 4. 数据库设计详细

### 4.1 核心表结构

#### 4.1.1 data_source (数据源表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| code | VARCHAR(50) | 数据源编码 |
| name | VARCHAR(100) | 数据源名称 |
| source_type | VARCHAR(20) | 数据源类型 |
| status | VARCHAR(20) | 状态: real/disabled/testing/mock/unavailable |
| is_enabled | BOOLEAN | 是否启用 |
| is_real_data | BOOLEAN | 是否真实数据 |
| environment | VARCHAR(20) | 环境: production/staging/development |
| description | TEXT | 描述 |
| config_json | JSON | 配置信息 |
| last_success_at | TIMESTAMP | 最后成功时间 |
| last_failed_at | TIMESTAMP | 最后失败时间 |
| last_error_message | TEXT | 最后错误信息 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

#### 4.1.2 raw_payload (原始数据表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| source_code | VARCHAR(50) | 数据源编码 |
| source_type | VARCHAR(20) | 数据源类型 |
| payload_json | JSONB | 原始JSON数据 |
| source_ip | VARCHAR(50) | 来源IP |
| received_at | TIMESTAMP | 接收时间 |
| is_valid | BOOLEAN | 是否有效 |
| validation_error | TEXT | 校验错误 |
| trace_id | VARCHAR(100) | 追踪ID |
| created_at | TIMESTAMP | 创建时间 |

#### 4.1.3 metric_snapshot (指标快照表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| market | VARCHAR(50) | 市场 |
| region | VARCHAR(50) | 区域 |
| country_code | VARCHAR(10) | 国家代码 |
| country_name | VARCHAR(100) | 国家名称 |
| brand | VARCHAR(50) | 品牌 |
| metric_name | VARCHAR(100) | 指标名称 |
| metric_value | DECIMAL(20, 2) | 指标值 |
| metric_unit | VARCHAR(20) | 指标单位 |
| collected_at | TIMESTAMP | 采集时间 |
| source_code | VARCHAR(50) | 数据源编码 |
| raw_payload_id | INTEGER | 原始数据ID |
| is_stale | BOOLEAN | 是否过期 |
| created_at | TIMESTAMP | 创建时间 |

#### 4.1.4 dashboard_cache (看板缓存表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| cache_key | VARCHAR(100) | 缓存键 |
| cache_json | JSONB | 缓存数据 |
| updated_at | TIMESTAMP | 更新时间 |
| expires_at | TIMESTAMP | 过期时间 |
| is_stale | BOOLEAN | 是否过期 |
| source_summary | JSON | 数据源摘要 |
| created_at | TIMESTAMP | 创建时间 |

#### 4.1.5 alert_event (告警事件表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| alert_level | VARCHAR(20) | 告警级别: High/Medium/Low |
| alert_type | VARCHAR(50) | 告警类型 |
| title | VARCHAR(200) | 标题 |
| description | TEXT | 描述 |
| market | VARCHAR(50) | 市场 |
| source_code | VARCHAR(50) | 数据源编码 |
| status | VARCHAR(20) | 状态: active/resolved/dismissed |
| first_seen_at | TIMESTAMP | 首次发现时间 |
| last_seen_at | TIMESTAMP | 最后发现时间 |
| closed_at | TIMESTAMP | 关闭时间 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

## 5. API接口设计

### 5.1 Dashboard API

#### 5.1.1 GET /api/v1/dashboard/overview

**请求参数：** 无

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total_activation": 112486,
    "oj_dau": 85781,
    "ebro_dau": 5615,
    "peak_online": 21540,
    "peak_online_time": "2026-06-09 14:30:00",
    "active_market_count": 7,
    "open_issue_count": 58,
    "server_health_score": 95.5,
    "task_health_score": 98.7,
    "data_updated_at": "2026-06-09 16:32:28",
    "data_status": "real"
  },
  "meta": {
    "source": "harbor",
    "updated_at": "2026-06-09 16:32:28",
    "is_stale": false,
    "trace_id": "abc123",
    "data_status": "real",
    "data_version": "v1"
  }
}
```

#### 5.1.2 GET /api/v1/dashboard/trends

**请求参数：**
- metric: 指标名称 (dau/activation/online)
- market: 市场代码 (可选)
- brand: 品牌代码 (可选)
- days: 天数 (默认7)

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "date": "2026-06-03",
      "value": 82340,
      "market": "EU",
      "brand": "OJ",
      "metric": "dau"
    },
    {
      "date": "2026-06-04",
      "value": 84520,
      "market": "EU",
      "brand": "OJ",
      "metric": "dau"
    }
  ],
  "meta": {
    "source": "harbor",
    "updated_at": "2026-06-09 16:32:28",
    "is_stale": false,
    "trace_id": "def456",
    "data_status": "real",
    "data_version": "v1"
  }
}
```

#### 5.1.3 GET /api/v1/dashboard/map

**请求参数：**
- region: 区域 (europe)

**响应示例：**
```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "country_code": "UK",
      "country_name": "United Kingdom",
      "activation": 24860,
      "dau": 21300,
      "online": 4820,
      "issue_count": 21,
      "health_score": 85.5,
      "data_status": "real"
    }
  ],
  "meta": {
    "source": "harbor",
    "updated_at": "2026-06-09 16:32:28",
    "is_stale": false,
    "trace_id": "ghi789",
    "data_status": "real",
    "data_version": "v1"
  }
}
```

## 6. 安全设计

### 6.1 Token管理

```python
# app/core/security.py
import os
from functools import wraps

def verify_harbor_token(token: str) -> bool:
    """校验Harbor Token"""
    expected_token = os.getenv("HARBOR_TOKEN")
    if not expected_token:
        raise ValueError("HARBOR_TOKEN not configured")
    
    return token == expected_token

def require_token(f):
    """Token校验装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get("X-Harbor-Token")
        if not token or not verify_harbor_token(token):
            return error_response(401, "Invalid or missing token")
        return f(*args, **kwargs)
    return decorated_function
```

### 6.2 环境变量管理

```python
# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 应用配置
    APP_ENV: str = "development"
    APP_PORT: int = 8000
    APP_DEBUG: bool = False
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///./telematics.db"
    
    # Harbor配置
    HARBOR_TOKEN: str = ""
    HARBOR_LATEST_JSON_PATH: str = "/data01/data/harbor/latest.json"
    
    # 功能开关
    ENABLE_MOCK_DATA: bool = False
    ENABLE_DEBUG_API: bool = False
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    
    # CORS配置
    CORS_ALLOWED_ORIGINS: str = "*"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

## 7. 部署设计

### 7.1 Systemd服务

```ini
# /etc/systemd/system/telematics-backend.service
[Unit]
Description=Overseas Telematics Backend Service
After=network.target

[Service]
Type=simple
User=telematics
WorkingDirectory=/opt/telematics-backend
Environment="PATH=/opt/telematics-backend/venv/bin"
EnvironmentFile=/opt/telematics-backend/.env
ExecStart=/opt/telematics-backend/venv/bin/gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 7.2 Nginx反代

```nginx
# /etc/nginx/sites-available/telematics-backend
server {
    listen 80;
    server_name api.telematics.example.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # 健康检查
    location /api/health {
        proxy_pass http://127.0.0.1:8000/api/health;
        access_log off;
    }
}
```

---

**文档版本：** v1.0  
**创建时间：** 2026-06-09  
**最后更新：** 2026-06-09
