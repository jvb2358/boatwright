import matplotlib.pyplot as plt
from .. import PortfolioBacktest, Backtest
import numpy as np
import pandas as pd
import matplotlib.dates as mdates


def plot_portfolio(portfolio_backtest:PortfolioBacktest):
    """
    plots the cumulative performance of the given portfoilio_backtest, consisting of multiple assets and strategies
    """

    starting_aum = np.sum([bt.strategy.broker.starting_aum for bt in portfolio_backtest.backtests])
    fig, ax = plt.subplots()
    ax.set_ylabel("value [$]")

    for bt in portfolio_backtest.backtests:
        dates = bt.data["datetime"]
        # buy_and_hold = (bt.strategy.broker.starting_aum / bt.data["close"].iloc[0]) * bt.data["close"]
        buy_and_hold = (starting_aum / bt.data["close"].iloc[0]) * bt.data["close"]
        ax.plot(dates, buy_and_hold, label=f"hold({bt.strategy.symbol})")
    
    indexes = [bt.data["datetime"] for bt in portfolio_backtest.backtests]
    joined_index = pd.Index([])
    for index in indexes:
        joined_index = joined_index.join(index, how="outer")

    aum_df = pd.DataFrame()
    for bt in portfolio_backtest.backtests:
        s = pd.Series(list(bt.data["aum"]), index=pd.Index(bt.data["datetime"]))
        s = s.reindex(joined_index, method="nearest")
        aum_df[f"{bt.strategy.strategy_id}({bt.strategy.symbol})"] = s

    aum_df["Net"] = aum_df.sum(axis=1)
    print(aum_df)
    ax.plot(aum_df["Net"], label="portfolio value")
    
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    for label in ax.get_xticklabels(which='major'):
        label.set(rotation=20, horizontalalignment='right')

    ax.legend(loc="best")
    fig.tight_layout()
