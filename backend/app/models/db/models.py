from sqlalchemy import (
    Column, String, Text, Float, Integer, DateTime, JSON,
    Boolean, ForeignKey, Enum as SAEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


def gen_uuid():
    return str(uuid.uuid4())


class AuditTaskDB(Base):
    __tablename__ = "audit_tasks"

    id = Column(String, primary_key=True, default=gen_uuid)
    target_path = Column(Text, nullable=False)
    project_type = Column(String(50))
    scan_depth = Column(String(20), default="standard")
    priority = Column(String(10), default="medium")
    status = Column(String(20), default="queued")
    enabled_scanners = Column(JSON, default=list)
    config = Column(JSON, default=dict)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    scan_duration = Column(Float, default=0.0)

    findings = relationship("FindingDB", back_populates="audit_task", cascade="all, delete-orphan")
    benchmark_reports = relationship("BenchmarkReportDB", back_populates="audit_task")


class FindingDB(Base):
    __tablename__ = "findings"

    id = Column(String, primary_key=True, default=gen_uuid)
    audit_id = Column(String, ForeignKey("audit_tasks.id", ondelete="CASCADE"), nullable=False)
    title = Column(Text, nullable=False)
    category = Column(String(100))
    severity = Column(String(20))
    confidence = Column(Float, default=0.5)
    location = Column(JSON)
    description = Column(Text)
    impact = Column(Text)
    recommendation = Column(Text)
    poc = Column(Text)
    sources = Column(JSON, default=list)
    validation_status = Column(String(30), default="uncertain")
    filter_reason = Column(String(100))
    design_rationale = Column(Text)
    rule_id = Column(String(100))
    extra_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    audit_task = relationship("AuditTaskDB", back_populates="findings")
    review_tasks = relationship("ReviewTaskDB", back_populates="finding")


class VulnerabilityDB(Base):
    __tablename__ = "vulnerabilities"

    id = Column(String, primary_key=True, default=gen_uuid)
    title = Column(Text, nullable=False)
    category = Column(String(100))
    severity = Column(String(20))
    description = Column(Text)
    code_pattern = Column(Text)
    exploit_detail = Column(Text)
    fix_guidance = Column(Text)
    source = Column(String(50), default="manual")
    source_id = Column(String(100))
    tags = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ChecklistItemDB(Base):
    __tablename__ = "checklist_items"

    id = Column(String, primary_key=True, default=gen_uuid)
    project_type = Column(String(50), nullable=False)
    category = Column(String(100), nullable=False)
    item_name = Column(Text, nullable=False)
    description = Column(Text)
    severity = Column(String(20))
    is_active = Column(Boolean, default=True)


class BenchmarkReportDB(Base):
    __tablename__ = "benchmark_reports"

    id = Column(String, primary_key=True, default=gen_uuid)
    audit_id = Column(String, ForeignKey("audit_tasks.id"))
    metrics = Column(JSON, nullable=False)
    alerts = Column(JSON, default=list)
    tp_count = Column(Integer, default=0)
    fp_count = Column(Integer, default=0)
    fn_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    audit_task = relationship("AuditTaskDB", back_populates="benchmark_reports")


class ReviewTaskDB(Base):
    __tablename__ = "review_tasks"

    id = Column(String, primary_key=True, default=gen_uuid)
    finding_id = Column(String, ForeignKey("findings.id"))
    audit_id = Column(String, ForeignKey("audit_tasks.id"))
    status = Column(String(20), default="pending")
    assigned_to = Column(String)
    priority = Column(String(10), default="medium")
    trigger_reason = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    assigned_at = Column(DateTime)
    completed_at = Column(DateTime)

    finding = relationship("FindingDB", back_populates="review_tasks")
    annotations = relationship("ReviewAnnotationDB", back_populates="review_task")


class ReviewAnnotationDB(Base):
    __tablename__ = "review_annotations"

    id = Column(String, primary_key=True, default=gen_uuid)
    review_task_id = Column(String, ForeignKey("review_tasks.id"))
    finding_id = Column(String, nullable=False)
    reviewer_id = Column(String, nullable=False)
    verdict = Column(String(30), nullable=False)
    corrected_severity = Column(String(20))
    corrected_description = Column(Text)
    fix_recommendation = Column(Text)
    rule_feedback = Column(JSON)
    reviewed_at = Column(DateTime, default=datetime.utcnow)

    review_task = relationship("ReviewTaskDB", back_populates="annotations")
