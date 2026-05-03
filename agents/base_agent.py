"""Base agent class with lifecycle and message bus integration."""
from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import structlog

from core.message_bus import MessageBus, get_bus
from core.models import PipelineMessage

logger = structlog.get_logger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all pipeline agents."""

    def __init__(self, name: str, bus: Optional[MessageBus] = None) -> None:
        self.name = name
        self.agent_id = f"{name}-{uuid.uuid4().hex[:8]}"
        self.bus = bus or get_bus()
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._log = logger.bind(agent=name, agent_id=self.agent_id)

    async def start(self) -> None:
        """Start the agent and subscribe to relevant topics."""
        self._running = True
        for topic in self.subscribed_topics():
            self.bus.subscribe(topic, self._on_message)
            self._log.info("agent.subscribed", topic=topic)
        self._task = asyncio.create_task(self._run_loop())
        self._log.info("agent.started")

    async def stop(self) -> None:
        """Stop the agent and unsubscribe from topics."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        for topic in self.subscribed_topics():
            self.bus.unsubscribe(topic, self._on_message)
        self._log.info("agent.stopped")

    @abstractmethod
    def subscribed_topics(self) -> list[str]:
        """Return list of topics this agent listens to."""
        ...

    @abstractmethod
    async def process(self, message: PipelineMessage) -> None:
        """Process an incoming message. Override in subclass."""
        ...

    async def _on_message(self, message: PipelineMessage) -> None:
        """Internal message handler wrapper."""
        if message.sender == self.agent_id:
            return  # Ignore self-published messages
        try:
            await self.process(message)
        except Exception as e:
            self._log.error("agent.process_error", error=str(e), topic=message.topic)

    async def _run_loop(self) -> None:
        """Background loop for periodic tasks. Override if needed."""
        while self._running:
            await asyncio.sleep(1)

    async def publish(self, topic: str, payload: Dict[str, Any], correlation_id: Optional[str] = None) -> None:
        """Publish a message to the bus."""
        msg = PipelineMessage(
            topic=topic,
            sender=self.agent_id,
            payload=payload,
            correlation_id=correlation_id,
        )
        await self.bus.publish(msg)
        self._log.debug("agent.published", topic=topic)
