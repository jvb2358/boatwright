.. _introduction:

QuantPyle Introduction
======================

This tutorial first introduces some basic concepts and terminology of automated trading and second the structure and intended usage of the QuantPyle package.

Brief Introduction to Automated Trading
---------------------------------------

Automated trading is any computational implementation of a systematic trading strategy. 
A strategy is the defining logic on how to buy and sell assets, e.g. stocks or crypto coins.
Stock, and now commonly crypto, assets are bought and sold via a broker by placing orders which specify how the trade should be executed.
Typically, strategies monitor one or more technical indicator for some event which triggers the generation of buy or sell orders.
Technical indicators can be as simple as the moving average of price data, or as complicated as the agregation of news, statistical analysis, and orderflow monitoring into a neural net. 
There is virtually no limitation on what a technical indicator or trading strategy can be.
It is highly desirable to test strategies on existing market data, refferred to as backtesting, before executing the strategy with live funds.
Extensive backtesting, spanning market conditions or strategy parameters can be conducted to further optimize a strategies performance.

The QuantPyle Python Package
----------------------------

The aim of QuantPyle is to facilitate the development and deployment of automated trading strategies by providing an objected oriented framework and implementing key functionality. 
The use of Python is so users can leverage the inumerous and powerful open source resources available, in addition to the tools available in QuantPyle. 
Indeed, QuantPyle includes several of software development kits (SDK) for 3rd party application programming interfaces (API) to support market data acquisition and external broker interactions.

Features:
~~~~~~~~~
1. Historical and real time market data acquisition
2. Technical indicators library
3. Backtesting and simulated broker model
4. Performance metrics library
5. Live execution of strategies with order placement to external brokers on real time data
6. Graphical visualization of backtests and live execution via matplotlib 
7. Optimization routines: parameter scan, (gradient descent, random forest, and other optimization algorithms forthcoming)
8. Automated optimization of strategies at periodic intervals ("Active Optimization")

Structure (and limitations...):
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. automodule:: src.QuantPyle

:ref:`Quantyle.Strategy <strategy>` are defined by a trading symbol e.g. "AAPL" or "BTC", a :ref:`Quantyle.Broker <Broker>` for handling orders, and three required methods which define the trading decision logic and order managment:

- :meth:`calculate_signals` for computing technical indicators and other signals
- :meth:`step` for completing any actions e.g. check indicators for buy/sell triggers, create an order and execute it with the broker
- :meth:`calculate_prerequisite_data_length` which communicates to :class:`backtest` and :class:`live execution` the minimum amount of data necessary for all technical indicators in the strategy to produce values e.g. a simple moving average with period=10, needs 10 bars of data before the signal can generate.

.. note::
    For the moment QuatPyle is designed such that strategies trade one symbol, support for multiple symbol trading will be explored in the future. 

The parent :ref:`Quantyle.Broker <Broker>` class imposes a number of methods for user broker interactions (:meth:`place_order`, :meth:`cancel_order`, :meth:`get_account_balance` etc).  
For backtesting :ref:`BacktestBroker <backtest_broker>` is provided which simulates how different order types are be executed for realistic backtesting.
For live execution :ref:`CoinbaseBroker <coinbase_broker>` and :ref:`AlpacaBroker <alpaca_broker>` are implemented, which are of type :class:`QuantPyle.Broker`, and whose methods use the appropriate :ref:`external_interfaces` SDK to make requests to the cooresponding broker API.
The point of :class:`QuantPyle.Broker` is to keep strategies independent of any specific broker which can differ in API request structure and available feautures, and in doing so enables QuantPyle to support multiple brokers.

.. note::
    At the time of writing this only Coinbase and Alpaca are implemented, more will be developed in the future.
    Further, not every API endpoint is supported by the SDKs; priority was given to key functionality for :class:`QuantPyle.Broker`. 
    More in package support will be developed in the future, but for the meantime users may need to develop their own SDKs to utilize more complex broker features.

As part of the generalization of broker interactions a set of :ref:`QuantPyle.Order <orders>` classes are defined (below). Additional order types are not currently supported by the :class:`BacktestBroker`

- :class:`MarketOrder`
- :class:`LimitOrder`
- :class:`StopOrder`
- :class:`TrailingOrder`

The life cycle of an order is: 

1. Orders are generated by strategies
2. Strategies place (or cancel) orders with a broker
3. The :class:`QuantPyle.Broker` handles the order
    - in a backtest the :class:`BacktestBroker` models order execution
    - in live execution the order is translated to the appropriate API request
4. The :class:`QuantPyle.Broker` maintains a dictionary of all orders, monitoring for activity and updating :attr:`Order.status` accordingly

A :ref:`QuantPyle.Backtest <backtest>` is composed of a :class:`QuantPyle.Strategy` and data, which is passed as a :class:`pandas.DataFrame` with columns `["timestamp", "datetime", "open", "high", "low", "close", "volume"]`.
The :ref:`Data <data>` module contains routines for collecting historical market data via external APIs, and a simple :ref:`database_interface` implimentation which saves data locally as `.csv` files.
Analgous to a :class:`Backtest`, the :ref:`QuantPyle.LiveExecution <live_execution>` class is to composed of a :class:`Strategy` and a :ref:`QuantPyle.DataStream <datastream>` which collects data from an external websocket.
:ref:`QuantPyle.LiveExecution <live_execution>` and supporting classes are written to work asychronously. 

:ref:`QuantPyle.Optimization <optimization>` is treated as any sequential run of backtests searching for the minimization of some loss function (presumably related to profitability). 
The simplest optimization (and currently only the optimization routine implemented) is a :ref:`QuantPyle.Optimization.ParameterScan <parameter_scan>` which runs all combinations of strategies parameters to identify the best performing parameter set.
:ref:`active_optimization` is itself a :class:`QuantPyle.Strategy` which is composed of a :class:`QuantPyle.Strategy` and :class:`QuantPyle.Optimization`; the optimization is run periodically to continuously update strategy parameters. 

Analysis of backtests or live execution instances are not inherit to the :class:`Backtest` or :class:`LiveExecution` classes. 
Rather the :ref:`QuantPyle.PerformanceMetrics <performance_metrics>` and :ref:`QuantPyle.Visualization <visualization>` modules written to accept :class:`Backtest` or :class:`LiveExecution` objects as input.

Please see the :ref:`examples` to review intended use case of QuantPyle's features.