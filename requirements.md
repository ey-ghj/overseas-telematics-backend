# 海外车联网运维看板后端 - 需求文档

## 1. 项目概述

### 1.1 项目名称
`overseas-telematics-backend` (海外车联网运维看板后端服务)

### 1.2 项目定位
海外车联网运维看板的数据汇聚、缓存、标准化、聚合和API输出服务。

### 1.3 项目目标
将当前分散、混乱的API和JSON文件数据，统一改造成一个可长期扩展的后端数据服务，支持现有海外车联网运维大屏前端展示。

## 2. 项目背景

### 2.1 当前状态
- 前端Vue3展示页已存在
- Harbor推送数据已可用，但缺少统一管理
- API接口零散，缺乏统一规范
- 前端部分数据依赖静态示例或临时JSON
- 华为云mock数据必须停用

### 2.2 核心需求
1. 统一数据接入层
2. 标准化指标管理
3. 统一API输出
4. 支持后续扩展

## 3. 功能需求

### 3.1 核心功能模块

#### 3.1.1 数据采集层 (Data Collector)
- Harbor数据源接入（文件读取 + Webhook接收）
- 服务器巡检数据接入
- 定时任务状态接入
- 日志告警接入
- 用户反馈/工单数据接入
- WAF/短信接口状态接入

#### 3.1.2 数据存储层 (Data Storage)
- 原始数据存储 (raw_payload)
- 标准化指标存储 (metric_snapshot)
- 缓存数据存储 (dashboard_cache)
- 告警事件存储 (alert_event)
- 配置数据存储 (system_config)

#### 3.1.3 数据处理层 (Data Processing)
- 数据标准化处理
- 指标计算聚合
- 缓存刷新管理
- 数据质量检查
- 告警规则匹配

#### 3.1.4 API输出层 (API Layer)
- Dashboard总览API
- 趋势数据API
- 地图数据API
- 市场排名API
- 告警数据API
- 服务器巡检API
- 任务状态API
- 数据源状态API
- 健康检查API

### 3.2 数据源需求

#### 3.2.1 Harbor数据源
**数据来源：**
- 文件：`/data01/data/harbor/latest.json`
- Webhook：`POST /api/collector/harbor`

**数据字段：**
- OJ累计激活量 (oj_total_activation)
- OJ DAU (oj_dau)
- EBRO DAU (ebro_dau)
- OJ峰值在线数 (oj_peak_online)
- OJ峰值时间 (oj_peak_time)
- 数据接收时间 (receive_time)
- 数据来源 (source)

**接入要求：**
- 支持Token校验
- 支持数据校验
- 原始数据入库
- 标准化指标转换

#### 3.2.2 服务器巡检数据源
- CPU使用率
- 内存使用率
- 磁盘使用率
- 负载均衡
- 服务状态
- 端口状态

#### 3.2.3 定时任务状态数据源
- 任务名称
- 任务类型
- 执行状态
- 执行时间
- 错误信息

#### 3.2.4 其他数据源（V1.1/V1.2）
- 用户反馈/工单数据
- WAF/短信接口状态
- TSP数据
- APP状态数据
- TBOX数据

### 3.3 API需求

#### 3.3.1 统一响应格式
```json
{
  "code": 0,
  "message": "success",
  "data": {},
  "meta": {
    "source": "harbor",
    "updated_at": "2026-06-08 16:32:28",
    "is_stale": false,
    "trace_id": "xxx",
    "data_status": "real",
    "data_version": "v1"
  }
}
```

#### 3.3.2 Dashboard API列表

**总览接口：**
- `GET /api/v1/dashboard/overview` - 看板总览数据

**趋势接口：**
- `GET /api/v1/dashboard/trends?metric=dau&market=EU&days=7` - 趋势数据

**地图接口：**
- `GET /api/v1/dashboard/map?region=europe` - 欧洲地图数据

**排名接口：**
- `GET /api/v1/dashboard/market-ranking` - 市场排名

**告警接口：**
- `GET /api/v1/dashboard/alerts` - 告警列表

**服务器接口：**
- `GET /api/v1/dashboard/servers` - 服务器巡检状态

**任务接口：**
- `GET /api/v1/dashboard/tasks` - 任务执行状态

**数据源接口：**
- `GET /api/v1/dashboard/datasources` - 数据源状态

**健康检查：**
- `GET /api/health` - 服务健康状态

**调试接口：**
- `GET /api/debug/raw/latest` - 最新原始数据
- `GET /api/debug/raw/{source_code}` - 指定数据源原始数据
- `GET /api/debug/cache/{cache_key}` - 缓存数据

#### 3.3.3 Collector API列表
- `POST /api/collector/harbor` - Harbor Webhook接收

### 3.4 数据质量需求

#### 3.4.1 必填字段检查
- Harbor数据必须包含：source, type, send_time, data
- data必须包含：oj_total_activation, oj_dau, ebro_dau

#### 3.4.2 数值异常检查
- DAU突然为0
- 累计激活量小于上一条记录
- 峰值在线数为负数
- 时间戳异常
- 数据超过30分钟未更新

#### 3.4.3 数据过期检查
- 数据源超时标记为stale
- 前端展示过期状态

### 3.5 定时任务需求

#### 3.5.1 Harbor数据采集
- 频率：每5分钟
- 动作：读取latest.json，保存raw_payload，转换metric_snapshot，更新dashboard_cache

#### 3.5.2 Dashboard Cache刷新
- 频率：每1分钟或数据更新触发
- 动作：重新计算overview、trends、alerts、map

#### 3.5.3 数据源健康检查
- 频率：每5分钟
- 动作：检查数据源超时、失败原因、stale数据

### 3.6 前端适配需求

前端组件与API对应关系：
- KPI卡片 → `/api/v1/dashboard/overview`
- 健康度仪表盘 → `/api/v1/dashboard/overview`
- 欧洲地图 → `/api/v1/dashboard/map?region=europe`
- 激活趋势 → `/api/v1/dashboard/trends?metric=activation`
- DAU趋势 → `/api/v1/dashboard/trends?metric=dau`
- 在线趋势 → `/api/v1/dashboard/trends?metric=online`
- 市场排名 → `/api/v1/dashboard/market-ranking`
- 告警卡片 → `/api/v1/dashboard/alerts`
- 服务器巡检 → `/api/v1/dashboard/servers`
- 任务状态 → `/api/v1/dashboard/tasks`

## 4. 非功能需求

### 4.1 性能需求
- API响应时间 < 200ms (P95)
- 支持并发请求
- 缓存机制优化

### 4.2 可用性需求
- 服务可用性 99.5%
- 数据源降级展示
- 错误恢复机制

### 4.3 安全需求
- Token不硬编码
- Token校验机制
- 生产环境禁用mock数据
- 生产环境禁用debug API
- 日志不打印完整Token

### 4.4 可扩展性需求
- 数据源可插拔
- 指标模型统一
- API版本管理
- 配置驱动
- 真实数据优先
- 可追溯链路

### 4.5 部署需求
- 支持Linux服务器部署
- 支持systemd
- 支持PM2
- 支持Nginx反代
- 支持环境变量配置
- 支持日志文件落盘
- 支持健康检查接口

## 5. 约束条件

### 5.1 真实数据约束
**禁止：**
- 使用mock数据冒充正式数据
- 使用随机数生成运营指标
- 使用写死的华为云资源数据
- 使用静态示例数据展示为真实状态
- 在生产环境启用mock source

**要求：**
- 无真实数据时返回：no_data, disabled, stale, unavailable
- 不编造数据

### 5.2 前端适配约束
- 现有Vue3前端展示页尽量不大改
- 后端需要主动适配现有前端组件
- 前端只需替换静态数据为API请求

### 5.3 安全约束
**禁止硬编码：**
- Token
- 密码
- 数据库密码
- 服务器IP密钥
- 第三方API密钥

**要求：**
- 所有敏感配置通过环境变量或配置文件加载

### 5.4 部署约束
- 必须支持Linux服务器部署
- 必须支持生产环境配置

## 6. 技术栈要求

### 6.1 推荐技术栈
- Python FastAPI
- PostgreSQL (生产) / SQLite (开发)
- SQLAlchemy
- Alembic
- APScheduler
- Pydantic
- Uvicorn / Gunicorn
- OpenAPI / Swagger

### 6.2 数据库要求
- 生产环境优先PostgreSQL
- 开发环境可用SQLite
- 支持数据库迁移

## 7. 版本规划

### 7.1 V1.0 (MVP)
**范围：**
1. FastAPI后端框架
2. 数据库连接
3. 基础表结构
4. Harbor latest.json读取
5. Harbor Webhook接收
6. raw_payload入库
7. metric_snapshot标准化
8. dashboard_cache聚合
9. overview API
10. trends API
11. alerts API
12. datasources API
13. health API
14. OpenAPI文档
15. 基础日志
16. 生产环境禁用mock数据

### 7.2 V1.1
**范围：**
1. 服务器巡检数据接入
2. 任务状态接入
3. stale数据识别
4. API请求日志
5. 数据质量告警
6. Nginx反代部署文档
7. systemd启动配置
8. 前端接口替换说明

### 7.3 V1.2
**范围：**
1. 用户反馈/工单数据
2. UK/EU问题积压展示
3. WAF/短信接口状态
4. 管理后台接口
5. 数据源手动刷新
6. 告警规则配置
7. 数据源启停配置

## 8. 验收标准

### 8.1 功能验收
- [ ] 后端服务可以正常启动
- [ ] `/api/health` 返回正常
- [ ] 可以读取Harbor latest.json
- [ ] 可以通过Webhook接收Harbor数据
- [ ] 每次接收的数据都会写入raw_payload
- [ ] 指标会写入metric_snapshot
- [ ] 看板数据会写入dashboard_cache
- [ ] 前端可以通过API获取overview、trends、alerts、datasources
- [ ] 无真实数据时不会返回假数据
- [ ] 华为云mock数据不出现在正式API中

### 8.2 数据验收
- [ ] OJ累计激活量解析正确
- [ ] OJ DAU解析正确
- [ ] EBRO DAU解析正确
- [ ] OJ峰值在线数解析正确
- [ ] OJ峰值时间解析正确
- [ ] 数据接收时间解析正确
- [ ] 数据来源解析正确

### 8.3 安全验收
- [ ] Token不硬编码
- [ ] Token校验失败时拒绝写入
- [ ] 生产环境debug API默认关闭
- [ ] 生产环境mock数据默认关闭
- [ ] 日志中不打印完整Token

### 8.4 前端适配验收
- [ ] KPI卡片从API获取数据
- [ ] 趋势图从API获取数据
- [ ] 告警卡片从API获取数据
- [ ] 数据源状态从API获取数据
- [ ] 不再依赖前端写死的核心运营数据

### 8.5 扩展性验收
- [ ] 新增数据源时不需要修改Dashboard API核心结构
- [ ] 新增市场时不需要修改数据库主结构
- [ ] 新增品牌时不需要修改已有API
- [ ] 新增指标时可以通过metric_definition承载
- [ ] 新增告警规则时可以通过alert_rule配置
- [ ] 新增前端模块时可以新增cache_key和API group
- [ ] 关闭某个数据源时前端不会报错
- [ ] 数据源异常时已有历史数据仍可展示
- [ ] 所有指标都能追溯到raw_payload
- [ ] 生产环境不会出现mock数据

## 9. 交付物

### 9.1 代码交付
- 完整的FastAPI项目代码
- 数据库迁移脚本
- 配置文件示例

### 9.2 文档交付
- README.md
- API文档 (OpenAPI/Swagger)
- 部署文档
- 配置说明
- 前端适配指南

### 9.3 配置交付
- .env.example
- systemd配置示例
- Nginx反代配置示例

---

**文档版本：** v1.0  
**创建时间：** 2026-06-09  
**最后更新：** 2026-06-09
