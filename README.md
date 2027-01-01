# mcprack-sync-omp

Set up the MCP servers of [oh-my-pi](https://github.com/can1357/oh-my-pi)
(`omp`) from a [mcprack](https://github.com/VitexSoftware/mcprack) catalog: the
servers you selected in mcprack → `~/.omp/agent/mcp.json`.

## Install and set up

oh-my-pi itself is installed separately, see its documentation.

```bash
sudo apt install mcprack-sync-omp
# a personal API token from mcprack (Account → API tokens) with the scopes
# config:read and proxy:access
mcprack-sync-omp configure --url https://mcprack.example.com   # asks for the token
mcprack-sync-omp sync
```

Then run `/mcp list` in omp.

`proxy:access` is needed because omp reaches the MCP servers through mcprack's
relay with this token. The "Client sync tool" preset does not include it; use
"Client sync tool on an OAuth instance" or pick the scopes by hand.

On a mcprack instance with OAuth the entries carry no token; sign in from omp
with `/mcp reauth <name>`.

Settings live in `~/.config/mcprack/client.env` (shared with the other
`mcprack-sync-*` tools). On a trusted private network with plain `http://` use
`configure --allow-insecure`.

## Sync

```bash
mcprack-sync-omp sync
mcprack-sync-omp sync --dry-run
mcprack-sync-omp sync --no-env           # you provide MCPRACK_TOKEN yourself
OMP_PROFILE=work mcprack-sync-omp sync   # an omp profile
mcprack-sync-omp status
```

- Only the servers mcprack manages are touched; your own servers and
  `disabledServers` stay. On a managed entry, `enabled`, `timeout`,
  `requestIdFormat`, `instructions` and `platforms` set by you are kept.
- `PI_CODING_AGENT_DIR` and `PI_CONFIG_DIR` are honoured as omp does.
- `--config FILE` writes another file; the token then goes to the `.env` next to
  it, except for a project `.omp/mcp.json`, where it goes to the user's agent
  directory.

## Security

- `mcp.json` holds no secrets, only `Bearer ${MCPRACK_TOKEN}`. The value is in
  `.env`, written with mode `0600` (also the `.bak` copy).
- omp takes a variable from your environment or a project's `.env` before its
  own. An exported `MCPRACK_TOKEN` therefore overrides the stored one.
- Any MCP config omp loads can refer to `${MCPRACK_TOKEN}`, including one
  shipped in a project you open. Do not run omp in untrusted directories, or
  use a token with only the scopes above.
- Everything mcprack sends is validated first (`mcprack-client`): no
  `command`/`args`/`env`, same origin as `MCPRACK_URL`, no other `${…}`
  references, no header value that omp would run as a command (`!…`) or replace
  by an environment variable; otherwise nothing is written.

## Agent Skills

`sync` also writes the skills you selected in mcprack into `~/.omp/agent/skills` (the active profile's `agent/skills`).
A skill directory you made yourself is never overwritten or removed; only the
skills mcprack put there are. Skip skills with `sync --no-skills`.

Scripts inside skills are programs your agent may run, so they are synced only
after `mcprack-sync-omp configure --allow-skill-scripts` on that machine.

## Server groups

Only the mcprack server groups you choose are registered, one entry
`mcprack-<group>` per group (create groups at `<mcprack>/groups`).

```bash
mcprack-sync-omp sync                 # asks which groups, then for confirmation
mcprack-sync-omp sync --group NAME    # no questions; repeatable
```

The choice is remembered. Unattended runs use it and never add a group by
themselves; without a confirmed choice they change nothing. After a sync in a
terminal you are offered the hourly systemd user timer.

## Automatic updates

```bash
systemctl --user enable --now mcprack-sync-omp.timer
```

## Windows

In PowerShell:

```powershell
winget install --id astral-sh.uv -e
```

Then in a new PowerShell window, where `uv` is on `PATH`:

```powershell
uv tool install mcprack-sync-omp
uvx mcprack-sync-omp configure --url https://mcprack.example.com
uvx mcprack-sync-omp sync
```

`configure` asks for your personal API token; do not put it on the command line.
A `sync` in a terminal offers an hourly scheduled task. To remove it:

```powershell
schtasks /Delete /TN mcprack-sync-omp /F
```

- Synced configuration: `%USERPROFILE%\.omp\agent\mcp.json`
- Tool settings, including the token: `%USERPROFILE%\.config\mcprack\client.env`

These files are protected by the permissions of your user profile; there are no
Unix file modes on Windows.

## License

MIT
