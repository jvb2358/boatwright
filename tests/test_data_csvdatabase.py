from datetime import datetime

import pandas as pd

from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase


def _sample_data():
    return pd.DataFrame(
        [
            {
                "datetime": datetime(2025, 1, 1, 0, 0),
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.5,
                "volume": 1000,
            },
            {
                "datetime": datetime(2025, 1, 2, 0, 0),
                "open": 101.0,
                "high": 102.0,
                "low": 100.0,
                "close": 101.5,
                "volume": 1100,
            },
            {
                "datetime": datetime(2025, 1, 3, 0, 0),
                "open": 102.0,
                "high": 103.0,
                "low": 101.0,
                "close": 102.5,
                "volume": 1200,
            },
        ]
    )


def test_csvdatabase_save_and_load_day_data(tmp_path):
    db = CSVdatabase(source="TEST", dir=str(tmp_path), debug=False)
    data = _sample_data()

    db.save(symbol="BTC", data=data, granularity_unit="DAY", verbose=False)

    loaded = db.load(
        symbol="BTC",
        start=datetime(2025, 1, 1, 0, 0),
        end=datetime(2025, 1, 3, 0, 0),
        granularity=1,
        granularity_unit="DAY",
    )

    assert not loaded.empty
    assert set(["datetime", "open", "high", "low", "close", "volume"]).issubset(loaded.columns)
    assert len(loaded) == 3


def test_csvdatabase_load_with_prerequisite_data(tmp_path):
    db = CSVdatabase(source="TEST", dir=str(tmp_path), debug=False)
    data = _sample_data()
    db.save(symbol="BTC", data=data, granularity_unit="DAY", verbose=False)

    loaded = db.load(
        symbol="BTC",
        start=datetime(2025, 1, 3, 0, 0),
        end=datetime(2025, 1, 3, 0, 0),
        prerequisite_data_length=2,
        granularity=1,
        granularity_unit="DAY",
    )

    assert len(loaded) == 3
