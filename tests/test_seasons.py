from datetime import date

import pytest

from nba_identity_lab.seasons import current_season, parse_season, season_label, season_range


def test_parse_and_label_round_trip() -> None:
    assert parse_season("2025-26") == 2025
    assert season_label(2025) == "2025-26"
    assert season_label(1999) == "1999-00"
    assert parse_season("1999-00") == 1999


@pytest.mark.parametrize("label", ["2025-27", "2025/26", "25-26", "2025-2026"])
def test_invalid_labels_are_rejected(label: str) -> None:
    with pytest.raises(ValueError):
        parse_season(label)


def test_current_season_switches_in_october() -> None:
    assert current_season(date(2026, 12, 10)) == "2026-27"
    assert current_season(date(2026, 9, 30)) == "2025-26"
    assert current_season(date(2026, 10, 1)) == "2026-27"


def test_season_range_is_inclusive() -> None:
    assert season_range("2024-25", "2026-27") == ["2024-25", "2025-26", "2026-27"]
    with pytest.raises(ValueError):
        season_range("2026-27", "2024-25")
