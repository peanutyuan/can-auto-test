"""Asynchronous message bus for inter-agent communication."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Callable, Dict, List, Optional

import structlog

from core.models import PipelineMessage

logger = structlog.get_logger(__name__)


class MessageBus:
    """Pub/sub message bus for agent communication."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Callable[[PipelineMessage], None]]] = defaultdict(list)
        self._queue: asyncio.Queue[PipelineMessage] = asyncio.Queue()
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self) -> None:
        """Start the message dispatch loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._dispatch_loop())
        logger.info("message_bus.started")

    async def stop(self) -> None:
        """Stop the message dispatch loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("message_bus.stopped")

    async def _dispatch_loop(self) -> None:
        """Background loop dispatching messages to subscribers."""
        while self._running:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            handlers = self._subscribers.get(msg.topic, [])
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        asyncio.create_task(handler(msg))
                    else:
                        handler(msg)
                except Exception as e:
                    logger.error("message_bus.handler_error", topic=msg.topic, error=str(e))

    def subscribe(self, topic: str, handler: Callable[[PipelineMessage], None]) -> None:
        """Subscribe a handler to a topic."""
        self._subscribers[topic].append(handler)
        logger.debug("message_bus.subscribed", topic=topic, handler=handler.__name__)

    def unsubscribe(self, topic: str, handler: Callable[[PipelineMessage], None]) -> None:
        """Unsubscribe a handler from a topic."""
        if handler in self._subscribers[topic]:
            self._subscribers[topic].remove(handler)

    async def publish(self, message: PipelineMessage) -> None:
        """Publish a message to the bus."""
        await self._queue.put(message)
        logger.debug("message_bus.published", topic=message.topic, sender=message.sender)


# Global singleton instance
_bus: Optional[MessageBus] = None


def get_bus() -> MessageBus:
    """Get the global message bus instance."""
    global _bus
    if _bus is None:
        _bus = MessageBus()
    return _bus
