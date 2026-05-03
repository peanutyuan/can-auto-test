"""CAN Auto Test System - Main entry point.

Orchestrates the multi-agent pipeline:
    RequirementParser → TestCaseGenerator → TestExecutor → ResultAnalyzer → FeedbackOptimizer

Usage:
    python main.py --config config/default.yaml
    python main.py --demo
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import structlog

from agents import (
    FeedbackOptimizerAgent,
    RequirementParserAgent,
    ResultAnalyzerAgent,
    TestCaseGeneratorAgent,
    TestExecutorAgent,
)
from core.config import get_config
from core.message_bus import get_bus
from utils.logger import configure_logging
from utils.report_generator import generate_all

logger = structlog.get_logger(__name__)


async def run_pipeline(cfg_path: str | None = None, demo: bool = False) -> None:
    """Run the full test automation pipeline."""
    cfg = get_config(cfg_path)
    configure_logging(
        level=cfg.get_nested("logging", "level", default="INFO"),
        fmt=cfg.get_nested("logging", "format", default="json"),
    )

    bus = get_bus()
    await bus.start()

    dbc_path = cfg.get("dbc_path")
    ldf_path = cfg.get("ldf_path")
    req_path = cfg.get("requirements_path")
    project_name = cfg.get("project_name", "CAN Auto Test")
    exec_cfg = cfg.get("test_execution", {})
    gen_cfg = cfg.get("test_generation", {})
    fb_cfg = cfg.get("feedback", {})
    executor_type = cfg.get_nested("executor", "type", default="mock")

    if demo:
        dbc_path = "tests/fixtures/sample.dbc"
        req_path = "data/sample_requirements.json"
        logger.info("main.demo_mode", dbc=dbc_path)

    # Create agents
    req_agent = RequirementParserAgent(
        dbc_path=dbc_path,
        ldf_path=ldf_path,
        req_path=req_path,
        bus=bus,
    )
    gen_agent = TestCaseGeneratorAgent(config=gen_cfg, bus=bus)
    exec_agent = TestExecutorAgent(config=exec_cfg, bus=bus)
    analyzer_agent = ResultAnalyzerAgent(project_name=project_name, bus=bus)
    fb_agent = FeedbackOptimizerAgent(config=fb_cfg, bus=bus)

    # Start agents
    for agent in [req_agent, gen_agent, exec_agent, analyzer_agent, fb_agent]:
        await agent.start()

    try:
        # Trigger pipeline
        correlation = "pipeline-001"
        from core.models import PipelineMessage
        await bus.publish(PipelineMessage(
            topic="pipeline.start",
            sender="main",
            correlation_id=correlation,
        ))

        # Wait for pipeline completion
        completion_event = asyncio.Event()

        async def on_complete(msg) -> None:
            if msg.topic == "pipeline.complete" and msg.correlation_id == correlation:
                completion_event.set()

        bus.subscribe("pipeline.complete", on_complete)

        # Also listen for optimized feedback to run additional iterations
        iteration_count = 0
        max_iter = fb_cfg.get("max_iterations", 3)

        while not completion_event.is_set() and iteration_count < max_iter + 1:
            try:
                await asyncio.wait_for(completion_event.wait(), timeout=10.0)
            except asyncio.TimeoutError:
                iteration_count += 1
                logger.warning("main.pipeline_timeout", iteration=iteration_count)

        bus.unsubscribe("pipeline.complete", on_complete)

        # Generate reports
        report = analyzer_agent.get_report()
        if report:
            output_dir = cfg.get("output_dir", "output")
            paths = generate_all(report, output_dir)
            logger.info("main.reports_generated", **paths)
            print(f"\n=== Test Report ===")
            print(report.summary)
            print(f"HTML Report: {paths['html']}")
            print(f"JSON Report: {paths['json']}")
        else:
            logger.warning("main.no_report")

    finally:
        for agent in [req_agent, gen_agent, exec_agent, analyzer_agent, fb_agent]:
            await agent.stop()
        await bus.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description="CAN Auto Test Multi-Agent System")
    parser.add_argument("--config", "-c", default="config/default.yaml", help="Path to config file")
    parser.add_argument("--demo", action="store_true", help="Run demo with sample data")
    args = parser.parse_args()

    try:
        asyncio.run(run_pipeline(cfg_path=args.config, demo=args.demo))
        return 0
    except KeyboardInterrupt:
        logger.info("main.interrupted")
        return 130
    except Exception as e:
        logger.error("main.error", error=str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
