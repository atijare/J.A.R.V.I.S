from dataclasses import dataclass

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
CURRENT_WEATHER_FIELDS = (
    "temperature_2m",
    "rain",
    "relative_humidity_2m",
    "apparent_temperature",
    "is_day",
    "weather_code",
    "cloud_cover",
    "pressure_msl",
    "surface_pressure",
    "showers",
    "snowfall",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "precipitation",
)
WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    71: "slight snow",
    73: "moderate snow",
    75: "heavy snow",
    80: "slight rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    95: "thunderstorm",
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
                "current": ",".join(CURRENT_WEATHER_FIELDS),
                "temperature_unit": "fahrenheit",
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "UTC",
            },
            timeout=15,
        )
        response.raise_for_status()

        return self._parse_response(location=resolved_location, data=response.json())

    def _parse_response(self, location, data):
        current = data.get("current", {})
        units = data.get("current_units", {})

        if not current:
            return WeatherResult(
                location=location,
                summary="current weather data was not available",
                source=self.api_url,
            )

        temperature = current.get("temperature_2m")
        apparent_temperature = current.get("apparent_temperature")
        humidity = current.get("relative_humidity_2m")
        rain = current.get("rain")
        precipitation = current.get("precipitation")
        cloud_cover = current.get("cloud_cover")
        wind_speed = current.get("wind_speed_10m")
        wind_direction = current.get("wind_direction_10m")
        wind_gusts = current.get("wind_gusts_10m")
        weather_code = current.get("weather_code")
        observed_time = current.get("time")
        condition = WEATHER_CODES.get(weather_code, "current conditions")

        temperature_unit = units.get("temperature_2m", "°F")
        speed_unit = self._normalize_unit(units.get("wind_speed_10m", "mph"))
        rain_unit = self._normalize_unit(units.get("rain", "in"))

        summary_parts = [
            f"{condition}",
            f"{temperature}{temperature_unit}",
        ]

        if apparent_temperature is not None:
            summary_parts.append(f"feels like {apparent_temperature}{temperature_unit}")

        if humidity is not None:
            summary_parts.append(f"humidity {humidity}%")

        if cloud_cover is not None:
            summary_parts.append(f"cloud cover {cloud_cover}%")

        if precipitation is not None:
            summary_parts.append(f"precipitation {precipitation}{rain_unit}")
        elif rain is not None:
            summary_parts.append(f"rain {rain}{rain_unit}")

        if wind_speed is not None:
            wind_text = f"wind {wind_speed} {speed_unit}"

            if wind_direction is not None:
                wind_text = f"{wind_text} from {wind_direction}°"

            if wind_gusts is not None:
                wind_text = f"{wind_text}, gusts {wind_gusts} {speed_unit}"

            summary_parts.append(wind_text)

        if observed_time:
            summary_parts.append(f"observed at {observed_time} UTC")

        return WeatherResult(
            location=location,
            summary=", ".join(summary_parts),
            source=self.api_url,
        )

    def _resolve_location(self, location):
        normalized_location = location.strip().lower()

        if normalized_location in KNOWN_LOCATIONS:
            return KNOWN_LOCATIONS[normalized_location]

        return KNOWN_LOCATIONS["garner, north carolina"]

    def _normalize_unit(self, unit):
        return {
            "mp/h": "mph",
            "inch": "in",
        }.get(unit, unit)
