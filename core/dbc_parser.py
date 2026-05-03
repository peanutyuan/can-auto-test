"""DBC file parser wrapper using cantools."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List

import cantools
import structlog

from core.models import SignalDef, SignalType

logger = structlog.get_logger(__name__)


def _map_signal_type(signal: cantools.database.Signal) -> SignalType:
    """Map cantools signal type to our SignalType enum."""
    if signal.choices:
        return SignalType.ENUM
    if signal.is_float:
        return SignalType.FLOAT if signal.length == 32 else SignalType.DOUBLE
    if signal.is_signed:
        return SignalType.SIGNED
    return SignalType.UNSIGNED


class DbcParser:
    """Parser for DBC (CAN Database) files."""

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)
        self.db: cantools.database.Database | None = None

    def load(self) -> None:
        """Load the DBC file into memory."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"DBC file not found: {self.file_path}")
        self.db = cantools.database.load_file(str(self.file_path))
        logger.info("dbc.loaded", file=str(self.file_path), messages=len(self.db.messages))

    def parse_signals(self) -> List[SignalDef]:
        """Extract all signal definitions from the DBC."""
        if self.db is None:
            raise RuntimeError("DBC not loaded. Call load() first.")

        signals: List[SignalDef] = []
        for msg in self.db.messages:
            cycle_time = msg.cycle_time
            for signal in msg.signals:
                sig_def = SignalDef(
                    name=signal.name,
                    message_id=msg.frame_id,
                    message_name=msg.name,
                    start_bit=signal.start,
                    length=signal.length,
                    signal_type=_map_signal_type(signal),
                    factor=signal.scale,
                    offset=signal.offset,
                    min_value=signal.minimum,
                    max_value=signal.maximum,
                    unit=signal.unit,
                    cycle_time_ms=cycle_time,
                    enum_values={k: str(v) for k, v in signal.choices.items()} if signal.choices else None,
                    receivers=list(signal.receivers) if signal.receivers else [],
                    sender=signal.comment if hasattr(signal, "comment") and isinstance(signal.comment, str) else None,
                )
                signals.append(sig_def)
        logger.info("dbc.signals_parsed", count=len(signals))
        return signals

    def get_message_by_id(self, message_id: int) -> cantools.database.Message | None:
        """Get a message definition by CAN ID."""
        if self.db is None:
            return None
        try:
            return self.db.get_message_by_frame_id(message_id)
        except KeyError:
            return None

    def get_message_by_name(self, name: str) -> cantools.database.Message | None:
        """Get a message definition by name."""
        if self.db is None:
            return None
        try:
            return self.db.get_message_by_name(name)
        except KeyError:
            return None
