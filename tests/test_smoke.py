"""Smoke tests: the package installs, imports and its entry point runs."""

import nba_identity_lab
from nba_identity_lab.cli import main


def test_version_is_defined() -> None:
    assert nba_identity_lab.__version__


def test_cli_prints_version(capsys) -> None:
    main()
    assert nba_identity_lab.__version__ in capsys.readouterr().out
