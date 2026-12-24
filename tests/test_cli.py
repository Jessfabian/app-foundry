import pytest

from foundry.cli import main


def test_check_outside_project_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["check", "--fast"]) == 2
    assert "Not a Foundry project (no foundry.toml found)" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [["screen"], ["update", "--yes"], ["export", "--out", "x"]])
def test_project_commands_outside_project_exit_2(tmp_path, monkeypatch, capsys, argv):
    monkeypatch.chdir(tmp_path)
    assert main(argv) == 2
    assert "Not a Foundry project (no foundry.toml found)" in capsys.readouterr().err


def test_unimplemented_command_in_project(tmp_path, monkeypatch, capsys):
    (tmp_path / "foundry.toml").write_text('[foundry]\napp_name="D"\ntemplate_version=1\n')
    monkeypatch.chdir(tmp_path)
    assert main(["check", "--engine", "firefox"]) == 2
    assert "not implemented yet" in capsys.readouterr().err


def test_no_command_shows_usage(capsys):
    assert main([]) == 2


@pytest.mark.parametrize(
    "toml, reason",
    [
        ('[foundry\napp_name="D"\n', "foundry.toml:"),
        ('[foundry]\ntemplate_version=1\n', "foundry.toml: missing 'app_name'"),
        ('[foundry]\napp_name="D"\ntemplate_version=1\n[check]\nviewports=["1024"]\n', "foundry.toml:"),
    ],
)
def test_malformed_config_exits_2(tmp_path, monkeypatch, capsys, toml, reason):
    (tmp_path / "foundry.toml").write_text(toml)
    monkeypatch.chdir(tmp_path)
    assert main(["check", "--fast"]) == 2
    assert reason in capsys.readouterr().err
