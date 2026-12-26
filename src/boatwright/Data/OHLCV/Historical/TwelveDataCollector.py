from datetime import date, datetime, timedelta
import math
import time

import pandas as pd
from requests.exceptions import ConnectionError, Timeout
from twelvedata import TDClient
from twelvedata.exceptions import InternalServerError, TwelveDataError

from .Collector import Collector
from ....config import config_data


_INTERVALS = {
    "MINUTE": ("1min", timedelta(minutes=1)),
    "HOUR": ("1h", timedelta(hours=1)),
    "DAY": ("1day", timedelta(days=1)),
}
_COLUMNS = ["datetime", "open", "high", "low", "close", "volume"]
_MAX_BARS = 5000


def _date_bound(value, daily, end=False):
    """Convert date bounds to UTC intraday times or daily calendar labels."""
    if not isinstance(value, date) or pd.isna(value):
        raise TypeError("start and end must be dates or datetimes")
    stamp = pd.Timestamp(value)
    if daily or not isinstance(value, datetime):
        stamp = pd.Timestamp(stamp.date())
        return stamp + timedelta(days=1) if end else stamp
    if stamp.tzinfo is not None:
        stamp = stamp.tz_convert("UTC").tz_localize(None)
    return stamp


class TwelveDataCollector(Collector):
    """Collect historical bars using the official Twelve Data Python SDK.

    :param api_key: Twelve Data key, defaults to config.json TWELVEDATA.key.
    :param debug: Enable collection progress messages.
    :param exchange: Optional exchange name for disambiguating symbols.
    :param requests_per_minute: Limit requests from this collector to this rate.
    """

    def __init__(self, api_key=None, debug=False, exchange=None, requests_per_minute=8):
        super().__init__(source="TWELVEDATA", debug=debug)
        if api_key is None:
            api_key = config_data.get("TWELVEDATA", {}).get("key")
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("Supply api_key or configure TWELVEDATA.key in config.json")
        if not math.isfinite(requests_per_minute) or requests_per_minute <= 0:
            raise ValueError("requests_per_minute must be positive and finite")
        self._api_key = api_key
        self.exchange = exchange
        self.requests_per_minute = requests_per_minute
        self._last_request = None
        # TDClient may request indicator metadata during initialization.
        self.client = self._request(lambda: TDClient(apikey=api_key), "client initialization")

    def _pace_request(self):
        if self._last_request is not None:
            remaining = 60 / self.requests_per_minute - (time.monotonic() - self._last_request)
            if remaining > 0:
                time.sleep(remaining)
        self._last_request = time.monotonic()

    def _request(self, operation, description, allow_empty=False):
        for attempt in range(3):
            self._pace_request()
            try:
                return operation()
            except (ConnectionError, Timeout, InternalServerError) as exc:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                error = str(exc)
            except TwelveDataError as exc:
                error = str(exc)
                if allow_empty and "no data is available on the specified dates" in error.lower():
                    return ()
            # The SDK may include a URL containing the key in network errors.
            error = error.replace(self._api_key, "[redacted]")
            raise RuntimeError(f"Twelve Data {description} failed: {error}") from None

    def _fetch(self, **params):
        description = f"collection for {params['symbol']} ({params['start_date']} to {params['end_date']})"
        return self._request(lambda: self.client.time_series(**params).as_json(), description, allow_empty=True)

    def collect(self, symbol, start, end, granularity="MINUTE", verbose=False):
        """Return sorted OHLCV bars for one instrument.

        Date bounds include the whole day. Intraday datetime bounds include
        both endpoints, with naive datetimes interpreted as UTC. Daily bounds
        use exchange-local calendar dates. Returned timestamps label bar
        opens (or trading dates for daily bars), and missing volume is NaN.
        """
        unit = granularity.upper()
        if unit not in _INTERVALS:
            raise ValueError("Invalid granularity. Choose from 'MINUTE', 'HOUR', or 'DAY'.")
        if not isinstance(symbol, str) or not symbol.strip() or "," in symbol:
            raise ValueError("Supply one Twelve Data symbol, e.g. AAPL or BTC/USD")
        symbol = symbol.strip()
        interval, duration = _INTERVALS[unit]
        daily = unit == "DAY"
        lower = _date_bound(start, daily)
        upper = _date_bound(end, daily, end=True)
        if not daily and isinstance(end, datetime):
            if lower > upper:
                raise ValueError("start must be on or before end")
            # API bounds have second precision. Extend the request to include
            # a bar exactly at end even if the API's upper bound is exclusive.
            upper = upper.floor("s") + timedelta(seconds=1)
        if lower >= upper:
            raise ValueError("start must be on or before end")

        window_size = (_MAX_BARS - 1) * duration
        cursor = lower.floor("s")
        frames = []
        date_format = "%Y-%m-%d" if daily else "%Y-%m-%dT%H:%M:%S"
        while cursor < upper:
            boundary = min(cursor + window_size, upper)
            params = {
                "symbol": symbol,
                "interval": interval,
                "start_date": cursor.strftime(date_format),
                "end_date": boundary.strftime(date_format),
                "outputsize": _MAX_BARS,
                "order": "asc",
                "dp": 11,
            }
            if not daily:
                params["timezone"] = "UTC"
            if self.exchange is not None:
                params["exchange"] = self.exchange
            if verbose or self.debug:
                print(f"Collecting {symbol} {interval}: {params['start_date']} to {params['end_date']}")

            rows = self._fetch(**params)
            if rows:
                frame = pd.DataFrame.from_records(rows)
                missing = set(_COLUMNS[:-1]) - set(frame.columns)
                if missing:
                    raise ValueError(f"Twelve Data {symbol} response missing columns: {sorted(missing)}")
                if "volume" not in frame:
                    frame["volume"] = float("nan")
                frame["datetime"] = pd.to_datetime(frame["datetime"], utc=not daily)
                if not daily:
                    frame["datetime"] = frame["datetime"].dt.tz_localize(None)
                if frame["datetime"].isna().any():
                    raise ValueError(f"Twelve Data {symbol} response contains missing datetimes")
                frame = frame.loc[(frame["datetime"] >= lower) & (frame["datetime"] < upper), _COLUMNS].copy()
                for column in _COLUMNS[1:-1]:
                    frame[column] = pd.to_numeric(frame[column])
                frame["volume"] = pd.to_numeric(frame["volume"], errors="coerce")
                if frame[_COLUMNS[1:-1]].isna().any().any():
                    raise ValueError(f"Twelve Data {symbol} response contains missing prices")
                frames.append(frame)
            cursor = boundary

        if frames:
            data = pd.concat(frames, ignore_index=True)
            if not data.empty:
                return data.drop_duplicates("datetime", keep="last").sort_values("datetime").reset_index(drop=True)
        raise ValueError(f"No data found for {symbol} from {start} to {end} with granularity {unit}.")
