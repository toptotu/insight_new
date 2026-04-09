# AI 智能审计系统特性设计说明书

**文档版本**：v1.0  
**创建日期**：2026-04-09  
**关联文档**：AI_Audit_Design_Specification.md（需求说明书）  
**技术栈**：Python · LangChain · OpenCode · FastAPI · React · Qdrant · PostgreSQL

---

## 目录

1. [特性总览](#1-特性总览)
2. [Scanner 系统特性](#2-scanner-系统特性)
   - F-S01 [智能规划器特性](#f-s01-智能规划器特性)
   - F-S02 [多智能体扫描特性](#f-s02-多智能体扫描特性)
   - F-S03 [不变式扫描特性](#f-s03-不变式扫描特性)
   - F-S04 [项目类型专项扫描特性](#f-s04-项目类型专项扫描特性)
   - F-S05 [LLM 扫描特性](#f-s05-llm-扫描特性)
   - F-S06 [RAG 语义扫描特性](#f-s06-rag-语义扫描特性)
   - F-S07 [去重合并特性](#f-s07-去重合并特性)
   - F-S08 [多阶段验证特性](#f-s08-多阶段验证特性)
   - F-S09 [增强报告生成特性](#f-s09-增强报告生成特性)
3. [Feedback 系统特性](#3-feedback-系统特性)
   - F-F01 [知识库管理特性](#f-f01-知识库管理特性)
   - F-F02 [基准测试与指标评估特性](#f-f02-基准测试与指标评估特性)
   - F-F03 [专家评审工作台特性](#f-f03-专家评审工作台特性)
   - F-F04 [闭环学习与模型优化特性](#f-f04-闭环学习与模型优化特性)
4. [UI 特性](#4-ui-特性)
   - F-U01 [审计任务提交面板](#f-u01-审计任务提交面板)
   - F-U02 [实时扫描进度监控](#f-u02-实时扫描进度监控)
   - F-U03 [审计报告可视化](#f-u03-审计报告可视化)
   - F-U04 [知识库浏览与管理界面](#f-u04-知识库浏览与管理界面)
   - F-U05 [基准测试仪表板](#f-u05-基准测试仪表板)
   - F-U06 [专家评审工作台界面](#f-u06-专家评审工作台界面)
5. [特性依赖矩阵](#5-特性依赖矩阵)
6. [接受标准（Acceptance Criteria）](#6-接受标准)

---

## 1. 特性总览

| 特性 ID | 名称 | 所属系统 | 优先级 | 实现方式 |
|---------|------|---------|--------|---------|
| F-S01 | 智能规划器 | Scanner | P0 | LangChain Agent + LLM |
| F-S02 | 多智能体扫描 | Scanner | P0 | LangChain Multi-Agent |
| F-S03 | 不变式扫描 | Scanner | P1 | OpenCode AST + Z3 |
| F-S04 | 项目类型专项扫描 | Scanner | P1 | Rule Engine + Semgrep |
| F-S05 | LLM 扫描 | Scanner | P0 | LangChain LLM Chain |
| F-S06 | RAG 语义扫描 | Scanner | P0 | LangChain RAG + Qdrant |
| F-S07 | 去重合并 | Scanner | P0 | 向量相似度 + 规则引擎 |
| F-S08 | 多阶段验证 | Scanner | P0 | LangChain Chain + Z3 |
| F-S09 | 增强报告生成 | Scanner | P0 | LLM + Template Engine |
| F-F01 | 知识库管理 | Feedback | P0 | Qdrant + PostgreSQL |
| F-F02 | 基准测试与指标评估 | Feedback | P1 | Python 计算引擎 |
| F-F03 | 专家评审工作台 | Feedback | P1 | FastAPI + React |
| F-F04 | 闭环学习与模型优化 | Feedback | P2 | Fine-tuning Pipeline |
| F-U01 | 审计任务提交面板 | UI | P0 | React + FastAPI |
| F-U02 | 实时扫描进度监控 | UI | P0 | WebSocket + React |
| F-U03 | 审计报告可视化 | UI | P0 | React + ECharts |
| F-U04 | 知识库浏览与管理界面 | UI | P1 | React |
| F-U05 | 基准测试仪表板 | UI | P1 | React + ECharts |
| F-U06 | 专家评审工作台界面 | UI | P1 | React |

---

## 2. Scanner 系统特性

### F-S01 智能规划器特性

#### 特性描述

规划器作为系统入口，接收审计任务请求，利用 LangChain Agent 进行目标分析与策略规划，输出结构化扫描计划。

#### 详细设计

**实现技术**：LangChain `AgentExecutor` + OpenAI Functions / Claude Tool Use

**Agent 工具集**：

| 工具名 | 功能 | 实现方式 |
|--------|------|---------|
| `analyze_target` | 识别代码语言、框架、项目类型 | OpenCode AST 解析 + 文件指纹 |
| `query_history_strategy` | 检索知识库中相似项目的历史扫描策略 | RAG 语义检索 |
| `estimate_scope` | 预估扫描范围（文件数、行数、复杂度） | 静态代码度量 |
| `generate_scan_plan` | 生成最优扫描器组合与参数配置 | LLM 推理 |

**核心数据模型**：

```python
class AuditTask(BaseModel):
    task_id: str
    target_path: str
    project_type: Optional[ProjectType]
    scan_depth: ScanDepth = ScanDepth.STANDARD
    priority: Priority = Priority.MEDIUM
    config: Dict[str, Any] = {}

class ScanPlan(BaseModel):
    task_id: str
    enabled_scanners: List[ScannerType]
    scanner_configs: Dict[ScannerType, Dict]
    estimated_files: int
    estimated_lines: int
    timeout_seconds: int
```

**Planner 提示词策略**：

```
System: 你是一位资深的代码安全审计专家。你的任务是分析给定的代码项目并制定最优的安全审计扫描策略。

根据以下项目信息，制定扫描计划：
- 目标路径: {target_path}
- 检测到的项目类型: {detected_type}
- 代码规模: {scope_info}
- 历史相似项目策略: {history_strategy}

请输出JSON格式的扫描计划，包括启用的扫描器列表、各扫描器的配置参数和优先级。
```

**错误处理**：
- 目标路径不存在 → 返回 `TaskError.INVALID_TARGET`；
- 无法识别项目类型 → 默认使用通用扫描策略；
- LLM 调用超时 → 降级为基于规则的静态策略生成。

---

### F-S02 多智能体扫描特性

#### 特性描述

基于 LangChain 的 Multi-Agent 框架，部署多个具有不同安全审计视角的 Agent，并行扫描目标代码，通过协作机制汇聚发现。

#### 详细设计

**Agent 角色定义**：

| Agent 角色 | 审计视角 | 核心工具 | 专注领域 |
|-----------|---------|---------|---------|
| `AttackerAgent` | 攻击者视角 | `code_trace`, `exploit_search` | 可利用漏洞 |
| `DefenderAgent` | 防御者视角 | `pattern_match`, `rule_check` | 防御缺失 |
| `LogicAgent` | 业务逻辑视角 | `flow_analysis`, `invariant_check` | 逻辑漏洞 |
| `ComplianceAgent` | 合规视角 | `checklist_scan`, `standard_check` | 合规问题 |

**实现框架**：

使用 LangChain 的 `langgraph` 构建多 Agent 协作图：

```python
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage

class MultiAgentScanner:
    def __init__(self, llm, tools, knowledge_base):
        self.agents = {
            "attacker": self._build_agent("attacker", llm, tools),
            "defender": self._build_agent("defender", llm, tools),
            "logic":    self._build_agent("logic",    llm, tools),
            "compliance": self._build_agent("compliance", llm, tools),
        }
        self.graph = self._build_collaboration_graph()

    def _build_collaboration_graph(self) -> StateGraph:
        graph = StateGraph(ScanState)
        for role, agent in self.agents.items():
            graph.add_node(role, agent)
        # 各 Agent 独立运行后汇聚至聚合节点
        graph.add_node("aggregator", self._aggregate_findings)
        for role in self.agents:
            graph.add_edge(role, "aggregator")
        graph.set_entry_point("attacker")  # 并行入口
        graph.add_edge("aggregator", END)
        return graph.compile()

    async def scan(self, code_chunks: List[CodeChunk]) -> List[Finding]:
        state = ScanState(code_chunks=code_chunks, findings=[])
        result = await self.graph.ainvoke(state)
        return result["findings"]
```

**Agent 间通信协议**：

```python
class AgentMessage(BaseModel):
    sender: str
    message_type: Literal["finding_hint", "context_share", "validation_request"]
    payload: Dict[str, Any]
    timestamp: datetime
```

**并发策略**：
- 4 个 Agent 并行运行，使用 `asyncio.gather` 管理；
- 每个 Agent 独立处理代码分块列表；
- 支持 Agent 间通过消息队列共享中间发现（`finding_hint`），触发交叉验证。

---

### F-S03 不变式扫描特性

#### 特性描述

基于 OpenCode 的 AST 解析能力，自动推导代码中的安全不变量，并通过 Z3 SMT 求解器验证不变量的成立性。

#### 详细设计

**处理流程**：

```
源代码
  │
  ▼ OpenCode AST 解析
抽象语法树 (AST)
  │
  ▼ 不变量提取器 (InvariantExtractor)
不变量候选列表
  │
  ▼ Z3 约束编码器 (ConstraintEncoder)
SMT 约束公式
  │
  ▼ Z3 求解器验证
违反不变量的反例 (Counterexample)
  │
  ▼ 发现转化器 (FindingConverter)
Finding 列表
```

**支持的不变量类型**：

```python
class InvariantType(Enum):
    ARITHMETIC      = "arithmetic"      # totalSupply == sum(balances)
    ACCESS_CONTROL  = "access_control"  # onlyOwner modifier
    STATE_MACHINE   = "state_machine"   # 状态转换合法性
    FUND_CONSERVATION = "fund_conservation"  # 资金守恒
    REENTRANCY_GUARD  = "reentrancy_guard"   # 重入防护

class Invariant(BaseModel):
    invariant_id: str
    invariant_type: InvariantType
    description: str
    formal_expression: str  # Z3 可解析的形式化表达
    source_location: CodeLocation
    user_defined: bool = False
```

**OpenCode 集成**：

使用 OpenCode 的代码理解能力进行语义级 AST 分析：

```python
class OpenCodeASTParser:
    def parse_invariants(self, source_code: str, lang: str) -> List[Invariant]:
        # 调用 OpenCode 分析代码结构，提取状态变量、函数约束
        analysis = opencode_client.analyze(
            code=source_code,
            language=lang,
            focus=["state_variables", "function_preconditions", "postconditions"]
        )
        return self._extract_invariants(analysis)
```

---

### F-S04 项目类型专项扫描特性

#### 特性描述

根据项目类型加载对应规则集，基于 Semgrep 规则引擎对代码进行精确模式匹配扫描。

#### 详细设计

**规则集注册表**：

```python
RULESET_REGISTRY = {
    ProjectType.DEFI: [
        "rules/defi/price-manipulation.yaml",
        "rules/defi/flash-loan-attack.yaml",
        "rules/defi/slippage-check.yaml",
        "rules/defi/oracle-manipulation.yaml",
    ],
    ProjectType.NFT: [
        "rules/nft/metadata-tampering.yaml",
        "rules/nft/randomness-vulnerability.yaml",
        "rules/nft/royalty-bypass.yaml",
    ],
    ProjectType.BRIDGE: [
        "rules/bridge/replay-attack.yaml",
        "rules/bridge/signature-verification.yaml",
    ],
    ProjectType.GOVERNANCE: [
        "rules/governance/governance-attack.yaml",
        "rules/governance/timelock-bypass.yaml",
    ],
    ProjectType.GENERIC: [
        "rules/common/reentrancy.yaml",
        "rules/common/integer-overflow.yaml",
        "rules/common/access-control.yaml",
        "rules/common/unchecked-return.yaml",
    ],
}
```

**Semgrep 规则格式（示例）**：

```yaml
# rules/defi/price-manipulation.yaml
rules:
  - id: defi-price-manipulation
    pattern: |
      $PRICE = $ORACLE.getPrice(...)
      ...
      $AMOUNT = $BALANCE * $PRICE
    message: "潜在的价格操纵漏洞：价格来源于可操纵的预言机，未进行 TWAP 验证"
    severity: HIGH
    languages: [solidity]
    metadata:
      category: price-manipulation
      cwe: CWE-682
```

**热更新机制**：

```python
class RulesetManager:
    def reload_rules(self, project_type: ProjectType) -> List[Rule]:
        # 从知识库拉取最新规则版本，无需重启服务
        rules = self.knowledge_base.get_latest_rules(project_type)
        self._rule_cache[project_type] = rules
        return rules
```

---

### F-S05 LLM 扫描特性

#### 特性描述

基于 LangChain LLMChain，使用 Chain-of-Thought 提示技术引导 LLM 进行深层业务逻辑漏洞分析，支持多模型投票机制。

#### 详细设计

**代码分块策略**：

```python
class CodeChunker:
    MAX_CHUNK_TOKENS = 4096
    OVERLAP_TOKENS = 512

    def chunk_by_function(self, source: str) -> List[CodeChunk]:
        # 按函数粒度切分，保留函数间依赖上下文
        functions = self._extract_functions(source)
        chunks = []
        for func in functions:
            if func.token_count <= self.MAX_CHUNK_TOKENS:
                chunks.append(CodeChunk(content=func.code, context=func.imports))
            else:
                chunks.extend(self._sliding_window_split(func.code))
        return chunks
```

**Chain-of-Thought 提示模板**：

```python
AUDIT_COT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """你是世界顶级的智能合约安全审计专家，拥有10年以上的安全审计经验。

你的审计方法论：
1. 首先识别代码的核心功能和业务逻辑
2. 分析所有外部调用和状态变更
3. 检查权限控制和访问控制
4. 识别潜在的攻击面
5. 评估每个发现的可利用性

相关历史漏洞案例：
{historical_cases}

请严格按照以下JSON格式输出审计结果，不要输出任何其他内容。"""),
    ("human", """请对以下代码进行安全审计：

```{language}
{code}
```

请按步骤思考，然后输出JSON格式的审计发现列表。""")
])
```

**多模型投票机制**：

```python
class VotingLLMScanner:
    def __init__(self, models: List[BaseLLM]):
        self.models = models  # [GPT-4, Claude-3, Gemini-Pro]

    async def scan_with_voting(self, chunk: CodeChunk) -> List[Finding]:
        tasks = [self._scan_with_model(m, chunk) for m in self.models]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        valid_results = [r for r in results if not isinstance(r, Exception)]
        return self._vote_and_merge(valid_results)

    def _vote_and_merge(self, results: List[List[Finding]]) -> List[Finding]:
        # 多数投票：至少2个模型认同的发现才保留
        finding_votes: Dict[str, List[Finding]] = defaultdict(list)
        for findings in results:
            for f in findings:
                key = f"{f.location.file}:{f.location.line}:{f.category}"
                finding_votes[key].append(f)
        threshold = max(1, len(results) // 2)
        return [
            self._merge_findings(findings)
            for key, findings in finding_votes.items()
            if len(findings) >= threshold
        ]
```

---

### F-S06 RAG 语义扫描特性

#### 特性描述

基于 LangChain RAG 链和 Qdrant 向量数据库，将当前代码与历史漏洞库进行语义匹配，发现已知漏洞模式的变体。

#### 详细设计

**RAG 链构建**：

```python
from langchain.chains import RetrievalQA
from langchain_community.vectorstores import Qdrant
from langchain_openai import OpenAIEmbeddings

class RAGScanner:
    def __init__(self, qdrant_client, collection_name: str, llm: BaseLLM):
        self.embeddings = OpenAIEmbeddings()
        self.vectorstore = Qdrant(
            client=qdrant_client,
            collection_name=collection_name,
            embeddings=self.embeddings,
        )
        self.retriever = self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 5, "score_threshold": 0.75}
        )
        self.rag_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=self.retriever,
            return_source_documents=True,
        )

    async def scan(self, chunk: CodeChunk) -> List[Finding]:
        query = f"分析以下代码是否存在已知的安全漏洞模式：\n{chunk.content}"
        result = await self.rag_chain.ainvoke({"query": query})
        return self._parse_findings(result, chunk)
```

**向量入库流程**：

```python
class KnowledgeIngester:
    async def ingest_vulnerability(self, vuln: Vulnerability):
        # 将漏洞的代码片段、描述、类型向量化后入库
        document = Document(
            page_content=vuln.code_pattern,
            metadata={
                "vuln_id": vuln.id,
                "severity": vuln.severity,
                "category": vuln.category,
                "description": vuln.description,
                "source": vuln.source,
            }
        )
        await self.vectorstore.aadd_documents([document])
```

**增量索引更新**：
- 新漏洞发现确认后，触发异步入库任务；
- 支持批量导入 CVE/SWC 数据库；
- 索引更新不影响在线查询服务。

---

### F-S07 去重合并特性

#### 特性描述

对多扫描器的并行输出进行三级去重，生成唯一的候选漏洞集合。

#### 详细设计

**三级去重流水线**：

```python
class DeduplicationPipeline:
    async def deduplicate(self, all_findings: List[Finding]) -> List[Finding]:
        # 第一级：精确匹配去重
        exact_deduped = self._exact_dedup(all_findings)
        # 第二级：语义相似去重
        semantic_deduped = await self._semantic_dedup(exact_deduped)
        # 第三级：位置聚合
        location_merged = self._location_merge(semantic_deduped)
        return location_merged

    def _exact_dedup(self, findings: List[Finding]) -> List[Finding]:
        seen = {}
        for f in findings:
            key = f"{f.location.file}:{f.location.line}:{f.category}"
            if key not in seen or f.confidence > seen[key].confidence:
                seen[key] = f
            else:
                seen[key].sources.extend(f.sources)
        return list(seen.values())

    async def _semantic_dedup(self, findings: List[Finding]) -> List[Finding]:
        if len(findings) < 2:
            return findings
        embeddings = await self.embed_model.aembed_documents(
            [f.description for f in findings]
        )
        # 使用 HDBSCAN 聚类，相似度 > 0.85 的发现合并为一组
        clusters = self._cluster(embeddings, threshold=0.85)
        return [self._merge_cluster(findings, cluster) for cluster in clusters]
```

**合并规则**：

```python
def _merge_cluster(self, findings: List[Finding], cluster: List[int]) -> Finding:
    cluster_findings = [findings[i] for i in cluster]
    best = max(cluster_findings, key=lambda f: f.confidence)
    merged = best.model_copy()
    merged.sources = list({s for f in cluster_findings for s in f.sources})
    merged.severity = max(f.severity for f in cluster_findings)
    merged.confidence = sum(f.confidence for f in cluster_findings) / len(cluster_findings)
    return merged
```

---

### F-S08 多阶段验证特性

#### 特性描述

对候选漏洞进行四阶段串行验证，逐步过滤误报，输出带验证状态的漏洞列表。

#### 详细设计

**验证器链（Chain of Validators）**：

```python
class MultiStageValidator:
    def __init__(self, llm, knowledge_base, z3_engine):
        self.stages = [
            InvalidRulesChecker(knowledge_base),
            MainValidator(llm, z3_engine),
            MissingChecker(llm, knowledge_base),
            IntendedDesignChecker(llm),
        ]

    async def validate(
        self, findings: List[Finding], context: AuditContext
    ) -> ValidationResult:
        current = findings
        stage_reports = []
        for stage in self.stages:
            current, report = await stage.run(current, context)
            stage_reports.append(report)
            if not current:
                break
        return ValidationResult(
            validated_findings=current,
            stage_reports=stage_reports,
            filtered_count=len(findings) - len(current),
        )
```

**第一阶段：无效规则检查**

```python
class InvalidRulesChecker:
    async def run(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], StageReport]:
        valid = []
        filtered = []
        for finding in findings:
            rule = self.kb.get_rule(finding.rule_id)
            if rule and self._is_applicable(rule, context):
                valid.append(finding)
            else:
                filtered.append(finding)
                finding.validation_status = ValidationStatus.FALSE_POSITIVE
                finding.filter_reason = "rule_not_applicable"
        return valid, StageReport(stage="invalid_rules", filtered=filtered)
```

**第二阶段：主验证（LLM + Z3）**

```python
class MainValidator:
    async def run(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], StageReport]:
        tasks = [self._validate_finding(f, context) for f in findings]
        results = await asyncio.gather(*tasks)
        confirmed = [f for f, status in results if status != ValidationStatus.FALSE_POSITIVE]
        return confirmed, StageReport(stage="main_validation", results=results)

    async def _validate_finding(
        self, finding: Finding, context: AuditContext
    ) -> Tuple[Finding, ValidationStatus]:
        # 尝试 Z3 形式化验证
        if finding.has_formal_constraint:
            z3_result = self.z3_engine.verify(finding.constraint, context.code_model)
            if z3_result.is_unsat:
                finding.validation_status = ValidationStatus.FALSE_POSITIVE
                return finding, ValidationStatus.FALSE_POSITIVE

        # LLM 语义验证
        validation_prompt = VALIDATION_PROMPT.format(
            finding=finding.model_dump_json(),
            code_context=context.get_code_context(finding.location)
        )
        llm_verdict = await self.llm.ainvoke(validation_prompt)
        status = self._parse_verdict(llm_verdict)
        finding.validation_status = status
        finding.confidence = self._update_confidence(finding.confidence, status)
        return finding, status
```

**第三阶段：遗漏检查**

```python
class MissingChecker:
    async def run(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], StageReport]:
        checklist = self.kb.get_checklist(context.project_type)
        covered_categories = {f.category for f in findings}
        missing_checks = [
            item for item in checklist
            if item.category not in covered_categories
        ]
        # 对未覆盖的高风险项，进行补充扫描
        supplementary = await self._targeted_scan(missing_checks, context)
        all_findings = findings + supplementary
        coverage_rate = len(covered_categories) / len(checklist) if checklist else 1.0
        return all_findings, StageReport(
            stage="missing_check",
            coverage_rate=coverage_rate,
            supplementary_count=len(supplementary),
        )
```

**第四阶段：设计意图检查**

```python
class IntendedDesignChecker:
    async def run(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], StageReport]:
        result = []
        by_design = []
        for finding in findings:
            verdict = await self._check_design_intent(finding, context)
            if verdict.is_by_design:
                finding.validation_status = ValidationStatus.BY_DESIGN
                finding.design_rationale = verdict.rationale
                by_design.append(finding)
            else:
                result.append(finding)
        return result, StageReport(
            stage="intended_design",
            by_design_count=len(by_design),
            by_design_items=by_design,
        )
```

---

### F-S09 增强报告生成特性

#### 特性描述

对验证通过的漏洞进行描述增强、影响分析、PoC 生成、修复建议生成，输出结构化审计报告。

#### 详细设计

**增强流水线**：

```python
class Enhancer:
    async def enhance(
        self, findings: List[Finding], context: AuditContext
    ) -> AuditReport:
        enhanced = await asyncio.gather(
            *[self._enhance_finding(f, context) for f in findings]
        )
        return AuditReport(
            audit_id=context.audit_id,
            target=context.target,
            scan_duration=context.elapsed_seconds,
            summary=self._build_summary(enhanced),
            findings=list(enhanced),
            generated_at=datetime.utcnow(),
        )

    async def _enhance_finding(self, finding: Finding, context: AuditContext) -> Finding:
        # 并行执行各增强步骤
        description, impact, poc, recommendation = await asyncio.gather(
            self._enhance_description(finding, context),
            self._analyze_impact(finding, context),
            self._generate_poc(finding, context),
            self._generate_recommendation(finding, context),
        )
        return finding.model_copy(update={
            "description": description,
            "impact": impact,
            "poc": poc,
            "recommendation": recommendation,
            "severity": self._calibrate_severity(finding, impact),
        })
```

**PoC 生成**（基于 LLM）：

```python
POC_GENERATION_PROMPT = """
基于以下漏洞信息，生成可验证该漏洞的最小化 PoC 代码：

漏洞类型: {category}
漏洞位置: {location}
漏洞描述: {description}
相关代码: {code_context}

要求：
1. PoC 代码必须最小化，仅展示漏洞触发路径
2. 添加注释说明每个步骤的目的
3. 如无法生成可执行 PoC，说明原因并提供攻击思路
"""
```

**严重性校准矩阵**：

```python
def _calibrate_severity(self, finding: Finding, impact: ImpactAnalysis) -> Severity:
    base_score = CVSS_BASE_SCORES[finding.category]
    modifiers = {
        "fund_loss": 2.0 if impact.involves_fund_loss else 0,
        "exploitability": impact.exploitability_score,
        "scope": 1.0 if impact.scope == "system_wide" else 0,
    }
    final_score = min(10.0, base_score + sum(modifiers.values()))
    return Severity.from_cvss(final_score)
```

---

## 3. Feedback 系统特性

### F-F01 知识库管理特性

#### 特性描述

管理五类知识子库（漏洞库、攻击模式库、审计发现库、Checklist 库、RAG 向量库），提供统一的 CRUD 接口和自动同步能力。

#### 详细设计

**知识库统一接口**：

```python
class KnowledgeBase:
    def __init__(self, pg_pool, qdrant_client):
        self.vuln_store = VulnerabilityStore(pg_pool)
        self.pattern_store = ExploitPatternStore(pg_pool)
        self.findings_store = AuditFindingsStore(pg_pool)
        self.checklist_store = ChecklistStore(pg_pool)
        self.vector_store = VectorStore(qdrant_client)

    async def add_vulnerability(self, vuln: Vulnerability) -> str:
        vuln_id = await self.vuln_store.insert(vuln)
        await self.vector_store.index_vulnerability(vuln)
        return vuln_id

    async def search_similar(self, code: str, top_k: int = 5) -> List[SimilarVuln]:
        return await self.vector_store.similarity_search(code, top_k)

    async def get_checklist(self, project_type: ProjectType) -> List[ChecklistItem]:
        return await self.checklist_store.get_by_type(project_type)
```

**外部数据库同步**：

```python
class ExternalSyncJob:
    """定时同步 CVE、SWC 等外部漏洞数据库"""
    SYNC_SOURCES = [
        CVESyncAdapter("https://nvd.nist.gov/feeds/json/cve/1.1/"),
        SWCSyncAdapter("https://swcregistry.io/docs/"),
        SlitherDBAdapter(),
    ]

    @scheduled(cron="0 2 * * *")  # 每天凌晨2点同步
    async def sync(self):
        for source in self.SYNC_SOURCES:
            new_entries = await source.fetch_new()
            for entry in new_entries:
                await self.kb.add_vulnerability(entry)
```

---

### F-F02 基准测试与指标评估特性

#### 特性描述

接收审计结果（Evals），与黄金标注数据集对比，计算 7 项核心质量指标，触发阈值告警。

#### 详细设计

**指标计算引擎**：

```python
class BenchmarkEngine:
    async def evaluate(
        self, audit_result: AuditReport, ground_truth: GroundTruth
    ) -> BenchmarkReport:
        tp, fp, fn = self._compute_confusion_matrix(audit_result, ground_truth)
        metrics = BenchmarkMetrics(
            coverage_rate=self._coverage_rate(tp, fn),
            precision=self._precision(tp, fp),
            recall=self._recall(tp, fn),
            f1_score=self._f1(tp, fp, fn),
            severity_distance=self._severity_distance(audit_result, ground_truth),
            consistency=await self._consistency_score(audit_result),
            cost=self._compute_cost(audit_result.metadata),
        )
        alerts = self._check_thresholds(metrics)
        if alerts:
            await self._trigger_expert_review(alerts, audit_result)
        return BenchmarkReport(
            audit_id=audit_result.audit_id,
            metrics=metrics,
            alerts=alerts,
            tp_list=tp, fp_list=fp, fn_list=fn,
        )

    def _check_thresholds(self, metrics: BenchmarkMetrics) -> List[Alert]:
        alerts = []
        if metrics.coverage_rate < 0.85:
            alerts.append(Alert(metric="coverage_rate", value=metrics.coverage_rate, threshold=0.85))
        if metrics.precision < 0.80:
            alerts.append(Alert(metric="precision", value=metrics.precision, threshold=0.80))
        if metrics.consistency < 0.90:
            alerts.append(Alert(metric="consistency", value=metrics.consistency, threshold=0.90))
        return alerts
```

---

### F-F03 专家评审工作台特性

#### 特性描述

提供结构化的专家标注工作流，支持 FP/FN 标注、修复意见录入、规则反馈，自动将标注结果写回知识库。

#### 详细设计

**评审任务状态机**：

```
PENDING → ASSIGNED → IN_REVIEW → COMPLETED
                         │
                         └──► DISPUTED → RESOLVED
```

**标注数据模型**：

```python
class ReviewAnnotation(BaseModel):
    finding_id: str
    reviewer_id: str
    verdict: Literal["true_positive", "false_positive", "by_design", "needs_more_info"]
    corrected_severity: Optional[Severity]
    corrected_description: Optional[str]
    fix_recommendation: Optional[str]
    rule_feedback: Optional[RuleFeedback]
    reviewed_at: datetime

class RuleFeedback(BaseModel):
    rule_id: str
    action: Literal["blacklist", "adjust_confidence", "update_condition"]
    reason: str
```

**自动反哺流程**：

```python
class ReviewFeedbackProcessor:
    async def process_annotation(self, annotation: ReviewAnnotation):
        if annotation.verdict == "false_positive":
            await self.kb.mark_false_positive(annotation.finding_id)
            if annotation.rule_feedback:
                await self.rule_engine.update_rule(annotation.rule_feedback)
        elif annotation.verdict == "true_positive":
            finding = await self.finding_store.get(annotation.finding_id)
            await self.kb.add_confirmed_finding(finding, annotation)
        # 触发增量向量索引更新
        await self.vector_store.update_index(annotation)
```

---

### F-F04 闭环学习与模型优化特性

#### 特性描述

利用专家标注数据定期微调 LLM 扫描器的 Prompt 策略，优化规则引擎配置，形成持续改进闭环。

#### 详细设计

**Prompt 优化流程**：

```python
class PromptOptimizer:
    async def optimize(self, feedback_batch: List[ReviewAnnotation]) -> PromptConfig:
        fp_cases = [a for a in feedback_batch if a.verdict == "false_positive"]
        fn_cases = [a for a in feedback_batch if a.verdict == "true_positive"
                    and a.finding_id in self.missed_findings]
        # 基于 FP/FN 案例，使用 DSPy 或 APE 自动优化 Prompt
        optimized_prompt = await self.prompt_optimizer.optimize(
            current_prompt=self.current_prompt,
            negative_examples=fp_cases,
            positive_examples=fn_cases,
        )
        return optimized_prompt
```

**指标驱动的优化触发**：
- 当 Precision < 0.80 → 触发 Prompt 优化（减少 FP）；
- 当 Coverage < 0.85 → 触发规则库扩充（减少 FN）；
- 累积 500 条标注数据后 → 可选触发 LoRA 微调。

---

## 4. UI 特性

### F-U01 审计任务提交面板

#### 特性描述

提供直观的任务提交界面，支持代码文件上传、GitHub/GitLab 仓库地址输入、智能合约地址输入三种模式。

#### UI 设计

**主要交互元素**：

| 组件 | 说明 |
|------|------|
| 目标输入区 | Tab 切换：本地上传 / 仓库 URL / 合约地址 |
| 项目类型选择器 | 下拉选择：DeFi / NFT / Bridge / Governance / Generic |
| 扫描深度滑块 | Standard（快速）/ Deep（全面） |
| 扫描器选择 | 多选 Checkbox，显示各扫描器预估耗时 |
| 高级配置折叠区 | 超时设置、规则集选择、自定义不变量上传 |
| 提交按钮 | 提交后跳转至进度监控页面 |

**技术实现**：
- React + Ant Design Pro 组件库；
- 文件上传使用分块上传，支持最大 50MB；
- 表单校验使用 react-hook-form + zod schema。

---

### F-U02 实时扫描进度监控

#### 特性描述

通过 WebSocket 实时推送扫描进度，展示各扫描器运行状态、当前阶段、已发现漏洞数量。

#### UI 设计

**进度展示区块**：

```
┌─────────────────────────────────────────────────────┐
│  Audit #AUD-2026-001  ●  Running  [████████░░] 78%  │
├─────────────────────────────────────────────────────┤
│  Current Stage: Multi-Stage Validation              │
│                                                     │
│  Scanner Status:                                    │
│  ✅ Multi-Agent Scanner     42 findings             │
│  ✅ Invariant Scanner        8 findings             │
│  ✅ LLM Scanner             31 findings             │
│  ✅ RAG Scanner             17 findings             │
│  ✅ Project Type Scanner    12 findings             │
│                                                     │
│  Deduplication:    → 58 unique candidates           │
│  Validation:       ████████░░  Stage 2/4            │
│                                                     │
│  Elapsed: 3m 42s  │  Est. Remaining: ~1m 20s        │
└─────────────────────────────────────────────────────┘
```

**技术实现**：
- 后端使用 FastAPI WebSocket 推送进度事件；
- 前端使用 React `useWebSocket` Hook 订阅；
- 进度条使用 CSS 动画平滑更新。

---

### F-U03 审计报告可视化

#### 特性描述

以可视化方式展示审计报告，包括严重性分布图表、漏洞列表、代码定位高亮、修复建议。

#### UI 设计

**报告页面布局**：

```
┌───────────────────────────────────────────────────────┐
│  报告概览                                              │
│  ┌────────────┐  ┌──────────────────────────────────┐ │
│  │ 风险分布   │  │  Critical: 2  High: 4            │ │
│  │ 饼图/雷达图 │  │  Medium: 3   Low: 2  Info: 1    │ │
│  └────────────┘  └──────────────────────────────────┘ │
├───────────────────────────────────────────────────────┤
│  漏洞列表（可排序/过滤）                               │
│  ┌──────────────────────────────────────────────────┐ │
│  │ [CRITICAL] Reentrancy in withdraw()             │ │
│  │  Vault.sol:87 | Sources: multi_agent, llm       │ │
│  │  Confidence: 95% | [展开详情]                   │ │
│  ├──────────────────────────────────────────────────┤ │
│  │ [HIGH] Price Oracle Manipulation                │ │
│  │  ...                                            │ │
│  └──────────────────────────────────────────────────┘ │
├───────────────────────────────────────────────────────┤
│  漏洞详情面板（点击展开）                              │
│  ┌──────────────────────────────────────────────────┐ │
│  │ 描述 | 影响分析 | PoC | 修复建议 | 代码高亮     │ │
│  └──────────────────────────────────────────────────┘ │
│  [导出 PDF] [导出 Markdown] [复制 JSON]               │
└───────────────────────────────────────────────────────┘
```

**代码高亮展示**：使用 `react-syntax-highlighter` + 行号高亮，标记漏洞所在行。

**导出功能**：
- PDF：使用 `reportlab` 在后端生成；
- Markdown：Jinja2 模板渲染；
- JSON：直接返回 `AuditReport` 序列化结果。

---

### F-U04 知识库浏览与管理界面

#### 特性描述

提供知识库的浏览、搜索、手动添加、版本管理界面，支持专家对知识条目进行标注和管理。

#### UI 设计

**功能模块**：
- **漏洞库浏览**：列表/卡片视图，支持按严重性、类型、来源筛选；
- **语义搜索**：输入代码片段，返回语义相似的历史漏洞；
- **条目详情**：展示漏洞描述、代码模式、历史关联案例；
- **手动添加**：Markdown 编辑器 + 代码编辑器；
- **版本历史**：显示条目变更记录，支持回滚。

---

### F-U05 基准测试仪表板

#### 特性描述

展示系统各版本的基准测试指标趋势，提供指标对比分析和告警管理界面。

#### UI 设计

**仪表板组件**：

| 组件 | 图表类型 | 数据 |
|------|---------|------|
| 核心指标卡 | 数字大卡 | Precision / Recall / F1 实时值 |
| 指标趋势图 | 折线图（ECharts） | 近30次审计的指标变化 |
| 严重性距离分布 | 箱线图 | 各版本严重性预测偏差分布 |
| 扫描器贡献度 | 堆叠柱状图 | 各扫描器发现 TP/FP 数量 |
| 告警列表 | 表格 | 未处理的阈值告警，支持转专家评审 |
| 成本分析 | 折线图 | Token 消耗、API 调用成本趋势 |

---

### F-U06 专家评审工作台界面

#### 特性描述

为安全专家提供高效的标注工作台，支持快捷键操作、批量标注、标注质量一致性检查。

#### UI 设计

**工作台布局**：

```
┌──────────────────────────────────────────────────────┐
│  评审队列 (12 待处理)          筛选: 全部 | Critical  │
├──────────────┬───────────────────────────────────────┤
│  任务列表    │           评审详情面板                 │
│  ──────────  │  漏洞标题: Reentrancy in withdraw()   │
│  [●] FIND-01 │  ──────────────────────────────────── │
│  [●] FIND-02 │  代码上下文（高亮显示）               │
│  [○] FIND-03 │                                       │
│  [○] FIND-04 │  AI 分析结果（可折叠）               │
│  ...         │  ──────────────────────────────────── │
│              │  专家判定:                             │
│              │  ○ True Positive   ○ False Positive   │
│              │  ○ By Design       ○ Needs More Info  │
│              │                                       │
│              │  修正严重性: [Critical ▼]             │
│              │  修复建议: [文本输入框]                │
│              │  规则反馈: [可选]                      │
│              │                                       │
│              │  [← 上一条]  [提交标注]  [下一条 →]   │
└──────────────┴───────────────────────────────────────┘
```

**快捷键支持**：

| 快捷键 | 操作 |
|--------|------|
| `T` | 标记为 True Positive |
| `F` | 标记为 False Positive |
| `D` | 标记为 By Design |
| `N` | 下一条 |
| `P` | 上一条 |
| `Enter` | 提交并跳至下一条 |

---

## 5. 特性依赖矩阵

```
F-S01 (Planner)
  ├── 依赖 F-F01 (知识库) — 历史策略检索
  └── 驱动 F-S02, F-S03, F-S04, F-S05, F-S06

F-S02 ~ F-S06 (各扫描器)
  ├── 依赖 F-F01 (知识库) — 规则/向量检索
  └── 驱动 F-S07 (去重)

F-S07 (去重)
  └── 驱动 F-S08 (验证)

F-S08 (验证)
  ├── 依赖 F-F01 (知识库) — Checklist/规则
  └── 驱动 F-S09 (增强)

F-S09 (增强)
  ├── Feeds → F-F01 (知识库写入)
  └── Evals → F-F02 (基准测试)

F-F02 (基准测试)
  └── 触发 F-F03 (专家评审)

F-F03 (专家评审)
  ├── 反哺 F-F01 (知识库更新)
  └── 触发 F-F04 (模型优化)

F-U02 (进度监控)
  └── 依赖 WebSocket 推送（后端所有 Scanner 阶段事件）

F-U03 (报告可视化)
  └── 依赖 F-S09 (增强报告) 输出

F-U06 (专家评审工作台)
  └── 依赖 F-F03 (评审工作台后端)
```

---

## 6. 接受标准

### Scanner 系统

| 特性 | 接受标准 |
|------|---------|
| F-S01 | Planner 在 10s 内完成策略生成；支持至少 5 种项目类型识别 |
| F-S02 | 4 个 Agent 并行运行，结果汇聚时间 < 并行最慢 Agent 完成时间 + 5s |
| F-S03 | 自动提取不变量准确率 ≥ 80%（基于 benchmark 数据集） |
| F-S04 | 规则集支持热更新，更新延迟 < 30s，不影响在线扫描 |
| F-S05 | LLM 调用超时（60s）自动 fallback 至单模型；多模型投票结果 FP 率 < 单模型 20% |
| F-S06 | RAG 检索 P99 延迟 < 2s；语义相似度阈值 0.75 可配置 |
| F-S07 | 去重后发现数量减少 ≥ 30%；不误删真实 TP |
| F-S08 | 四阶段验证串行执行；验证后 FP 率 < 15% |
| F-S09 | 100% 发现生成修复建议；PoC 生成成功率 ≥ 60% |

### Feedback 系统

| 特性 | 接受标准 |
|------|---------|
| F-F01 | 知识库支持 10 万条以上漏洞记录；向量检索 P99 < 500ms |
| F-F02 | 7 项指标计算结果与人工计算误差 < 0.1%；告警触发延迟 < 5s |
| F-F03 | 单条标注操作 < 3s 响应；支持 50 位专家并发使用 |
| F-F04 | Prompt 优化后 Precision 提升 ≥ 5%（基于验证集） |

### UI

| 特性 | 接受标准 |
|------|---------|
| F-U01 | 任务提交成功率 100%；文件上传支持 .sol/.py/.js/.ts |
| F-U02 | WebSocket 推送延迟 < 1s；进度数据每 3s 刷新 |
| F-U03 | 报告渲染时间 < 2s（100 条发现）；支持 PDF/Markdown/JSON 导出 |
| F-U04 | 知识库语义搜索 < 1s 返回结果 |
| F-U05 | 仪表板加载时间 < 3s；图表支持实时数据刷新 |
| F-U06 | 快捷键操作响应 < 100ms；支持批量标注 |
