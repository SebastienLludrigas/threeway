"""The days the company works: not weekends, not French public holidays."""

from datetime import date, timedelta
from functools import cache

# No run of days off is longer: a weekend and two holidays beside it.
LONGEST_BREAK = 4


def easter(year: int) -> date:
    """Easter Sunday, by the Gregorian computus (Meeus, Jones and Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    weekday = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * weekday) // 451
    month, day = divmod(h + weekday - 7 * m + 114, 31)
    return date(year, month, day + 1)


@cache
def public_holidays(year: int) -> frozenset[date]:
    """The eleven French public holidays of a year."""
    fixed = ((1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25))
    # Easter Monday, Ascension Thursday and Whit Monday.
    moving = (easter(year) + timedelta(days=days) for days in (1, 39, 50))
    return frozenset({*(date(year, month, day) for month, day in fixed), *moving})


def is_working_day(day: date) -> bool:
    return day.weekday() < 5 and day not in public_holidays(day.year)


def working_day(day: date, after: bool = False) -> date:
    """`day` if the company works on it, else the nearest working day before it, or after it."""
    step = timedelta(days=1 if after else -1)
    return next(
        nearby
        for nearby in (day + rank * step for rank in range(LONGEST_BREAK + 1))
        if is_working_day(nearby)
    )
