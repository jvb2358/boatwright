"""Collect and save historical Twelve Data bars using the configured API key."""

from datetime import datetime

from boatwright.Data.OHLCV.Historical import TwelveDataCollector
from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase


if __name__ == "__main__":
    collector = TwelveDataCollector()
    database = CSVdatabase(source=collector.source)
    start = datetime(2025, 6, 2)
    end = datetime(2025, 6, 6, 23, 59)

    for symbol in ("AAPL", "BTC/USD", "EUR/USD"):
        for unit in ("MINUTE", "HOUR", "DAY"):
            data = collector.collect(symbol, start, end, unit, verbose=True)
            database.save(symbol, data, unit, verbose=True)
