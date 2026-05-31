try:
    from backend.tools.weather import WeatherResult, WeatherTool
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from tools.weather import WeatherResult, WeatherTool

__all__ = ["WeatherResult", "WeatherTool"]
