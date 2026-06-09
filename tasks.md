# 海外车联网运维看板后端 - 任务文档

## 项目实施阶段

本文档将任务拆分为可执行的阶段性任务，每个阶段完成后进行验证再进入下一阶段。

---

## Phase 0: 项目初始化 ✅

### 任务清单

- [x] **0.1 创建项目目录结构**
  - 创建所有必需的目录
  - 创建`__init__.py`文件
  - 预估时间：15分钟
  - **完成时间：** 2026-06-09

- [x] **0.2 初始化Python项目**
  - 创建`requirements.txt`
  - 创建`.env.example`
  - 创建`.gitignore`
  - 预估时间：10分钟
  - **完成时间：** 2026-06-09

- [x] **0.3 配置开发环境**
  - 安装Python依赖
  - 配置环境变量
  - 预估时间：20分钟
  - **完成时间：** 2026-06-09

**验收标准：** ✅
- 目录结构完整
- Python依赖安装成功
- 环境变量配置完成

---

## Phase 1: 项目骨架

### 任务清单

- [ ] **1.1 创建FastAPI应用入口**
  - 文件：`app/main.py`
  - 创建基础FastAPI应用
  - 配置CORS
  - 配置异常处理
  - 预估时间：30分钟

- [ ] **1.2 创建配置模块**
  - 文件：`app/core/config.py`
  - 使用Pydantic Settings管理配置
  - 支持环境变量加载
  - 预估时间：20分钟

- [ ] **1.3 创建数据库连接模块**
  - 文件：`app/core/database.py`
  - 配置SQLAlchemy引擎
  - 创建会话管理
  - 支持PostgreSQL和SQLite
  - 预估时间：30分钟

- [ ] **1.4 创建统一响应结构**
  - 文件：`app/core/response.py`
  - 定义`ApiResponse`模型
  - 定义`ResponseMeta`模型
  - 创建成功/错误响应函数
  - 预估时间：30分钟

- [ ] **1.5 创建日志配置模块**
  - 文件：`app/core/logging.py`
  - 配置结构化日志
  - 配置日志文件输出
  - 预估时间：20分钟

- [ ] **1.6 创建异常处理模块**
  - 文件：`app/core/exceptions.py`
  - 定义自定义异常类
  - 创建全局异常处理器
  - 预估时间：20分钟

- [ ] **1.7 创建健康检查接口**
  - 文件：`app/api/health.py`
  - 实现`GET /api/health`
  - 检查数据库连接
  - 返回服务状态
  - 预估时间：30分钟

**验收标准：**
- FastAPI应用可以启动
- `/api/health`返回正常
- 配置模块工作正常
- 日志输出正常

---

## Phase 2: 数据库模型

### 任务清单

- [ ] **2.1 创建基础模型类**
  - 文件：`app/models/base.py`
  - 定义公共字段：id, created_at, updated_at
  - 配置模型基类
  - 预估时间：15分钟

- [ ] **2.2 创建数据源模型**
  - 文件：`app/models/data_source.py`
  - 表：`data_source`
  - 字段：code, name, source_type, status, is_enabled, is_real_data等
  - 预估时间：30分钟

- [ ] **2.3 创建原始数据模型**
  - 文件：`app/models/raw_payload.py`
  - 表：`raw_payload`
  - 字段：source_code, source_type, payload_json, source_ip等
  - 预估时间：30分钟

- [ ] **2.4 创建指标快照模型**
  - 文件：`app/models/metric_snapshot.py`
  - 表：`metric_snapshot`
  - 字段：market, region, country_code, brand, metric_name, metric_value等
  - 预估时间：30分钟

- [ ] **2.5 创建看板缓存模型**
  - 文件：`app/models/dashboard_cache.py`
  - 表：`dashboard_cache`
  - 字段：cache_key, cache_json, updated_at, expires_at等
  - 预估时间：30分钟

- [ ] **2.6 创建告警事件模型**
  - 文件：`app/models/alert_event.py`
  - 表：`alert_event`
  - 字段：alert_level, alert_type, title, description, market等
  - 预估时间：30分钟

- [ ] **2.7 创建指标定义模型**
  - 文件：`app/models/metric_definition.py`
  - 表：`metric_definition`
  - 字段：metric_name, metric_display_name, metric_category等
  - 预估时间：30分钟

- [ ] **2.8 创建市场定义模型**
  - 文件：`app/models/market_definition.py`
  - 表：`market_definition`
  - 字段：market_code, market_name, region, country_code等
  - 预估时间：30分钟

- [ ] **2.9 创建品牌定义模型**
  - 文件：`app/models/brand_definition.py`
  - 表：`brand_definition`
  - 字段：brand_code, brand_name等
  - 预估时间：20分钟

- [ ] **2.10 创建API请求日志模型**
  - 文件：`app/models/api_request_log.py`
  - 表：`api_request_log`
  - 字段：path, method, status_code, duration_ms等
  - 预估时间：20分钟

- [ ] **2.11 配置Alembic迁移**
  - 初始化Alembic
  - 配置`alembic.ini`
  - 生成初始迁移文件
  - 预估时间：30分钟

**验收标准：**
- 所有模型定义完成
- 数据库表创建成功
- 迁移脚本工作正常

---

## Phase 3: Harbor数据接入

### 任务清单

- [ ] **3.1 创建数据源基类**
  - 文件：`app/datasources/base.py`
  - 定义`BaseDataSource`抽象类
  - 定义必需方法：collect, validate, parse, normalize
  - 预估时间：30分钟

- [ ] **3.2 创建数据源注册表**
  - 文件：`app/datasources/registry.py`
  - 实现`DataSourceRegistry`类
  - 支持数据源注册、查询、列表
  - 预估时间：30分钟

- [ ] **3.3 创建Harbor数据模式**
  - 文件：`app/schemas/harbor.py`
  - 定义`HarborPayload` Pydantic模型
  - 定义`HarborData`模型
  - 预估时间：30分钟

- [ ] **3.4 创建Harbor适配器**
  - 文件：`app/datasources/harbor/adapter.py`
  - 实现`HarborAdapter`类
  - 实现文件读取功能
  - 实现Webhook接收功能
  - 预估时间：60分钟

- [ ] **3.5 创建Harbor数据解析器**
  - 文件：`app/datasources/harbor/parser.py`
  - 解析OJ累计激活量
  - 解析OJ DAU
  - 解析EBRO DAU
  - 解析峰值在线数
  - 预估时间：45分钟

- [ ] **3.6 创建Harbor数据校验器**
  - 文件：`app/datasources/harbor/validator.py`
  - 校验必需字段
  - 校验数据类型
  - 校验数值范围
  - 预估时间：30分钟

- [ ] **3.7 创建Harbor Webhook接口**
  - 文件：`app/api/v1/collector.py`
  - 实现`POST /api/v1/collector/harbor`
  - 实现Token校验
  - 保存raw_payload
  - 转换metric_snapshot
  - 预估时间：60分钟

- [ ] **3.8 注册Harbor数据源**
  - 在启动时注册Harbor适配器
  - 在数据库创建数据源记录
  - 预估时间：15分钟

**验收标准：**
- Harbor适配器创建完成
- Webhook接口可以接收数据
- 数据保存到raw_payload
- 数据转换为metric_snapshot

---

## Phase 4: 指标标准化

### 任务清单

- [ ] **4.1 创建指标服务**
  - 文件：`app/services/metric_service.py`
  - 实现指标保存方法
  - 实现指标查询方法
  - 实现指标聚合方法
  - 预估时间：60分钟

- [ ] **4.2 实现指标标准化转换**
  - 将Harbor数据转换为标准指标
  - 保存到metric_snapshot表
  - 关联raw_payload_id
  - 预估时间：45分钟

- [ ] **4.3 创建初始指标定义**
  - 创建OJ累计激活量指标定义
  - 创建DAU指标定义
  - 创建峰值在线数指标定义
  - 预估时间：30分钟

- [ ] **4.4 创建初始市场定义**
  - 创建EU市场定义
  - 创建UK市场定义
  - 预估时间：20分钟

- [ ] **4.5 创建初始品牌定义**
  - 创建OJ品牌定义
  - 创建EBRO品牌定义
  - 预估时间：20分钟

**验收标准：**
- 指标标准化转换正常
- metric_snapshot表数据正确
- 指标可追溯到raw_payload

---

## Phase 5: Dashboard Cache机制

### 任务清单

- [ ] **5.1 创建缓存服务**
  - 文件：`app/services/cache_service.py`
  - 实现缓存获取方法
  - 实现缓存设置方法
  - 实现缓存刷新方法
  - 预估时间：60分钟

- [ ] **5.2 创建Dashboard服务**
  - 文件：`app/services/dashboard_service.py`
  - 实现overview聚合
  - 实现trends聚合
  - 实现map聚合
  - 实现alerts聚合
  - 预估时间：90分钟

- [ ] **5.3 实现Overview缓存**
  - 聚合KPI数据
  - 计算健康分数
  - 保存到dashboard_cache
  - 预估时间：45分钟

- [ ] **5.4 实现Trends缓存**
  - 聚合7天DAU趋势
  - 聚合30天激活趋势
  - 保存到dashboard_cache
  - 预估时间：45分钟

- [ ] **5.5 实现数据源状态缓存**
  - 聚合数据源状态
  - 计算stale状态
  - 保存到dashboard_cache
  - 预估时间：30分钟

**验收标准：**
- 缓存服务正常工作
- Dashboard聚合正确
- 缓存数据可查询

---

## Phase 6: Dashboard API

### 任务清单

- [ ] **6.1 创建API路由聚合**
  - 文件：`app/api/v1/router.py`
  - 聚合所有v1 API路由
  - 配置路由前缀
  - 预估时间：15分钟

- [ ] **6.2 创建Dashboard API**
  - 文件：`app/api/v1/dashboard.py`
  - 实现所有Dashboard接口
  - 预估时间：120分钟

- [ ] **6.3 实现Overview接口**
  - 路由：`GET /api/v1/dashboard/overview`
  - 从缓存获取数据
  - 返回统一响应格式
  - 预估时间：30分钟

- [ ] **6.4 实现Trends接口**
  - 路由：`GET /api/v1/dashboard/trends`
  - 支持指标参数
  - 支持市场参数
  - 支持天数参数
  - 预估时间：45分钟

- [ ] **6.5 实现Map接口**
  - 路由：`GET /api/v1/dashboard/map`
  - 支持区域参数
  - 返回国家维度数据
  - 预估时间：45分钟

- [ ] **6.6 实现市场排名接口**
  - 路由：`GET /api/v1/dashboard/market-ranking`
  - 支持指标排序
  - 支持数量限制
  - 预估时间：30分钟

- [ ] **6.7 实现告警接口**
  - 路由：`GET /api/v1/dashboard/alerts`
  - 返回告警列表
  - 支持级别过滤
  - 预估时间：30分钟

- [ ] **6.8 实现数据源状态接口**
  - 路由：`GET /api/v1/dashboard/datasources`
  - 返回数据源状态
  - 包含健康信息
  - 预估时间：30分钟

- [ ] **6.9 配置OpenAPI文档**
  - 配置Swagger UI
  - 添加API文档说明
  - 配置请求/响应模型
  - 预估时间：30分钟

**验收标准：**
- 所有Dashboard API实现完成
- API返回格式统一
- OpenAPI文档可访问

---

## Phase 7: 定时任务

### 任务清单

- [ ] **7.1 创建调度器配置**
  - 文件：`app/jobs/scheduler.py`
  - 配置APScheduler
  - 配置任务存储
  - 预估时间：30分钟

- [ ] **7.2 创建Harbor采集任务**
  - 文件：`app/jobs/collect_harbor_job.py`
  - 定时读取latest.json
  - 触发数据处理流程
  - 预估时间：45分钟

- [ ] **7.3 创建缓存刷新任务**
  - 文件：`app/jobs/refresh_cache_job.py`
  - 定时刷新所有缓存
  - 处理过期缓存
  - 预估时间：45分钟

- [ ] **7.4 创建数据源健康检查任务**
  - 文件：`app/jobs/health_check_job.py`
  - 检查数据源超时
  - 生成告警
  - 更新数据源状态
  - 预估时间：45分钟

- [ ] **7.5 集成调度器到应用**
  - 在应用启动时启动调度器
  - 在应用关闭时停止调度器
  - 预估时间：20分钟

**验收标准：**
- 调度器正常启动
- 定时任务按时执行
- 任务日志记录正常

---

## Phase 8: 数据质量和告警

### 任务清单

- [ ] **8.1 创建告警服务**
  - 文件：`app/services/alert_service.py`
  - 实现告警创建
  - 实现告警更新
  - 实现告警查询
  - 预估时间：60分钟

- [ ] **8.2 实现stale数据识别**
  - 检查数据过期时间
  - 标记stale状态
  - 生成告警
  - 预估时间：45分钟

- [ ] **8.3 实现字段缺失告警**
  - 检查必需字段
  - 生成告警事件
  - 预估时间：30分钟

- [ ] **8.4 实现数值异常告警**
  - 检查DAU为0
  - 检查激活量下降
  - 检查负数指标
  - 预估时间：45分钟

- [ ] **8.5 实现数据源超时告警**
  - 检查数据源最后更新时间
  - 超过阈值生成告警
  - 预估时间：30分钟

**验收标准：**
- 数据质量检查正常
- 告警生成正常
- 告警可查询

---

## Phase 9: 部署与文档

### 任务清单

- [ ] **9.1 创建环境变量示例**
  - 文件：`.env.example`
  - 包含所有配置项
  - 添加配置说明
  - 预估时间：15分钟

- [ ] **9.2 创建README文档**
  - 文件：`README.md`
  - 项目介绍
  - 安装说明
  - 运行说明
  - API文档链接
  - 预估时间：45分钟

- [ ] **9.3 创建部署文档**
  - 文件：`docs/DEPLOYMENT.md`
  - Linux部署步骤
  - Docker部署步骤
  - 预估时间：60分钟

- [ ] **9.4 创建Systemd配置示例**
  - 文件：`deploy/systemd.service`
  - 服务配置
  - 环境变量配置
  - 预估时间：20分钟

- [ ] **9.5 创建Nginx配置示例**
  - 文件：`deploy/nginx.conf`
  - 反向代理配置
  - SSL配置示例
  - 预估时间：20分钟

- [ ] **9.6 创建数据源接入指南**
  - 文件：`docs/DATASOURCE_GUIDE.md`
  - 如何新增数据源
  - 适配器开发指南
  - 预估时间：60分钟

- [ ] **9.7 创建前端适配说明**
  - 文件：`docs/FRONTEND_MIGRATION.md`
  - API接口对照表
  - 迁移步骤
  - 预估时间：45分钟

- [ ] **9.8 创建Docker配置**
  - 文件：`deploy/Dockerfile`
  - 文件：`deploy/docker-compose.yml`
  - 预估时间：45分钟

**验收标准：**
- 所有文档创建完成
- 部署配置文件可用
- 前端适配说明清晰

---

## Phase 10: 可拓展性基础建设

### 任务清单

- [ ] **10.1 完善数据源注册机制**
  - 实现数据源动态加载
  - 实现数据源状态管理
  - 实现数据源启停功能
  - 预估时间：60分钟

- [ ] **10.2 完善指标字典管理**
  - 实现指标定义CRUD
  - 实现指标分类管理
  - 预估时间：45分钟

- [ ] **10.3 完善市场品牌管理**
  - 实现市场定义CRUD
  - 实现品牌定义CRUD
  - 预估时间：45分钟

- [ ] **10.4 实现Mock/Real数据隔离**
  - 环境变量控制
  - 数据源状态标识
  - 生产环境强制检查
  - 预估时间：45分钟

- [ ] **10.5 实现数据追溯链路**
  - 保留raw_payload_id
  - 实现溯源查询
  - 预估时间：45分钟

- [ ] **10.6 创建调试接口**
  - 实现`GET /api/debug/raw/latest`
  - 实现`GET /api/debug/raw/{source_code}`
  - 实现`GET /api/debug/cache/{cache_key}`
  - 生产环境禁用逻辑
  - 预估时间：60分钟

- [ ] **10.7 编写扩展验收测试**
  - 测试新增数据源流程
  - 测试新增指标流程
  - 测试新增市场流程
  - 预估时间：60分钟

**验收标准：**
- 数据源可插拔
- 指标可扩展
- 市场可配置
- Mock/Real隔离
- 数据可追溯

---

## 验收总清单

### 功能验收
- [ ] 后端服务可以正常启动
- [ ] `/api/health` 返回正常
- [ ] 可以读取Harbor latest.json
- [ ] 可以通过Webhook接收Harbor数据
- [ ] 每次接收的数据都会写入raw_payload
- [ ] 指标会写入metric_snapshot
- [ ] 看板数据会写入dashboard_cache
- [ ] 前端可以通过API获取overview、trends、alerts、datasources
- [ ] 无真实数据时不会返回假数据
- [ ] 生产环境mock数据默认禁用

### 安全验收
- [ ] Token不硬编码
- [ ] Token校验失败时拒绝写入
- [ ] 生产环境debug API默认关闭
- [ ] 日志中不打印完整Token

### 扩展性验收
- [ ] 新增数据源时不需要修改Dashboard API核心结构
- [ ] 新增市场时不需要修改数据库主结构
- [ ] 新增品牌时不需要修改已有API
- [ ] 所有指标都能追溯到raw_payload
- [ ] 生产环境不会出现mock数据

---

**文档版本：** v1.0  
**创建时间：** 2026-06-09  
**最后更新：** 2026-06-09

**总预估时间：** 约 35-40 小时
