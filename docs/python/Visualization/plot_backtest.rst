.. _plot_backtest:

Plot Backtest
=============

``plot_backtest(backtest)`` returns figures and axes for account value, asset
holdings, price, volume, and the signals configured in ``strategy.plot_info()``.
Use the same ``ax_id`` to overlay multiple series on one axis.

A column name such as ``"minute__rsi"`` plots values from ``backtest.data``
at the strategy's decision times. For a multi-dataframe backtest, a
``(frame, column)`` key such as ``("minute", "rsi")`` plots every source bar
whose ``available_at`` timestamp falls between the first and last steps,
inclusive. These native columns are available in ``backtest.signal_frames``
after signal preparation. See the :doc:`multi-dataframe RSI example
</examples/multi_dataframe_backtest>` for an overlay using both slow and fast bars.

**Python source code:** :download:`../../../src/boatwright/Visualization/plot_backtest.py`

.. literalinclude:: ../../../src/boatwright/Visualization/plot_backtest.py
