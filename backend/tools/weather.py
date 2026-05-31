from dataclasses import dataclass

import httpx


@dataclass
class WeatherResult:
    location: str
    summary: str
    source: str | None = None

    def to_prompt_context(self):
        source_text = f" Source: {self.source}." if self.source else ""
        return f"Weather for {self.location}: {self.summary}.{source_text}"


class WeatherTool:
    def __init__(self, api_url=None):
        self.api_url = api_url

    def get_weather(self, location="Garner, North Carolina"):
        if not self.api_url:
            return WeatherResult(
                location=location,
                summary=(
                    "weather API endpoint is not configured yet. "
                    "Add an endpoint to WeatherTool before live weather can be fetched"
                ),
            )

        response = httpx.get(
            self.api_url,
            params={
                "location": location,
            },
            timeout=15,
        )
        response.raise_for_status()

        return self._parse_response(location=location, data=response.json())

    def _parse_response(self, location, data):
        return WeatherResult(
            location=location,
            summary=str(data),
            source=self.api_url,
        )
