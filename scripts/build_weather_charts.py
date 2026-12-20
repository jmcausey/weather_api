#!/usr/bin/env python3
"""Generate compact regional weather charts from the latest JSON snapshots."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "data/weather/latest"
CHARTS = ROOT / "docs/charts"
REGIONS = {
    "texas": "Texas Top Twenty",
    "west_coast": "West Coast",
    "east_gulf_coast": "East Coast & Gulf Coast",
    "hawaii": "Hawaiian Islands",
    "caribbean": "Caribbean Islands",
}

def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    for key, title in REGIONS.items():
        path = LATEST / f"{key}.json"
        if not path.exists():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for item in payload.get("places", []):
            current = item.get("current", {})
            main = current.get("main", {})
            temp = main.get("temp")
            if temp is not None:
                rows.append((item["place"]["city"], float(temp)))
        if not rows:
            continue
        rows.sort(key=lambda x: x[1])
        fig, ax = plt.subplots(figsize=(10, max(4, len(rows) * .28)))
        ax.barh([r[0] for r in rows], [r[1] for r in rows])
        ax.set_title(f"{title} — current temperature")
        ax.set_xlabel("Temperature (°F)")
        ax.grid(axis="x", alpha=.25)
        fig.tight_layout()
        fig.savefig(CHARTS / f"{key}-temperature.png", dpi=140)
        plt.close(fig)

if __name__ == "__main__":
    main()
