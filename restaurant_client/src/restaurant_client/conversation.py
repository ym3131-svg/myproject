from __future__ import annotations

from typing import Optional

import pandas as pd

from .client import RestaurantClient
from .utils import place_details_to_row, places_to_dataframe


def _parse_optional_int(raw: str) -> Optional[int]:
    raw = (raw or "").strip()
    if raw == "":
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _parse_int_with_default(raw: str, default: int) -> int:
    raw = (raw or "").strip()
    if raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def run_conversation(include_details: bool = True, top_n: int = 5) -> pd.DataFrame:
    print("🍜 Restaurant Finder (Foursquare)")
    print("(Tip: distance filtering is applied locally using distance_m.)\n")

    near = input("Where are you searching? (e.g., 'New York, NY'): ").strip()
    query = input("What cuisine / keyword? (e.g., 'sushi', 'korean', 'italian'): ").strip()

    if not near:
        print("\nYou must provide a location (near).")
        return pd.DataFrame()

    if not query:
        print("\nYou must provide a search keyword (query).")
        return pd.DataFrame()

    max_dist_raw = input("Max distance in meters? (press Enter to skip): ")
    max_distance_m = _parse_optional_int(max_dist_raw)
    if max_dist_raw.strip() and max_distance_m is None:
        print("⚠️  Invalid distance input. Skipping distance filter.")
        max_distance_m = None
    elif max_distance_m is not None and max_distance_m <= 0:
        print("⚠️  Distance must be positive. Skipping distance filter.")
        max_distance_m = None

    limit_raw = input("How many results to fetch (1–50)? (default 10): ")
    limit = _parse_int_with_default(limit_raw, 10)
    if limit < 1 or limit > 50:
        print("⚠️  Limit must be between 1 and 50. Using default 10.")
        limit = 10

    top_raw = input(f"How many results to show? (default {top_n}): ")
    top_n_in = _parse_int_with_default(top_raw, top_n)
    if top_n_in <= 0:
        top_n_in = top_n
    top_n = top_n_in

    client = RestaurantClient()

    # IMPORTANT: do NOT pass radius when using `near`
    payload = client.search_places(query=query, near=near, limit=limit)
    base_df = places_to_dataframe(payload)

    if base_df.empty:
        print("\nNo results found.")
        return base_df

    # Apply distance cutoff locally
    df = base_df.copy()
    if max_distance_m is not None and "distance_m" in df.columns:
        df = df[df["distance_m"].notna() & (df["distance_m"] <= max_distance_m)].copy()

    if df.empty:
        print("\nNo results found with those filters.")
        return df

    # Sort by distance when available; otherwise keep original order
    if "distance_m" in df.columns and df["distance_m"].notna().any():
        df = df.sort_values("distance_m", ascending=True)

    df = df.head(top_n).reset_index(drop=True)

    # If include_details, fetch details for each place and return the richer dataframe
    if include_details:
        rows = []
        for pid in df["fsq_place_id"].dropna().astype(str).tolist():
            details = client.get_place_details(pid)
            rows.append(place_details_to_row(details))

        details_df = pd.DataFrame(rows)
        if not details_df.empty:
            df = details_df

    print("\nTop results:")
    cols = [c for c in ["name", "category", "address", "distance_m", "rating", "price", "open_now"] if c in df.columns]
    print(df[cols].to_string(index=False))
    return df
