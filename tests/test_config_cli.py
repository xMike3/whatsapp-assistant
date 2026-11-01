from __future__ import annotations

import pytest

from assistant import cli
from assistant.config import PROJECT_ROOT, Settings, load_settings


@pytest.fixture
def clean_env(monkeypatch):
    for name in ("WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET"):
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def test_load_settings_from_yaml_and_env(tmp_path, clean_env):
    settings_file = tmp_path / "settings.yaml"
    settings_file.write_text(
        "server:\n  host: 127.0.0.2\n  port: 9001\nstorage:\n  db_path: data/x.db\n",
        encoding="utf-8",
    )
    clean_env.setenv("WHATSAPP_VERIFY_TOKEN", "test-verify")
    clean_env.setenv("WHATSAPP_APP_SECRET", " test-secret \n")

    settings = load_settings(settings_file, env_file=None)

    assert settings.host == "127.0.0.2"
    assert settings.port == 9001
    assert settings.db_path == PROJECT_ROOT / "data" / "x.db"
    assert settings.verify_token == "test-verify"
    assert settings.app_secret == "test-secret"
    assert settings.missing_server_secrets() == []


def test_env_file_is_read_but_real_env_wins(tmp_path, clean_env):
    settings_file = tmp_path / "settings.yaml"
    settings_file.write_text("", encoding="utf-8")
    env_file = tmp_path / ".env"
    env_file.write_text(
        "WHATSAPP_VERIFY_TOKEN=from-file\nWHATSAPP_APP_SECRET=from-file\n", encoding="utf-8"
    )
    clean_env.setenv("WHATSAPP_APP_SECRET", "from-env")

    settings = load_settings(settings_file, env_file=env_file)

    assert settings.verify_token == "from-file"
    assert settings.app_secret == "from-env"
    assert settings.port == 8000


def test_missing_secrets_are_reported(tmp_path):
    settings = Settings(db_path=tmp_path / "a.db", verify_token="", app_secret="")
    assert settings.missing_server_secrets() == ["WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET"]


def test_repr_hides_secrets(tmp_path):
    settings = Settings(db_path=tmp_path / "a.db", verify_token="test-vt", app_secret="test-as")
    assert "test-vt" not in repr(settings)
    assert "test-as" not in repr(settings)


def test_repo_settings_file_loads(clean_env):
    settings = load_settings(env_file=None)
    assert settings.port > 0
    assert settings.db_path.is_relative_to(PROJECT_ROOT / "data")


def test_serve_refuses_to_start_without_secrets(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_settings", lambda: Settings(db_path=tmp_path / "a.db"))
    monkeypatch.setattr(cli.uvicorn, "run", lambda *a, **k: pytest.fail("server must not start"))

    assert cli.main(["serve"]) == 1
    err = capsys.readouterr().err
    assert "WHATSAPP_VERIFY_TOKEN" in err
    assert "WHATSAPP_APP_SECRET" in err


def test_serve_starts_uvicorn_without_access_log(tmp_path, monkeypatch, capsys):
    settings = Settings(db_path=tmp_path / "a.db", verify_token="test-vt", app_secret="test-as")
    monkeypatch.setattr(cli, "load_settings", lambda: settings)
    calls = []
    monkeypatch.setattr(cli.uvicorn, "run", lambda app, **kwargs: calls.append(kwargs))

    assert cli.main(["serve", "--port", "8123"]) == 0
    assert calls == [{"host": "127.0.0.1", "port": 8123, "access_log": False}]
    out = capsys.readouterr()
    assert "test-vt" not in out.out + out.err
    assert "test-as" not in out.out + out.err
