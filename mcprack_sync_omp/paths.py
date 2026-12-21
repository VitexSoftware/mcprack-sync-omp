"""Where oh-my-pi keeps its user-level MCP config, resolved the way omp does it:

    ~/.omp/agent/mcp.json                    default
    ~/.omp/profiles/<name>/agent/mcp.json    OMP_PROFILE or PI_PROFILE
    $PI_CODING_AGENT_DIR/mcp.json            without a profile only

PI_CONFIG_DIR renames the `.omp` directory (relative to the home directory).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

_PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")


def profile_name() -> str | None:
    """The active omp profile, None for the default one. ValueError if omp would refuse it."""
    raw = os.environ.get("OMP_PROFILE")
    if raw is None:
        raw = os.environ.get("PI_PROFILE")
    name = (raw or "").strip()
    if not name or name == "default":
        return None
    if not _PROFILE_NAME.fullmatch(name) or name.endswith("."):
        raise ValueError(f"invalid omp profile name {name!r}")
    return name


def agent_dir() -> Path:
    profile = profile_name()
    root = Path.home() / (os.environ.get("PI_CONFIG_DIR") or ".omp").lstrip("/")
    if profile:
        return root / "profiles" / profile / "agent"
    override = os.environ.get("PI_CODING_AGENT_DIR")
    if override:
        return Path(os.path.abspath(override))
    return root / "agent"


def config_path() -> Path:
    return agent_dir() / "mcp.json"


def skills_dir() -> Path:
    return agent_dir() / "skills"
