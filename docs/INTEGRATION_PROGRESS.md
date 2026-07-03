# 前后端联调进度记录（方案 A）

> 目标：让前端 `overseas-telematics-dashboard` 真实请求后端 `overseas-telematics-backend`，
> 不再用前端自带的静态 mock 强转。采用方案 A：后端补一个兼容前端的聚合接口
> `GET /api/v1/dashboard/{scope}`，返回前端 `DashboardData` 所需的 camelCase 结构；
> 缺失数据块给稳定可解释的兜底。

最后更新：2026-06-13

---

## 一、已完成（后端，已验证通过）

### 1. 新增聚合接口 `GET /api/v1/dashboard/{scope}`
- scope 取值：`global` / `uk` / `europe`
- 返回完整 `DashboardData`（camelCase），字段与前端 `src/types/dashboard.ts` 对齐：
  `scope, kpi, marketRanking, onlineTrend, activationTrend, dauTrend,
  taskHealth, issueClosure, issueType, alerts, mapData`
- 有真实数据时从 DB 叠加（KPI 指标、活跃告警），无数据时返回稳定兜底，
  并在 `meta.data_status` 标记 `real` / `fallback`，绝不返回空导致前端炸页。
- 非法 scope 返回干净的错误响应（`data_status=error`），不抛 500。

### 2. 修复了 3 个会导致系统跑不起来的既有 bug
1. **`AlertEvent.metadata` 字段名非法**：`metadata` 是 SQLAlchemy Declarative 保留名，
   导致整个 app 无法 import。已将 Python 属性改名为 `alert_metadata`，DB 列名仍保留 `metadata`。
   同步更新了 `app/services/alert_service.py` 的调用。
2. **存在两个 `Base` 声明**：`app/core/database.py` 和 `app/models/base.py` 各自
   `declarative_base()`，导致 `create_all()` 实际不建任何模型表（"Tables created" 是假象）。
   已让 `database.py` 统一从 `app/models/base.py` 导入 `Base`。
3. **测试基础设施不可用**：缺少 pytest-asyncio 配置 + 弃用的 `event_loop` fixture +
   缺少 `greenlet` 依赖。已添加 `pytest.ini`（asyncio_mode=auto）、移除自定义
   `event_loop` fixture、把 `greenlet` 加入 requirements。

### 3. 验证结果
- 后端测试：`9 passed`（4 个原有 health 用例 + 5 个新增聚合接口用例）。
- 实跑：`python scripts/init_db.py` 建库成功；uvicorn 启动后
  `curl http://127.0.0.1:8000/api/v1/dashboard/global` 返回完整 camelCase 结构，
  `meta.data_status=fallback`（本地无真实采集数据时的预期）。

### 改动文件清单（后端）
| 文件 | 改动 |
|---|---|
| `app/services/dashboard_aggregate_service.py` | 新增。聚合 + 兜底逻辑 |
| `app/api/v1/dashboard.py` | 新增 `GET /{scope}` 路由（声明在最后，不影响已有显式路由）|
| `app/models/alert_event.py` | `metadata` → `alert_metadata`（保留 DB 列名）|
| `app/services/alert_service.py` | 调用处同步改名 |
| `app/core/database.py` | 统一使用 `app/models/base.py` 的 Base |
| `pytest.ini` | 新增。asyncio_mode=auto 等 |
| `tests/conftest.py` | 移除弃用的 event_loop fixture |
| `tests/test_api/test_dashboard_aggregate.py` | 新增。聚合接口契约测试 |
| `requirements.txt` | 新增 `greenlet==3.0.3` |

---

## 状态：联调已跑通 ✅（2026-06-13 更新）

- 后端测试 9/9 通过。
- 前端 `npm run build:check`（vue-tsc 类型检查 + vite 构建）通过。
- 全链路冒烟通过：浏览器 → vite(3000) → 代理 → 后端(8000)，
  `/api/v1/dashboard/{global,uk,europe}` 均返回正确的 camelCase 结构。
- 真实数据叠加验证通过：seed 指标+告警后 `meta.data_status` 由 `fallback` 翻转为 `real`，
  KPI/告警反映真实 DB 数据。

> Node 环境说明：命令沙箱访问不到本机 `/usr/bin/node`，改用 Homebrew 安装的
> node v26.4.0 + npm 11.17.0 完成前端安装与构建。你本机自己的 node 也可正常使用。

---

## 二、已完成（前端，配置改动，已 build 验证）

### 改动文件清单（前端）
| 文件 | 改动 |
|---|---|
| `.env.development` | 新增。`VITE_API_BASE_URL=/api/v1` |
| `.env.example` | `/api` → `/api/v1` |
| `vite.config.ts` | 新增 dev proxy：`/api` → `http://localhost:8000`（可用 `VITE_BACKEND_ORIGIN` 覆盖）|

说明：前端 `src/api/dashboard.ts` 本身**无需改动** —— 它已经请求 `/dashboard/{scope}`
并做 `payload?.data || payload` 解包，正好命中后端新接口；base path 通过上面的
env + proxy 修正到 `/api/v1`，浏览器请求 `/api/v1/dashboard/global` 经 vite 代理到后端。

---

## 三、待办（可选增强，非阻塞）

1. 浏览器里人工过一遍大屏（切换 Global/UK/Europe，确认 KPI/地图/趋势/告警渲染观感）。
2. `taskHealth` / `issueClosure` / `issueType` 目前纯兜底，后续接真实数据源。
3. 生产环境把 `.env.production` 的 `VITE_API_BASE_URL` 指向真实后端域名。
4. `scripts/seed_demo_data.py` 仅用于本地演示真实数据叠加，生产勿用。

---

## 四、如何启动联调（当前可用步骤）

### 后端
```bash
cd /Users/ahang/krio/overseas-telematics-backend
python3 -m venv .venv                 # 已创建
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/init_db.py   # 初始化 SQLite（telematics.db）
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 验证：curl http://127.0.0.1:8000/api/v1/dashboard/global
```

### 前端（待 node 环境就绪）
```bash
cd /Users/ahang/krio/overseas-telematics-dashboard
npm install
npm run dev        # http://localhost:3000，已配置代理转发 /api 到 8000
```

---

## 五、备注 / 取舍
- 兜底数据为去随机化的稳定值（与前端 mock 数值基本一致），保证刷新不抖动、页面好看。
- `taskHealth` / `issueClosure` / `issueType` 后端暂无对应数据源，目前纯兜底；
  后续若要真实化，需要在采集与指标层补充对应数据，再在聚合服务里叠加。
- 后端代码里 `datetime.utcnow()` 有弃用告警（全项目一致用法），本次未改以保持一致。
