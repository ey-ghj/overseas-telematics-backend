# 前端适配指南

## 概述

本文档说明如何将前端从 Mock 数据迁移到后端 API。

## API 端点对照表

| 功能 | Mock 数据 | API 端点 |
|------|-----------|----------|
| 总览 KPI | `mockDashboardData.kpiData` | `GET /api/v1/dashboard/overview` |
| 欧洲地图 | `mockDashboardData.mapData` | `GET /api/v1/dashboard/map?region=europe` |
| DAU 趋势 | `mockDashboardData.dauTrendData` | `GET /api/v1/dashboard/trends?metric=dau` |
| 激活趋势 | `mockDashboardData.activationTrendData` | `GET /api/v1/dashboard/trends?metric=activation` |
| 市场排名 | `mockDashboardData.marketRankingData` | `GET /api/v1/dashboard/market-ranking` |
| 告警列表 | `mockDashboardData.alertsData` | `GET /api/v1/dashboard/alerts` |
| 数据源状态 | - | `GET /api/v1/datasources` |

## 响应格式

所有 API 返回统一格式：

```typescript
interface ApiResponse<T> {
  code: number;        // 0 表示成功
  message: string;     // 状态消息
  data: T;            // 响应数据
  meta: {
    source: string;       // 数据来源
    updated_at: string;   // 更新时间
    is_stale: boolean;    // 数据是否过期
    trace_id: string;     // 追踪ID
    data_status: string;  // 数据状态: real/no_data/error
  };
}
```

## 迁移步骤

### 1. 更新 API 层

修改 `src/api/dashboard.ts`：

```typescript
// 之前 (返回 Mock)
export async function getDashboardKpi(scope: DashboardScope) {
  return mockDashboardData[scope].kpiData;
}

// 之后 (调用真实 API)
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

export async function getDashboardOverview() {
  const response = await fetch(`${API_BASE}/api/v1/dashboard/overview`);
  const result = await response.json();
  
  if (result.code !== 0) {
    throw new Error(result.message);
  }
  
  return {
    data: result.data,
    meta: result.meta,
  };
}
```

### 2. 更新类型定义

```typescript
// src/types/api.ts

export interface OverviewData {
  total_activation: number;
  oj_dau: number;
  ebro_dau: number;
  peak_online: number;
  peak_online_time: string | null;
  active_market_count: number;
  open_issue_count: number;
  server_health_score: number;
  task_health_score: number;
  data_updated_at: string | null;
  data_status: 'real' | 'no_data' | 'stale';
}

export interface TrendDataPoint {
  date: string;
  value: number;
  market: string;
  brand: string;
  metric: string;
}

export interface MapCountryData {
  country_code: string;
  country_name: string;
  activation: number;
  dau: number;
  online: number;
  issue_count: number;
  health_score: number;
  data_status: string;
}

export interface AlertItem {
  id: number;
  level: 'critical' | 'important' | 'warning' | 'info';
  type: string;
  title: string;
  description: string | null;
  market: string | null;
  source_code: string | null;
  status: 'active' | 'resolved' | 'dismissed';
  first_seen_at: string;
  last_seen_at: string;
  occurrence_count: number;
}

export interface DataSourceStatus {
  code: string;
  name: string;
  type: string;
  status: string;
  is_enabled: boolean;
  is_real_data: boolean;
  last_success_at: string | null;
  last_failed_at: string | null;
  last_error_message: string | null;
  is_stale: boolean;
}
```

### 3. 更新组件

#### KPI 卡片组件

```vue
<!-- src/components/KpiCard.vue -->
<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { getDashboardOverview } from '@/api/dashboard';

const kpiData = ref(null);
const loading = ref(true);
const error = ref(null);
const lastUpdate = ref(null);
const isStale = ref(false);

const fetchKpi = async () => {
  try {
    loading.value = true;
    const result = await getDashboardOverview();
    kpiData.value = result.data;
    lastUpdate.value = result.meta.updated_at;
    isStale.value = result.meta.is_stale;
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  fetchKpi();
  
  // 定时刷新
  setInterval(fetchKpi, 30000); // 30秒
});
</script>
```

#### 地图组件

```vue
<!-- src/components/EuropeMapPanel.vue -->
<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { getMapData } from '@/api/dashboard';

const mapData = ref([]);

const fetchMapData = async () => {
  const result = await getMapData('europe');
  mapData.value = result.data;
};

onMounted(fetchMapData);
</script>
```

### 4. 处理数据状态

```typescript
// 根据 data_status 显示不同状态
const getDataStatusMessage = (status: string): string => {
  switch (status) {
    case 'no_data':
      return t('status.noData'); // 暂无数据
    case 'stale':
      return t('status.stale'); // 数据可能已过期
    case 'error':
      return t('status.error'); // 数据获取失败
    default:
      return '';
  }
};
```

### 5. 错误处理

```typescript
// src/api/client.ts
export class ApiError extends Error {
  constructor(public code: number, message: string) {
    super(message);
  }
}

export async function apiRequest<T>(url: string): Promise<T> {
  try {
    const response = await fetch(url);
    
    if (!response.ok) {
      throw new ApiError(response.status, `HTTP Error: ${response.status}`);
    }
    
    const result = await response.json();
    
    if (result.code !== 0) {
      throw new ApiError(result.code, result.message);
    }
    
    return result;
  } catch (e) {
    // 网络错误处理
    if (e instanceof TypeError) {
      throw new ApiError(0, 'Network error');
    }
    throw e;
  }
}
```

### 6. 环境配置

```env
# .env.development
VITE_API_BASE=http://localhost:8000

# .env.production
VITE_API_BASE=https://api.telematics.example.com
```

## 数据映射

### 旧格式 → 新格式

```typescript
// 旧 Mock 格式
const oldData = {
  totalActivation: 112486,
  ojDau: 85781,
  // ...
};

// 新 API 格式
const newData = {
  total_activation: 112486,
  oj_dau: 85781,
  // ...
};

// 映射函数
function mapKpiData(apiData: OverviewData) {
  return {
    totalActivation: apiData.total_activation,
    ojDau: apiData.oj_dau,
    ebroDau: apiData.ebro_dau,
    peakOnline: apiData.peak_online,
    peakOnlineTime: apiData.peak_online_time,
    activeMarketCount: apiData.active_market_count,
    lastUpdate: apiData.data_updated_at,
    dataStatus: apiData.data_status,
  };
}
```

## 调试

### 查看 API 响应

```typescript
// 开发环境打印 API 响应
if (import.meta.env.DEV) {
  console.log('API Response:', result);
}
```

### 使用 Swagger 文档

开发环境访问：http://localhost:8000/docs

## 注意事项

1. **数据状态检查**: 始终检查 `meta.data_status` 和 `meta.is_stale`
2. **错误边界**: 组件需要处理加载失败的情况
3. **缓存策略**: 使用浏览器缓存或前端状态管理减少请求
4. **超时处理**: 设置合理的请求超时时间
5. **取消请求**: 组件卸载时取消未完成的请求
