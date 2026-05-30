## 1. 架构设计

```mermaid
graph TB
    subgraph "前端层"
        A["React + D3.js 看板"]
    end
    subgraph "后端层 - Python FastAPI"
        B["API 路由层"]
        C["日志解析器模块"]
        D["关联分析引擎"]
        E["定时任务调度器"]
    end
    subgraph "数据层"
        F["SQLite 统一存储"]
    end
    subgraph "外部数据源"
        G["MySQL Slow Log 文件"]
        H["Redis Slowlog"]
        I["Elasticsearch 查询日志"]
    end
    E --> C
    C --> G
    C --> H
    C --> I
    C --> F
    E --> D
    D --> F
    B --> F
    B --> D
    A --> B
```

## 2. 技术说明

- 前端：React@18 + TypeScript + Vite + TailwindCSS + D3.js@7
- 前端初始化工具：vite-init (react-ts 模板)
- 后端：Python 3.11+ / FastAPI
- 数据库：SQLite（轻量统一存储，无需额外部署）
- 定时调度：APScheduler

## 3. 路由定义

| 路由 | 用途 |
|------|------|
| `/` | 仪表盘首页，慢查询概览统计 |
| `/topology` | 关系拓扑图页面 |
| `/detail/:id` | 慢查询详情页面 |

## 4. API 定义

### 4.1 数据源类型

```typescript
type DataSourceType = "mysql" | "redis" | "elasticsearch"

interface SlowQuery {
  id: string
  source: DataSourceType
  query_text: string
  execution_time_ms: number
  timestamp: string
  host: string
  database: string
  extra: Record<string, unknown>
}

interface CorrelationGroup {
  id: string
  queries: SlowQuery[]
  bottleneck_query_id: string
  total_time_ms: number
  correlation_reason: string
}

interface TopologyNode {
  id: string
  type: "app" | "mysql" | "redis" | "elasticsearch"
  label: string
  slow_query_count: number
  avg_time_ms: number
  max_time_ms: number
}

interface TopologyEdge {
  source: string
  target: string
  weight: number
  max_time_ms: number
  is_bottleneck: boolean
}

interface TopologyData {
  nodes: TopologyNode[]
  edges: TopologyEdge[]
  bottleneck_path: string[]
}

interface DashboardStats {
  mysql: { count: number; avg_ms: number; p99_ms: number }
  redis: { count: number; avg_ms: number; p99_ms: number }
  elasticsearch: { count: number; avg_ms: number; p99_ms: number }
}

interface TrendPoint {
  timestamp: string
  mysql_count: number
  redis_count: number
  es_count: number
}
```

### 4.2 接口列表

| 方法 | 路径 | 请求参数 | 响应 | 用途 |
|------|------|----------|------|------|
| GET | `/api/stats` | - | `DashboardStats` | 获取各数据源慢查询统计 |
| GET | `/api/trend` | `?hours=24` | `TrendPoint[]` | 获取慢查询趋势数据 |
| GET | `/api/queries` | `?source=&page=&limit=` | `{ items: SlowQuery[], total: number }` | 获取慢查询列表 |
| GET | `/api/queries/:id` | - | `SlowQuery` | 获取单条慢查询详情 |
| GET | `/api/topology` | - | `TopologyData` | 获取拓扑图数据 |
| GET | `/api/correlations` | `?page=&limit=` | `{ items: CorrelationGroup[], total: number }` | 获取关联分析结果 |
| POST | `/api/collect/trigger` | - | `{ status: string }` | 手动触发采集任务 |

## 5. 后端架构图

```mermaid
graph LR
    subgraph "FastAPI 应用"
        R["路由层 routes/"]
        S["服务层 services/"]
        P["解析器层 parsers/"]
        M["模型层 models/"]
    end
    R --> S
    S --> P
    S --> M
    P --> M
```

## 6. 数据模型

### 6.1 数据模型定义

```mermaid
erDiagram
    SlowQuery ||--o{ CorrelationMember : "belongs_to"
    CorrelationGroup ||--o{ CorrelationMember : "contains"

    SlowQuery {
        string id PK
        string source
        string query_text
        float execution_time_ms
        datetime timestamp
        string host
        string database
        string extra_json
    }

    CorrelationGroup {
        string id PK
        string bottleneck_query_id
        float total_time_ms
        string correlation_reason
        datetime created_at
    }

    CorrelationMember {
        string id PK
        string group_id FK
        string query_id FK
        int sequence
    }
```

### 6.2 数据定义语言

```sql
CREATE TABLE slow_queries (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL CHECK(source IN ('mysql', 'redis', 'elasticsearch')),
    query_text TEXT NOT NULL,
    execution_time_ms REAL NOT NULL,
    timestamp DATETIME NOT NULL,
    host TEXT NOT NULL DEFAULT '',
    database TEXT NOT NULL DEFAULT '',
    extra_json TEXT DEFAULT '{}',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_slow_queries_source ON slow_queries(source);
CREATE INDEX idx_slow_queries_timestamp ON slow_queries(timestamp);
CREATE INDEX idx_slow_queries_host ON slow_queries(host);

CREATE TABLE correlation_groups (
    id TEXT PRIMARY KEY,
    bottleneck_query_id TEXT,
    total_time_ms REAL NOT NULL,
    correlation_reason TEXT NOT NULL DEFAULT '',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE correlation_members (
    id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL REFERENCES correlation_groups(id),
    query_id TEXT NOT NULL REFERENCES slow_queries(id),
    sequence INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_correlation_members_group ON correlation_members(group_id);
CREATE INDEX idx_correlation_members_query ON correlation_members(query_id);
```

## 7. 项目目录结构

```
ao7/
├── backend/                    # Python 后端
│   ├── main.py                 # FastAPI 入口
│   ├── requirements.txt        # Python 依赖
│   ├── config.py               # 配置管理
│   ├── database.py             # 数据库连接和初始化
│   ├── models.py               # SQLAlchemy 数据模型
│   ├── parsers/                # 日志解析器
│   │   ├── __init__.py
│   │   ├── base.py             # 解析器基类
│   │   ├── mysql_parser.py     # MySQL slow log 解析器
│   │   ├── redis_parser.py     # Redis slowlog 解析器
│   │   └── es_parser.py        # Elasticsearch 查询日志解析器
│   ├── services/               # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── query_service.py    # 慢查询查询服务
│   │   ├── correlation_service.py  # 关联分析服务
│   │   └── topology_service.py # 拓扑图数据服务
│   ├── routes/                 # API 路由
│   │   ├── __init__.py
│   │   ├── stats.py            # 统计接口
│   │   ├── queries.py          # 慢查询 CRUD 接口
│   │   ├── topology.py         # 拓扑图接口
│   │   └── collect.py          # 采集触发接口
│   ├── scheduler.py            # APScheduler 定时任务
│   └── seed.py                 # 模拟数据种子
├── src/                        # React 前端
│   ├── components/             # 通用组件
│   ├── pages/                  # 页面组件
│   ├── hooks/                  # 自定义 hooks
│   ├── utils/                  # 工具函数
│   └── App.tsx                 # 前端入口
├── package.json
├── vite.config.ts
├── tailwind.config.js
└── tsconfig.json
```
