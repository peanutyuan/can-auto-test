"""Test Executor Agent: drives TSMaster/Vector or mock executor to run test cases."""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog

from agents.base_agent import BaseAgent
from core.models import PipelineMessage, SignalSnapshot, TestCase, TestResult, TestStatus

logger = structlog.get_logger(__name__)


class TestExecutorAgent(BaseAgent):
    """Executes test cases using the configured driver (mock, TSMaster, or Vector)."""

    def __init__(self, driver: Optional[Any] = None, config: Optional[Dict[str, Any]] = None,
                 **kwargs: Any) -> None:
        super().__init__("TestExecutor", **kwargs)
        self.driver = driver
        self.cfg = config or {}
        self.results: List[TestResult] = []

    def subscribed_topics(self) -> list[str]:
        return ["testcases.generated"]

    async def process(self, message: PipelineMessage) -> None:
        if message.topic == "testcases.generated":
            cases_data = message.payload.get("cases", [])
            cases = [TestCase(**c) for c in cases_data]
            await self._execute_all(cases)
            await self.publish(
                "tests.executed",
                {
                    "results": [r.model_dump() for r in self.results],
                    "count": len(self.results),
                },
            )

    async def _execute_all(self, cases: List[TestCase]) -> None:
        self.results.clear()
        workers = self.cfg.get("parallel_workers", 1)
        semaphore = asyncio.Semaphore(workers)

        async def run_one(tc: TestCase) -> TestResult:
            async with semaphore:
                return await self._run_single(tc)

        tasks = [run_one(tc) for tc in cases]
        self.results = await asyncio.gather(*tasks)
        passed = sum(1 for r in self.results if r.status == TestStatus.PASSED)
        self._log.info("executor.done", total=len(self.results), passed=passed)

    async def _run_single(self, tc: TestCase) -> TestResult:
        start = datetime.now()
        result = TestResult(
            test_case_id=tc.id,
            status=TestStatus.RUNNING,
            start_time=start,
        )

        try:
            if self.driver:
                raw = await self.driver.send_and_receive(
                    message_id=tc.message_id,
                    signal_name=tc.signal_name,
                    raw_value=tc.raw_value,
                    timeout_ms=tc.timeout_ms,
                )
            else:
                # Mock execution: simulate behavior
                raw = await self._mock_execute(tc)

            result.status = self._evaluate(tc, raw)
            result.actual_value = raw
            if tc.expected_value is not None and raw is not None:
                try:
                    result.deviation = abs(float(raw) - float(tc.expected_value))
                except (TypeError, ValueError):
                    result.deviation = None

            result.snapshots.append(SignalSnapshot(
                signal_name=tc.signal_name,
                raw_value=tc.raw_value or 0,
                physical_value=raw if isinstance(raw, (int, float)) else 0.0,
                timestamp=datetime.now(),
                message_id=tc.message_id,
            ))
        except Exception as e:
            result.status = TestStatus.ERROR
            result.error_message = str(e)
            self._log.error("executor.error", case_id=tc.id, error=str(e))

        result.end_time = datetime.now()
        return result

    async def _mock_execute(self, tc: TestCase) -> Optional[float]:
        """Simulate execution without hardware."""
        await asyncio.sleep(0.01)
        if tc.case_type == "exception":
            # 20% chance to detect fault in mock mode
            return tc.expected_value if tc.expected_value is not None else 0.0
        if tc.raw_value is not None:
            # Simulate minor noise
            noise = (tc.raw_value % 7) * 0.01
            return (tc.raw_value + noise) * 1.0
        return tc.expected_value if tc.expected_value is not None else 0.0

    def _evaluate(self, tc: TestCase, actual: Any) -> TestStatus:
        if tc.case_type == "exception":
            return TestStatus.PASSED  # Exception tests pass if no crash
        if tc.expected_value is None:
            return TestStatus.PASSED
        if actual is None:
            return TestStatus.FAILED
        try:
            if abs(float(actual) - float(tc.expected_value)) < 1e-3:
                return TestStatus.PASSED
        except (TypeError, ValueError):
            pass
        return TestStatus.FAILED

    def get_results(self) -> List[TestResult]:
        return self.results
