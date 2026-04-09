# AI 智能审计系统设计需求说明书

**文档版本**：v1.0  
**创建日期**：2026-04-09  
**文档状态**：草稿

---

## 目录

1. [项目背景与目标](#1-项目背景与目标)
2. [系统总体架构](#2-系统总体架构)
3. [核心模块详细设计](#3-核心模块详细设计)
   - 3.1 [规划器（Planner）](#31-规划器planner)
   - 3.2 [多扫描器（Multi-Scanner）](#32-多扫描器multi-scanner)
   - 3.3 [去重模块（Deduplication）](#33-去重模块deduplication)
   - 3.4 [多阶段验证器（Multi-Stage Validator）](#34-多阶段验证器multi-stage-validator)
   - 3.5 [增强器（Enhancer）](#35-增强器enhancer)
4. [反馈闭环系统](#4-反馈闭环系统)
   - 4.1 [知识库（Knowledge Base）](#41-知识库knowledge-base)
   - 4.2 [基准测试系统（Benchmarking System）](#42-基准测试系统benchmarking-system)
   - 4.3 [专家评审（Expert Review）](#43-专家评审expert-review)
5. [数据流与接口设计](#5-数据流与接口设计)
6. [非功能性需求](#6-非功能性需求)
7. [系统集成与部署](#7-系统集成与部署)
8. [风险与约束](#8-风险与约束)
9. [术语表](#9-术语表)

---

## 1. 项目背景与目标

### 1.1 背景

随着软件系统复杂度持续提升，传统人工安全审计面临以下核心挑战：

- **覆盖率不足**：人工审计受限于时间与精力，难以全面覆盖大规模代码库；
- **一致性差**：不同审计员的审计标准和深度存在主观差异；
- **速度瓶颈**：安全漏洞发现周期长，无法适应快速迭代的软件开发节奏；
- **知识孤岛**：审计知识和历史案例难以系统化沉淀与复用。

### 1.2 目标

本系统旨在构建一套 **AI 驱动的多扫描器智能审计引擎**，通过以下方式解决上述问题：

- 结合多种 AI 技术（多智能体、大语言模型、RAG 检索增强生成、不变式分析等）实现高覆盖率扫描；
- 通过多阶段验证机制降低误报率，提升审计精度；
- 建立持续学习的反馈闭环，驱动系统自我演进；
- 构建可量化的基准测试体系，保障审计质量。

### 1.3 适用范围

本说明书适用于以下场景：

- 智能合约安全审计
- 后端服务代码安全扫描
- 合规性检查与漏洞挖掘

---

## 2. 系统总体架构

系统由两大子系统组成，通过双向数据流（Feeds / Evals）形成完整的闭环：

```
┌─────────────────────────────────────────┐        ┌─────────────────────────────────────┐
│          Multi-Scanner AI Engine        │        │            Feedback Loop            │
│                                         │        │                                     │
│  ┌────────┐                             │        │  ┌──────────────────────────────┐   │
│  │Planner │                             │        │  │        Knowledge Base        │   │
│  └───┬────┘                             │ Feeds  │  │  Vulnerabilities             │   │
│      │                                  │ ──────►│  │  Exploit Patterns            │   │
│  ┌───▼──────────────────────────────┐  │        │  │  Audit Findings              │   │
│  │         Multi-Scanner            │  │        │  │  Checklists / RAG Database   │   │
│  │  ┌──────────────┬─────────────┐  │  │        │  └──────────────────────────────┘   │
│  │  │Multi-Agent   │ Invariant   │  │  │        │                                     │
│  │  │Scanner       │ Scanner     │  │  │        │  ┌──────────────────────────────┐   │
│  │  ├──────────────┼─────────────┤  │  │        │  │    Benchmarking System       │   │
│  │  │Project Type  │ LLM         │  │  │ Evals  │  │  Coverage Rate / Hit Rate    │   │
│  │  │Scanner       │ Scanner     │  │  │ ──────►│  │  Precision / Recall          │   │
│  │  ├──────────────┼─────────────┤  │  │        │  │  Severity Distance           │   │
│  │  │RAG Scanner   │ ...         │  │  │        │  │  Consistency / Cost          │   │
│  │  └──────────────┴─────────────┘  │  │        │  └──────────────────────────────┘   │
│  └────────────┬─────────────────────┘  │        │                                     │
│               │                         │        │  ┌──────────────────────────────┐   │
│  ┌────────────▼─────────────────────┐  │        │  │       Expert Review          │   │
│  │        Deduplication             │  │        │  └──────────────────────────────┘   │
│  └────────────┬─────────────────────┘  │        └─────────────────────────────────────┘
│               │                         │
│  ┌────────────▼─────────────────────┐  │
│  │     Multi-Stage Validator        │  │
│  │  ┌─────────────────────────────┐ │  │
│  │  │  Invalid Rules Check        │ │  │
│  │  │  Main Validation            │ │  │
│  │  │  Missing Check              │ │  │
│  │  │  Intended Design Check      │ │  │
│  │  └─────────────────────────────┘ │  │
│  └────────────┬─────────────────────┘  │
│               │                         │
│  ┌────────────▼─────────────────────┐  │
│  │          Enhancer                │  │
│  └────────────┬─────────────────────┘  │
│               │                         │
│  ┌────────────▼─────────────────────┐  │
│  │       Preliminary Result         │  │
│  └──────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

**数据流说明：**

| 数据流 | 方向 | 说明 |
|--------|------|------|
| Feeds | AI Engine → Knowledge Base | 审计发现的漏洞、模式等写入知识库，持续扩充 |
| Evals | AI Engine → Benchmarking | 审计结果送入基准测试系统进行指标评估 |
| Improves | Benchmarking ↔ Expert Review | 基准测试结果驱动专家评审，专家反馈再优化基准 |
| Improves | Expert Review → Knowledge Base | 专家评审结果反哺知识库，形成完整闭环 |

---

## 3. 核心模块详细设计

### 3.1 规划器（Planner）

#### 3.1.1 功能描述

规划器是整个 AI 审计引擎的入口和调度中枢，负责：

- 接收审计任务（代码库、合约地址、配置等）；
- 分析目标特征，制定审计策略；
- 决策启用哪些扫描器及其优先级与权重；
- 协调各扫描器的并发执行与资源分配。

#### 3.1.2 输入

| 字段 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `target` | string | 是 | 审计目标（代码路径 / 合约地址） |
| `project_type` | enum | 否 | 项目类型（智能合约 / Web 服务 / 移动端等） |
| `audit_config` | object | 否 | 自定义审计配置（扫描深度、规则集等） |
| `priority` | enum | 否 | 任务优先级（High / Medium / Low） |

#### 3.1.3 输出

| 字段 | 类型 | 描述 |
|------|------|------|
| `scan_plan` | object | 扫描计划，包含扫描器列表及其参数 |
| `estimated_scope` | object | 预估扫描范围（文件数、行数等） |

#### 3.1.4 核心逻辑

1. **目标解析**：识别代码语言、框架、依赖，判断项目类型；
2. **历史检索**：从知识库中检索相似项目的历史审计策略；
3. **策略生成**：基于项目特征和知识库，生成最优扫描组合方案；
4. **任务编排**：将扫描计划分发至多扫描器模块，设置超时与重试策略。

---

### 3.2 多扫描器（Multi-Scanner）

多扫描器模块采用插件化架构，支持多种扫描技术并行运行，各扫描器独立产出候选漏洞列表，最终汇聚至去重模块。

#### 3.2.1 多智能体扫描器（Multi-Agent Scanner）

**设计目标**：模拟多名安全研究员协同审计，从不同视角发现漏洞。

**技术方案**：
- 部署多个独立 AI Agent，每个 Agent 配置不同的审计视角（如：攻击者视角、防御者视角、业务逻辑视角）；
- Agent 间通过消息协议共享中间发现，进行协作推理；
- 支持 Agent 动态扩缩容，根据代码规模自适应调整并发数。

**输出格式**：
```json
{
  "scanner": "multi_agent",
  "findings": [
    {
      "id": "MA-001",
      "type": "reentrancy",
      "severity": "critical",
      "location": { "file": "Contract.sol", "line": 42 },
      "description": "...",
      "confidence": 0.92
    }
  ]
}
```

#### 3.2.2 不变式扫描器（Invariant Scanner）

**设计目标**：自动推导并验证代码中的安全不变量（Invariants），发现违反不变量的执行路径。

**技术方案**：
- 静态分析代码，自动提取状态变量约束（如：余额不变量、权限不变量）；
- 使用形式化方法或符号执行验证不变量在所有执行路径下的成立性；
- 支持用户自定义不变量规则。

**典型不变量类型**：

| 类型 | 示例 |
|------|------|
| 算术不变量 | `totalSupply == sum(balances)` |
| 权限不变量 | `onlyOwner 函数调用前 msg.sender == owner` |
| 状态机不变量 | `状态转换路径合法性` |
| 资金守恒不变量 | `操作前后合约资金流向守恒` |

#### 3.2.3 项目类型扫描器（Project Type Scanner）

**设计目标**：针对特定项目类型加载专属规则集，提升特定领域的检测精度。

**技术方案**：
- 内置多种项目类型规则库（DeFi、NFT、跨链桥、借贷协议等）；
- 规则集以插件形式管理，支持热更新；
- 根据 Planner 识别的项目类型，自动选取最匹配的规则集。

**支持的项目类型**（初期）：

| 类型 | 检测重点 |
|------|----------|
| DeFi / AMM | 价格操纵、闪电贷攻击、滑点异常 |
| NFT | 元数据篡改、随机数漏洞、版税绕过 |
| 跨链桥 | 重放攻击、签名验证缺陷 |
| 借贷协议 | 清算逻辑、利率操纵、预言机攻击 |
| 治理合约 | 治理攻击、时间锁绕过 |

#### 3.2.4 大语言模型扫描器（LLM Scanner）

**设计目标**：利用 LLM 的自然语言理解能力，发现深层业务逻辑漏洞。

**技术方案**：
- 将代码分段输入 LLM，引导其进行安全分析；
- 使用 Chain-of-Thought（思维链）提示技术提升推理深度；
- 支持多模型集成（如：GPT-4、Claude、本地微调模型），通过投票机制降低单模型偏差；
- 上下文窗口管理：对大文件进行智能分块，保留关键上下文。

**Prompt 策略**：
- 系统提示：注入审计专家角色及领域知识；
- 用户提示：提供代码片段 + 历史相似漏洞案例（来自知识库 RAG）；
- 输出约束：要求结构化 JSON 输出，包含漏洞类型、位置、置信度。

#### 3.2.5 RAG 扫描器（RAG Scanner）

**设计目标**：基于检索增强生成技术，将历史漏洞库与当前代码进行语义匹配，发现已知漏洞模式的变体。

**技术方案**：
- 将代码片段向量化，与知识库中的历史漏洞向量进行相似度检索；
- 检索到的历史案例作为上下文，增强 LLM 的分析能力；
- 支持增量更新向量索引，新漏洞发现后实时入库。

**向量数据库选型**：优先支持 Pinecone、Weaviate、Qdrant。

---

### 3.3 去重模块（Deduplication）

#### 3.3.1 功能描述

多扫描器并行运行会产生大量重复或高度相似的发现，去重模块负责合并同类项，生成唯一候选漏洞集合。

#### 3.3.2 去重策略

| 策略 | 说明 |
|------|------|
| 精确匹配 | 相同文件、相同行号、相同漏洞类型 → 直接合并 |
| 语义相似 | 使用向量余弦相似度，阈值 ≥ 0.85 → 合并 |
| 位置聚合 | 同一函数/同一代码块的相关发现 → 聚合为一条 |
| 置信度加权 | 合并后取各来源置信度的加权平均值 |

#### 3.3.3 合并规则

- 保留置信度最高的描述作为主描述；
- 记录所有来源扫描器，增强可信度；
- 合并后的严重级别取各来源中的最高级别。

---

### 3.4 多阶段验证器（Multi-Stage Validator）

多阶段验证器对去重后的候选漏洞逐级过滤，是系统降低误报率的核心机制。

#### 3.4.1 第一阶段：无效规则检查（Invalid Rules Check）

**目标**：过滤掉基于过时、错误或不适用规则产生的误报。

**检查内容**：
- 规则版本与目标代码版本的兼容性；
- 规则适用范围（语言、框架、版本）匹配校验；
- 已知误报规则黑名单过滤。

**通过标准**：发现项所依赖的规则在当前上下文中合法有效。

#### 3.4.2 第二阶段：主验证（Main Validation）

**目标**：深度验证漏洞的真实可触发性。

**验证手段**：
- **数据流分析**：追踪污染数据从输入到危险操作的完整路径；
- **控制流分析**：验证漏洞触发路径在实际执行流中是否可达；
- **约束求解**：使用 SMT 求解器（如 Z3）验证触发条件的可满足性；
- **LLM 二次确认**：对高置信度但逻辑复杂的发现，使用 LLM 进行语义层面的二次验证。

**输出**：每个发现附带验证结论（Confirmed / Likely / Uncertain / False Positive）及置信度更新。

#### 3.4.3 第三阶段：遗漏检查（Missing Check）

**目标**：发现扫描器可能遗漏的漏洞，确保覆盖率。

**检查策略**：
- 对照知识库中该项目类型的标准漏洞检查清单（Checklist），逐项核查；
- 对代码中高风险区域（外部调用、权限控制、资金操作等）进行专项复查；
- 输出覆盖率报告，标记未覆盖的风险点。

#### 3.4.4 第四阶段：设计意图检查（Intended Design Check）

**目标**：区分"安全漏洞"与"设计决策"，避免将业务逻辑合理实现误判为漏洞。

**检查策略**：
- 分析代码注释、文档、NatSpec 等说明，理解开发者意图；
- 对照项目白皮书、README 等文档，验证实现是否符合设计规范；
- 对疑似"故意设计"的行为，标注为 `by_design`，附上理由，而非直接删除。

---

### 3.5 增强器（Enhancer）

#### 3.5.1 功能描述

增强器在验证完成后，对最终保留的漏洞发现进行质量增强：

- **描述增强**：生成详细、规范、可读性强的漏洞描述；
- **影响分析**：评估漏洞的业务影响范围（资金损失、权限劫持等）；
- **PoC 生成**：尝试自动生成概念验证代码（Proof of Concept），提升可信度；
- **修复建议**：基于知识库生成针对性的修复方案；
- **严重性校准**：综合多维度指标（CVSS、业务影响、可利用性）最终评定严重等级。

#### 3.5.2 严重性等级定义

| 等级 | CVSS 参考范围 | 描述 |
|------|--------------|------|
| Critical | 9.0 - 10.0 | 可直接导致资金损失或系统完全失控 |
| High | 7.0 - 8.9 | 严重影响系统安全性，需立即修复 |
| Medium | 4.0 - 6.9 | 存在安全风险，建议尽快修复 |
| Low | 0.1 - 3.9 | 安全影响有限，建议修复 |
| Informational | N/A | 信息性发现，代码质量或最佳实践建议 |

#### 3.5.3 输出（Preliminary Result）

```json
{
  "audit_id": "AUD-2026-001",
  "target": "Project XYZ",
  "scan_duration_seconds": 142,
  "summary": {
    "total_findings": 12,
    "critical": 2,
    "high": 4,
    "medium": 3,
    "low": 2,
    "informational": 1
  },
  "findings": [
    {
      "id": "FIND-001",
      "title": "Reentrancy in withdraw()",
      "severity": "critical",
      "category": "reentrancy",
      "location": { "file": "Vault.sol", "function": "withdraw", "line": 87 },
      "description": "...",
      "impact": "攻击者可通过重入攻击耗尽合约所有资金",
      "recommendation": "使用 Checks-Effects-Interactions 模式，或添加 ReentrancyGuard",
      "poc": "...",
      "sources": ["multi_agent", "llm"],
      "confidence": 0.95,
      "validation_status": "confirmed"
    }
  ]
}
```

---

## 4. 反馈闭环系统

反馈闭环系统与 AI 审计引擎并行运行，持续收集审计结果、评估系统质量，并将改进反哺回系统。

### 4.1 知识库（Knowledge Base）

#### 4.1.1 知识库组成

| 子库 | 内容 | 用途 |
|------|------|------|
| 漏洞库（Vulnerabilities） | 已知漏洞的详细描述、代码模式、影响分析 | 供 RAG Scanner 检索 |
| 攻击模式库（Exploit Patterns） | 攻击向量、Payload 模板、利用路径 | 辅助验证器判断可利用性 |
| 审计发现库（Audit Findings） | 历史审计的真实发现案例（含 FP/FN 标注） | 提升扫描器召回率 |
| 检查清单库（Checklists） | 按项目类型分类的标准检查项 | 遗漏检查阶段使用 |
| RAG 向量数据库 | 代码片段与漏洞的向量表示 | 语义相似检索 |

#### 4.1.2 知识库更新机制

- **自动写入**：每次审计完成后，经人工或半自动确认的发现自动入库；
- **专家标注**：专家评审环节对 FP/FN 进行标注，反哺模型训练；
- **外部同步**：定期同步 CVE、SWC（Smart Contract Weakness Classification）等外部漏洞数据库；
- **版本管理**：知识库条目带版本号，支持回溯。

### 4.2 基准测试系统（Benchmarking System）

#### 4.2.1 核心评估指标

| 指标 | 定义 | 计算方式 |
|------|------|----------|
| **覆盖率（Coverage Rate）** | 系统发现的真实漏洞占所有真实漏洞的比例 | TP / (TP + FN) |
| **命中率（Hit Rate）** | 在审计发现中真实漏洞的占比（精确率） | TP / (TP + FP) |
| **精确率（Precision）** | 同命中率 | TP / (TP + FP) |
| **召回率（Recall）** | 同覆盖率 | TP / (TP + FN) |
| **严重性距离（Severity Distance）** | 预测严重级别与专家标注的平均偏差 | avg(\|pred_sev - true_sev\|) |
| **一致性（Consistency）** | 对同一代码多次审计结果的一致程度 | Jaccard Similarity |
| **成本（Cost）** | 每次审计消耗的计算资源（Token、API 调用、时长） | 统计汇总 |

#### 4.2.2 基准数据集

- 内置标注数据集（含已知 TP/FP/FN 标注的历史项目）；
- 支持自定义黄金数据集上传；
- 定期发布系统版本的 Benchmark 报告。

#### 4.2.3 告警与触发机制

当核心指标低于预设阈值时，自动触发专家评审流程：

| 指标 | 告警阈值 |
|------|---------|
| Coverage Rate | < 0.85 |
| Precision | < 0.80 |
| Consistency | < 0.90 |

### 4.3 专家评审（Expert Review）

#### 4.3.1 角色与职责

| 角色 | 职责 |
|------|------|
| 安全专家 | 对系统输出进行人工复核，标注 FP/FN，提供修复意见 |
| 规则工程师 | 基于 FP/FN 反馈更新规则库，优化无效规则黑名单 |
| 模型工程师 | 利用标注数据微调 LLM 扫描器，提升检测精度 |
| 知识库管理员 | 审核并入库经专家确认的漏洞案例 |

#### 4.3.2 评审工作流

```
Benchmarking 触发 → 专家任务分配 → 人工复核（FP/FN 标注）
                                        │
                    ┌───────────────────┼──────────────────┐
                    ▼                   ▼                  ▼
               更新规则库         优化 Prompt/       入库知识库
                                  微调模型
```

---

## 5. 数据流与接口设计

### 5.1 系统主数据流

```
[用户提交审计任务]
        │
        ▼
[Planner: 生成扫描计划]
        │
        ▼ (并行)
[Multi-Scanner: 各扫描器并行执行]
   ├── Multi-Agent Scanner
   ├── Invariant Scanner
   ├── Project Type Scanner
   ├── LLM Scanner
   └── RAG Scanner
        │
        ▼ (汇聚)
[Deduplication: 去重合并]
        │
        ▼ (串行)
[Multi-Stage Validator]
   ├── Invalid Rules Check
   ├── Main Validation
   ├── Missing Check
   └── Intended Design Check
        │
        ▼
[Enhancer: 描述/修复建议生成]
        │
        ▼
[Preliminary Result: 输出审计报告]
        │
        ├──── Feeds ────► [Knowledge Base: 新发现入库]
        │
        └──── Evals ────► [Benchmarking System: 指标评估]
                                    │
                                    ▼
                          [Expert Review: 人工复核]
                                    │
                          [Improves Knowledge Base & Model]
```

### 5.2 对外 API 接口（REST）

#### 提交审计任务

```
POST /api/v1/audit/submit
Content-Type: application/json

{
  "target_type": "contract" | "repository",
  "target_url": "https://...",
  "project_type": "defi" | "nft" | "bridge" | "governance" | "other",
  "config": {
    "scan_depth": "standard" | "deep",
    "rule_sets": ["erc20", "reentrancy", ...],
    "timeout_seconds": 300
  }
}

Response 200:
{
  "audit_id": "AUD-2026-001",
  "status": "queued",
  "estimated_duration_seconds": 120
}
```

#### 查询审计状态

```
GET /api/v1/audit/{audit_id}/status

Response 200:
{
  "audit_id": "AUD-2026-001",
  "status": "running" | "completed" | "failed",
  "progress": 0.65,
  "current_stage": "validation"
}
```

#### 获取审计报告

```
GET /api/v1/audit/{audit_id}/report?format=json|pdf|markdown

Response 200: [审计报告内容]
```

---

## 6. 非功能性需求

### 6.1 性能需求

| 指标 | 要求 |
|------|------|
| 单合约（< 1000 行）审计时长 | ≤ 3 分钟 |
| 中型项目（1000 - 10000 行）审计时长 | ≤ 15 分钟 |
| 大型项目（> 10000 行）审计时长 | ≤ 60 分钟 |
| API 响应时间（任务提交） | ≤ 500ms |
| 系统并发审计任务数 | ≥ 50 |

### 6.2 可靠性需求

- 系统可用性：SLA ≥ 99.5%；
- 扫描任务失败自动重试（最多 3 次），记录失败原因；
- 关键模块（Validator、Knowledge Base）支持主备切换。

### 6.3 安全需求

- 所有审计目标代码在隔离沙箱环境中处理，禁止外部网络访问；
- 用户数据（代码、报告）按租户隔离存储，加密保存；
- API 接口需身份认证（JWT / API Key）；
- 审计日志完整保存，支持操作审计。

### 6.4 可扩展性需求

- 扫描器模块采用插件化设计，支持新增扫描器而不影响现有流程；
- 规则库和知识库支持热更新，无需重启服务；
- 支持水平扩展，通过增加计算节点提升并发能力。

### 6.5 可观测性需求

- 全链路追踪（OpenTelemetry）；
- 结构化日志（JSON 格式，按 audit_id 聚合）；
- 指标监控（Prometheus + Grafana）：扫描延迟、队列深度、FP 率等；
- 告警规则：关键指标超阈值自动告警（PagerDuty / 钉钉）。

---

## 7. 系统集成与部署

### 7.1 部署架构

- **容器化**：所有服务打包为 Docker 镜像，使用 Kubernetes 编排；
- **扫描器工作节点**：独立 Pod，支持自动扩缩容（HPA）；
- **知识库服务**：独立部署，提供高可用向量检索服务；
- **消息队列**：使用 Kafka 或 RabbitMQ 解耦任务提交与执行。

### 7.2 外部依赖

| 依赖 | 用途 | 备注 |
|------|------|------|
| LLM API（OpenAI / Anthropic / 自部署） | LLM Scanner 推理 | 需要 API Key |
| 向量数据库（Qdrant / Pinecone） | RAG 检索 | 可自部署 |
| SMT 求解器（Z3） | 约束求解验证 | 开源，内嵌部署 |
| 代码分析框架（Slither / Semgrep） | 静态分析基础 | 开源 |

### 7.3 CI/CD 集成

支持通过 GitHub Actions / GitLab CI 触发自动审计：

```yaml
# .github/workflows/audit.yml 示例
on: [pull_request]
jobs:
  ai-audit:
    runs-on: ubuntu-latest
    steps:
      - uses: ai-audit-action@v1
        with:
          api_key: ${{ secrets.AI_AUDIT_KEY }}
          fail_on_severity: high
```

---

## 8. 风险与约束

| 风险 | 等级 | 缓解措施 |
|------|------|----------|
| LLM 幻觉导致高误报率 | 高 | 多阶段验证器过滤 + 多模型交叉验证 |
| 代码上下文超出 LLM 窗口限制 | 中 | 智能分块策略 + 摘要压缩技术 |
| 新型漏洞模式知识库缺失 | 中 | 定期外部知识同步 + 专家持续标注 |
| 大规模项目扫描超时 | 中 | 超时熔断 + 分模块增量扫描 |
| 代码数据安全与隐私泄露 | 高 | 沙箱隔离 + 数据加密 + 合规审查 |
| 依赖第三方 LLM API 服务中断 | 中 | 多模型 fallback + 本地模型备份 |

---

## 9. 术语表

| 术语 | 说明 |
|------|------|
| RAG | Retrieval-Augmented Generation，检索增强生成 |
| LLM | Large Language Model，大语言模型 |
| SMT | Satisfiability Modulo Theories，可满足性模理论（形式化验证方法） |
| TP | True Positive，真阳性（正确识别的漏洞） |
| FP | False Positive，假阳性（误报） |
| FN | False Negative，假阴性（漏报） |
| PoC | Proof of Concept，概念验证 |
| NatSpec | Ethereum 自然语言规范注释格式 |
| HPA | Horizontal Pod Autoscaler，Kubernetes 水平自动扩缩容 |
| SWC | Smart Contract Weakness Classification，智能合约弱点分类 |
| Invariant | 不变量，在程序执行过程中始终保持为真的条件 |
| CVSS | Common Vulnerability Scoring System，通用漏洞评分系统 |
| AMM | Automated Market Maker，自动做市商（DeFi 协议类型） |
