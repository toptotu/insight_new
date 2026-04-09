from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime
import uuid


class ProjectType(str, Enum):
    DEFI = "defi"
    NFT = "nft"
    BRIDGE = "bridge"
    GOVERNANCE = "governance"
    GENERIC = "generic"


class ScanDepth(str, Enum):
    STANDARD = "standard"
    DEEP = "deep"


class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ScannerType(str, Enum):
    MULTI_AGENT = "multi_agent"
    INVARIANT = "invariant"
    PROJECT_TYPE = "project_type"
    LLM = "llm"
    RAG = "rag"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"

    def to_int(self) -> int:
        mapping = {
            "critical": 4, "high": 3, "medium": 2, "low": 1, "informational": 0
        }
        return mapping.get(self.value, 0)


class ValidationStatus(str, Enum):
    CONFIRMED = "confirmed"
    LIKELY = "likely"
    UNCERTAIN = "uncertain"
    FALSE_POSITIVE = "false_positive"
    BY_DESIGN = "by_design"


class CodeLocation(BaseModel):
    file: str
    function: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None


class CodeChunk(BaseModel):
    chunk_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    file_path: str
    content: str
    language: str = "unknown"
    start_line: int = 1
    end_line: int = 1
    context: Optional[str] = None


class Finding(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    audit_id: str = ""
    title: str
    category: str
    severity: Severity
    confidence: float = 0.5
    location: CodeLocation
    description: str
    impact: Optional[str] = None
    recommendation: Optional[str] = None
    poc: Optional[str] = None
    sources: List[str] = []
    validation_status: ValidationStatus = ValidationStatus.UNCERTAIN
    filter_reason: Optional[str] = None
    design_rationale: Optional[str] = None
    rule_id: Optional[str] = None
    metadata: Dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AuditRequest(BaseModel):
    target_type: str = "repository"
    target_path: Optional[str] = None
    project_type: Optional[ProjectType] = None
    scan_depth: ScanDepth = ScanDepth.STANDARD
    priority: Priority = Priority.MEDIUM
    enabled_scanners: Optional[List[ScannerType]] = None
    config: Dict[str, Any] = {}


class AuditTask(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    target_path: str
    project_type: Optional[ProjectType] = None
    scan_depth: ScanDepth = ScanDepth.STANDARD
    priority: Priority = Priority.MEDIUM
    enabled_scanners: List[ScannerType] = []
    config: Dict[str, Any] = {}
    status: TaskStatus = TaskStatus.QUEUED
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ScanPlan(BaseModel):
    task_id: str
    enabled_scanners: List[ScannerType]
    scanner_configs: Dict[str, Dict] = {}
    estimated_files: int = 0
    estimated_lines: int = 0
    timeout_seconds: int = 300
    project_type: ProjectType = ProjectType.GENERIC


class AuditContext(BaseModel):
    audit_id: str
    task: AuditTask
    target_path: str
    project_type: ProjectType = ProjectType.GENERIC
    elapsed_seconds: float = 0.0
    metadata: Dict[str, Any] = {}


class AuditSummary(BaseModel):
    total_findings: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    informational: int = 0
    false_positives_filtered: int = 0
    coverage_rate: float = 0.0


class AuditReport(BaseModel):
    audit_id: str
    target: str
    project_type: str
    scan_duration_seconds: float = 0.0
    summary: AuditSummary = AuditSummary()
    findings: List[Finding] = []
    stage_reports: List[Dict[str, Any]] = []
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "completed"
    error: Optional[str] = None


class ProgressEvent(BaseModel):
    audit_id: str
    stage: str
    progress: float
    message: Optional[str] = None
    finding_counts: Optional[Dict[str, int]] = None
    elapsed_seconds: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
