"""mcprack-sync-omp end to end with a faked mcprack answer."""

import os
import copy
import json
import stat

import pytest

from mcprack_sync_omp import paths
from mcprack_sync_omp.__main__ import main
from mcprack_sync_omp.envfile import set_env

URL = "https://rack.example.com"
ANSWER = {
    "mcpServers": {
        "srv": {
            "type": "http",
            "url": f"{URL}/proxy/mcp/1",
            "headers": {"Authorization": "Bearer ${MCPRACK_TOKEN}"},
        }
    }
}


@pytest.fixture(autouse=True)
def home(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    for name in ("OMP_PROFILE", "PI_PROFILE", "PI_CONFIG_DIR", "PI_CODING_AGENT_DIR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MCPRACK_URL", URL)
    monkeypatch.setenv("MCPRACK_TOKEN", "tok123")
    return tmp_path


@pytest.fixture(autouse=True)
def no_skills(monkeypatch):
    """No skills selected; the real request would go out to the network."""
    monkeypatch.setattr("mcprack_client.cli.fetch_skills", lambda *a, **k: [])


@pytest.fixture
def answer(monkeypatch):
    data = copy.deepcopy(ANSWER)
    monkeypatch.setattr("mcprack_client.cli.fetch_client_config", lambda *a, **k: copy.deepcopy(data))
    return data


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def mode(path):
    return stat.S_IMODE(path.stat().st_mode)


def test_paths_follow_omp(home, monkeypatch):
    assert paths.config_path() == home / ".omp/agent/mcp.json"
    monkeypatch.setenv("PI_CODING_AGENT_DIR", str(home / "elsewhere"))
    assert paths.config_path() == home / "elsewhere/mcp.json"
    monkeypatch.setenv("PI_PROFILE", "work")
    assert paths.config_path() == home / ".omp/profiles/work/agent/mcp.json"
    monkeypatch.setenv("PI_CONFIG_DIR", ".pi")
    monkeypatch.setenv("OMP_PROFILE", "default")
    assert paths.config_path() == home / "elsewhere/mcp.json"
    monkeypatch.delenv("PI_CODING_AGENT_DIR")
    assert paths.config_path() == home / ".pi/agent/mcp.json"


def test_invalid_profile(monkeypatch, answer):
    monkeypatch.setenv("OMP_PROFILE", "../x")
    assert main(["sync"]) == 2


def test_set_env_keeps_other_lines(home):
    target = home / ".env"
    target.write_text("# mine\nOTHER=1\nMCPRACK_TOKEN=old\nMCPRACK_TOKEN=older\n", encoding="utf-8")
    assert set_env(target, {"MCPRACK_TOKEN": "new"}) == ["MCPRACK_TOKEN"]
    assert target.read_text(encoding="utf-8") == "# mine\nOTHER=1\nMCPRACK_TOKEN=new\n"
    assert os.name == "nt" or mode(target) == 0o600
    assert set_env(target, {"MCPRACK_TOKEN": "new"}) == []


def test_set_env_refuses_a_second_line(home):
    with pytest.raises(ValueError):
        set_env(home / ".env", {"MCPRACK_TOKEN": "a\nB=1"})


def test_sync_keeps_the_token_out_of_mcp_json(home, answer):
    assert main(["sync"]) == 0
    config = home / ".omp/agent/mcp.json"
    assert read(config)["mcpServers"] == ANSWER["mcpServers"]
    assert "tok123" not in config.read_text(encoding="utf-8")
    env = home / ".omp/agent/.env"
    assert env.read_text(encoding="utf-8") == "MCPRACK_TOKEN=tok123\n"
    assert os.name == "nt" or mode(env) == 0o600


def test_users_settings_and_servers_survive(home, answer):
    config = home / ".omp/agent/mcp.json"
    assert main(["sync"]) == 0
    data = read(config)
    data["mcpServers"]["srv"].update(enabled=False, timeout=5000)
    data["mcpServers"]["own"] = {"type": "stdio", "command": "own-server"}
    data["disabledServers"] = ["something"]
    config.write_text(json.dumps(data), encoding="utf-8")
    assert main(["sync"]) == 0
    merged = read(config)
    assert merged["mcpServers"]["srv"]["enabled"] is False
    assert merged["mcpServers"]["srv"]["timeout"] == 5000
    assert merged["mcpServers"]["own"]["command"] == "own-server"
    assert merged["disabledServers"] == ["something"]


@pytest.mark.parametrize("option", ["--dry-run", "--no-env"])
def test_no_env_file_written(home, answer, option):
    assert main(["sync", option]) == 0
    assert not (home / ".omp/agent/.env").exists()
    assert (home / ".omp/agent/mcp.json").exists() == (option == "--no-env")


def test_token_never_goes_into_a_project_directory(home, answer):
    project = home / "repo/.omp/mcp.json"
    project.parent.mkdir(parents=True)
    assert main(["sync", "--config", str(project)]) == 0
    assert project.exists()
    assert not (project.parent / ".env").exists()
    assert (home / ".omp/agent/.env").exists()


def test_oauth_entries_need_no_token(home, answer, capsys):
    del answer["mcpServers"]["srv"]["headers"]
    assert main(["sync"]) == 0
    assert not (home / ".omp/agent/.env").exists()
    assert "/mcp reauth" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["!touch pwned", "HOME"])
def test_dangerous_header_values_stop_the_sync(home, answer, value):
    answer["mcpServers"]["srv"]["headers"]["X-Extra"] = value
    assert main(["sync"]) == 3
    assert not (home / ".omp").exists()
