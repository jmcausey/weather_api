#!/usr/bin/env python3
"""Collect population-ranked regional weather snapshots and NOAA storm status."""
from __future__ import annotations
import argparse, json, os, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv("LOCATIONS_DATABASE_PATH", ROOT / "data/locations.sqlite3"))
OUT = ROOT / "data/weather"
STATES = {
    "texas": ["TX"],
    "west_coast": ["AK", "WA", "OR", "CA"],
    "east_gulf_coast": ["TX", "LA", "MS", "AL", "FL", "GA", "SC", "NC", "VA", "MD", "DE", "NJ", "NY", "CT", "RI", "MA", "NH", "ME"],
    "hawaii": ["HI"],
}
CARIBBEAN = ["AG","AI","AW","BB","BL","BQ","BS","CU","CW","DM","DO","GD","GP","HT","JM","KN","KY","LC","MF","MQ","MS","PR","SX","TC","TT","VC","VG","VI"]
REGIONS = {
    "texas": ("Texas Top Twenty", 20, "states", STATES["texas"]),
    "west_coast": ("West Coast", 30, "states", STATES["west_coast"]),
    "east_gulf_coast": ("East Coast & Gulf Coast", 40, "states", STATES["east_gulf_coast"]),
    "hawaii": ("Hawaiian Islands", 20, "states", STATES["hawaii"]),
    "caribbean": ("Caribbean Islands", 30, "countries", CARIBBEAN),
}

def locations():
    if not DB.exists():
        raise FileNotFoundError(f"GeoNames SQLite database missing: {DB}")
    db = sqlite3.connect(f"file:{DB.resolve()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    found = {}
    try:
        for key, (label, limit, mode, codes) in REGIONS.items():
            if mode == "states":
                marks = ",".join("?" for _ in codes)
                rows = db.execute(f"""SELECT geoname_id, city, country, country_code,
                    state_province, state_province_code, latitude, longitude, population, timezone
                    FROM location_hierarchy WHERE country_code='US'
                    AND state_province_code IN ({marks})
                    ORDER BY population DESC, city COLLATE NOCASE LIMIT ?""", (*codes, limit)).fetchall()
            else:
                marks = ",".join("?" for _ in codes)
                rows = db.execute(f"""SELECT geoname_id, city, country, country_code,
                    state_province, state_province_code, latitude, longitude, population, timezone
                    FROM location_hierarchy WHERE country_code IN ({marks})
                    ORDER BY population DESC, city COLLATE NOCASE LIMIT ?""", (*codes, limit)).fetchall()
            found[key] = [dict(r) for r in rows]
    finally:
        db.close()
    return found

def fetch_weather(place, key):
    params = {"lat": place["latitude"], "lon": place["longitude"], "appid": key, "units": "imperial"}
    current = requests.get("https://api.openweathermap.org/data/2.5/weather", params=params, timeout=25)
    current.raise_for_status()
    forecast = requests.get("https://api.openweathermap.org/data/2.5/forecast", params=params, timeout=25)
    forecast.raise_for_status()
    return {"current": current.json(), "forecast": forecast.json()}

def collect_weather():
    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        raise RuntimeError("OPENWEATHER_API_KEY secret is required")
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    selected = locations()
    snapshot = {"generated_at": now.isoformat(), "source": "OpenWeatherMap", "regions": {}}
    errors = []
    for region, places in selected.items():
        results = []
        for place in places:
            try:
                result = fetch_weather(place, key)
                results.append({"place": place, **result})
            except Exception as exc:
                errors.append({"region": region, "place": place["city"], "error": str(exc)})
                print(f"ERROR {region}/{place['city']}: {exc}", file=sys.stderr)
        snapshot["regions"][region] = results
    snapshot["errors"] = errors
    target = OUT / now.strftime("%Y/%m/%d")
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{stamp}.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    for region, rows in snapshot["regions"].items():
        latest = {"generated_at": snapshot["generated_at"], "source": snapshot["source"],
                  "region": region, "places": rows,
                  "errors": [e for e in errors if e["region"] == region]}
        path = OUT / "latest" / f"{region}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(latest, indent=2), encoding="utf-8")
    (OUT / "latest" / "collection-status.json").write_text(
        json.dumps({"generated_at": snapshot["generated_at"], "locations": sum(map(len, selected.values())),
                    "successful": sum(map(len, snapshot["regions"].values())), "errors": errors}, indent=2),
        encoding="utf-8")
    print(f"Collected {sum(map(len, snapshot['regions'].values()))} places; {len(errors)} errors.")
    if errors and not any(snapshot["regions"].values()):
        raise RuntimeError("No regional weather requests succeeded")

def collect_storms():
    now = datetime.now(timezone.utc)
    response = requests.get("https://www.nhc.noaa.gov/CurrentStorms.json",
                            headers={"User-Agent": "weather-api-regional-monitor/1.0"}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    payload["_collected_at"] = now.isoformat()
    path = OUT / "storms"
    path.mkdir(parents=True, exist_ok=True)
    (path / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (path / f"{now.strftime('%Y%m%dT%H%M%SZ')}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved NOAA/NHC active storm feed ({payload.get('activeStorms', 'count unavailable')} active storms).")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=["weather", "storms", "all"], nargs="?", default="all")
    args = parser.parse_args()
    if args.task in ("weather", "all"): collect_weather()
    if args.task in ("storms", "all"): collect_storms()
