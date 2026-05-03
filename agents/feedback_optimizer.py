"""Feedback Optimizer Agent: iteratively improves test coverage based on historical failures."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

import structlog

from agents.base_agent import BaseAgent
from core.models import FailureRecord, PipelineMessage, TestCase, TestCaseType

logger = structlog.get_logger(__name__)


class FeedbackOptimizerAgent(BaseAgent):
    """Analyzes failure history and generates additional test cases to improve coverage."""

    def __init__(self, config: Optional[Dict[str, Any]] = None, **kwargs: Any) -> None:
        super().__init__("FeedbackOptimizer", **kwargs)
        self.cfg = config or {}
        self.iteration = 0
        self.additional_cases: List[TestCase] = []

    def subscribed_topics(self) -> list[str]:
        return ["report.generated"]

    async def process(self, message: PipelineMessage) -> None:
        if message.topic == "report.generated":
            report_data = message.payload.get("report", {})
            failures_data = report_data.get("failure_history", [])
            failures = [FailureRecord(**f) for f in failures_data]
            coverage = report_data.get("coverage_percent", 0.0)
            target = self.cfg.get("optimize_coverage_target", 99.0)
            max_iter = self.cfg.get("max_iterations", 3)

            if coverage < target and self.iteration < max_iter:
                self.iteration += 1
                await self._optimize(failures)
                await self.publish(
                    "feedback.optimized",
                    {
                        "additional_cases": [c.model_dump() for c in self.additional_cases],
                        "iteration": self.iteration,
                        "coverage_target": target,
                    },
                )
            else:
                await self.publish(
                    "pipeline.complete",
                    {"status": "done", "final_coverage": coverage, "iterations": self.iteration},
                )

    async def _optimize(self, failures: List[FailureRecord]) -> None:
        self.additional_cases.clear()
        threshold = self.cfg.get("failure_threshold", 2)

        for rec in failures:
            if rec.failure_count >= threshold:
                # Generate more granular boundary tests around failure point
                for offset in [-0.1, 0, 0.1]:
                    self.additional_cases.append(TestCase(
                        id=f"TC-OPT-{rec.signal_name}-{uuid.uuid4().hex[:6]}",
                        name=f"Optimized boundary for {rec.signal_name} (iter {self.iteration})",
                        case_type=TestCaseType.BOUNDARY,
                        signal_name=rec.signal_name,
                        message_id=0,
                        description=f"Iterative optimization case with offset {offset}",
                        expected_value=None,
                        raw_value=None,
                        tags=["optimized", rec.signal_name, f"iter_{self.iteration}"],
                        iteration=self.iteration,
                    ))

        # Always add one robustness sweep per iteration
        for rec in failures:
            self.additional_cases.append(TestCase(
                id=f"TC-ROB-{rec.signal_name}-{uuid.uuid4().hex[:6]}",
                name=f"Robustness sweep for {rec.signal_name} (iter {self.iteration})",
                case_type=TestCaseType.ROBUSTNESS,
                signal_name=rec.signal_name,
                message_id=0,
                description="Additional robustness test from feedback loop",
                expected_value=None,
                raw_value=None,
                tags=["robustness", rec.signal_name, f"iter_{self.iteration}"],
                iteration=self.iteration,
            ))

        self._log.info(
            "feedback.optimizer.done",
            iteration=self.iteration,
            new_cases=len(self.additional_cases),
        )

    def get_additional_cases(self) -> List[TestCase]:
        return self.additional_cases
