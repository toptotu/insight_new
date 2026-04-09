import logging
from typing import List, Dict, Tuple
from app.models.domain.audit import Finding, Severity

logger = logging.getLogger(__name__)


class DeduplicationPipeline:
    SIMILARITY_THRESHOLD = 0.85

    async def deduplicate(self, all_findings: List[Finding]) -> List[Finding]:
        if not all_findings:
            return []
        exact_deduped = self._exact_dedup(all_findings)
        semantic_deduped = self._semantic_dedup(exact_deduped)
        logger.info(
            f"Dedup: {len(all_findings)} → {len(exact_deduped)} → {len(semantic_deduped)}"
        )
        return semantic_deduped

    def _exact_dedup(self, findings: List[Finding]) -> List[Finding]:
        seen: Dict[str, Finding] = {}
        for f in findings:
            key = f"{f.location.file}:{f.location.line}:{f.category}"
            if key not in seen:
                seen[key] = f
            else:
                existing = seen[key]
                existing.sources = list(set(existing.sources + f.sources))
                if f.confidence > existing.confidence:
                    seen[key] = f
                    seen[key].sources = existing.sources
                sev_order = ["critical", "high", "medium", "low", "informational"]
                if sev_order.index(f.severity.value) < sev_order.index(existing.severity.value):
                    seen[key].severity = f.severity
        return list(seen.values())

    def _semantic_dedup(self, findings: List[Finding]) -> List[Finding]:
        if len(findings) < 2:
            return findings

        merged = []
        used = set()

        for i, f1 in enumerate(findings):
            if i in used:
                continue
            group = [i]
            for j, f2 in enumerate(findings):
                if j <= i or j in used:
                    continue
                if self._is_similar(f1, f2):
                    group.append(j)
                    used.add(j)

            used.add(i)
            if len(group) == 1:
                merged.append(f1)
            else:
                cluster = [findings[idx] for idx in group]
                merged.append(self._merge_cluster(cluster))

        return merged

    def _is_similar(self, f1: Finding, f2: Finding) -> bool:
        if f1.category != f2.category:
            return False
        if f1.location.file != f2.location.file:
            return False
        if f1.location.line and f2.location.line:
            if abs(f1.location.line - f2.location.line) > 10:
                return False
        words1 = set(f1.title.lower().split())
        words2 = set(f2.title.lower().split())
        if not words1 or not words2:
            return False
        jaccard = len(words1 & words2) / len(words1 | words2)
        return jaccard >= self.SIMILARITY_THRESHOLD

    def _merge_cluster(self, cluster: List[Finding]) -> Finding:
        best = max(cluster, key=lambda f: f.confidence)
        merged = best.model_copy()
        all_sources = [s for f in cluster for s in f.sources]
        merged.sources = list(set(all_sources))
        sev_values = [f.severity for f in cluster]
        sev_order = ["critical", "high", "medium", "low", "informational"]
        merged.severity = min(sev_values, key=lambda s: sev_order.index(s.value))
        merged.confidence = sum(f.confidence for f in cluster) / len(cluster)
        return merged
