"""Core data models using Pydantic."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SignalType(str, Enum):
    """CAN signal data types."""
    UNSIGNED = "unsigned"
    SIGNED = "signed"
    FLOAT = "float"
    DOUBLE = "double"
    ENUM = "enum"


class TestCaseType(str, Enum):
    """Types of test cases."""
    BOUNDARY = "boundary"
    EXCEPTION = "exception"
    FAULT_INJECTION = "fault_injection"
    ROBUSTNESS = "robustness"
    COMBINATORIAL = "combinatorial"


class TestStatus(str, Enum):
    """Test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class SignalDef(BaseModel):
    """Definition of a CAN signal."""
    name: str = Field(..., description="Signal name")
    message_id: int = Field(..., description="Parent message CAN ID")
    message_name: str = Field(..., description="Parent message name")
    start_bit: int = Field(..., description="Start bit position")
    length: int = Field(..., description="Bit length")
    signal_type: SignalType = Field(SignalType.UNSIGNED, description="Data type")
    factor: float = Field(1.0, description="Scaling factor")
    offset: float = Field(0.0, description="Offset")
    min_value: Optional[float] = Field(None, description="Physical minimum")
    max_value: Optional[float] = Field(None, description="Physical maximum")
    unit: Optional[str] = Field(None, description="Physical unit")
    cycle_time_ms: Optional[int] = Field(None, description="Transmission cycle time in ms")
    enum_values: Optional[Dict[int, str]] = Field(None, description="Enum value mapping")
    receivers: List[str] = Field(default_factory=list, description="Receiving ECUs")
    sender: Optional[str] = Field(None, description="Sending ECU")


class TestCase(BaseModel):
    """A single test case."""
    id: str = Field(..., description="Unique test case ID")
    name: str = Field(..., description="Human-readable name")
    case_type: TestCaseType = Field(..., description="Type of test case")
    signal_name: str = Field(..., description="Target signal name")
    message_id: int = Field(..., description="Target message ID")
    description: str = Field(..., description="Test case description")
    expected_value: Any = Field(..., description="Expected signal value")
    raw_value: Optional[int] = Field(None, description="Raw CAN value to inject")
    timeout_ms: int = Field(5000, description="Timeout for test execution")
    preconditions: List[str] = Field(default_factory=list, description="Pre-conditions")
    cleanup_steps: List[str] = Field(default_factory=list, description="Cleanup steps")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    priority: int = Field(1, ge=1, le=5, description="Priority 1= highest")
    iteration: int = Field(1, description="Optimization iteration count")


class SignalSnapshot(BaseModel):
    """Snapshot of a signal at a point in time."""
    signal_name: str
    raw_value: int
    physical_value: float
    timestamp: datetime
    message_id: int


class TestResult(BaseModel):
    """Result of executing a single test case."""
    test_case_id: str
    status: TestStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    actual_value: Optional[Any] = None
    expected_value: Optional[Any] = None
    deviation: Optional[float] = None
    logs: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    snapshots: List[SignalSnapshot] = Field(default_factory=list)


class FailureRecord(BaseModel):
    """Historical failure record for feedback optimization."""
    test_case_id: str
    signal_name: str
    failure_count: int = 1
    last_failure_time: datetime
    error_patterns: List[str] = Field(default_factory=list)
    suggested_improvements: List[str] = Field(default_factory=list)


class TestReport(BaseModel):
    """Aggregated test report."""
    project_name: str
    created_at: datetime = Field(default_factory=datetime.now)
    total_cases: int
    passed: int
    failed: int
    skipped: int
    error: int
    coverage_percent: float
    duration_seconds: float
    results: List[TestResult] = Field(default_factory=list)
    failure_history: List[FailureRecord] = Field(default_factory=list)
    summary: str = ""


class PipelineMessage(BaseModel):
    """Message exchanged between agents via message bus."""
    topic: str
    sender: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)
    correlation_id: Optional[str] = None
