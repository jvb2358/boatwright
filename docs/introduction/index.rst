.. _introduction:

Introduction
============

Automated trading strategies are advantagous because they remove human bias, stringently adhereing to pre-defined rules on how to enter and exit the market, 
and because they are inherently reactive to real time data, which may be impractical for investors unable to constantly monitor the market. 
Developing an automated trading strategy requires 'backtesting' against historical data for both design and validation. 
In practice, both design and validation processes require many backtests to optimize performance for profitability and risk tolerance.
This python pacakge streamlines the development, backtesting, optimization, and live execution of automated trading strategies.

Features:
~~~~~~~~~
1. :ref:`Historical <HistoricalDataCollecion>` and :ref:`real time <LiveDataCollection>` market data acquisition
2. Local :ref:`database <CSVdatabase>` for maintaining historical data 
3. Technical :ref:`Indicators` library (Moving averages, RSI, Bollinger Bands, etc)
4. Compatability with 3rd party software and data
5. Simulated :ref:`broker model <backtest_broker>`
6. Fast and parrallizable backtesting routine (see :ref:`Performance`)
7. :ref:`Performance metrics <performance_metrics>` library (sharpe and calmer ratios, max drawdown, etc)
8. Python SDKs for :ref:`external <external_interfaces>` broker APIs (Alpaca, Coinbase, more coming soon)
9. :ref:`Live <live_execution>` testing and execution
10. Graphical :ref:`visualization` of backtests and live execution via matplotlib
11. Strategy :ref:`optimization <Optimizations>` routines: parameter scan, (gradient descent, random forest, and other optimization algorithms coming soon)
12. Periodic optimization strategy (see :ref:`Active Optimization <active_optimization>`)



Package Structure and Concepts:
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. automodule:: src.QuantPyle

A trading :ref:`Strategy <strategy>` is the logic on how to enter and exit market positions 
including the generation of any technical indicators used for the decision making process. 
Strategies are interchangable between :ref:`Backtest <backtest>` and :ref:`LiveExecution <live_execution>` instances empowering seamless transition from testing to deployment.

.. image:: Backtest_LiveExec.png
    :align: center



Data is passed to backtest and maintained in live execution instances as `Pandas.DataFrames <https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html>`_ with columns [datetime, open, high, low, close, volume]. 
The use of pandas leverages its efficiency for computing along large datasets, in this context additional technical indicators which are then appeneded to the dataframe.
Additionality, it is easy to encorporate 3rd party data or software into pandas dataframes.
For each 'step' in the backtest or execution process the strategy evaluates the signals, and accordingly generates orders which it then places with a broker.

The :ref:`Broker <broker>` class enforces common functionality to the :ref:`BacktestBroker <backtest_broker>` model, and live broker interfances (e.g. :ref:`CoinbaseBroker <coinbase_broker>` and :ref:`AlpacaBroker <alpaca_broker>`).
Presently, this includes handling :ref:`Order <orders>` types: :class:`MarketOrder`, :class:`LimitOrder`, :class:`StopOrder`, :class:`TrailingOrder`, and informational inquiries regarding order status, and asset values.
In this way, order generation and managment by strategies is kept independent of differences between different brokers and APIs.

.. image:: OrderFlow.png
    :align: center



Optimizing your strategy:
~~~~~~~~~~~~~~~~~~~~~~~~~

Our thesis is that the ability to quickly iterate through new ideas and different market conditions will empower users to more efficiently develop a strategy which maximizes profitability and minimizes risk.
To further accelerate that process :ref:`optimization <optimizations>` routines are provided which can generate many backtests, exploring strategy parameters, market condtions, or even different technical indicators. 
Backtests and optimization processes can even be built into strategies themselves; 
as with the :ref:`active optimization <active_optimization>` strategy which periodically runs an optimization on the most recent data and chooses the best performing parameters to use subsequently.



Additional Resources:
~~~~~~~~~~~~~~~~~~~~~

- See the :ref:`examples` section for use cases of this package.
- See the :ref:`modules` section for detail on the each submodule.
- `Investopedia <https://www.investopedia.com/terms/t/technical-analysis-of-stocks-and-trends.asp>`_ provides articles succinctly explaining technical indicators, order types, and other concepts relevant to automated trading.
- Algorithmic Trading: Winning Strategies and Their Rationale by Ernie Chan
