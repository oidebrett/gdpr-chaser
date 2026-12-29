"""Dates and legal periods.

EU: Regulation 1182/71, Article 3. The day of receipt is not counted, a period in months ends on the same date of the last
month (or its last day when that date does not exist), and one that would end on a weekend or public holiday runs to the end
of the next working day. The UK rule published by the ICO gives the same dates. Weekends are handled here. Public holidays
differ by country and are not, which is one reason `chase` waits GRACE_DAYS before it calls an answer late.
"""
from __future__ import annotations

import calendar
import datetime as dt
import os

from . import ENV
from .errors import Oops

GRACE_DAYS = 3


def today() -> dt.date:
    fixed = os.environ.get(ENV + 'TODAY')  # for tests and for trying the tool out
    return dt.date.fromisoformat(fixed) if fixed else dt.date.today()


def parse(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text.strip())
    except ValueError:
        raise Oops('Write the date as YYYY-MM-DD, for example 2026-12-29.') from None


def add_months(day: dt.date, months: int) -> dt.date:
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return dt.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def working_day(day: dt.date) -> dt.date:
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    return day


def due(received: dt.date, months: int = 1) -> dt.date:
    """The last day to answer: one month from receipt, three when the company validly extended."""
    return working_day(add_months(received, months))


def after(day: dt.date, days: int) -> dt.date:
    return day + dt.timedelta(days=days)
