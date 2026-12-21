"""CLI delegation and the studio launcher's directory resolution."""

from __future__ import annotations

import json

from vibeml.cli import main
from vibeml.studio import resolve_studio_dir


def test_version_flag(capsys) -> None:
    assert main(["--version"]) == 0
    assert "vibeml 0.1.10" in capsys.readouterr().out


def test_engine_commands_are_delegated(tmp_path, capsys) -> None:
    source = tmp_path / "data.jsonl"
    source.write_text(
        "\n".join(
            json.dumps(
                {
                    "label": "safe" if i < 9 else "toxic",
                    "messages": [
                        {"role": "user", "content": f"q{i}"},
                        {"role": "assistant", "content": f"a{i}"},
                    ],
                }
            )
            for i in range(10)
        ),
        encoding="utf-8",
    )

    code = main(["dataset", "audit", "-i", str(source), "--label-key", "label"])

    assert code == 0
    assert '"recommended_metric": "macro_f1"' in capsys.readouterr().out


def test_studio_dir_resolution_prefers_explicit_and_env(tmp_path, monkeypatch) -> None:
    explicit = tmp_path / "explicit"
    explicit.mkdir()
    (explicit / "package.json").write_text("{}", encoding="utf-8")
    via_env = tmp_path / "env-studio"
    via_env.mkdir()
    (via_env / "package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("VIBEML_STUDIO_DIR", str(via_env))

    assert resolve_studio_dir(explicit) == explicit
    assert resolve_studio_dir() == via_env


def test_studio_without_a_checkout_fails_cleanly(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.delenv("VIBEML_STUDIO_DIR", raising=False)
    monkeypatch.chdir(tmp_path)

    code = main(["studio", "--dir", str(tmp_path / "missing"), "--no-open"])

    assert code == 1
    assert "Vibe-ML-Studio checkout not found" in capsys.readouterr().err


def test_unknown_engine_command_shows_help(capsys) -> None:
    assert main([]) == 0
    assert "usage:" in capsys.readouterr().out
