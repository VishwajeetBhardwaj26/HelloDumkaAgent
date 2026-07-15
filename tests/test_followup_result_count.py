import pytest

from app.api.v1.routes.followup_utils import (
    extract_followup_result_count,
    extract_top_result_count,
    resolve_previous_results,
)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("give me top 3 results from the previous results", 3),
        ("give me top 3", 3),
        ("show me 4 from the previous results", 4),
        ("top 5 results", 0),
        ("show top 5 cafes", 0),
        ("first", 1),
        ("second", 2),
        ("third", 3),
        ("find cafes", 0),
    ],
)
def test_extract_followup_result_count(query, expected):
    assert extract_followup_result_count(query) == expected


def test_extract_top_result_count_for_top_n_queries():
    assert extract_top_result_count("top 3 hotels") == 3
    assert extract_top_result_count("show top 3 hotels") == 3


def test_extract_followup_result_count_for_ordinals():
    assert extract_followup_result_count("tell me about the 3rd hotel that you gave me") == 3


def test_resolve_previous_results_prefers_same_entity_context():
    context = {
        "history": [
            {"entity": "hospital", "results": [{"vendorName": "City Hospital"}]},
            {"entity": "hotel", "results": [{"vendorName": "Hotel Galaxy"}]},
        ]
    }
    results = resolve_previous_results("tell me about the 3rd hotel", context)
    assert results[0]["vendorName"] == "Hotel Galaxy"
