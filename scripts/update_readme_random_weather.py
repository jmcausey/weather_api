#!/usr/bin/env python3
"""Refresh the README's featured current weather with a randomly selected city."""
from __future__ import annotations

import json
import random
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "data" / "weather" / "latest"
README = ROOT / "README.md"
START = "<!-- RANDOM_WEATHER_START -->"
END = "<!-- RANDOM_WEATHER_END -->"
REGIONS = ("texas", "west_coast", "east_gulf_coast", "hawaii", "caribbean")


def compass_direction(degrees):
    if degrees is None:
        return "—"
    directions = (
        "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
    )
    return directions[int((float(degrees) % 360) / 22.5 + 0.5) % 16]


def city_label(place):
    city = place.get("city", "Unknown")
    state = place.get("state_province")
    country = place.get("country")
    if state:
        return f"{city}, {state}"
    if country:
        return f"{city}, {country}"
    return city


def load_candidates():
    # A city can occur in more than one regional list (notably Texas).
    # De-duplicate by GeoNames ID so it has only one chance of selection.
    candidates = {}
    for region in REGIONS:
        path = LATEST / f"{region}.json"
        if not path.exists():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        generated_at = payload.get("generated_at")
        for row in payload.get("places", []):
            current = row.get("current") or {}
            main = current.get("main") or {}
            if not main or "temp" not in main:
                continue
            place = row.get("place") or {}
            identity = place.get("geoname_id") or (
                place.get("city"), place.get("state_province"), place.get("country")
            )
            candidates[identity] = (place, current, generated_at)
    if not candidates:
        raise RuntimeError("No current weather records found in data/weather/latest.")
    return list(candidates.values())


def render_weather():
    place, current, generated_at = random.SystemRandom().choice(load_candidates())
    main = current.get("main") or {}
    weather = (current.get("weather") or [{}])[0]
    wind = current.get("wind") or {}
    speed = wind.get("speed")
    direction = "Calm" if speed == 0 else compass_direction(wind.get("deg"))
    humidity = main.get("humidity", "—")
    temp = main.get("temp", "—")
    feels = main.get("feels_like", "—")
    condition = weather.get("description", "—").capitalize()
    try:
        collected = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
        collected_label = collected.strftime("%Y-%m-%d %H:%M UTC")
    except (AttributeError, ValueError):
        collected_label = generated_at or "time unavailable"

    return (
        f"**{city_label(place)}**  \n"
        f"_{condition}_  \n\n"
        "| Temperature | Feels like | Humidity | Wind | Wind direction |\n"
        "|---:|---:|---:|---:|---|\n"
        f"| {temp} °F | {feels} °F | {humidity}% | "
        f"{speed if speed is not None else '—'} mph | {direction} |\n\n"
        f"<sub>Collected {collected_label} · OpenWeatherMap · Randomly selected from the regional collection</sub>"
    )


def main():
    content = README.read_text(encoding="utf-8")
    start = content.find(START)
    end = content.find(END)
    if start < 0 or end < 0 or end < start:
        raise RuntimeError("README random-weather markers are missing or out of order.")
    end += len(END)
    updated = content[:start] + START + "\n" + render_weather() + "\n" + END + content[end:]
    README.write_text(updated, encoding="utf-8")
    print("Updated README with a randomly selected city's current weather.")


if __name__ == "__main__":
    main()
