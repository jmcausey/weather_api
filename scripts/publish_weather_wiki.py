#!/usr/bin/env python3
"""Render the regional weather Wiki pages from committed JSON snapshots."""
import json, os, subprocess, tempfile
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "data/weather/latest"
CHARTS = ROOT / "docs/charts"
PAGES = {
    "Home": ("Weather monitoring", ["texas", "west_coast", "east_gulf_coast", "hawaii", "caribbean"]),
    "Texas-Top-Twenty": ("Texas Top Twenty", ["texas"]),
    "West-Coast": ("West Coast", ["west_coast"]),
    "East-Coast-and-Gulf-Coast": ("East Coast & Gulf Coast", ["east_gulf_coast"]),
    "Hawaiian-Islands": ("Hawaiian Islands", ["hawaii"]),
    "Caribbean-Islands": ("Caribbean Islands", ["caribbean"]),
}
LABELS = {"texas":"Texas Top Twenty","west_coast":"West Coast",
          "east_gulf_coast":"East Coast & Gulf Coast","hawaii":"Hawaiian Islands",
          "caribbean":"Caribbean Islands"}

def load(region):
    path = LATEST / f"{region}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

def compass_direction(degrees):
    """Convert meteorological wind degrees to a 16-point compass direction."""
    if degrees is None:
        return "—"
    directions = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")
    return directions[int((float(degrees) % 360) / 22.5 + 0.5) % 16]


def render_region(region):
    data = load(region)
    if not data:
        return f"## {LABELS[region]}\n\n_No snapshot has been collected yet._\n"
    lines = [f"## {LABELS[region]}", "",
             f"Last successful collection: **{data.get('generated_at','unknown')}** (UTC)", "",
             f"Population-ranked locations: **{len(data.get('places', []))}**", "",
             f"![Current temperatures](https://raw.githubusercontent.com/jmcausey/weather_api/main/docs/charts/{region}-temperature.png)", "",
             "| Rank | Place | Conditions | Temp (°F) | Feels like (°F) | Wind (mph) | Wind Direction |",
             "|---:|---|---|---:|---:|---:|---|"]
    for rank, item in enumerate(data.get("places", []), 1):
        p, c = item["place"], item.get("current", {})
        main, wind = c.get("main", {}), c.get("wind", {})
        weather = (c.get("weather") or [{}])[0].get("description", "—")
        direction = compass_direction(wind.get("deg"))
        if wind.get("speed") == 0:
            direction = "Calm"
        lines.append(f"| {rank} | {p['city']}, {p.get('state_province') or p.get('country','')} | {weather} | {main.get('temp','—')} | {main.get('feels_like','—')} | {wind.get('speed','—')} | {direction} |")
    errors = data.get("errors", [])
    if errors:
        lines += ["", f"Collection errors: **{len(errors)}**", ""]
        lines += [f"- {e['place']}: {e['error']}" for e in errors]
    return "\n".join(lines) + "\n"

def storm_section():
    path = ROOT / "data/weather/storms/latest.json"
    if not path.exists():
        return "## NOAA / National Hurricane Center\n\n_Storm feed has not been collected yet._\n"
    data = json.loads(path.read_text(encoding="utf-8"))
    storms = data.get("activeStorms") or []
    lines = ["## NOAA / National Hurricane Center", "",
             f"Feed collected: **{data.get('_collected_at','unknown')}** (UTC)", "",
             "Primary source: [NHC active storms](https://www.nhc.noaa.gov/CurrentStorms.json).", ""]
    if not storms:
        lines.append("No active tropical cyclones are listed in the current NHC feed.")
    else:
        lines += ["| Storm | Name | Basin |", "|---|---|---|"]
        for storm in storms:
            lines.append(f"| {storm.get('id','—')} | {storm.get('name','—')} | {storm.get('classification','—')} |")
    return "\n".join(lines) + "\n"

def main():
    token = os.environ.get("WIKI_TOKEN")
    if not token:
        raise RuntimeError("WIKI_TOKEN secret is required to publish the repository Wiki")
    with tempfile.TemporaryDirectory() as tmp:
        wiki = Path(tmp) / "wiki"
        url = f"https://x-access-token:{token}@github.com/jmcausey/weather_api.wiki.git"
        subprocess.run(["git","clone","--depth","1",url,str(wiki)], check=True)
        for slug, (title, regions) in PAGES.items():
            parts = [f"# {title}", ""]
            if slug == "Home":
                parts += ["Population-ranked city weather, regional forecasts, and official tropical-cyclone status.", "",
                          "Weather observations and forecasts are supplied by OpenWeatherMap. Tropical cyclone status is supplied by NOAA/National Hurricane Center.", ""]
                parts += [storm_section(), ""]
            for region in regions:
                parts += [render_region(region), ""]
            (wiki / f"{slug}.md").write_text("\n".join(parts), encoding="utf-8")
        subprocess.run(["git","-C",str(wiki),"config","user.name","github-actions[bot]"], check=True)
        subprocess.run(["git","-C",str(wiki),"config","user.email","41898282+github-actions[bot]@users.noreply.github.com"], check=True)
        subprocess.run(["git","-C",str(wiki),"add","*.md"], check=True)
        status = subprocess.run(["git","-C",str(wiki),"status","--porcelain"], check=True, capture_output=True, text=True)
        if not status.stdout.strip():
            print("Wiki is already up to date.")
            return
        subprocess.run(["git","-C",str(wiki),"commit","-m","Update regional weather pages"], check=True)
        subprocess.run(["git","-C",str(wiki),"push"], check=True)

if __name__ == "__main__":
    main()
