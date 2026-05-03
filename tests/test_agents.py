"""Tests for agent modules."""
import pytest

from agents.feedback_optimizer import FeedbackOptimizerAgent
from agents.requirement_parser import RequirementParserAgent
from agents.result_analyzer import ResultAnalyzerAgent
from agents.test_executor import TestExecutorAgent
from agents.testcase_generator import TestCaseGeneratorAgent
from core.message_bus import MessageBus
from core.models import PipelineMessage, SignalDef, TestCase, TestResult, TestStatus


@pytest.fixture
def bus():
    return MessageBus()


@pytest.mark.asyncio
async def test_requirement_parser(bus):
    agent = RequirementParserAgent(
        dbc_path="tests/fixtures/sample.dbc",
        bus=bus,
    )
    await agent.start()
    msg = PipelineMessage(topic="pipeline.start", sender="test")
    await agent.process(msg)
    assert len(agent.signals) > 0
    await agent.stop()


@pytest.mark.asyncio
async def test_testcase_generator(bus, sample_config):
    agent = TestCaseGeneratorAgent(config=sample_config["test_generation"], bus=bus)
    await agent.start()
    sig = SignalDef(
        name="Speed",
        message_id=0x123,
        message_name="TestMessage",
        start_bit=0,
        length=8,
        min_value=0,
        max_value=255,
        unit="km/h",
    )
    await agent._generate([sig])
    assert len(agent.cases) > 0
    await agent.stop()


@pytest.mark.asyncio
async def test_test_executor(bus, sample_config):
    agent = TestExecutorAgent(config=sample_config["test_execution"], bus=bus)
    await agent.start()
    tc = TestCase(
        id="TC-001",
        name="Test",
        case_type="boundary",
        signal_name="Speed",
        message_id=0x123,
        description="demo",
        expected_value=100.0,
        raw_value=100,
    )
    result = await agent._run_single(tc)
    assert result.status in (TestStatus.PASSED, TestStatus.FAILED, TestStatus.ERROR)
    await agent.stop()


@pytest.mark.asyncio
async def test_result_analyzer(bus):
    agent = ResultAnalyzerAgent(project_name="TestProject", bus=bus)
    await agent.start()
    from datetime import datetime
    results = [
        TestResult(test_case_id="TC-1", status=TestStatus.PASSED, start_time=datetime.now()),
        TestResult(test_case_id="TC-2", status=TestStatus.FAILED, start_time=datetime.now()),
    ]
    await agent._analyze(results)
    report = agent.get_report()
    assert report is not None
    assert report.total_cases == 2
    assert report.passed == 1
    assert report.failed == 1
    await agent.stop()


@pytest.mark.asyncio
async def test_feedback_optimizer(bus, sample_config):
    agent = FeedbackOptimizerAgent(config=sample_config["feedback"], bus=bus)
    await agent.start()
    msg = PipelineMessage(
        topic="report.generated",
        sender="test",
        payload={
            "report": {
                "project_name": "T",
                "created_at": "2024-01-01T00:00:00",
                "total_cases": 10,
                "passed": 8,
                "failed": 2,
                "skipped": 0,
                "error": 0,
                "coverage_percent": 80.0,
                "duration_seconds": 1.0,
                "results": [],
                "failure_history": [
                    {"test_case_id": "TC-1", "signal_name": "Speed", "failure_count": 3, "last_failure_time": "2024-01-01T00:00:00"}
                ],
                "summary": "",
            }
        },
    )
    await agent.process(msg)
    assert agent.iteration == 1
    assert len(agent.additional_cases) > 0
    await agent.stop()
