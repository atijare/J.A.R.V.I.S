from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from backend.config import USER_TIMEZONE
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from config import USER_TIMEZONE


@dataclass
class DateTimeResult:
    timezone: str
    weekday: str
    date: str
    time: str
    iso_datetime: str

    def to_prompt_context(self):
        return (
            "Current user date/time: "
            f"{self.weekday}, {self.date} at {self.time} "
            f"({self.timezone}). ISO datetime: {self.iso_datetime}."
        )

    def to_user_response(self):
        return (
            f"It is {self.weekday}, {self.date} at {self.time} "
            f"in {self.timezone}."
        )


class DateTimeTool:
    def __init__(self, timezone=USER_TIMEZONE):
        self.timezone = timezone

    def get_current_datetime(self):
        now = datetime.now(self._load_timezone())

        return DateTimeResult(
            timezone=self.timezone,
            weekday=now.strftime("%A"),
            date=now.strftime("%B %d, %Y"),
            time=now.strftime("%I:%M %p").lstrip("0"),
            iso_datetime=now.isoformat(timespec="seconds"),
        )

    def _load_timezone(self):
        try:
            return ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError:
            self.timezone = datetime.now().astimezone().tzname() or "local time"
            return datetime.now().astimezone().tzinfo
