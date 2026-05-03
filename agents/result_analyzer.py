"""Result Analyzer Agent: compares actual vs expected, locates faults, generates report."""
from __future__ import annotations

import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog

from agents.base_agent import BaseAgent
from core.models import FailureRecord, PipelineMessage, TestReport, TestResult, TestStatus

logger = structlog.get_logger(__name__)


class ResultAnalyzerAgent(BaseAgent):
    """Analyzes test results and generates structured reports."""

    def __init__(self, project_name: str = "CAN Auto Test", **kwargs: Any) -> None:
        super().__init__("ResultAnalyzer", **kwargs)
        self.project_name = project_name
        self.report: Optional[TestReport] = None

    def subscribed_topics(self) -> list[str]:
        return ["tests.executed"]

    async def process(self, message: PipelineMessage) -> None:
        if message.topic == "tests.executed":
            results_data = message.payload.get("results", [])
            results = [TestResult(**r) for r in results_data]
            await self._analyze(results)
            await self.publish(
                "report.generated",
                {
                    "report": self.report.model_dump() if self.report else {},
                },
            )

    async def _analyze(self, results: List[TestResult]) -> None:
        total = len(results)
        passed = sum(1 for r in results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in results if r.status == TestStatus.FAILED)
        skipped = sum(1 for r in results if r.status == TestStatus.SKIPPED)
        error = sum(1 for r in results if r.status == TestStatus.ERROR)

        coverage = (passed / total * 100) if total > 0 else 0.0
        duration = sum(
            ((r.end_time - r.start_time).total_seconds() if r.end_time else 0)
            for r in results
        )

        failures: List[FailureRecord] = []
        for r in results:
            if r.status in (TestStatus.FAILED, TestStatus.ERROR):
                failures.append(FailureRecord(
                    test_case_id=r.test_case_id,
                    signal_name=r.test_case_id.split("-")[2] if "-" in r.test_case_id else "unknown",
                    last_failure_time=r.end_time or datetime.now(),
                    error_patterns=[r.error_message] if r.error_message else [],
                ))

        self.report = TestReport(
            project_name=self.project_name,
            total_cases=total,
            passed=passed,
            failed=failed,
            skipped=skipped,
            error=error,
            coverage_percent=round(coverage, 2),
            duration_seconds=round(duration, 2),
            results=results,
            failure_history=failures,
            summary=self._generate_summary(total, passed, failed, error, coverage),
        )
        self._log.info(
            "analyzer.done",
            total=total,
            passed=passed,
            failed=failed,
            coverage=coverage,
        )

    def _generate_summary(self, total: int, passed: int, failed: int, error: int, coverage: float) -> str:
        lines = [
            f"Project: {self.project_name}",
            f"Total Cases: {total}",
            f"Passed: {passed} | Failed: {failed} | Error: {error}",
            f"Coverage: {coverage:.2f}%",
        ]
        if failed > 0:
            lines.append("Recommendation: Review failed signals for threshold violations.")
        return "\n".join(lines)

    def get_report(self) -> Optional[TestReport]:
        return self.report
