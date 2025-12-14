from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd


def _price_tier_to_symbol(price_tier: Optional[int]) -> Optional[str]:
    """Convert price tier (1–4) into $, $$, $$$, $$$$."""
    if not isinstance(price_tier, int) or price_tier <= 0:
        return None
    return "$" * min(price_tier, 4)


def _extract_hours(hours_obj: Any) -> Dict[str, Optional[Any]]:
    """Extract open hours defensively."""
    if not isinstance(hours_obj, dict):
        return {"open_now": None, "hours_display": None}

    return {
        "open_now": hours_obj.get("open_now"),
        "hours_display": hours_obj.get("display"),
    }


def places_to_dataframe(payload: Dict[str, Any]) -> pd.DataFrame:
    """
    Convert a /places/search response JSON into a clean DataFrame (simple version).
    Keeps only: id, name, category, address fields, distance.
    """
    results: List[Dict[str, Any]] = payload.get("results", []) or []
    rows: List[Dict[str, Any]] = []

    for r in results:
        loc = r.get("location") or {}
        cats = r.get("categories") or []
        category_name = cats[0].get("name") if cats else None

        rows.append(
            {
                "fsq_place_id": r.get("fsq_place_id") or r.get("fsq_id"),
                "name": r.get("name"),
                "category": category_name,
                "address": loc.get("address"),
                "locality": loc.get("locality"),
                "region": loc.get("region"),
                "postcode": loc.get("postcode"),
                "country": loc.get("country"),
                "distance_m": r.get("distance_m") if r.get("distance_m") is not None else r.get("distance"),
            }
        )

    return pd.DataFrame(rows)


def place_details_to_row(details: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a /places/{id} details response into a flat dict row (simple version).
    NO geocodes / lat / lon.
    """
    loc = details.get("location") or {}
    cats = details.get("categories") or []
    category_name = cats[0].get("name") if cats else None

    rating = details.get("rating")
    price_tier = details.get("price")
    price_symbol = _price_tier_to_symbol(price_tier)
    hours_info = _extract_hours(details.get("hours"))

    return {
        "fsq_place_id": details.get("fsq_place_id") or details.get("fsq_id"),
        "name": details.get("name"),
        "category": category_name,
        "address": loc.get("address"),
        "locality": loc.get("locality"),
        "region": loc.get("region"),
        "postcode": loc.get("postcode"),
        "country": loc.get("country"),
        "rating": rating,
        "price_tier": price_tier,
        "price": price_symbol,  # "$", "$$", ...
        "open_now": hours_info["open_now"],
        "hours": hours_info["hours_display"],
        "tel": details.get("tel"),
        "website": details.get("website"),
    }
