import pytest

from nba_identity_lab.ingestion.parse import flatten_headers, slugify, to_frame
from tests.helpers import make_response


def test_plain_headers_are_kept_and_deduplicated() -> None:
    assert flatten_headers(["A", "B", "A"]) == ["A", "B", "A_2"]


def test_shot_zone_headers_are_flattened() -> None:
    headers = [
        {
            "name": "SHOT_CATEGORY",
            "columnsToSkip": 2,
            "columnSpan": 2,
            "columnNames": ["Restricted Area", "In The Paint (Non-RA)"],
        },
        {"name": "columns", "columnNames": ["TEAM_ID", "TEAM_NAME", "FGM", "FGA", "FGM", "FGA"]},
    ]
    assert flatten_headers(headers) == [
        "TEAM_ID",
        "TEAM_NAME",
        "restricted_area_FGM",
        "restricted_area_FGA",
        "in_the_paint_non_ra_FGM",
        "in_the_paint_non_ra_FGA",
    ]


def test_slugify() -> None:
    assert slugify("Above the Break 3") == "above_the_break_3"


def test_to_frame_supports_singular_result_set() -> None:
    response = {"resultSet": {"name": "X", "headers": ["A", "B"], "rowSet": [[1, 2]]}}
    frame = to_frame(response)
    assert list(frame.columns) == ["A", "B"]
    assert frame.iloc[0].tolist() == [1, 2]


def test_to_frame_rejects_misaligned_rows() -> None:
    with pytest.raises(ValueError):
        to_frame(make_response(["A", "B"], [[1, 2, 3]]))
