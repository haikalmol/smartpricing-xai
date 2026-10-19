"""Calendar uses the holidays package (incl. lunar holidays, any year) and WIB, not server time."""
from datetime import date, datetime, timedelta, timezone

import holidays

from app.engine.weighting import WIB, check_calendar, local_date


def _idul_fitri(year):
    """First day of Idul Fitri per the package itself -- not hard-coded."""
    return min(d for d, name in holidays.country_holidays("ID", years=year).items() if "Idul Fitri" in name)


def test_idul_fitri_2026_and_2027_are_holidays():
    for year, expected in ((2026, date(2026, 3, 21)), (2027, date(2027, 3, 10))):
        day = _idul_fitri(year)
        assert day == expected  # package dates as verified on 2026-10-19 (prompt assumed 2026-03-20)
        signal = check_calendar(day)
        assert signal.is_holiday and "Idul Fitri" in signal.holiday_name


def test_other_lunar_holidays_present():
    assert "Idul Adha" in check_calendar(date(2026, 5, 27)).holiday_name
    assert "Maulid" in check_calendar(date(2026, 8, 25)).holiday_name


def test_0030_wib_saturday_is_weekend_even_though_utc_is_friday():
    # Saturday 2026-10-24 00:30 WIB == Friday 2026-10-23 17:30 UTC
    now_utc = datetime(2026, 10, 23, 17, 30, tzinfo=timezone.utc)
    assert now_utc.astimezone(WIB).utcoffset() == timedelta(hours=7)
    today = local_date(now_utc)
    assert today == date(2026, 10, 24)
    assert check_calendar(today).is_weekend
