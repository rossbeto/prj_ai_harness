"""Runtime settings. from the environment.
"""

import difflib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from agentic_harness.core.errors import ConfigError

PREFIX = "HARNESS_"
KNOWN_VARS = ("HARNESS_PACK")


@dataclass(frozen=True)
class Settings:
    pack_path: Path = Path("pack")

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> "Settings":
        unknown = sorted(k for k in environ if k.startswith(PREFIX) and k not in KNOWN_VARS)
        if unknown:
            name = unknown[0]
            # Compare without the shared prefix, or every HARNESS_* name looks "close".
            suffixes = [k.removeprefix(PREFIX) for k in KNOWN_VARS]
            close = difflib.get_close_matches(name.removeprefix(PREFIX), suffixes, n=1)
            hint = f" (did you mean {PREFIX}{close[0]}?)" if close else ""
            raise ConfigError(f"unknown setting {name}{hint}")

        defaults = cls()
        return cls(
            pack_path=Path(environ.get("HARNESS_PACK", str(defaults.pack_path))),
        )
