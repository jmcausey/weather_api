"""Resolve locations through the reusable locations_db package."""
from __future__ import annotations

from pathlib import Path

from flask import current_app

from locations_db import LocationDatabase


US_STATES = {
    "ALABAMA", "ALASKA", "ARIZONA", "ARKANSAS", "CALIFORNIA", "COLORADO",
    "CONNECTICUT", "DELAWARE", "FLORIDA", "GEORGIA", "HAWAII", "IDAHO",
    "ILLINOIS", "INDIANA", "IOWA", "KANSAS", "KENTUCKY", "LOUISIANA",
    "MAINE", "MARYLAND", "MASSACHUSETTS", "MICHIGAN", "MINNESOTA",
    "MISSISSIPPI", "MISSOURI", "MONTANA", "NEBRASKA", "NEVADA",
    "NEW HAMPSHIRE", "NEW JERSEY", "NEW MEXICO", "NEW YORK",
    "NORTH CAROLINA", "NORTH DAKOTA", "OHIO", "OKLAHOMA", "OREGON",
    "PENNSYLVANIA", "RHODE ISLAND", "SOUTH CAROLINA", "SOUTH DAKOTA",
    "TENNESSEE", "TEXAS", "UTAH", "VERMONT", "VIRGINIA", "WASHINGTON",
    "WEST VIRGINIA", "WISCONSIN", "WYOMING", "DISTRICT OF COLUMBIA",
}
US_STATE_CODES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI",
    "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI",
    "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC",
    "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT",
    "VT", "VA", "WA", "WV", "WI", "WY", "DC",
}


def _database_path(database_path=None):
    if database_path:
        return Path(database_path)
    try:
        configured = current_app.config.get("LOCATIONS_DATABASE_PATH")
    except RuntimeError:
        configured = None
    return Path(configured) if configured else None


def _record_matches_country(record, country):
    if not country:
        return True
    value = country.strip().casefold()
    return value in {
        str(record.get("country") or "").casefold(),
        str(record.get("country_code") or "").casefold(),
        str(record.get("country_code_3") or "").casefold(),
    }


def resolve_location(query, database_path=None):
    """Resolve a human-readable place using the canonical locations_db snapshot.

    Handles common inputs such as "Athens, TX", "Athens, Texas", and
    "Paris, France". Returns a plain dictionary or None when not found.
    """
    if not isinstance(query, str) or not query.strip():
        return None

    path = _database_path(database_path)
    if path is None:
        return None

    text = query.strip()
    parts = [part.strip() for part in text.split(",")]
    city = parts[0]
    state = None
    country = None
    country_code = None

    if len(parts) == 2:
        qualifier = parts[1]
        if qualifier.upper() in US_STATE_CODES or qualifier.upper() in US_STATES:
            state = qualifier
            country_code = "US"
        else:
            country = qualifier
    elif len(parts) >= 3:
        state, country = parts[1], parts[2]
        if country.upper() in {"US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA"}:
            country_code = "US"

    try:
        with LocationDatabase(path) as catalog:
            if state or country_code:
                rows = catalog.search(
                    city, country_code=country_code, state=state, limit=1, offset=0
                )
            else:
                rows = catalog.search(city, limit=20, offset=0)
                if country:
                    rows = [
                        row for row in rows
                        if _record_matches_country(row, country)
                    ][:1]
                else:
                    rows = rows[:1]

            if not rows and len(parts) == 1:
                rows = catalog.search(text, limit=1, offset=0)
    except (FileNotFoundError, OSError):
        return None

    if not rows:
        return None
    place = dict(rows[0])
    place["display_name"] = ", ".join(
        str(value) for value in (
            place.get("city"), place.get("state_province"), place.get("country")
        ) if value
    )
    return place
