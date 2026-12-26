Multi-dataframe backtest
========================

:class:`boatwright.MultiDataframeBacktest` trades one symbol with a single
broker account. Pass a dictionary of dataframes and select its execution clock
with ``stepframe``. Omitting the key selects the first entry. The stepframe
supplies OHLCV for fills and equity. An order submitted at an hourly close is
first eligible for execution on the next hourly bar.

Each frame supplies a ``datetime`` column or a pandas ``DatetimeIndex``.
By default, that timestamp is the time at which the entire row is known.
For a bar labeled by its start or trading date, supply an ``available_at``
column containing its actual completion time. For example, a stock's daily
bar labeled Monday at midnight with an availability time of Monday at 16:00
first enters an hourly decision at or after 16:00. Use the actual session
close on shortened trading days. Timezone-aware clocks are compared in UTC.
All naive clocks must use the same time zone.

Use ``calculate_frame_signals(key, frame)`` for indicators measured in native
bars. In ``calculate_signals(data)`` and ``step(row)``, stepframe columns keep
their names and secondary columns use the form ``daily__close``. Each match
carries the last available row forward, including across gaps. Check
``daily__available_at`` to assess its age. The stepframe's ``datetime`` is
the decision time and ``bar_datetime`` is its source label. A secondary
frame's ``daily__datetime`` likewise holds its source label.

Both signal hooks receive full dataframes. Use trailing calculations so every
signal depends only on information available through its row. Set warm-up
lengths in native bars via ``calc_prerequisite_data_length()``. For example,
a two-day moving average requires skipping one initial daily row. The broker
starts at the first step where all frames meet their warm-up lengths.
To inspect the aligned data before execution, call ``calculate_signals()``
on the backtest, then use ``run(skip_calculate_signals=True)``.

The example loads daily, hourly, and one-minute BTC bars from
``examples/quickstart_data/ALPACA/BTC`` with ``CSVdatabase``. It computes a
14-bar RSI on each timeframe and checks all three at each hourly close after
warm-up. Its ``plot_info()`` puts the three native RSI series on the same axis.
For example, ``("minute", "rsi")`` shows RSI between hourly decisions.
To see only the minute readings used in those decisions, use the aligned
column name ``"minute__rsi"`` instead.

.. literalinclude:: ../../examples/multi_dataframe_backtest.py
   :language: python
