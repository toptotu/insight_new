# AI 智能审计系统架构说明书

**文档版本**：v1.0  
**创建日期**：2026-04-09  
**关联文档**：AI_Audit_Design_Specification.md / Feature_Design_Specification.md  
**技术栈**：Python 3.11 · LangChain · OpenCode · FastAPI · React · Qdrant · PostgreSQL · Redis · Celery · Docker · Kubernetes

---

## 目录

1. [架构总览](#1-架构总览)
2. [技术选型说明](#2-技术选型说明)
3. [后端架构设计](#3-后端架构设计)
   - 3.1 [项目结构](#31-项目结构)
   - 3.2 [Scanner 引擎架构](#32-scanner-引擎架构)
   - 3.3 [Feedback 系统架构](#33-feedback-系统架构)
   - 3.4 [API 服务架构](#34-api-服务架构)
4. [前端架构设计](#4-前端架构设计)
   - 4.1 [前端项目结构](#41-前端项目结构)
   - 4.2 [状态管理](#42-状态管理)
   - 4.3 [实时通信](#43-实时通信)
   - 4.4 [页面路由设计](#44-页面路由设计)
5. [数据架构设计](#5-数据架构设计)
   - 5.1 [关系型数据库（PostgreSQL）](#51-关系型数据库postgresql)
   - 5.2 [向量数据库（Qdrant）](#52-向量数据库qdrant)
   - 5.3 [缓存层（Redis）](#53-缓存层redis)
6. [异步任务架构](#6-异步任务架构)
7. [LangChain 集成架构](#7-langchain-集成架构)
8. [OpenCode 集成架构](#8-opencode-集成架构)
9. [部署架构](#9-部署架构)
   - 9.1 [容器化设计](#91-容器化设计)
   - 9.2 [Kubernetes 编排](#92-kubernetes-编排)
   - 9.3 [服务网格与流量管理](#93-服务网格与流量管理)
10. [安全架构](#10-安全架构)
11. [可观测性架构](#11-可观测性架构)
12. [关键接口规范](#12-关键接口规范)

---

## 1. 架构总览

### 1.1 系统分层架构图

```
┌──────────────────────────────────────────────────────────────────────┐
│                          用户交互层 (UI Layer)                        │
│                                                                      │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                     React Web Application                    │   │
│   │  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────┐  │   │
│   │  │任务提交  │ │进度监控  │ │报告可视化│ │专家评审工作台  │  │   │
│   │  │  Panel  │ │Dashboard │ │  Report  │ │  Review Desk  │  │   │
│   │  └─────────┘ └──────────┘ └──────────┘ └────────────────┘  │   │
│   │  ┌─────────────────────┐  ┌────────────────────────────┐    │   │
│   │  │  知识库管理界面      │  │    基准测试仪表板           │    │   │
│   │  └─────────────────────┘  └────────────────────────────┘    │   │
│   └─────────────────────────────────────────────────────────────┘   │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │ HTTP/WebSocket
┌────────────────────────────────▼─────────────────────────────────────┐
│                         API 网关层 (API Gateway)                      │
│              FastAPI Application  │  Nginx Reverse Proxy              │
│         JWT Auth  │  Rate Limit   │  CORS  │  WebSocket Upgrade       │
└──────────┬─────────────┬──────────────────────────────────────────────┘
           │             │
┌──────────▼──────┐  ┌───▼──────────────────────────────────────────────┐
│  Scanner Engine │  │              Feedback System                      │
│  (Celery Tasks) │  │                                                  │
│                 │  │  ┌────────────┐ ┌───────────┐ ┌───────────────┐ │
│ ┌─────────────┐ │  │  │ Knowledge  │ │Benchmarking│ │Expert Review  │ │
│ │   Planner   │ │  │  │    Base    │ │  Engine   │ │   Service     │ │
│ │   (Agent)   │ │  │  │  Service   │ │           │ │               │ │
│ └──────┬──────┘ │  │  └────────────┘ └───────────┘ └───────────────┘ │
│        │        │  └──────────────────────────────────────────────────┘
│ ┌──────▼──────┐ │
│ │Multi-Scanner│ │
│ │  (Parallel) │ │
│ │ ┌─────────┐ │ │     ┌──────────────────────────────────────────────┐
│ │ │MA-Agent │ │ │     │              AI 能力层 (AI Layer)             │
│ │ │Invariant│ │ │     │                                              │
│ │ │ProjType │ │◄──────│  LangChain Agents  │  OpenCode Client        │
│ │ │LLM Scan │ │ │     │  LLM APIs (OpenAI/ │  AST Parser            │
│ │ │RAG Scan │ │ │     │  Anthropic/Local)  │  Code Analyzer         │
│ │ └─────────┘ │ │     └──────────────────────────────────────────────┘
│ └─────────────┘ │
│ ┌─────────────┐ │     ┌──────────────────────────────────────────────┐
│ │   Dedup     │ │     │              数据存储层 (Data Layer)           │
│ └──────┬──────┘ │     │                                              │
│        │        │     │  ┌──────────┐  ┌──────────┐  ┌───────────┐  │
│ ┌──────▼──────┐ │     │  │PostgreSQL│  │  Qdrant  │  │   Redis   │  │
│ │  Validator  │ │◄────│  │(关系数据) │  │(向量数据) │  │(缓存/队列)│  │
│ └──────┬──────┘ │     │  └──────────┘  └──────────┘  └───────────┘  │
│        │        │     └──────────────────────────────────────────────┘
│ ┌──────▼──────┐ │
│ │  Enhancer   │ │
│ └──────┬──────┘ │
│        │        │
│ ┌──────▼──────┐ │
│ │   Result    │ │
│ └─────────────┘ │
└─────────────────┘
```

### 1.2 核心数据流

```
用户请求
   │
   ▼ REST API
API Gateway (FastAPI)
   │ 
   ▼ 异步任务投递
Celery Task Queue (Redis Broker)
   │
   ├──► Scanner Engine Task
   │         │
   │    [Planner → Scanner → Dedup → Validator → Enhancer]
   │         │
   │    ┌────▼────┐           ┌──────────────────┐
   │    │ Result  │──Feeds───►│  Knowledge Base  │
   │    └────┬────┘           └──────────────────┘
   │         │
   │         └──Evals───►Benchmark Engine
   │                            │
   └──► WebSocket Push ◄───────┘
            │
         React UI (实时进度 / 报告展示)
```

---

## 2. 技术选型说明

### 2.1 核心技术栈

| 层次 | 技术 | 选型理由 |
|------|------|---------|
| **AI Agent 框架** | LangChain + LangGraph | 成熟的 Agent 编排框架，原生支持 Multi-Agent、RAG、Tool Use；LangGraph 提供状态机式 Agent 协作图 |
| **代码理解** | OpenCode | 专为代码分析设计，支持多语言 AST、语义理解，优于通用 LLM 的代码结构解析能力 |
| **后端框架** | FastAPI | 异步原生、自动 OpenAPI 文档、Pydantic 数据校验、WebSocket 原生支持 |
| **异步任务** | Celery + Redis | 成熟的分布式任务队列，支持任务优先级、重试、结果存储；Redis 双用（Broker + Cache） |
| **关系数据库** | PostgreSQL | JSONB 支持灵活存储 Finding 结构；全文搜索；行级安全（RLS）支持多租户隔离 |
| **向量数据库** | Qdrant | 纯 Rust 实现，高性能；支持 payload 过滤；可自部署；Python SDK 完善 |
| **前端框架** | React 18 + TypeScript | 生态成熟；Concurrent Mode 支持流式渲染大型报告 |
| **UI 组件库** | Ant Design Pro | 开箱即用的企业级 UI 组件，表格、表单、图表一体化 |
| **图表库** | ECharts (via echarts-for-react) | 丰富的可视化类型，支持大数据量渲染 |
| **代码高亮** | react-syntax-highlighter | 支持 Solidity、Python 等多语言语法高亮 |
| **静态分析** | Semgrep | 支持自定义 YAML 规则，跨语言，API 友好 |
| **形式化验证** | Z3 Theorem Prover | 工业级 SMT 求解器，Python 绑定完善 |
| **容器编排** | Kubernetes | 生产级容器编排，支持 HPA 自动扩缩 |
| **服务网格** | Istio (可选) | 流量管理、mTLS、可观测性 |
| **监控** | Prometheus + Grafana | 业界标准的指标采集与可视化方案 |
| **日志** | Loki + Grafana | 与 Prometheus 同栈，降低运维复杂度 |
| **链路追踪** | Jaeger + OpenTelemetry | 标准 OTel SDK，与 LangChain 集成良好 |

---

## 3. 后端架构设计

### 3.1 项目结构

```
ai-audit/
├── backend/
│   ├── pyproject.toml              # 依赖管理 (Poetry)
│   ├── alembic/                    # 数据库迁移
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py                 # FastAPI 应用入口
│   │   ├── config.py               # 配置管理 (Pydantic Settings)
│   │   ├── dependencies.py         # 依赖注入
│   │   │
│   │   ├── api/                    # API 路由层
│   │   │   ├── v1/
│   │   │   │   ├── audit.py        # 审计任务 CRUD
│   │   │   │   ├── reports.py      # 报告查询与导出
│   │   │   │   ├── knowledge.py    # 知识库管理
│   │   │   │   ├── benchmark.py    # 基准测试
│   │   │   │   ├── review.py       # 专家评审
│   │   │   │   └── ws.py           # WebSocket 端点
│   │   │   └── router.py
│   │   │
│   │   ├── scanner/                # Scanner 引擎
│   │   │   ├── planner/
│   │   │   │   ├── planner.py      # LangChain Agent Planner
│   │   │   │   ├── tools.py        # Planner 工具集
│   │   │   │   └── prompts.py      # Planner 提示词
│   │   │   ├── scanners/
│   │   │   │   ├── base.py         # 扫描器抽象基类
│   │   │   │   ├── multi_agent.py  # Multi-Agent Scanner
│   │   │   │   ├── invariant.py    # Invariant Scanner
│   │   │   │   ├── project_type.py # Project Type Scanner
│   │   │   │   ├── llm_scanner.py  # LLM Scanner
│   │   │   │   └── rag_scanner.py  # RAG Scanner
│   │   │   ├── dedup/
│   │   │   │   └── deduplication.py
│   │   │   ├── validator/
│   │   │   │   ├── pipeline.py     # 验证器流水线
│   │   │   │   ├── invalid_rules.py
│   │   │   │   ├── main_validator.py
│   │   │   │   ├── missing_check.py
│   │   │   │   └── design_check.py
│   │   │   ├── enhancer/
│   │   │   │   └── enhancer.py
│   │   │   └── engine.py           # 引擎主入口，编排全流程
│   │   │
│   │   ├── feedback/               # Feedback 系统
│   │   │   ├── knowledge/
│   │   │   │   ├── knowledge_base.py
│   │   │   │   ├── vector_store.py
│   │   │   │   └── sync_jobs.py    # 外部数据库同步
│   │   │   ├── benchmark/
│   │   │   │   └── engine.py
│   │   │   ├── review/
│   │   │   │   ├── service.py
│   │   │   │   └── feedback_processor.py
│   │   │   └── optimizer/
│   │   │       └── prompt_optimizer.py
│   │   │
│   │   ├── models/                 # Pydantic & ORM 数据模型
│   │   │   ├── domain/             # 领域模型
│   │   │   │   ├── audit.py
│   │   │   │   ├── finding.py
│   │   │   │   ├── vulnerability.py
│   │   │   │   └── benchmark.py
│   │   │   └── db/                 # SQLAlchemy ORM 模型
│   │   │       ├── audit_task.py
│   │   │       ├── finding.py
│   │   │       └── review.py
│   │   │
│   │   ├── tasks/                  # Celery 任务定义
│   │   │   ├── celery_app.py
│   │   │   ├── scan_task.py        # 扫描主任务
│   │   │   ├── feedback_task.py    # Feedback 异步任务
│   │   │   └── sync_task.py        # 知识库同步任务
│   │   │
│   │   ├── services/               # 业务服务层
│   │   │   ├── audit_service.py
│   │   │   ├── report_service.py
│   │   │   └── export_service.py
│   │   │
│   │   └── utils/
│   │       ├── code_utils.py       # 代码解析工具
│   │       ├── chunker.py          # 代码分块
│   │       └── crypto.py           # 加密工具
│   │
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── fixtures/
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── pages/
│       ├── components/
│       ├── stores/
│       ├── hooks/
│       ├── services/
│       └── types/
│
├── rules/                          # Semgrep 规则集
│   ├── common/
│   ├── defi/
│   ├── nft/
│   ├── bridge/
│   └── governance/
│
├── deploy/                         # 部署配置
│   ├── docker/
│   │   ├── Dockerfile.backend
│   │   ├── Dockerfile.frontend
│   │   └── docker-compose.yml
│   └── k8s/
│       ├── namespace.yaml
│       ├── backend-deployment.yaml
│       ├── frontend-deployment.yaml
│       ├── worker-deployment.yaml
│       ├── qdrant-statefulset.yaml
│       ├── postgres-statefulset.yaml
│       └── ingress.yaml
│
└── docs/
    ├── AI_Audit_Design_Specification.md
    ├── Feature_Design_Specification.md
    └── Architecture_Specification.md
```

---

### 3.2 Scanner 引擎架构

#### 3.2.1 扫描器抽象基类

```python
# backend/app/scanner/scanners/base.py
from abc import ABC, abstractmethod
from typing import List
from app.models.domain.finding import Finding, CodeChunk
from app.models.domain.audit import AuditContext

class BaseScanner(ABC):
    scanner_type: str

    @abstractmethod
    async def scan(
        self, chunks: List[CodeChunk], context: AuditContext
    ) -> List[Finding]:
        """执行扫描，返回 Finding 列表"""
        ...

    async def health_check(self) -> bool:
        return True
```

#### 3.2.2 引擎编排（Engine Orchestrator）

```python
# backend/app/scanner/engine.py
import asyncio
from typing import List
from app.scanner.planner.planner import Planner
from app.scanner.scanners.base import BaseScanner
from app.scanner.dedup.deduplication import DeduplicationPipeline
from app.scanner.validator.pipeline import MultiStageValidator
from app.scanner.enhancer.enhancer import Enhancer
from app.feedback.knowledge.knowledge_base import KnowledgeBase

class ScanEngine:
    def __init__(
        self,
        planner: Planner,
        scanners: dict[str, BaseScanner],
        dedup: DeduplicationPipeline,
        validator: MultiStageValidator,
        enhancer: Enhancer,
        knowledge_base: KnowledgeBase,
        progress_emitter,
    ):
        self.planner = planner
        self.scanners = scanners
        self.dedup = dedup
        self.validator = validator
        self.enhancer = enhancer
        self.kb = knowledge_base
        self.emit = progress_emitter

    async def run(self, task: AuditTask) -> AuditReport:
        context = AuditContext(task=task)

        # 1. 规划
        await self.emit(task.task_id, "planning", 0.05)
        plan = await self.planner.plan(task)
        chunks = await self._load_code_chunks(task.target_path, plan)

        # 2. 并行扫描
        await self.emit(task.task_id, "scanning", 0.10)
        scanner_tasks = [
            self.scanners[st].scan(chunks, context)
            for st in plan.enabled_scanners
            if st in self.scanners
        ]
        all_findings = []
        for result in await asyncio.gather(*scanner_tasks, return_exceptions=True):
            if isinstance(result, list):
                all_findings.extend(result)
            # 单扫描器失败不影响整体流程

        await self.emit(task.task_id, "scanning", 0.45)

        # 3. 去重
        await self.emit(task.task_id, "deduplication", 0.50)
        unique_findings = await self.dedup.deduplicate(all_findings)

        # 4. 多阶段验证
        await self.emit(task.task_id, "validation", 0.55)
        validation_result = await self.validator.validate(unique_findings, context)
        await self.emit(task.task_id, "validation", 0.80)

        # 5. 增强
        await self.emit(task.task_id, "enhancing", 0.85)
        report = await self.enhancer.enhance(validation_result.validated_findings, context)

        # 6. 反馈写入（异步，不阻塞主流程）
        asyncio.create_task(self._async_feedback(report))

        await self.emit(task.task_id, "completed", 1.0)
        return report

    async def _async_feedback(self, report: AuditReport):
        await self.kb.ingest_report(report)
```

#### 3.2.3 进度事件系统

```python
# backend/app/api/v1/ws.py
from fastapi import WebSocket, WebSocketDisconnect
from app.services.progress_service import ProgressService

class ConnectionManager:
    def __init__(self):
        self.connections: dict[str, list[WebSocket]] = {}

    async def connect(self, audit_id: str, websocket: WebSocket):
        await websocket.accept()
        self.connections.setdefault(audit_id, []).append(websocket)

    async def broadcast(self, audit_id: str, event: ProgressEvent):
        for ws in self.connections.get(audit_id, []):
            try:
                await ws.send_json(event.model_dump())
            except Exception:
                pass

manager = ConnectionManager()

@router.websocket("/ws/audit/{audit_id}/progress")
async def audit_progress_ws(websocket: WebSocket, audit_id: str):
    await manager.connect(audit_id, websocket)
    try:
        while True:
            await websocket.receive_text()  # Keep-alive
    except WebSocketDisconnect:
        manager.connections.get(audit_id, []).remove(websocket)
```

---

### 3.3 Feedback 系统架构

#### 3.3.1 知识库服务层

```python
# backend/app/feedback/knowledge/knowledge_base.py
class KnowledgeBase:
    """知识库统一服务层，屏蔽底层存储差异"""

    def __init__(self, pg_session_factory, qdrant_client):
        self._pg = pg_session_factory
        self._qdrant = qdrant_client
        self._embeddings = OpenAIEmbeddings()

    async def ingest_report(self, report: AuditReport):
        """扫描结果写入知识库（Feeds 数据流）"""
        async with self._pg() as session:
            for finding in report.findings:
                if finding.validation_status == ValidationStatus.CONFIRMED:
                    await self._store_confirmed_finding(session, finding)
                    await self._index_to_vector(finding)
        await session.commit()

    async def similarity_search(
        self, code: str, top_k: int = 5, score_threshold: float = 0.75
    ) -> List[SimilarVuln]:
        embedding = await self._embeddings.aembed_query(code)
        results = self._qdrant.search(
            collection_name="vulnerabilities",
            query_vector=embedding,
            limit=top_k,
            score_threshold=score_threshold,
        )
        return [SimilarVuln.from_qdrant_result(r) for r in results]
```

#### 3.3.2 基准测试引擎（Evals 数据流）

```python
# backend/app/feedback/benchmark/engine.py
class BenchmarkEngine:
    THRESHOLDS = {
        "coverage_rate": 0.85,
        "precision": 0.80,
        "consistency": 0.90,
    }

    async def run_eval(
        self, audit_report: AuditReport, ground_truth_id: Optional[str] = None
    ) -> BenchmarkReport:
        if ground_truth_id:
            gt = await self.gt_store.get(ground_truth_id)
            metrics = self._compute_full_metrics(audit_report, gt)
        else:
            metrics = self._compute_partial_metrics(audit_report)

        report = BenchmarkReport(
            audit_id=audit_report.audit_id,
            metrics=metrics,
            alerts=self._check_alerts(metrics),
        )
        await self.store.save(report)

        if report.alerts:
            await self.review_service.create_review_tasks(report)
        return report
```

---

### 3.4 API 服务架构

#### 3.4.1 FastAPI 应用结构

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api.router import api_router
from app.config import settings
from app.db import init_db
from app.dependencies import get_knowledge_base, get_qdrant_client

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(
    title="AI Audit System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")
```

#### 3.4.2 完整 REST API 设计

```
# 审计任务
POST   /api/v1/audit/submit                    提交审计任务
GET    /api/v1/audit/{id}/status               查询任务状态
GET    /api/v1/audit/{id}/report               获取审计报告
GET    /api/v1/audit/{id}/report/export        导出报告（?format=pdf|md|json）
GET    /api/v1/audit/list                      历史任务列表
DELETE /api/v1/audit/{id}                      删除任务

# WebSocket
WS     /api/v1/ws/audit/{id}/progress          实时进度推送

# 知识库
GET    /api/v1/knowledge/vulnerabilities        漏洞库列表
POST   /api/v1/knowledge/vulnerabilities        手动添加漏洞
GET    /api/v1/knowledge/search                 语义搜索（?q=code_snippet）
GET    /api/v1/knowledge/checklists/{type}      获取 Checklist
POST   /api/v1/knowledge/rules                  添加/更新规则
POST   /api/v1/knowledge/sync                   触发外部同步

# 基准测试
GET    /api/v1/benchmark/reports                历史基准报告
GET    /api/v1/benchmark/metrics/trend          指标趋势（?days=30）
POST   /api/v1/benchmark/run                    手动触发 Benchmark
GET    /api/v1/benchmark/alerts                 告警列表

# 专家评审
GET    /api/v1/review/tasks                     评审任务列表
GET    /api/v1/review/tasks/{id}                任务详情
POST   /api/v1/review/tasks/{id}/annotate       提交标注
GET    /api/v1/review/stats                     评审统计
```

---

## 4. 前端架构设计

### 4.1 前端项目结构

```
frontend/src/
├── main.tsx
├── App.tsx                        # 路由根组件
├── pages/
│   ├── AuditSubmit/               # F-U01 任务提交
│   │   ├── index.tsx
│   │   ├── TargetInput.tsx
│   │   ├── ScannerSelector.tsx
│   │   └── AdvancedConfig.tsx
│   ├── AuditProgress/             # F-U02 进度监控
│   │   ├── index.tsx
│   │   ├── ProgressBar.tsx
│   │   ├── ScannerStatusList.tsx
│   │   └── LiveFindingsCounter.tsx
│   ├── AuditReport/               # F-U03 报告可视化
│   │   ├── index.tsx
│   │   ├── SeverityChart.tsx
│   │   ├── FindingsList.tsx
│   │   ├── FindingDetail.tsx
│   │   └── ExportPanel.tsx
│   ├── KnowledgeBase/             # F-U04 知识库管理
│   │   ├── index.tsx
│   │   ├── VulnList.tsx
│   │   ├── SemanticSearch.tsx
│   │   └── VulnEditor.tsx
│   ├── Benchmark/                 # F-U05 基准仪表板
│   │   ├── index.tsx
│   │   ├── MetricsCards.tsx
│   │   ├── TrendCharts.tsx
│   │   └── AlertsTable.tsx
│   └── ExpertReview/              # F-U06 专家工作台
│       ├── index.tsx
│       ├── TaskQueue.tsx
│       ├── ReviewPanel.tsx
│       └── AnnotationForm.tsx
│
├── components/                    # 通用组件
│   ├── Layout/
│   │   ├── AppLayout.tsx          # 主布局（侧边栏 + 顶部导航）
│   │   ├── Sidebar.tsx
│   │   └── Header.tsx
│   ├── CodeViewer/                # 代码高亮展示
│   │   └── index.tsx
│   ├── SeverityBadge/             # 严重性徽章
│   │   └── index.tsx
│   └── ConfidenceBar/             # 置信度进度条
│       └── index.tsx
│
├── stores/                        # Zustand 状态管理
│   ├── auditStore.ts
│   ├── reportStore.ts
│   └── reviewStore.ts
│
├── hooks/                         # 自定义 Hook
│   ├── useAuditProgress.ts        # WebSocket 进度订阅
│   ├── useReport.ts               # 报告查询
│   └── useKnowledge.ts            # 知识库操作
│
├── services/                      # API 请求封装
│   ├── api.ts                     # Axios 实例 + 拦截器
│   ├── auditService.ts
│   ├── knowledgeService.ts
│   ├── benchmarkService.ts
│   └── reviewService.ts
│
└── types/                         # TypeScript 类型定义
    ├── audit.ts
    ├── finding.ts
    └── knowledge.ts
```

### 4.2 状态管理

使用 **Zustand** 轻量状态管理，按业务域划分 Store：

```typescript
// frontend/src/stores/auditStore.ts
import { create } from 'zustand'
import { immer } from 'zustand/middleware/immer'

interface AuditState {
  tasks: AuditTask[]
  currentTask: AuditTask | null
  progress: ProgressEvent | null
  submitTask: (request: AuditRequest) => Promise<string>
  fetchStatus: (taskId: string) => Promise<void>
  setProgress: (event: ProgressEvent) => void
}

export const useAuditStore = create<AuditState>()(
  immer((set) => ({
    tasks: [],
    currentTask: null,
    progress: null,
    submitTask: async (request) => {
      const { audit_id } = await auditService.submit(request)
      set((state) => { state.tasks.push({ ...request, audit_id }) })
      return audit_id
    },
    setProgress: (event) => set((state) => { state.progress = event }),
  }))
)
```

### 4.3 实时通信

```typescript
// frontend/src/hooks/useAuditProgress.ts
import { useEffect, useRef } from 'react'
import { useAuditStore } from '../stores/auditStore'

export function useAuditProgress(auditId: string) {
  const setProgress = useAuditStore((s) => s.setProgress)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!auditId) return
    const ws = new WebSocket(`${WS_BASE_URL}/ws/audit/${auditId}/progress`)
    wsRef.current = ws

    ws.onmessage = (event) => {
      const data: ProgressEvent = JSON.parse(event.data)
      setProgress(data)
    }

    ws.onerror = () => {
      // 指数退避重连
      setTimeout(() => reconnect(auditId), 3000)
    }

    return () => ws.close()
  }, [auditId])
}
```

### 4.4 页面路由设计

```typescript
// frontend/src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

const routes = [
  { path: '/',              element: <Navigate to="/audit/submit" /> },
  { path: '/audit/submit',  element: <AuditSubmitPage /> },
  { path: '/audit/:id',     element: <AuditProgressPage /> },
  { path: '/report/:id',    element: <AuditReportPage /> },
  { path: '/knowledge',     element: <KnowledgeBasePage /> },
  { path: '/benchmark',     element: <BenchmarkPage /> },
  { path: '/review',        element: <ExpertReviewPage /> },
  { path: '/review/:taskId',element: <ReviewDetailPage /> },
]
```

---

## 5. 数据架构设计

### 5.1 关系型数据库（PostgreSQL）

**Schema 设计：**

```sql
-- 审计任务表
CREATE TABLE audit_tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    target_path     TEXT NOT NULL,
    project_type    VARCHAR(50),
    scan_depth      VARCHAR(20) DEFAULT 'standard',
    status          VARCHAR(20) DEFAULT 'queued',
    priority        VARCHAR(10) DEFAULT 'medium',
    config          JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    error_message   TEXT,
    tenant_id       UUID NOT NULL
);

-- 审计发现表
CREATE TABLE findings (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_id            UUID REFERENCES audit_tasks(id) ON DELETE CASCADE,
    title               TEXT NOT NULL,
    category            VARCHAR(100),
    severity            VARCHAR(20),
    confidence          FLOAT,
    location            JSONB,       -- {file, function, line, column}
    description         TEXT,
    impact              TEXT,
    recommendation      TEXT,
    poc                 TEXT,
    sources             TEXT[],      -- ['multi_agent', 'llm']
    validation_status   VARCHAR(30),
    filter_reason       VARCHAR(100),
    design_rationale    TEXT,
    metadata            JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

-- 知识库：漏洞表
CREATE TABLE vulnerabilities (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           TEXT NOT NULL,
    category        VARCHAR(100),
    severity        VARCHAR(20),
    description     TEXT,
    code_pattern    TEXT,
    exploit_detail  TEXT,
    fix_guidance    TEXT,
    source          VARCHAR(50),     -- 'manual', 'cve', 'swc', 'audit'
    source_id       VARCHAR(100),
    version         INTEGER DEFAULT 1,
    is_active       BOOLEAN DEFAULT TRUE,
    vector_id       UUID,            -- Qdrant 向量 ID 关联
    tags            TEXT[],
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 规则表
CREATE TABLE rules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id         VARCHAR(100) UNIQUE NOT NULL,
    project_types   TEXT[],
    severity        VARCHAR(20),
    rule_content    TEXT NOT NULL,   -- Semgrep YAML 内容
    is_blacklisted  BOOLEAN DEFAULT FALSE,
    version         INTEGER DEFAULT 1,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Checklist 表
CREATE TABLE checklists (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_type    VARCHAR(50) NOT NULL,
    category        VARCHAR(100) NOT NULL,
    item_name       TEXT NOT NULL,
    description     TEXT,
    severity        VARCHAR(20),
    is_active       BOOLEAN DEFAULT TRUE
);

-- 基准测试报告表
CREATE TABLE benchmark_reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_id        UUID REFERENCES audit_tasks(id),
    ground_truth_id UUID,
    metrics         JSONB NOT NULL,  -- {precision, recall, f1, ...}
    alerts          JSONB DEFAULT '[]',
    tp_count        INTEGER,
    fp_count        INTEGER,
    fn_count        INTEGER,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 专家评审任务表
CREATE TABLE review_tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    finding_id      UUID REFERENCES findings(id),
    audit_id        UUID REFERENCES audit_tasks(id),
    status          VARCHAR(20) DEFAULT 'pending',
    assigned_to     UUID,
    priority        VARCHAR(10),
    trigger_reason  TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    assigned_at     TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ
);

-- 评审标注表
CREATE TABLE review_annotations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_task_id      UUID REFERENCES review_tasks(id),
    finding_id          UUID REFERENCES findings(id),
    reviewer_id         UUID NOT NULL,
    verdict             VARCHAR(30) NOT NULL,
    corrected_severity  VARCHAR(20),
    corrected_desc      TEXT,
    fix_recommendation  TEXT,
    rule_feedback       JSONB,
    reviewed_at         TIMESTAMPTZ DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_findings_audit_id ON findings(audit_id);
CREATE INDEX idx_findings_severity ON findings(severity);
CREATE INDEX idx_audit_tasks_status ON audit_tasks(status);
CREATE INDEX idx_audit_tasks_tenant ON audit_tasks(tenant_id);
CREATE INDEX idx_review_tasks_status ON review_tasks(status);
CREATE INDEX idx_vulnerabilities_category ON vulnerabilities(category);
```

### 5.2 向量数据库（Qdrant）

**Collection 设计：**

```python
# Collection: vulnerabilities
# 存储漏洞代码模式的向量表示
qdrant_client.create_collection(
    collection_name="vulnerabilities",
    vectors_config=VectorParams(
        size=1536,           # OpenAI text-embedding-3-small 维度
        distance=Distance.COSINE,
    ),
    optimizers_config=OptimizersConfigDiff(
        indexing_threshold=20000,
    ),
)

# Collection: code_chunks
# 存储已审计代码块的向量（用于一致性计算）
qdrant_client.create_collection(
    collection_name="code_chunks",
    vectors_config=VectorParams(size=1536, distance=Distance.COSINE),
)

# Payload 结构（vulnerabilities collection）
# {
#     "vuln_id": "UUID",
#     "title": "Reentrancy Attack",
#     "category": "reentrancy",
#     "severity": "critical",
#     "source": "manual",
#     "tags": ["defi", "solidity"],
#     "created_at": "2026-04-09T00:00:00Z"
# }
```

### 5.3 缓存层（Redis）

| Key 模式 | 数据 | TTL | 用途 |
|---------|------|-----|------|
| `audit:progress:{audit_id}` | ProgressEvent JSON | 24h | 进度缓存 |
| `scan:plan:{task_id}` | ScanPlan JSON | 1h | 扫描计划缓存 |
| `kb:checklist:{project_type}` | List[ChecklistItem] | 1h | Checklist 热缓存 |
| `kb:rules:{project_type}` | List[Rule] | 30m | 规则集热缓存 |
| `benchmark:trend:{days}` | BenchmarkTrend JSON | 10m | 指标趋势缓存 |
| `celery:task:{task_id}` | Celery Task 状态 | - | Celery Result Backend |

---

## 6. 异步任务架构

```python
# backend/app/tasks/celery_app.py
from celery import Celery
from app.config import settings

celery_app = Celery(
    "ai_audit",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    task_routes={
        "tasks.scan_task.run_scan":      {"queue": "scan_high"},
        "tasks.feedback_task.*":          {"queue": "feedback"},
        "tasks.sync_task.sync_external":  {"queue": "sync"},
    },
    task_default_priority=5,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# backend/app/tasks/scan_task.py
from app.tasks.celery_app import celery_app
from app.scanner.engine import ScanEngine

@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="scan_high",
)
def run_scan(self, task_dict: dict) -> dict:
    try:
        task = AuditTask(**task_dict)
        engine = build_engine(task.task_id)
        report = asyncio.run(engine.run(task))
        return report.model_dump()
    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries * 30)
```

**队列策略：**

| 队列 | 优先级 | Worker 数 | 处理任务 |
|------|--------|---------|---------|
| `scan_high` | 高 | 10 | 扫描主任务 |
| `scan_low` | 低 | 5 | 低优先级扫描 |
| `feedback` | 中 | 3 | 知识库写入、基准测试 |
| `sync` | 低 | 1 | 外部数据库同步 |

---

## 7. LangChain 集成架构

### 7.1 LangChain 组件映射

```
AI Audit System Component  →  LangChain Abstraction
─────────────────────────────────────────────────────
Planner                    →  AgentExecutor (OpenAI Functions Agent)
Multi-Agent Scanner        →  LangGraph StateGraph (Multi-Agent)
LLM Scanner               →  LLMChain + ChatPromptTemplate
RAG Scanner               →  RetrievalQA + Qdrant VectorStore
Enhancer (描述/建议)       →  LLMChain + StructuredOutputParser
Validator (LLM 二次确认)   →  LLMChain + JsonOutputParser
Prompt Optimizer           →  DSPy / 自定义优化逻辑
```

### 7.2 LLM 客户端配置

```python
# backend/app/config.py
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_anthropic import ChatAnthropic

class LLMFactory:
    @staticmethod
    def get_primary_llm() -> BaseChatModel:
        return ChatOpenAI(
            model=settings.PRIMARY_LLM_MODEL,   # "gpt-4o"
            temperature=0.1,
            timeout=60,
            max_retries=3,
        )

    @staticmethod
    def get_fallback_llm() -> BaseChatModel:
        return ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            temperature=0.1,
            timeout=60,
        )

    @staticmethod
    def get_voting_llms() -> List[BaseChatModel]:
        return [
            LLMFactory.get_primary_llm(),
            LLMFactory.get_fallback_llm(),
        ]
```

### 7.3 LangGraph Multi-Agent 拓扑

```python
# backend/app/scanner/scanners/multi_agent.py
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from typing import TypedDict, List, Annotated
import operator

class ScanState(TypedDict):
    code_chunks: List[CodeChunk]
    findings: Annotated[List[Finding], operator.add]
    messages: Annotated[List[BaseMessage], operator.add]
    current_agent: str

def build_multi_agent_graph(agents: dict, tools: list) -> CompiledGraph:
    graph = StateGraph(ScanState)

    # 并行扫描节点
    for role, agent in agents.items():
        graph.add_node(role, agent.scan_node)

    # 工具节点
    graph.add_node("tools", ToolNode(tools))

    # 聚合节点
    graph.add_node("aggregator", aggregate_findings)

    # 并行入口（通过 START 边定义）
    graph.set_conditional_entry_point(
        lambda _: list(agents.keys()),
        {role: role for role in agents}
    )

    # 各 Agent → 工具 → 聚合
    for role in agents:
        graph.add_conditional_edges(role, should_use_tool,
                                    {"tools": "tools", "done": "aggregator"})
    graph.add_edge("tools", "aggregator")
    graph.add_edge("aggregator", END)

    return graph.compile()
```

### 7.4 RAG 向量链

```python
# backend/app/scanner/scanners/rag_scanner.py
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_qdrant import QdrantVectorStore

class RAGScanner(BaseScanner):
    scanner_type = "rag"

    def __init__(self, llm, qdrant_client, settings):
        self.vector_store = QdrantVectorStore(
            client=qdrant_client,
            collection_name="vulnerabilities",
            embedding=OpenAIEmbeddings(),
        )
        self.retriever = self.vector_store.as_retriever(
            search_type="mmr",           # 最大边界相关性，减少重复
            search_kwargs={"k": 5, "fetch_k": 20},
        )
        combine_docs_chain = create_stuff_documents_chain(llm, RAG_AUDIT_PROMPT)
        self.rag_chain = create_retrieval_chain(self.retriever, combine_docs_chain)

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        findings = []
        for chunk in chunks:
            result = await self.rag_chain.ainvoke({
                "input": chunk.content,
                "language": chunk.language,
            })
            findings.extend(self._parse_findings(result["answer"], chunk))
        return findings
```

---

## 8. OpenCode 集成架构

### 8.1 OpenCode 客户端封装

```python
# backend/app/utils/opencode_client.py
import httpx
from app.config import settings

class OpenCodeClient:
    """
    OpenCode 提供代码语义理解、AST 解析和代码导航能力。
    通过 HTTP API 与 OpenCode 服务交互（支持本地 CLI 模式或远程 API 模式）。
    """
    BASE_URL = settings.OPENCODE_API_URL

    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            timeout=120.0,
        )

    async def analyze_structure(self, source_code: str, language: str) -> CodeStructure:
        """提取代码的函数/类结构、状态变量、导入关系"""
        resp = await self.client.post("/analyze/structure", json={
            "code": source_code,
            "language": language,
        })
        return CodeStructure(**resp.json())

    async def extract_call_graph(self, source_code: str) -> CallGraph:
        """提取函数调用图，用于数据流分析"""
        resp = await self.client.post("/analyze/call-graph", json={
            "code": source_code,
        })
        return CallGraph(**resp.json())

    async def find_state_variables(self, source_code: str) -> List[StateVariable]:
        """识别所有状态变量及其修改位置"""
        resp = await self.client.post("/analyze/state-vars", json={
            "code": source_code,
        })
        return [StateVariable(**v) for v in resp.json()["variables"]]

    async def semantic_search(self, query: str, codebase_path: str) -> List[CodeLocation]:
        """在代码库中语义搜索（如：'所有外部 call 的位置'）"""
        resp = await self.client.post("/search/semantic", json={
            "query": query,
            "codebase_path": codebase_path,
        })
        return [CodeLocation(**loc) for loc in resp.json()["results"]]
```

### 8.2 OpenCode 在各模块的应用

| 模块 | OpenCode 能力 | 具体用途 |
|------|-------------|---------|
| Planner | `analyze_structure` | 识别项目类型、文件结构、依赖 |
| Invariant Scanner | `find_state_variables` + `extract_call_graph` | 提取不变量候选，建立 AST 约束 |
| Multi-Agent Attacker | `semantic_search` | 查找所有外部调用、危险函数使用点 |
| Main Validator | `extract_call_graph` | 验证漏洞触发路径的可达性 |
| Missing Checker | `semantic_search` | 主动搜索高风险代码模式 |

---

## 9. 部署架构

### 9.1 容器化设计

**后端 Dockerfile：**

```dockerfile
# deploy/docker/Dockerfile.backend
FROM python:3.11-slim AS base

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

FROM base AS deps
COPY backend/pyproject.toml backend/poetry.lock ./
RUN pip install poetry && poetry config virtualenvs.create false \
    && poetry install --no-dev --no-interaction

FROM deps AS runtime
COPY backend/ .
COPY rules/ /app/rules/

# API Server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

**前端 Dockerfile：**

```dockerfile
# deploy/docker/Dockerfile.frontend
FROM node:20-alpine AS builder
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:alpine AS runtime
COPY --from=builder /app/dist /usr/share/nginx/html
COPY deploy/docker/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**Docker Compose（开发环境）：**

```yaml
# deploy/docker/docker-compose.yml
version: '3.9'

services:
  api:
    build:
      context: ../..
      dockerfile: deploy/docker/Dockerfile.backend
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql+asyncpg://audit:audit@postgres:5432/audit_db
      REDIS_URL: redis://redis:6379/0
      QDRANT_URL: http://qdrant:6333
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
    depends_on: [postgres, redis, qdrant]
    volumes:
      - ../../backend:/app  # 开发热重载

  worker:
    build:
      context: ../..
      dockerfile: deploy/docker/Dockerfile.backend
    command: celery -A app.tasks.celery_app worker -Q scan_high,feedback,sync -c 4 -l info
    environment:
      DATABASE_URL: postgresql+asyncpg://audit:audit@postgres:5432/audit_db
      REDIS_URL: redis://redis:6379/0
      QDRANT_URL: http://qdrant:6333
      OPENAI_API_KEY: ${OPENAI_API_KEY}
    depends_on: [postgres, redis, qdrant]

  frontend:
    build:
      context: ../..
      dockerfile: deploy/docker/Dockerfile.frontend
    ports: ["3000:80"]

  postgres:
    image: postgres:16-alpine
    volumes:
      - pg_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: audit_db
      POSTGRES_USER: audit
      POSTGRES_PASSWORD: audit

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  qdrant:
    image: qdrant/qdrant:latest
    ports: ["6333:6333"]
    volumes:
      - qdrant_data:/qdrant/storage

volumes:
  pg_data:
  redis_data:
  qdrant_data:
```

### 9.2 Kubernetes 编排

**核心资源清单：**

```yaml
# deploy/k8s/backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-audit-api
  namespace: ai-audit
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-audit-api
  template:
    spec:
      containers:
        - name: api
          image: ai-audit/backend:latest
          ports:
            - containerPort: 8000
          resources:
            requests:
              cpu: "500m"
              memory: "512Mi"
            limits:
              cpu: "2000m"
              memory: "2Gi"
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
          readinessProbe:
            httpGet:
              path: /ready
              port: 8000

---
# deploy/k8s/worker-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-audit-worker
  namespace: ai-audit
spec:
  replicas: 5
  template:
    spec:
      containers:
        - name: worker
          image: ai-audit/backend:latest
          command: ["celery", "-A", "app.tasks.celery_app", "worker",
                    "-Q", "scan_high,feedback", "-c", "4", "-l", "info"]
          resources:
            requests:
              cpu: "1000m"
              memory: "2Gi"
            limits:
              cpu: "4000m"
              memory: "8Gi"

---
# HPA: Worker 自动扩缩
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: worker-hpa
  namespace: ai-audit
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-audit-worker
  minReplicas: 3
  maxReplicas: 20
  metrics:
    - type: External
      external:
        metric:
          name: celery_queue_length
          selector:
            matchLabels:
              queue: scan_high
        target:
          type: AverageValue
          averageValue: "5"
```

### 9.3 服务网格与流量管理

```yaml
# Istio VirtualService：金丝雀发布
apiVersion: networking.istio.io/v1alpha3
kind: VirtualService
metadata:
  name: ai-audit-api
spec:
  hosts:
    - ai-audit-api
  http:
    - match:
        - headers:
            x-canary:
              exact: "true"
      route:
        - destination:
            host: ai-audit-api
            subset: canary
          weight: 100
    - route:
        - destination:
            host: ai-audit-api
            subset: stable
          weight: 100
```

---

## 10. 安全架构

### 10.1 认证与授权

```python
# backend/app/dependencies.py
from fastapi_jwt_auth import AuthJWT
from pydantic import BaseModel

class Settings(BaseModel):
    authjwt_secret_key: str
    authjwt_algorithm: str = "HS256"
    authjwt_access_token_expires: int = 3600

async def get_current_user(
    Authorize: AuthJWT = Depends(),
    db: AsyncSession = Depends(get_db),
) -> User:
    Authorize.jwt_required()
    user_id = Authorize.get_jwt_subject()
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# RBAC 角色定义
class Role(str, Enum):
    ADMIN = "admin"
    AUDITOR = "auditor"       # 提交任务、查看报告
    EXPERT = "expert"         # 专家评审工作台
    VIEWER = "viewer"         # 只读
```

### 10.2 代码沙箱隔离

```yaml
# 扫描 Worker 运行在严格受限的 Pod 安全上下文中
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]

# 网络策略：Worker Pod 禁止出站流量（防止代码泄露）
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: worker-network-isolation
spec:
  podSelector:
    matchLabels:
      app: ai-audit-worker
  policyTypes:
    - Egress
  egress:
    - to:
        - podSelector:
            matchLabels:
              app: postgres
        - podSelector:
            matchLabels:
              app: redis
        - podSelector:
            matchLabels:
              app: qdrant
    # 仅允许访问 LLM API 白名单
    - to:
        - ipBlock:
            cidr: 0.0.0.0/0
            except:
              - 10.0.0.0/8
              - 172.16.0.0/12
              - 192.168.0.0/16
      ports:
        - protocol: TCP
          port: 443
```

### 10.3 数据加密

- **传输加密**：全站 HTTPS/TLS 1.3；WebSocket over WSS；
- **存储加密**：PostgreSQL 透明数据加密（TDE）；Qdrant 存储加密；
- **多租户隔离**：PostgreSQL Row-Level Security（RLS）按 `tenant_id` 隔离；
- **API Key 管理**：LLM API Key 存储于 Kubernetes Secret，通过环境变量注入，不写入代码。

---

## 11. 可观测性架构

### 11.1 全链路追踪（OpenTelemetry）

```python
# backend/app/main.py
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider()
jaeger_exporter = JaegerExporter(
    agent_host_name=settings.JAEGER_HOST,
    agent_port=6831,
)
provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))
trace.set_tracer_provider(provider)

# 自动仪表化 FastAPI 和 SQLAlchemy
FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument()
```

**LangChain 追踪集成：**

```python
from langchain.callbacks import LangChainTracer
from langsmith import Client

# 使用 LangSmith 追踪 LangChain 调用
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = settings.LANGSMITH_API_KEY
```

### 11.2 指标（Prometheus）

```python
# backend/app/utils/metrics.py
from prometheus_client import Counter, Histogram, Gauge

SCAN_DURATION = Histogram(
    "audit_scan_duration_seconds",
    "Total scan duration",
    ["project_type", "scan_depth"],
    buckets=[30, 60, 180, 300, 600, 900, 1800],
)
FINDINGS_TOTAL = Counter(
    "audit_findings_total",
    "Total findings by severity and scanner",
    ["severity", "scanner"],
)
FP_RATE = Gauge(
    "audit_false_positive_rate",
    "Current false positive rate",
)
QUEUE_DEPTH = Gauge(
    "celery_queue_depth",
    "Current task queue depth",
    ["queue_name"],
)
LLM_TOKEN_USAGE = Counter(
    "llm_token_usage_total",
    "Total LLM token usage",
    ["model", "usage_type"],
)
```

### 11.3 Grafana 仪表板指标

| 仪表板 | 核心面板 |
|--------|---------|
| 系统总览 | 活跃任务数、队列深度、P99 扫描延迟、错误率 |
| 扫描质量 | Precision/Recall 趋势、FP 率、各扫描器命中率 |
| LLM 成本 | Token 消耗量、API 调用次数、每次审计成本 |
| 基础设施 | CPU/内存使用、Pod 数量、数据库连接池 |

---

## 12. 关键接口规范

### 12.1 扫描器插件接口

实现自定义扫描器只需继承 `BaseScanner` 并注册：

```python
from app.scanner.scanners.base import BaseScanner

class MyCustomScanner(BaseScanner):
    scanner_type = "my_custom"

    async def scan(
        self, chunks: List[CodeChunk], context: AuditContext
    ) -> List[Finding]:
        # 实现扫描逻辑
        return findings

# 注册到扫描器注册表
SCANNER_REGISTRY["my_custom"] = MyCustomScanner
```

### 12.2 规则插件接口

```yaml
# rules/custom/my-rule.yaml
rules:
  - id: my-custom-rule
    pattern: |
      $VAR.transfer($AMOUNT)
    message: "Unprotected transfer call"
    severity: HIGH
    languages: [solidity]
    metadata:
      category: access-control
      scanner: project_type
      project_types: [defi, generic]
```

### 12.3 知识库同步适配器接口

```python
class ExternalSyncAdapter(ABC):
    @abstractmethod
    async def fetch_new(
        self, since: Optional[datetime] = None
    ) -> List[Vulnerability]:
        """拉取新漏洞数据"""
        ...

    @abstractmethod
    def source_name(self) -> str:
        """数据源名称标识"""
        ...
```

### 12.4 进度事件 Schema

```python
class ProgressEvent(BaseModel):
    audit_id: str
    stage: Literal[
        "planning", "scanning", "deduplication",
        "validation", "enhancing", "completed", "failed"
    ]
    progress: float        # 0.0 ~ 1.0
    message: Optional[str]
    scanner_statuses: Optional[Dict[str, ScannerStatus]]
    finding_counts: Optional[Dict[str, int]]
    elapsed_seconds: float
    timestamp: datetime

class ScannerStatus(BaseModel):
    scanner: str
    status: Literal["pending", "running", "completed", "failed"]
    finding_count: int
    duration_seconds: Optional[float]
```
