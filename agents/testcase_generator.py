"""Test Case Generator Agent: auto-generates boundary, exception, fault injection cases."""
from __future__ import annotations

import random
import uuid
from typing import Any, Dict, List, Optional

import structlog

from agents.base_agent import BaseAgent
from core.models import PipelineMessage, SignalDef, TestCase, TestCaseType

logger = structlog.get_logger(__name__)


class TestCaseGeneratorAgent(BaseAgent):
    """Generates comprehensive test cases from signal definitions."""

    def __init__(self, config: Optional[Dict[str, Any]] = None, **kwargs: Any) -> None:
        super().__init__("TestCaseGenerator", **kwargs)
        self.cfg = config or {}
        self.cases: List[TestCase] = []

    def subscribed_topics(self) -> list[str]:
        return ["requirements.parsed"]

    async def process(self, message: PipelineMessage) -> None:
        if message.topic == "requirements.parsed":
            signals_data = message.payload.get("signals", [])
            signals = [SignalDef(**s) for s in signals_data]
            await self._generate(signals)
            await self.publish(
                "testcases.generated",
                {
                    "cases": [c.model_dump() for c in self.cases],
                    "count": len(self.cases),
                },
            )

    async def _generate(self, signals: List[SignalDef]) -> None:
        self.cases.clear()
        for sig in signals:
            if self.cfg.get("boundary_enabled", True):
                self.cases.extend(self._boundary_cases(sig))
            if self.cfg.get("exception_enabled", True):
                self.cases.extend(self._exception_cases(sig))
            if self.cfg.get("fault_injection_enabled", True):
                self.cases.extend(self._fault_injection_cases(sig))
            if self.cfg.get("robustness_enabled", True):
                self.cases.extend(self._robustness_cases(sig))
        self._log.info("tc_generator.done", count=len(self.cases))

    def _boundary_cases(self, sig: SignalDef) -> List[TestCase]:
        """Generate boundary value analysis cases."""
        cases: List[TestCase] = []
        if sig.min_value is None or sig.max_value is None:
            return cases

        boundaries = [
            (sig.min_value, "min"),
            (sig.max_value, "max"),
            (sig.min_value + (sig.max_value - sig.min_value) * 0.5, "mid"),
        ]
        for val, label in boundaries:
            raw = self._physical_to_raw(sig, val)
            cases.append(TestCase(
                id=f"TC-B-{sig.name}-{label}-{uuid.uuid4().hex[:6]}",
                name=f"Boundary {label} for {sig.name}",
                case_type=TestCaseType.BOUNDARY,
                signal_name=sig.name,
                message_id=sig.message_id,
                description=f"Test {sig.name} at boundary value {val} {sig.unit or ''}",
                expected_value=val,
                raw_value=raw,
                tags=["boundary", sig.name],
            ))
        return cases

    def _exception_cases(self, sig: SignalDef) -> List[TestCase]:
        """Generate out-of-range exception cases."""
        cases: List[TestCase] = []
        if sig.min_value is None or sig.max_value is None:
            return cases

        exceptions = [
            (sig.min_value - 1, "below_min"),
            (sig.max_value + 1, "above_max"),
        ]
        for val, label in exceptions:
            cases.append(TestCase(
                id=f"TC-E-{sig.name}-{label}-{uuid.uuid4().hex[:6]}",
                name=f"Exception {label} for {sig.name}",
                case_type=TestCaseType.EXCEPTION,
                signal_name=sig.name,
                message_id=sig.message_id,
                description=f"Test out-of-range {label} for {sig.name}: {val}",
                expected_value=None,
                raw_value=self._physical_to_raw_clamped(sig, val),
                tags=["exception", sig.name],
            ))
        return cases

    def _fault_injection_cases(self, sig: SignalDef) -> List[TestCase]:
        """Generate fault injection cases."""
        cases: List[TestCase] = []
        # Bus-off simulation, cycle time violation, etc.
        cases.append(TestCase(
            id=f"TC-F-{sig.name}-cycle-{uuid.uuid4().hex[:6]}",
            name=f"Fault cycle time for {sig.name}",
            case_type=TestCaseType.FAULT_INJECTION,
            signal_name=sig.name,
            message_id=sig.message_id,
            description=f"Inject delayed message for {sig.name}",
            expected_value=None,
            raw_value=0,
            preconditions=["disable_normal_tx"],
            cleanup_steps=["restore_normal_tx"],
            tags=["fault", "timing", sig.name],
        ))
        return cases

    def _robustness_cases(self, sig: SignalDef) -> List[TestCase]:
        """Generate robustness cases."""
        cases: List[TestCase] = []
        random.seed(sig.name)
        for i in range(3):
            if sig.min_value is not None and sig.max_value is not None:
                val = random.uniform(sig.min_value, sig.max_value)
                cases.append(TestCase(
                    id=f"TC-R-{sig.name}-{i}-{uuid.uuid4().hex[:6]}",
                    name=f"Robustness random {i} for {sig.name}",
                    case_type=TestCaseType.ROBUSTNESS,
                    signal_name=sig.name,
                    message_id=sig.message_id,
                    description=f"Random value robustness test {i}",
                    expected_value=val,
                    raw_value=self._physical_to_raw(sig, val),
                    tags=["robustness", sig.name],
                ))
        return cases

    @staticmethod
    def _physical_to_raw(sig: SignalDef, physical: float) -> int:
        """Convert physical value to raw CAN value."""
        raw = int((physical - sig.offset) / sig.factor)
        max_raw = (1 << sig.length) - 1
        return max(0, min(raw, max_raw))

    @staticmethod
    def _physical_to_raw_clamped(sig: SignalDef, physical: float) -> int:
        raw = int((physical - sig.offset) / sig.factor)
        max_raw = (1 << sig.length) - 1
        return max(0, min(raw, max_raw))

    def get_cases(self) -> List[TestCase]:
        return self.cases
