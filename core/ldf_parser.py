"""LDF (LIN Description File) parser."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import structlog

from core.models import SignalDef, SignalType

logger = structlog.get_logger(__name__)


class LdfParser:
    """Parser for LDF files.

    NOTE: LDF is a text-based format. For production use, integrate
    with a dedicated library (e.g., ldfparser) or Vector tools.
    This implementation provides a lightweight fallback.
    """

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)
        self.raw_data: Dict[str, Any] = {}

    def load(self) -> None:
        """Parse the LDF file manually."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"LDF file not found: {self.file_path}")

        with open(self.file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Lightweight extraction of signal definitions
        self.raw_data = {"content": content, "signals": []}
        self._extract_signals(content)
        logger.info("ldf.loaded", file=str(self.file_path))

    def _extract_signals(self, content: str) -> None:
        """Extract signal blocks from LDF content."""
        in_signals = False
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("Signals {"):
                in_signals = True
                continue
            if in_signals and stripped == "}":
                break
            if in_signals and stripped.endswith(";"):
                parts = stripped.rstrip(";").split(":")
                if len(parts) == 2:
                    sig_name = parts[0].strip()
                    rest = parts[1].split(",")
                    if len(rest) >= 2:
                        try:
                            size = int(rest[0].strip())
                            init = rest[1].strip()
                            self.raw_data["signals"].append({
                                "name": sig_name,
                                "size": size,
                                "init": init,
                            })
                        except ValueError:
                            continue

    def parse_signals(self) -> List[SignalDef]:
        """Convert extracted LDF signals to SignalDef models."""
        if not self.raw_data:
            raise RuntimeError("LDF not loaded. Call load() first.")

        signals: List[SignalDef] = []
        for s in self.raw_data.get("signals", []):
            sig_def = SignalDef(
                name=s["name"],
                message_id=0,  # LIN does not use message IDs like CAN
                message_name="LIN_Frame",
                start_bit=0,
                length=s["size"],
                signal_type=SignalType.UNSIGNED,
                cycle_time_ms=None,
            )
            signals.append(sig_def)
        logger.info("ldf.signals_parsed", count=len(signals))
        return signals

    def get_raw(self) -> Dict[str, Any]:
        """Return raw parsed data for advanced usage."""
        return self.raw_data
