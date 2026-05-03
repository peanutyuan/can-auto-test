"""Requirement Parser Agent: extracts signal definitions from DBC/LDF and requirements."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import structlog

from agents.base_agent import BaseAgent
from core.dbc_parser import DbcParser
from core.ldf_parser import LdfParser
from core.models import PipelineMessage, SignalDef

logger = structlog.get_logger(__name__)


class RequirementParserAgent(BaseAgent):
    """Parses DBC/LDF files and requirement documents to produce SignalDef list."""

    def __init__(self, dbc_path: Optional[str] = None, ldf_path: Optional[str] = None,
                 req_path: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__("RequirementParser", **kwargs)
        self.dbc_path = dbc_path
        self.ldf_path = ldf_path
        self.req_path = req_path
        self.signals: List[SignalDef] = []
        self.requirements: Dict[str, Any] = {}

    def subscribed_topics(self) -> list[str]:
        return ["pipeline.start", "feedback.requirements_updated"]

    async def process(self, message: PipelineMessage) -> None:
        if message.topic == "pipeline.start":
            await self._parse_all()
            await self.publish(
                "requirements.parsed",
                {
                    "signals": [s.model_dump() for s in self.signals],
                    "requirements": self.requirements,
                    "count": len(self.signals),
                },
            )

    async def _parse_all(self) -> None:
        """Parse DBC, LDF, and requirement JSON."""
        if self.dbc_path and Path(self.dbc_path).exists():
            parser = DbcParser(self.dbc_path)
            parser.load()
            self.signals.extend(parser.parse_signals())
            self._log.info("req_parser.dbc_done", count=len(self.signals))

        if self.ldf_path and Path(self.ldf_path).exists():
            parser = LdfParser(self.ldf_path)
            parser.load()
            self.signals.extend(parser.parse_signals())
            self._log.info("req_parser.ldf_done", count=len(self.signals))

        if self.req_path and Path(self.req_path).exists():
            with open(self.req_path, "r", encoding="utf-8") as f:
                self.requirements = json.load(f)
            self._log.info("req_parser.req_done", keys=list(self.requirements.keys()))

    def get_signals(self) -> List[SignalDef]:
        return self.signals

    def get_signal_by_name(self, name: str) -> Optional[SignalDef]:
        for s in self.signals:
            if s.name == name:
                return s
        return None
