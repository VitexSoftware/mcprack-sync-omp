"""mcprack-sync-omp - merge the MCP servers selected in mcprack into oh-my-pi."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from mcprack_client.cli import run_cli
from mcprack_client.write import ConcurrentModification

from .envfile import set_env
from .paths import agent_dir, config_path, profile_name, skills_dir

TOKEN_VARIABLE = "MCPRACK_TOKEN"
TOKEN_REFERENCE = "${" + TOKEN_VARIABLE + "}"

# What the user may set on a server mcprack manages; a sync must not undo it.
KEEP_LOCAL = frozenset({"enabled", "timeout", "requestIdFormat", "instructions", "platforms"})


def env_path(target: Path) -> Path:
    """The .env omp reads the token from. Next to the user config - but never
    inside a project's .omp/ directory, which omp does not read it from and
    which may well be committed to git."""
    directory = target.parent
    if directory.name == ".omp":
        directory = agent_dir()
    return directory / ".env"


class Sync:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.needs_token = False

    def transform(self, remote: dict[str, Any], settings: Any) -> dict[str, Any]:
        servers = remote.get("mcpServers", {})
        self.names = sorted(servers)
        self.needs_token = any(
            TOKEN_REFERENCE in value
            for entry in servers.values()
            for value in entry.get("headers", {}).values()
        )
        return remote

    def after(self, args: argparse.Namespace, settings: Any) -> int:
        if not self.needs_token:
            if self.names:
                print(
                    "auth:      these servers use OAuth - in omp run /mcp reauth <name> "
                    f"for: {', '.join(self.names)}"
                )
            return 0
        target = env_path(args.config or config_path())
        if args.no_env:
            print(f"auth:      set {TOKEN_VARIABLE} in your environment or in {target} (--no-env)")
            return 0
        try:
            changed = set_env(target, {TOKEN_VARIABLE: settings.token}, dry_run=args.dry_run)
        except (OSError, ValueError, ConcurrentModification) as exc:
            print(f"cannot store {TOKEN_VARIABLE} in {target}: {exc}", file=sys.stderr)
            return 1
        if changed:
            print(f"{'would set' if args.dry_run else 'stored'}:    {TOKEN_VARIABLE} in {target}")
        return 0


def _extend_sync(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--no-env",
        action="store_true",
        help=f"Do not write {TOKEN_VARIABLE} into omp's .env (you provide it yourself)",
    )


def main(argv: list[str] | None = None) -> int:
    try:
        profile = profile_name()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    sync = Sync()
    return run_cli(
        prog="mcprack-sync-omp",
        description=(
            "Merge the MCP servers you selected in mcprack into oh-my-pi's mcp.json. "
            "Honours OMP_PROFILE, PI_CODING_AGENT_DIR and PI_CONFIG_DIR."
        ),
        # each profile remembers separately which servers mcprack manages in it
        tool=f"omp-{profile}" if profile else "omp",
        api_client="omp",
        servers_key="mcpServers",
        resolve_config_path=config_path,
        argv=sys.argv[1:] if argv is None else argv,
        keep_local_keys=KEEP_LOCAL,
        extend_sync_parser=_extend_sync,
        transform_remote=sync.transform,
        after_sync=sync.after,
        strict_header_values=True,
        resolve_skills_dir=skills_dir,
    )


if __name__ == "__main__":
    raise SystemExit(main())
