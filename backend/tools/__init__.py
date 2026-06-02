try:
    from backend.tools.date_time import DateTimeResult, DateTimeTool
    from backend.tools.registry import ToolRegistry, ToolResult
    from backend.tools.weather import WeatherResult, WeatherTool
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from tools.date_time import DateTimeResult, DateTimeTool
    from tools.registry import ToolRegistry, ToolResult
    from tools.weather import WeatherResult, WeatherTool

__all__ = [
    "DateTimeResult",
    "DateTimeTool",
    "ToolRegistry",
    "ToolResult",
    "WeatherResult",
    "WeatherTool",
]
