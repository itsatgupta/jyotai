"""The app's way of writing a date in a text."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo


def date_label(value: datetime | date, zone: ZoneInfo | None = None) -> str:
    """ "29 Mar 2025" (the app's reply dates); a datetime is shown in ``zone``."""
    if isinstance(value, datetime):
        value = value.astimezone(zone or UTC).date()
    return f"{value.day} {value.strftime('%b %Y')}"
