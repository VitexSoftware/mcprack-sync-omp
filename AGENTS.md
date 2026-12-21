# mcprack-sync-omp

Client wrapper over `mcprack_client.cli.run_cli` for oh-my-pi (`omp`).

- omp's MCP format and path rules: `docs/mcp-config.md` in can1357/oh-my-pi.
  omp runs header values starting with `!` as shell commands and replaces a
  value naming an environment variable: keep `strict_header_values=True`.
- Tests: `PYTHONPATH=.:../mcprack-client python3 -m pytest -q`
  (set `PI_CODING_AGENT_DIR`/`HOME` to a temp directory, never touch `~/.omp`).
- Server side: client `omp` in `mcprack/mcprack/config_formats.py` and `catalog.py`.
