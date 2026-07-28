"""
Configuration loading for the Kernel. Reads a JSON config file if
present, applies environment-variable overrides prefixed with
``GENESIS_``, and falls back to sensible defaults so Genesis boots with
zero configuration required.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_ENV_PREFIX = "GENESIS_"

_DEFAULTS: dict[str, Any] = {
    "creator_name": "Numaan",
    "storage_backend": "json",
    "storage_path": "genesis_state.json",
    "storage_dsn": "",
    "storage_database": "genesis",
    "heartbeat_interval_seconds": 5.0,
    "reflection_interval_seconds": 120.0,
    "memory_cleanup_interval_seconds": 300.0,
    # 0.0.0.0 (not "localhost") so the server accepts connections from
    # outside its own process/container -- required for the port to be
    # reachable when this runs inside Docker. Still works identically
    # for a plain local run; "http://localhost:8765" in the browser
    # continues to work either way.
    "http_host": "0.0.0.0",
    "http_port": 8765,
}


@dataclass
class GenesisConfig:
    """Resolved configuration for a Genesis Kernel instance."""

    creator_name: str
    storage_backend: str
    storage_path: str
    storage_dsn: str
    storage_database: str
    heartbeat_interval_seconds: float
    reflection_interval_seconds: float
    memory_cleanup_interval_seconds: float
    http_host: str
    http_port: int
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, config_path: Path | None = None) -> "GenesisConfig":
        """Load configuration from ``config_path`` (if it exists),
        then apply ``GENESIS_*`` environment variable overrides."""
        values: dict[str, Any] = dict(_DEFAULTS)

        if config_path is not None and config_path.exists():
            try:
                file_values = json.loads(config_path.read_text(encoding="utf-8"))
                values.update(file_values)
            except (json.JSONDecodeError, OSError):
                pass

        for key in list(values.keys()):
            env_key = _ENV_PREFIX + key.upper()
            if env_key in os.environ:
                env_value = os.environ[env_key]
                default = _DEFAULTS[key]
                if isinstance(default, float):
                    values[key] = float(env_value)
                elif isinstance(default, int):
                    values[key] = int(env_value)
                else:
                    values[key] = env_value

        return cls(
            creator_name=values["creator_name"],
            storage_backend=values["storage_backend"],
            storage_path=values["storage_path"],
            storage_dsn=values["storage_dsn"],
            storage_database=values["storage_database"],
            heartbeat_interval_seconds=values["heartbeat_interval_seconds"],
            reflection_interval_seconds=values["reflection_interval_seconds"],
            memory_cleanup_interval_seconds=values["memory_cleanup_interval_seconds"],
            http_host=values["http_host"],
            http_port=values["http_port"],
            raw=values,
        )
