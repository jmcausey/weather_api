## weather_api

<img width="1152" height="864" alt="Gemini_Generated_Image_8f9500f82945462c" src="https://github.com/user-attachments/assets/1edfa961-1e0f-4a0f-a5a8-0ab13d322ad2" />

## Current weather — randomly selected city

This snapshot is selected automatically from the regional cities collected by GitHub Actions and refreshed with each regional weather run.

<!-- RANDOM_WEATHER_START -->
**Holguín, Holguín Province**  
_Broken clouds_  

| Temperature | Feels like | Humidity | Wind | Wind direction |
|---:|---:|---:|---:|---|
| 72.9 °F | 74.59 °F | 100% | 2.3 mph | N |

<sub>Collected 2026-12-20 04:22 UTC · OpenWeatherMap · Randomly selected from the regional collection</sub>
<!-- RANDOM_WEATHER_END -->

## Install

For an interactive first-time setup, run:

```bash
bash install.sh
```

The installer opens the official OpenWeatherMap registration or API-key page, asks you to paste your key securely, gathers the remaining configuration, writes a private `.env`, validates Docker Compose configuration, and runs `docker compose up -d --build`. Account registration and email/CAPTCHA verification remain user-assisted; see the [installer guide](docs/installer.md).

## Documentation

Detailed Markdown documentation is in [docs/](docs/README.md):

- [Interactive installer](docs/installer.md)
- [Architecture and code map](docs/architecture.md)
- [HTTP API reference](docs/api-reference.md)
- [Database schema](docs/database.md)
- [Configuration and deployment](docs/configuration.md)

## Endpoints

- GET /api/v1/health
- GET /api/v1/config
- GET /api/v1/locations?q=Seattle&limit=20
- GET /api/v1/locations/geonames?q=Seattle&limit=20
- GET /api/v1/weather?location=Seattle,WA
- GET /api/v1/forecast?location=Seattle,WA
- POST /api/v1/weather/collect
- GET /api/v1/history?location=Seattle,WA&limit=50
- GET /api/v1/forecasts?location=Seattle,%20WA&limit=100
- GET /api/v1/jobs
- POST /api/v1/jobs
- DELETE /api/v1/jobs/{id}
- POST /api/v1/jobs/{id}/run

## Global GeoNames catalog

A normalized global populated-place catalog can be imported from [jmcausey/locations](https://github.com/jmcausey/locations) without replacing the bundled legacy location catalog.

```bash
# In a checkout of jmcausey/locations:
python3 scripts/build_database.py

# In this repository, with DATABASE_URL configured:
python3 scripts/import_geonames.py --sqlite ../locations/data/locations.sqlite3
```

The `locations` repository is the canonical source. `weather_api` imports its SQLite snapshot into PostgreSQL and now serves canonical GeoNames results from `GET /api/v1/locations`; `GET /api/v1/locations/geonames` remains available for explicit hierarchy searches. Search accepts city names and common `City, ST` queries, and returns coordinates, timezone, population, GeoNames ID, and hierarchy fields. The previous local JSON catalog remains a compatibility fallback for installations that have not imported GeoNames yet. `GET /api/v1/config` exposes the configured non-secret `CURRENT_LOCATION` default to the dashboard. See [the API reference](docs/api-reference.md#global-geonames-locations) for details and attribution requirements.

## Locations

The repository includes `data/locations/locations.json`, containing location names and coordinates, and `data/locations/states.json` for US state-name searching. PostgreSQL loads these datasets on startup.

## Scheduled collection

The scheduler container polls enabled `weather_jobs` every 30 seconds and runs jobs when their interval is due. A job can collect either `current` weather or `forecast` snapshots. Current conditions are stored in the existing `chart` table. Forecast collection stores every forecast period returned by OpenWeatherMap in `weather_forecasts`, with both the retrieval time (`snapshot_at`) and forecast-valid time (`valid_at`).

Forecast snapshots are retained instead of overwritten so later you can compare what a forecast predicted with what actually happened. Current conditions from a weather API are not necessarily quality-controlled weather-station observations.

The examples below use Seattle, WA (latitude `47.6062`, longitude `-122.3321`).

Create an hourly current-weather job for Seattle, WA:

    curl -sS -X POST http://localhost:5000/api/v1/jobs \
      -H 'Content-Type: application/json' \
      -d '{"name":"Seattle hourly current weather","location":"Seattle, WA","latitude":47.6062,"longitude":-122.3321,"interval_minutes":60,"job_type":"current","enabled":true}'

Create a forecast job that refreshes every four hours:

    curl -sS -X POST http://localhost:5000/api/v1/jobs \
      -H 'Content-Type: application/json' \
      -d '{"name":"Seattle forecast every 4 hours","location":"Seattle, WA","latitude":47.6062,"longitude":-122.3321,"interval_minutes":240,"job_type":"forecast","enabled":true}'

New jobs are eligible on the next scheduler poll. Inspect jobs and their last status with:

    curl -sS http://localhost:5000/api/v1/jobs

Inspect stored actual-weather samples and forecast snapshots with:

    curl -sS 'http://localhost:5000/api/v1/history?location=Seattle%2C%20WA&limit=10'
    curl -sS 'http://localhost:5000/api/v1/forecasts?location=Seattle%2C%20WA&limit=20'

Use `last_status` and `last_error` on each job to troubleshoot collection. Allowed intervals are 15, 60, 240, and 1440 minutes.

## Manual Docker setup

If you prefer not to use the installer:

    cp .env.example .env
    # set OPENWEATHER_API_KEY and matching PostgreSQL credentials
    docker compose up -d --build

The existing PostgreSQL `chart` and `weather_jobs` tables are retained. Startup adds the `job_type` column to existing installations and creates `weather_forecasts` without dropping data.


## Local sensor station

The API can accept locally measured observations from an ESP32-based station independently of OpenWeatherMap. Sensor readings are stored in dedicated PostgreSQL tables and do not alter existing OpenWeatherMap current-weather or forecast behavior.

- [Sensor station setup and ESP32-S2 Feather firmware](docs/sensor-station.md)
- [Sensor API reference](docs/api-reference.md#local-sensor-station-ingestion)
- [Example observation schema](docs/sensor-observation-schema.json)

Set a long random `SENSOR_INGEST_API_KEY` in `.env` before sending readings. The firmware currently supports the BME280 measurements (temperature, humidity, pressure); the API schema also accommodates future wind speed, wind direction, and rainfall readings.
