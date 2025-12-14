from __future__ import annotations

import argparse
from typing import Optional

import pandas as pd

from .client import RestaurantClient
from .conversation import run_conversation
from .utils import place_details_to_row, places_to_dataframe


def _print_df(df: pd.DataFrame, max_rows: int = 25) -> None:
    if df.empty:
        print("No results.")
        return
    print(df.head(max_rows).to_string(index=False))


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="restaurant-client",
        description="Search restaurants using the Foursquare Places API (simple version).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    search = sub.add_parser("search", help="Search for restaurants/places")
    search.add_argument("--query", required=True, help='Search keyword, e.g. "ramen"')
    search.add_argument("--near", required=True, help='Location, e.g. "Atlanta, GA"')
    search.add_argument("--limit", type=int, default=10, help="Number of results (1-50)")
    search.add_argument("--radius", type=int, default=None, help="Radius in meters (optional)")
    search.add_argument("--details", action="store_true", help="Include rating/price/hours")

    chat = sub.add_parser("chat", help="Interactive conversation mode")
    chat.add_argument("--no-details", action="store_true", help="Skip details lookups")
    chat.add_argument("--top", type=int, default=10, help="Show top N rows")

    args = parser.parse_args(argv)

    if args.cmd == "chat":
        df = run_conversation(include_details=not args.no_details, top_n=args.top)
        _print_df(df, max_rows=args.top)
        return 0

    # cmd == search
    if args.limit < 1 or args.limit > 50:
        raise ValueError("--limit must be between 1 and 50.")
    if args.radius is not None and args.radius <= 0:
        raise ValueError("--radius must be a positive integer (meters).")

    client = RestaurantClient()
    payload = client.search_places(
        query=args.query.strip(),
        near=args.near.strip(),
        limit=args.limit,
        radius=args.radius,
    )

    base_df = places_to_dataframe(payload)

    if not args.details:
        _print_df(base_df)
        return 0

    rows = []
    for pid in base_df["fsq_place_id"].dropna().astype(str).tolist():
        details = client.get_place_details(pid)
        rows.append(place_details_to_row(details))

    df = pd.DataFrame(rows)
    _print_df(df)
    return 0
