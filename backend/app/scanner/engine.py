import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Optional, Callable, Awaitable
from app.models.domain.audit import (
    AuditTask, AuditReport, AuditContext, ScannerType, TaskStatus, ProgressEvent, ProjectType
)
from app.scanner.planner.planner import Planner
from app.scanner.scanners.base import BaseScanner
from app.scanner.dedup.deduplication import DeduplicationPipeline
from app.scanner.validator.pipeline import MultiStageValidator
from app.scanner.enhancer.enhancer import Enhancer
from app.utils.code_utils import load_code_chunks

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[ProgressEvent], Awaitable[None]]


class ScanEngine:
    def __init__(
        self,
        planner: Planner,
        scanners: Dict[str, BaseScanner],
        dedup: DeduplicationPipeline,
        validator: MultiStageValidator,
        enhancer: Enhancer,
        knowledge_base=None,
        progress_callback: Optional[ProgressCallback] = None,
    ):
        self.planner = planner
        self.scanners = scanners
        self.dedup = dedup
        self.validator = validator
        self.enhancer = enhancer
        self.kb = knowledge_base
        self._progress_callback = progress_callback

    async def run(self, task: AuditTask) -> AuditReport:
        start_time = datetime.utcnow()
        audit_id = task.task_id

        async def emit(stage: str, progress: float, message: str = ""):
            event = ProgressEvent(
                audit_id=audit_id,
                stage=stage,
                progress=progress,
                message=message,
                elapsed_seconds=(datetime.utcnow() - start_time).total_seconds(),
            )
            if self._progress_callback:
                await self._progress_callback(event)

        try:
            await emit("planning", 0.05, "Analyzing target and generating scan plan...")
            plan = await self.planner.plan(task)
            context = AuditContext(
                audit_id=audit_id,
                task=task,
                target_path=task.target_path,
                project_type=plan.project_type,
            )

            chunks = load_code_chunks(task.target_path)
            logger.info(f"[{audit_id}] Loaded {len(chunks)} code chunks")

            await emit("scanning", 0.10, f"Running {len(plan.enabled_scanners)} scanners in parallel...")
            scanner_tasks = [
                self.scanners[st.value].scan(chunks, context)
                for st in plan.enabled_scanners
                if st.value in self.scanners
            ]

            all_findings = []
            if scanner_tasks:
                results = await asyncio.gather(*scanner_tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, list):
                        all_findings.extend(result)
                    elif isinstance(result, Exception):
                        logger.error(f"Scanner error: {result}")

            for f in all_findings:
                f.audit_id = audit_id

            await emit("scanning", 0.45, f"Found {len(all_findings)} raw findings")

            await emit("deduplication", 0.50, "Deduplicating findings...")
            unique_findings = await self.dedup.deduplicate(all_findings)
            logger.info(f"[{audit_id}] After dedup: {len(unique_findings)}")

            await emit("validation", 0.55, "Running multi-stage validation...")
            validated, stage_reports = await self.validator.validate(unique_findings, context)
            await emit("validation", 0.80, f"Validated: {len(validated)} findings confirmed")

            await emit("enhancing", 0.85, "Enhancing findings with AI analysis...")
            report = await self.enhancer.enhance(validated, context, start_time=start_time)
            report.stage_reports = stage_reports

            if self.kb:
                asyncio.create_task(self._async_feedback(report))

            await emit("completed", 1.0, f"Audit complete: {report.summary.total_findings} findings")
            return report

        except Exception as e:
            logger.error(f"[{audit_id}] Scan engine error: {e}", exc_info=True)
            return AuditReport(
                audit_id=audit_id,
                target=task.target_path,
                project_type=(task.project_type or ProjectType.GENERIC).value,
                status="failed",
                error=str(e),
            )

    async def _async_feedback(self, report: AuditReport):
        try:
            await self.kb.ingest_report(report)
        except Exception as e:
            logger.error(f"Feedback ingestion error: {e}")


def build_engine(
    progress_callback: Optional[ProgressCallback] = None,
    knowledge_base=None,
) -> ScanEngine:
    from app.config import settings
    from app.scanner.scanners.invariant import InvariantScanner
    from app.scanner.scanners.project_type import ProjectTypeScanner
    from app.scanner.scanners.llm_scanner import LLMScanner
    from app.scanner.scanners.multi_agent import MultiAgentScanner
    from app.scanner.scanners.rag_scanner import RAGScanner

    llm = None
    if settings.OPENAI_API_KEY:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            model=settings.PRIMARY_LLM_MODEL,
            temperature=0.1,
            timeout=60,
            max_retries=2,
        )
    elif settings.ANTHROPIC_API_KEY:
        from langchain_anthropic import ChatAnthropic
        llm = ChatAnthropic(
            model="claude-3-haiku-20240307",
            temperature=0.1,
            timeout=60,
        )

    scanners = {
        "invariant": InvariantScanner(),
        "project_type": ProjectTypeScanner(),
        "llm": LLMScanner(llm=llm),
        "multi_agent": MultiAgentScanner(llm=llm),
        "rag": RAGScanner(llm=llm, knowledge_base=knowledge_base),
    }

    planner = Planner(has_llm=llm is not None)
    dedup = DeduplicationPipeline()
    validator = MultiStageValidator(llm=llm, knowledge_base=knowledge_base)
    enhancer = Enhancer(llm=llm)

    return ScanEngine(
        planner=planner,
        scanners=scanners,
        dedup=dedup,
        validator=validator,
        enhancer=enhancer,
        knowledge_base=knowledge_base,
        progress_callback=progress_callback,
    )
