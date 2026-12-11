"""The days the company works: not weekends, not French public holidays."""

from datetime import date

import pytest

from datagen.working_days import is_working_day, public_holidays, working_day


def test_the_public_holidays_of_2026():
    assert public_holidays(2026) == {
        date(2026, 1, 1),
        date(2026, 4, 6),
        date(2026, 5, 1),
        date(2026, 5, 8),
        date(2026, 5, 14),
        date(2026, 5, 25),
        date(2026, 7, 14),
        date(2026, 8, 15),
        date(2026, 11, 1),
        date(2026, 11, 11),
        date(2026, 12, 25),
    }


@pytest.mark.parametrize(
    ("year", "easter_monday"),
    [(2024, date(2024, 4, 1)), (2025, date(2025, 4, 21)), (2027, date(2027, 3, 29))],
)
def test_easter_monday_moves_with_the_year(year, easter_monday):
    assert easter_monday in public_holidays(year)


@pytest.mark.parametrize(
    ("day", "working"),
    [
        (date(2026, 11, 10), True),
        (date(2026, 11, 11), False),
        (date(2026, 11, 14), False),
        (date(2026, 11, 15), False),
        (date(2026, 11, 16), True),
        (date(2026, 12, 2), True),
    ],
)
def test_weekends_and_holidays_are_not_worked(day, working):
    assert is_working_day(day) is working


def test_a_working_day_stays_as_it_is():
    assert working_day(date(2026, 11, 10)) == date(2026, 11, 10)
    assert working_day(date(2026, 11, 10), after=True) == date(2026, 11, 10)


def test_a_day_off_moves_to_the_working_day_before_or_after():
    assert working_day(date(2026, 11, 11)) == date(2026, 11, 10)
    assert working_day(date(2026, 11, 11), after=True) == date(2026, 11, 12)
    assert working_day(date(2026, 11, 15)) == date(2026, 11, 13)
    assert working_day(date(2026, 11, 14), after=True) == date(2026, 11, 16)


def test_a_holiday_next_to_a_weekend_is_stepped_over():
    assert working_day(date(2027, 3, 29)) == date(2027, 3, 26)
    assert working_day(date(2026, 12, 26), after=True) == date(2026, 12, 28)
    assert working_day(date(2027, 1, 1)) == date(2026, 12, 31)
