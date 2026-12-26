from datetime import date, datetime, timedelta, timezone
import importlib
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest
from requests import Response, Session
from requests.exceptions import Timeout

pytest.importorskip("twelvedata")

from boatwright.Data.OHLCV.Historical import TwelveDataCollector, get_collector
from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase
from boatwright.cli.collect import collect_historical_data
from boatwright.cli.init import _CONFIG_TEMPLATE


collector_module = importlib.import_module("boatwright.Data.OHLCV.Historical.TwelveDataCollector")


def bar(stamp, **changes):
    row = {"datetime": str(stamp), "open": "10", "high": "12", "low": "9",
           "close": "11", "volume": "2.5"}
    row.update(changes)
    return row


def response(rows=None, *, status=200, error=None):
    result = Response()
    result.status_code = status
    result._content = json.dumps(
        {"status": "ok", "values": rows} if error is None
        else {"status": "error", "code": status if status != 200 else 400, "message": error}
    ).encode()
    return result


@pytest.fixture(autouse=True)
def sdk_startup(monkeypatch):
    def metadata(_session, url, **kwargs):
        assert url.endswith("/technical_indicators"), "Unexpected live SDK request"
        result = Response()
        result.status_code = 200
        result._content = b"{}"
        return result

    monkeypatch.setattr(Session, "get", metadata)


@pytest.fixture
def td(monkeypatch):
    collector = TwelveDataCollector(api_key="mock-key", exchange="NASDAQ")
    monkeypatch.setattr(collector, "_pace_request", lambda: None)
    get = Mock()
    # Mock HTTP at the SDK boundary, retaining its time_series and as_json logic.
    monkeypatch.setattr(collector.client.ctx.http_client.session, "get", get)
    return collector, get


@pytest.mark.parametrize(("unit", "interval", "symbol"), [
    ("minute", "1min", "AAPL"), ("HOUR", "1h", "BTC/USD"), ("DAY", "1day", "EUR/USD"),
])
def test_collect_normalizes_sdk_bars(td, unit, interval, symbol):
    collector, get = td
    start = datetime(2025, 6, 2)
    end = datetime(2025, 6, 3)
    get.return_value = response([bar(end), bar(start)])
    data = collector.collect(symbol, start, end, unit)
    params = get.call_args.kwargs["params"]
    assert params["symbol"] == symbol
    assert params["interval"] == interval
    assert params["outputsize"] == 5000
    assert params["order"] == "asc"
    assert params["exchange"] == "NASDAQ"
    assert params["apikey"] == "mock-key"
    assert params["timezone"] == ("Exchange" if unit == "DAY" else "UTC")
    assert list(data.columns) == ["datetime", "open", "high", "low", "close", "volume"]
    assert data["datetime"].tolist() == [start, end]
    assert data["volume"].tolist() == [2.5, 2.5]
    assert data["close"].tolist() == [11, 11]
    assert data.index.tolist() == [0, 1]


@pytest.mark.parametrize("inclusive_end", [True, False])
def test_chunk_boundaries_and_trim(td, inclusive_end):
    collector, get = td
    start = pd.Timestamp("2025-01-01")
    end = start + pd.Timedelta(minutes=9998)

    def generate(_url, **kwargs):
        params = kwargs["params"]
        lower = pd.Timestamp(params["start_date"])
        upper = pd.Timestamp(params["end_date"])
        if not inclusive_end:
            upper -= pd.Timedelta(seconds=1)
        times = pd.date_range(lower, upper, freq="min")
        assert len(times) <= 5000
        return response([bar(t) for t in reversed(times)])

    get.side_effect = generate
    data = collector.collect("BTC/USD", start, end)
    assert get.call_count == 3
    assert data["datetime"].tolist() == pd.date_range(start, end, freq="min").tolist()
    windows = [(pd.Timestamp(call.kwargs["params"]["start_date"]),
                pd.Timestamp(call.kwargs["params"]["end_date"])) for call in get.call_args_list]
    assert all(lo < hi for lo, hi in windows)
    assert windows[0][1] == windows[1][0]
    assert windows[1][1] == windows[2][0]


def test_daily_single_day_and_missing_volume(td):
    collector, get = td
    row = bar("2025-06-02")
    row.pop("volume")
    get.return_value = response([bar("2025-06-03"), row])
    data = collector.collect("EUR/USD", date(2025, 6, 2), date(2025, 6, 2), "DAY")
    assert get.call_args.kwargs["params"]["start_date"] == "2025-06-02"
    assert get.call_args.kwargs["params"]["end_date"] == "2025-06-03"
    assert data["datetime"].tolist() == [pd.Timestamp("2025-06-02")]
    assert pd.api.types.is_numeric_dtype(data["volume"])
    assert data["volume"].isna().all()


def test_intraday_timezone_and_date_bounds(td):
    collector, get = td
    get.return_value = response([bar("2025-06-02 14:30:00")])
    start = datetime(2025, 6, 2, 10, 30, tzinfo=timezone(timedelta(hours=-4)))
    data = collector.collect("AAPL", start, start)
    params = get.call_args.kwargs["params"]
    assert params["start_date"] == "2025-06-02T14:30:00"
    assert params["end_date"] == "2025-06-02T14:30:01"
    assert data["datetime"].iloc[0] == pd.Timestamp("2025-06-02 14:30:00")
    assert data["datetime"].dt.tz is None
    get.return_value = response([bar("2025-06-02 23:59:00"), bar("2025-06-03 00:00:00")])
    data = collector.collect("BTC/USD", date(2025, 6, 2), date(2025, 6, 2))
    assert data["datetime"].tolist() == [pd.Timestamp("2025-06-02 23:59:00")]


def test_empty_window_and_trading_gaps(td):
    collector, get = td
    start = datetime(2025, 6, 1)
    end = start + timedelta(minutes=5000)
    get.side_effect = [
        response(error="No data is available on the specified dates. Try setting different start/end dates.", status=400),
        response([bar(end)]),
    ]
    assert collector.collect("AAPL", start, end)["datetime"].tolist() == [end]
    get.side_effect = None
    get.return_value = response([])
    with pytest.raises(ValueError, match="No data found for AAPL"):
        collector.collect("AAPL", start, end)


def test_failed_later_chunk_never_returns_partial_data(td):
    collector, get = td
    start = datetime(2025, 6, 1)
    end = start + timedelta(minutes=5000)
    get.side_effect = [response([bar(start)]), response(status=429, error="API credits exhausted")]
    with pytest.raises(RuntimeError, match="API credits exhausted"):
        collector.collect("AAPL", start, end)
    assert get.call_count == 2


def test_retries_and_secret_redaction(td, monkeypatch):
    collector, get = td
    sleep = Mock()
    monkeypatch.setattr(collector_module, "time", SimpleNamespace(sleep=sleep))
    start = datetime(2025, 6, 2)
    get.side_effect = [Timeout("network issue"), response(status=500, error="server failure"), response([bar(start)])]
    assert len(collector.collect("AAPL", start, start)) == 1
    assert [call.args[0] for call in sleep.call_args_list] == [1, 2]
    get.reset_mock()
    get.side_effect = Timeout("failed at https://api.twelvedata.com/?apikey=mock-key")
    with pytest.raises(RuntimeError, match="AAPL") as error:
        collector.collect("AAPL", start, start)
    assert get.call_count == 3
    assert "mock-key" not in str(error.value)


@pytest.mark.parametrize("status", [400, 401, 403, 429])
def test_permanent_api_errors_are_not_empty_data(td, status):
    collector, get = td
    get.return_value = response(status=status, error="provider refused request")
    start = datetime(2025, 6, 2)
    with pytest.raises(RuntimeError, match="provider refused request"):
        collector.collect("AAPL", start, start)
    assert get.call_count == 1


def test_pacing_across_collections(monkeypatch):
    collector = TwelveDataCollector(api_key="mock-key", requests_per_minute=8)
    collector._last_request = None
    now = [0.]
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(collector_module, "time", SimpleNamespace(monotonic=lambda: now[0], sleep=sleep))
    collector._pace_request()
    now[0] += 2
    collector._pace_request()
    collector._pace_request()
    assert waits == [5.5, 7.5]


def test_factory_configuration_and_cli(monkeypatch, tmp_path):
    monkeypatch.setattr(TwelveDataCollector, "_pace_request", lambda self: None)
    monkeypatch.setitem(collector_module.config_data, "TWELVEDATA", {"key": "mock-key"})
    assert _CONFIG_TEMPLATE["TWELVEDATA"] == {"key": ""}
    collector = get_collector("twelvedata")
    assert isinstance(collector, TwelveDataCollector)
    monkeypatch.setattr(collector_module, "TDClient", lambda **kwargs: collector.client)
    get = Mock(return_value=response([bar("2025-06-02"), bar("2025-06-03")]))
    monkeypatch.setattr(collector.client.ctx.http_client.session, "get", get)
    answers = iter(["BTC/USD", "2025-06-02", "2025-06-03", "DAY"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    symbol, data = collect_historical_data(source="twelvedata", save_loc=str(tmp_path))
    assert symbol == "BTC/USD"
    assert get.call_args.kwargs["params"]["symbol"] == symbol
    db = CSVdatabase("TWELVEDATA", dir=str(tmp_path))
    loaded = db.load(symbol, datetime(2025, 6, 2), datetime(2025, 6, 3), granularity_unit="DAY")
    pd.testing.assert_frame_equal(data, loaded)


def test_initialization_errors_and_missing_key(monkeypatch):
    monkeypatch.setitem(collector_module.config_data, "TWELVEDATA", {"key": ""})
    with pytest.raises(ValueError, match="TWELVEDATA.key"):
        TwelveDataCollector()
    constructor = Mock(side_effect=Timeout("request URL contains mock-key"))
    monkeypatch.setattr(collector_module, "TDClient", constructor)
    monkeypatch.setattr(TwelveDataCollector, "_pace_request", lambda self: None)
    monkeypatch.setattr(collector_module, "time", SimpleNamespace(sleep=Mock()))
    with pytest.raises(RuntimeError, match="client initialization") as error:
        TwelveDataCollector(api_key="mock-key")
    assert constructor.call_count == 3
    assert "mock-key" not in str(error.value)


@pytest.mark.parametrize("unit", ["MINUTE", "HOUR", "DAY"])
def test_csv_roundtrip(td, tmp_path, unit):
    collector, get = td
    start = datetime(2025, 6, 2)
    step = {"MINUTE": timedelta(minutes=1), "HOUR": timedelta(hours=1), "DAY": timedelta(days=1)}[unit]
    end = start + step
    get.return_value = response([bar(start), bar(end, volume=None)])
    data = collector.collect("AAPL", start, end, unit)
    db = CSVdatabase("TWELVEDATA", dir=str(tmp_path))
    db.save("AAPL", data, unit)
    loaded = db.load("AAPL", start, end, granularity_unit=unit)
    pd.testing.assert_frame_equal(data, loaded, check_dtype=False)


def test_invalid_arguments(td):
    collector, get = td
    start = datetime(2025, 6, 2)
    with pytest.raises(ValueError, match="granularity"):
        collector.collect("AAPL", start, start, "WEEK")
    with pytest.raises(ValueError, match="start"):
        collector.collect("AAPL", start, start - timedelta(days=1))
    with pytest.raises(ValueError, match="one Twelve Data symbol"):
        collector.collect("AAPL,MSFT", start, start)
    assert not get.called
