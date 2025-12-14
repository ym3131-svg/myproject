import pytest

from restaurant_client.client import RestaurantClient
from restaurant_client.utils import places_to_dataframe, place_details_to_row


def test_places_to_dataframe_empty():
    df = places_to_dataframe({"results": []})
    assert df.empty


def test_places_to_dataframe_basic_distance():
    # distance may come back as "distance" or "distance_m" depending on API/version
    payload = {
        "results": [
            {
                "fsq_place_id": "abc123",
                "name": "Test Restaurant",
                "distance": 120,
                "location": {"address": "1 Main St", "locality": "Atlanta", "region": "GA"},
                "geocodes": {"main": {"latitude": 33.7, "longitude": -84.3}},
                "categories": [{"name": "Ramen"}],
            }
        ]
    }
    df = places_to_dataframe(payload)
    assert len(df) == 1
    assert df.loc[0, "fsq_place_id"] == "abc123"
    assert df.loc[0, "name"] == "Test Restaurant"
    assert df.loc[0, "category"] == "Ramen"
    assert df.loc[0, "distance_m"] == 120


def test_places_to_dataframe_basic_distance_m():
    payload = {
        "results": [
            {
                "fsq_place_id": "abc123",
                "name": "Test Restaurant",
                "distance_m": 250,
                "location": {"address": "1 Main St", "locality": "Atlanta", "region": "GA"},
                "categories": [{"name": "Ramen"}],
            }
        ]
    }
    df = places_to_dataframe(payload)
    assert len(df) == 1
    assert df.loc[0, "distance_m"] == 250


def test_place_details_to_row_extracts_fields():
    details = {
        "fsq_place_id": "abc123",
        "name": "Test Restaurant",
        "rating": 8.6,
        "price": 2,
        "hours": {"open_now": True, "display": "Mon-Sun 11:00-21:00"},
        "location": {"address": "1 Main St", "locality": "Atlanta", "region": "GA"},
        "geocodes": {"main": {"latitude": 33.7, "longitude": -84.3}},
        "categories": [{"name": "Ramen"}],
    }
    row = place_details_to_row(details)
    assert row["fsq_place_id"] == "abc123"
    assert row["name"] == "Test Restaurant"
    assert row["category"] == "Ramen"
    assert row["rating"] == 8.6
    assert row["price_tier"] == 2
    assert row["price"] == "$$"
    assert row["open_now"] is True
    assert "Mon-Sun" in (row["hours"] or "")


def test_search_places_validates_inputs(monkeypatch):
    monkeypatch.setenv("FOURSQUARE_API_KEY", "fake")
    client = RestaurantClient()

    with pytest.raises(ValueError):
        client.search_places(query="", near="Atlanta, GA")

    with pytest.raises(ValueError):
        client.search_places(query="ramen", near="")

    with pytest.raises(ValueError):
        client.search_places(query="ramen", near="Atlanta, GA", limit=0)

    with pytest.raises(ValueError):
        client.search_places(query="ramen", near="Atlanta, GA", limit=51)
