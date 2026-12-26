.. _TwelveDataCollector:

TwelveDataCollector
===================

Install the optional SDK with ``pip install "boatwright[twelvedata]"`` or
``pip install twelvedata``. In the Boatwright user configuration file,
add a Twelve Data API key under ``"TWELVEDATA": {"key": "YOUR_API_KEY"}``.
Alternatively, pass ``api_key`` to the constructor.

The collector uses the official Twelve Data Python SDK and supports
``MINUTE``, ``HOUR`` and ``DAY`` bars. Pass native Twelve Data symbols such
as ``AAPL``, ``BTC/USD`` or ``EUR/USD`` and optionally an exchange.
Long periods are fetched in consecutive date windows, subject to the
provider's 5,000-bar response limit. Set ``requests_per_minute`` to match
your API credit allowance (the collector defaults to eight requests per minute).
History and instrument availability depend on the subscription.

Intraday datetimes use UTC; naive datetime inputs are interpreted as UTC.
Daily bars retain their exchange-local trading date. A date input includes
the entire calendar day, and datetime bounds include the specified times
for intraday bars. The ``datetime`` column labels the bar opening time or
daily trading date. For multi-dataframe backtests, set ``available_at`` to
the actual completion time, using the exchange session schedule where
necessary. The most recent bar may still be forming.

The returned dataframe contains datetime, open, high, low, close and volume.
Instruments without reported volume have NaN in that column. Strategies
requiring volume need to account for those missing observations.
Trading gaps are preserved.

Use the standard ``CSVdatabase`` with source ``TWELVEDATA``. Use the same
storage symbol on save and load, including the quote currency for a currency
pair. Keep different exchange feeds under distinct storage symbols.
The CLI also supports ``boatwright collect --source TWELVEDATA``.

.. literalinclude:: ../../../../../examples/twelve_data_collector.py
    :language: python

.. automodule:: src.boatwright.Data.OHLCV.Historical.TwelveDataCollector

.. autoclass:: TwelveDataCollector
    :members:

`Official Python SDK <https://github.com/twelvedata/twelvedata-python>`_

`Time-series API documentation <https://twelvedata.com/docs/market-data/time-series>`_
