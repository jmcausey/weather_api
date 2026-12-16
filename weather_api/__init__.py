import os
from pathlib import Path
from flask import Flask
from .db import init_db
from .routes import api
from .graphs import graphs


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_URL=os.environ.get("DATABASE_URL", "postgresql://cl:change-me@localhost:5432/cl"),
        CURRENT_LOCATION=os.environ.get("CURRENT_LOCATION", ""),
        LOCATIONS_DATABASE_PATH=os.environ.get(
            "LOCATIONS_DATABASE_PATH",
            str(Path(__file__).resolve().parents[2] / "locations" / "data" / "locations.sqlite3"),
        ),
        OPENWEATHER_API_KEY=os.environ.get("OPENWEATHER_API_KEY", ""),
        SENSOR_INGEST_API_KEY=os.environ.get("SENSOR_INGEST_API_KEY", ""),
    )
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(api)
    app.register_blueprint(graphs)
    return app
