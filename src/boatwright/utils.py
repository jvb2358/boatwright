# a collection of 'utility' functions/classes used throughout the package

from datetime import timedelta
import math

# Ratio of calendar time to trading time for US equities (Mon-Fri, 9:30-16:00 ET)
# 6.5 trading hours/day × 5 days = 32.5 trading hours per 168 calendar hours
_EQUITY_INTRADAY_MULTIPLIER = 168 / 32.5   # ≈ 5.17
_EQUITY_DAY_MULTIPLIER      = 7 / 5        # ≈ 1.40  (ignores holidays; BDay handles that below)

def market_timedelta(n_bars: int, granularity: str, market: str = "stock") -> timedelta:
    """
    Returns a :class:`datetime.timedelta` large enough to contain ``n_bars`` trading bars,
    accounting for non-trading hours, weekends, and (for the DAY granularity) holidays.

    :param n_bars: number of trading bars required
    :param granularity: one of ``"MINUTE"``, ``"HOUR"``, ``"DAY"``
    :param market: ``"stock"`` (US equities, Mon-Fri 9:30-16:00 ET) or ``"crypto"`` (24/7, no adjustment)
    :return: :class:`datetime.timedelta`

    Example::

        start_date = datetime.now() - market_timedelta(prerequisite_length, "DAY")
    """
    granularity = granularity.upper()

    if market == "crypto":
        # Crypto trades 24/7 – no calendar adjustment needed
        if granularity == "MINUTE":
            return timedelta(minutes=n_bars)
        elif granularity == "HOUR":
            return timedelta(hours=n_bars)
        elif granularity == "DAY":
            return timedelta(days=n_bars)
        else:
            raise ValueError(f"Unsupported granularity: {granularity}")

    # --- US equity market adjustment ---
    if granularity == "MINUTE":
        calendar_minutes = math.ceil(n_bars * _EQUITY_INTRADAY_MULTIPLIER)
        return timedelta(minutes=calendar_minutes)

    elif granularity == "HOUR":
        calendar_hours = math.ceil(n_bars * _EQUITY_INTRADAY_MULTIPLIER)
        return timedelta(hours=calendar_hours)

    elif granularity == "DAY":
            calendar_days = math.ceil(n_bars * _EQUITY_DAY_MULTIPLIER) + 10
            return timedelta(days=calendar_days)

    else:
        raise ValueError(f"Unsupported granularity: {granularity}")


def interpret_granularity(granularity:str):
    """
    :param granularity: i.e. "5-Min" or "12-DaYs"
    :return: granularity (int), granularity_unit (str)
    """

    assert "-" in granularity, "granularity must be formated as \"number-unit\""
    [num,unit] = granularity.split("-")
    num = int(num)
    unit = unit.upper()
    assert unit in ["MIN", "HOUR", "DAY"], "only MIN, HOUR, and DAY are supported"
    return num, unit
    

