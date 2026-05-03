"""Configuration management."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import yaml


DEFAULT_CONFIG = {
    "project_name": "CAN Auto Test",
    "dbc_path": "data/sample.dbc",
    "ldf_path": None,
    "requirements_path": "data/sample_requirements.json",
    "output_dir": "output",
    "test_execution": {
        "default_timeout_ms": 5000,
        "max_retry": 3,
        "parallel_workers": 4,
    },
    "test_generation": {
        "boundary_enabled": True,
        "exception_enabled": True,
        "fault_injection_enabled": True,
        "robustness_enabled": True,
        "combinatorial_enabled": False,
        "max_combinatorial_signals": 3,
    },
    "feedback": {
        "max_iterations": 3,
        "failure_threshold": 2,
        "optimize_coverage_target": 99.0,
    },
    "logging": {
        "level": "INFO",
        "format": "json",
    },
    "executor": {
        "type": "mock",  # mock | tsmaster | vector
        "tsmaster_dll": None,
        "vector_channel": 0,
        "vector_baudrate": 500000,
    },
}


class Config:
    """Application configuration container."""

    def __init__(self, path: Optional[str] = None) -> None:
        self._data: Dict[str, Any] = dict(DEFAULT_CONFIG)
        if path:
            self.load(path)

    def load(self, path: str) -> None:
        """Load YAML configuration from file."""
        p = Path(path)
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            self._merge(data)

    def _merge(self, data: Dict[str, Any]) -> None:
        """Deep merge loaded config over defaults."""
        for key, value in data.items():
            if isinstance(value, dict) and key in self._data and isinstance(self._data[key], dict):
                self._data[key].update(value)
            else:
                self._data[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """Get a top-level config value."""
        return self._data.get(key, default)

    def get_nested(self, *keys: str, default: Any = None) -> Any:
        """Get a nested config value using dot-like keys."""
        current: Any = self._data
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return default
        return current

    def to_dict(self) -> Dict[str, Any]:
        """Return full config as dictionary."""
        return dict(self._data)


# Global instance
_config: Optional[Config] = None


def get_config(path: Optional[str] = None) -> Config:
    """Get or create global config instance."""
    global _config
    if _config is None:
        _config = Config(path)
    return _config
