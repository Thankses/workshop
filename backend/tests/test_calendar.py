from datetime import datetime
from zoneinfo import ZoneInfo


def test_14_december_2026_is_monday_in_india() -> None:
    local = datetime(2026, 12, 14, 10, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    assert local.strftime("%A") == "Monday"
