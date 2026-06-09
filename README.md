# 海外车联网运维看板后端服务

Overseas Telematics Backend Service

## 项目简介

海外车联网运维看板后端服务，负责数据汇聚、缓存、标准化、聚合和API输出。

### 核心功能

- Harbor 数据源接入（Webhook + 文件读取）
- 数据标准化处理
- 看板缓存聚合
- Dashboard API 输出
- 数据质量检查和告警

### 技术栈

- Python 3.11+
- FastAPI
- SQLAlchemy (异步支持)
- PostgreSQL / SQLite
- APScheduler
- Pydantic

## 快速开始

### 环境要求

- Python 3.11+
- PostgreSQL 15+ (生产环境)
- SQLite (开发环境)

### 安装步骤

1. 克隆项目
```bash
git clone <repository-url>
cd overseas-telematics-backend
```

2. 创建虚拟环境
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

3. 安装依赖
```bash
pip install -r requirements.txt
```

4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，填写必要配置
```

5. 启动服务
```bash
# 开发模式
python -m app.main

# 或使用 uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 配置说明

主要配置项：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| APP_ENV | 运行环境 | development |
| DATABASE_URL | 数据库连接 | sqlite+aiosqlite:///./telematics.db |
| HARBOR_TOKEN | Harbor Token | - |
| HARBOR_LATEST_JSON_PATH | Harbor数据文件路径 | /data01/data/harbor/latest.json |
| ENABLE_MOCK_DATA | 启用Mock数据 | false |
| ENABLE_DEBUG_API | 启用Debug API | true |

## API 文档

启动服务后访问：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 主要接口

#### 健康检查

```
GET /api/health
```

#### Dashboard 总览

```
GET /api/v1/dashboard/overview
```

#### 趋势数据

```
GET /api/v1/dashboard/trends?metric=dau&days=7
```

#### 地图数据

```
GET /api/v1/dashboard/map?region=europe
```

#### 市场排名

```
GET /api/v1/dashboard/market-ranking
```

#### 告警列表

```
GET /api/v1/dashboard/alerts
```

#### 数据源状态

```
GET /api/v1/datasources
```

#### Harbor Webhook

```
POST /api/v1/collector/harbor
Header: X-Harbor-Token: <token>
Body: JSON payload
```

## 项目结构

```
overseas-telematics-backend/
├── app/
│   ├── api/              # API 路由
│   │   └── v1/           # API v1
│   ├── core/             # 核心模块
│   │   ├── config.py     # 配置管理
│   │   ├── database.py   # 数据库连接
│   │   ├── response.py   # 统一响应
│   │   └── exceptions.py # 异常处理
│   ├── datasources/      # 数据源适配器
│   │   ├── base.py       # 数据源基类
│   │   ├── registry.py   # 数据源注册表
│   │   └── harbor/       # Harbor 数据源
│   ├── models/           # 数据库模型
│   ├── schemas/          # Pydantic 模式
│   ├── services/         # 业务服务
│   ├── jobs/             # 定时任务
│   └── main.py           # 应用入口
├── docs/                 # 文档
├── deploy/               # 部署配置
├── requirements.txt      # Python 依赖
└── README.md             # 项目说明
```

## 数据源接入

### Harbor 数据源

支持两种接入方式：

1. **Webhook 接收**
   - 端点: `POST /api/v1/collector/harbor`
   - Header: `X-Harbor-Token: <token>`
   - 自动校验、入库、标准化

2. **文件读取**
   - 定时读取 `latest.json`
   - 支持自定义路径

### 新增数据源

1. 创建适配器类继承 `BaseDataSource`
2. 实现必需方法
3. 在 `app/datasources/` 创建目录
4. 注册到 `DataSourceRegistry`

## 部署

### Docker 部署

```bash
docker build -t telematics-backend .
docker run -p 8000:8000 telematics-backend
```

### Systemd 服务

```bash
# 复制配置文件
sudo cp deploy/telematics-backend.service /etc/systemd/system/

# 启动服务
sudo systemctl daemon-reload
sudo systemctl enable telematics-backend
sudo systemctl start telematics-backend
```

### Nginx 反代

参考 `deploy/nginx.conf`

## 开发指南

### 代码规范

- 使用 Black 格式化
- 使用 Flake8 检查
- 遵循 PEP 8

### 测试

```bash
pytest tests/ -v --cov=app
```

## 版本历史

### v1.0.0 (2026-06-09)

- 初始版本
- Harbor 数据源接入
- Dashboard API
- 数据标准化
- 缓存机制

## License

MIT License
