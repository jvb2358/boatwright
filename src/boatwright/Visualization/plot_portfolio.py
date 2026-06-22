import matplotlib.pyplot as plt
from .. import PortfolioBacktest, Backtest
import numpy as np
import pandas as pd
import matplotlib.dates as mdates


def plot_portfolio(portfolio_backtest:PortfolioBacktest, figsize=(10,4)):
    """
    plots the cumulative performance of the given portfoilio_backtest, consisting of multiple assets and strategies

    :param portfolio_backtest: the PortfolioBacktest object to plot 
    :param figsize: the size of the figure to plot. Default is (10,4)
    """

    starting_aum = portfolio_backtest.broker.starting_aum
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_ylabel("value [$]")

    for bt in portfolio_backtest.backtests:
        dates = bt.data["datetime"]
        buy_and_hold = (starting_aum / bt.data["close"].iloc[0]) * bt.data["close"]
        ax.plot(dates, buy_and_hold, label=f"hold({bt.strategy.symbol})", alpha=0.5)
    
    # Create common datetime index for each asset
    indexes = [bt.data["datetime"] for bt in portfolio_backtest.backtests]
    joined_index = pd.Index([])
    for index in indexes:
        joined_index = joined_index.join(index, how="outer")
    
    # create pandas series of the cumulative 'buy and hold reference'
    net_hold = pd.Series(np.zeros(len(joined_index)), index=joined_index)
    for bt in portfolio_backtest.backtests:
        frac = portfolio_backtest.split_dict[bt.strategy.symbol]
        s = (frac * starting_aum / bt.data["close"].iloc[0]) * pd.Series(list(bt.data["close"]), index=pd.Index(bt.data["datetime"]))
        s = s[~s.index.duplicated(keep='last')]
        s = s.reindex(joined_index, method="nearest")
        net_hold += s
    ax.plot(net_hold, label="hold(portfolio)", color="black")

    aum_df = pd.DataFrame()
    for bt in portfolio_backtest.backtests:
        s = pd.Series(list(bt.data["aum"]), index=pd.Index(bt.data["datetime"]))
        s = s[~s.index.duplicated(keep='last')]
        s = s.reindex(joined_index, method="nearest")
        aum_df[f"{bt.strategy.strategy_id}({bt.strategy.symbol})"] = s

    aum_df["NetStrategy"] = aum_df.sum(axis=1)
    ax.plot(aum_df["NetStrategy"], label="Strategy(portfolio)", color="blue")
    
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    for label in ax.get_xticklabels(which='major'):
        label.set(rotation=20, horizontalalignment='right')

    ax.legend(loc="best", ncols=2)
    fig.tight_layout()

    fig2, ax2 = plt.subplots(sharex=ax, figsize=figsize)
    ax2.set_ylabel("value [$]")
    # plot Strategy AUM for each asset
    for bt in portfolio_backtest.backtests:
        ax2.plot(bt.data["datetime"], bt.data["aum"], label=f"Strategy({bt.strategy.symbol})")
    
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    for label in ax2.get_xticklabels(which='major'):
        label.set(rotation=20, horizontalalignment='right')
    
    ax2.legend(loc="best", ncols=2)
    fig2.tight_layout()

    return fig, ax, fig2, ax2
