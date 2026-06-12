import tempfile
from pathlib import Path


from aid.config import DEFAULT_CONFIG, load_config, save_config


def test_default_config():
    assert "provider" in DEFAULT_CONFIG
    assert "model" in DEFAULT_CONFIG
    assert "temperature" in DEFAULT_CONFIG
    assert DEFAULT_CONFIG["provider"] == "openai"


def test_save_and_load_config():
    with tempfile.TemporaryDirectory() as tmp:
        # monkeypatch the config path
        from aid import config as cfg_module
        original = cfg_module.config_path

        def fake_path():
            return Path(tmp) / "aid" / "config.json"

        cfg_module.config_path = fake_path

        try:
            test_config = dict(DEFAULT_CONFIG)
            test_config["temperature"] = 0.9
            save_config(test_config)

            loaded = load_config()
            assert loaded["temperature"] == 0.9
            assert loaded["provider"] == "openai"
        finally:
            cfg_module.config_path = original


def test_config_persists_values():
    with tempfile.TemporaryDirectory() as tmp:
        from aid import config as cfg_module
        original = cfg_module.config_path

        def fake_path():
            return Path(tmp) / "aid" / "config.json"

        cfg_module.config_path = fake_path

        try:
            save_config({"provider": "ollama", "temperature": 0.5})
            loaded = load_config()
            assert loaded["provider"] == "ollama"
            assert loaded["temperature"] == 0.5
        finally:
            cfg_module.config_path = original


def test_default_config_not_mutated():
    orig = DEFAULT_CONFIG["temperature"]
    cfg = dict(DEFAULT_CONFIG)
    cfg["temperature"] = 999
    assert DEFAULT_CONFIG["temperature"] == orig


def test_cli_help():
    from typer.testing import CliRunner
    from aid.cli import app

    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "aid" in result.output.lower()


def test_version():
    from typer.testing import CliRunner
    from aid.cli import app

    runner = CliRunner()
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
