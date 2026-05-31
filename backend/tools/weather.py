from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

try:
    from backend.config import WEATHER_API_URL
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import WEATHER_API_URL


DEFAULT_LOCATION = "Garner, North Carolina"
KNOWN_LOCATIONS = {
    "garner": (35.7113, -78.6142, DEFAULT_LOCATION),
    "garner, nc": (35.7113, -78.6142, DEFAULT_LOCATION),
    "garner, north carolina": (35.7113, -78.6142, DEFAULT_LOCATION),
    "berlin": (52.52, 13.41, "Berlin, Germany"),
}


@dataclass
class WeatherResult:
    location: str
    summary: str
    source: str | None = None

    def to_prompt_context(self):
        source_text = f" Source: {self.source}." if self.source else ""
        return f"Weather for {self.location}: {self.summary}.{source_text}"


class WeatherTool:
    def __init__(self, api_url=WEATHER_API_URL):
        self.api_url = api_url

    def get_weather(self, location=DEFAULT_LOCATION):
        if not self.api_url:
            return WeatherResult(
                location=location,
                summary=(
                    "weather API endpoint is not configured yet. "
                    "Add an endpoint to WeatherTool before live weather can be fetched"
                ),
            )

        latitude, longitude, resolved_location = self._resolve_location(location)
        response = httpx.get(
            self.api_url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "temperature_2m",
                "temperature_unit": "fahrenheit",
                "timezone": "UTC",
            },
            timeout=15,
        )
        response.raise_for_status()

        return self._parse_response(location=resolved_location, data=response.json())

    def _parse_response(self, location, data):
        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        temperatures = hourly.get("temperature_2m", [])
        unit = data.get("hourly_units", {}).get("temperature_2m", "F")

        if not times or not temperatures:
            return WeatherResult(
                location=location,
                summary="temperature data was not available",
                source=self.api_url,
            )

        index = self._nearest_hour_index(times)
        temperature = temperatures[index]
        weather_time = times[index]

        return WeatherResult(
            location=location,
            summary=f"about {temperature}{unit} at {weather_time}",
            source=self.api_url,
        )

    def _resolve_location(self, location):
        normalized_location = location.strip().lower()

        if normalized_location in KNOWN_LOCATIONS:
            return KNOWN_LOCATIONS[normalized_location]

        return KNOWN_LOCATIONS["garner, north carolina"]

    def _nearest_hour_index(self, times):
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

        parsed_times = [
            datetime.fromisoformat(time_value).replace(tzinfo=timezone.utc)
            for time_value in times
        ]

        return min(
            range(len(parsed_times)),
            key=lambda index: abs(parsed_times[index] - now),
        )
