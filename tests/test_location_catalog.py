import unittest
from unittest.mock import MagicMock, patch

from weather_api.location_catalog import resolve_location


class LocationCatalogTests(unittest.TestCase):
    @patch("weather_api.location_catalog.LocationDatabase")
    def test_resolves_city_and_state_abbreviation(self, database_class):
        record = {
            "geoname_id": 123,
            "city": "Athens",
            "state_province": "Texas",
            "state_province_code": "TX",
            "country": "United States",
            "country_code": "US",
            "latitude": 32.2044,
            "longitude": -95.8549,
            "timezone": "America/Chicago",
        }
        database = MagicMock()
        database.__enter__.return_value.search.return_value = [record]
        database_class.return_value = database

        result = resolve_location("Athens, TX", "/tmp/locations.sqlite3")

        self.assertEqual(result["geoname_id"], 123)
        self.assertEqual(result["latitude"], 32.2044)
        database.__enter__.return_value.search.assert_called_once_with(
            "Athens", country_code="US", state="TX", limit=1, offset=0
        )

    @patch("weather_api.location_catalog.LocationDatabase")
    def test_returns_none_when_catalog_has_no_match(self, database_class):
        database = MagicMock()
        database.__enter__.return_value.search.return_value = []
        database_class.return_value = database

        self.assertIsNone(resolve_location("Unknownville, TX", "/tmp/locations.sqlite3"))

    def test_empty_query_returns_none(self):
        self.assertIsNone(resolve_location("  ", "/tmp/locations.sqlite3"))


if __name__ == "__main__":
    unittest.main()
