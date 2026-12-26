from ..Backtest import Backtest
from .candles_and_volume import plot_candles, plot_volume
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def _signal_series(backtest, dates):
    """Resolve the configured lines before opening any figures."""
    plot_info = backtest.strategy.plot_info() or {}
    for key, info in plot_info.items():
        options = info.copy()
        axis_id = options.pop("ax_id", key)
        if isinstance(key, tuple):
            if len(key) != 2:
                raise ValueError(f"Expected a (frame, column) plot key, got {key!r}")
            frame_key, column = key
            frames = getattr(backtest, "signal_frames", {})
            if frame_key not in frames:
                raise KeyError(f"Unknown frame {frame_key!r} for plot series {key!r}")
            frame = frames[frame_key]
            if column not in frame.columns:
                raise KeyError(f"Unknown column {column!r} for plot series {key!r}")
            times = frame["available_at"]
            steps = backtest.data["datetime"]
            in_window = times.between(steps.iloc[0], steps.iloc[-1])
            x = mdates.date2num(times[in_window])
            y = frame.loc[in_window, column]
            options.setdefault("label", f"{frame_key} {column}")
        else:
            if key not in backtest.data:
                continue
            x, y = dates, backtest.data[key]
            options.setdefault("label", key)
        yield axis_id, x, y, options


def plot_backtest(backtest:Backtest, figsize=(10,4), candles:bool=True):
    """
    plots the results of a backtest, including AUM over time, asset amounts, price and buy/sell markers, volume, and any additional signals specified by strategy.plot_info()
    
    :param backtest: the backtest object to plot
    :param figsize: the size of the figure to plot. Default is (10,4)
    :param candles: whether to plot candles or just a line plot for price. Default is True

    """
    
    dates = mdates.date2num(backtest.data["datetime"])
    signals = list(_signal_series(backtest, dates))
    figs = {}
    axs = {}

    # AUM and buy/hold reference
    try:
        fig, ax = plt.subplots(figsize=figsize)
        figs["aum"] = fig
        axs["aum"] = ax
        
        ax.plot(dates, backtest.data["aum"], label="aum", color="blue")
        buy_and_hold = (backtest.broker.starting_aum / backtest.data["close"].iloc[0]) * backtest.data["close"]
        ax.plot(dates, buy_and_hold, label="buy & hold", color="black")
        ax.set_ylabel(backtest.broker.quote_symbol)
        ax.legend(loc="best")
    except:
        pass

    # Assets
    try:
        fig = plt.figure(figsize=figsize)
        ax = fig.add_subplot(sharex=axs["aum"])
        figs["assets"] = fig
        axs["assets"] = ax
        quote_fraction = backtest.data["quote_amount"] / backtest.data["aum"]
        base_fraction = backtest.data["base_amount"] * backtest.data["close"] / backtest.data["aum"]
        ax.plot(dates, quote_fraction, color="black", label=backtest.strategy.broker.quote_symbol)
        ax.plot(dates, base_fraction, color="blue", label=backtest.strategy.symbol)
        ax.set_ylabel("fraction")
        ax.legend(loc="best")
    except:
        pass

    # Price, i.e. candles
    try:
        fig = plt.figure(figsize=figsize)
        ax = fig.add_subplot(sharex=axs["aum"])
        figs["price"] = fig
        axs["price"] = ax
        if candles: plot_candles(backtest.data, ax=ax)
        else: ax.plot(dates, backtest.data["close"], label=backtest.strategy.symbol, color="black")
        ax.set_ylabel(f"{backtest.strategy.symbol} [{backtest.broker.quote_symbol}]")
    except:
        pass

    # buy / sells markers
    try:
        buy_orders = [o for o in backtest.broker.orders["FILLED"].values() if o.side=="BUY" and (o.type == "MARKET" or o.type == "LIMIT")]
        buy_dates = mdates.date2num([order.time_closed for order in buy_orders])
        buy_prices = [order.info["avg_price"] for order in buy_orders]
        ax.scatter(buy_dates, buy_prices, color="lime", edgecolors="black", marker="^", label="buy", zorder=5, alpha=0.75)

        sell_orders = [o for o in backtest.broker.orders["FILLED"].values() if o.side=="SELL" and (o.type == "MARKET" or o.type == "LIMIT")]
        sell_dates = mdates.date2num([order.time_closed for order in sell_orders])
        sell_prices = [order.info["avg_price"] for order in sell_orders]
        ax.scatter(sell_dates, sell_prices, color="red", edgecolors="black", marker="v", label="sell", zorder=5, alpha=0.75)
        ax.legend(loc="upper left")
    except:
        pass

    # Volume
    try:
        fig = plt.figure(figsize=figsize)
        ax = fig.add_subplot(sharex=axs["aum"])
        figs["volume"] = fig
        axs["volume"] = ax
        plot_volume(backtest.data, ax=ax)
        ax.set_ylabel(f"volume")
    except:
        pass

    # plot any additional signals as specified by strategy.plot_info()
    for axis_id, x, y, options in signals:
        if axis_id not in axs:
            fig = plt.figure(figsize=figsize)
            axs[axis_id] = fig.add_subplot(sharex=axs["aum"])
            figs[axis_id] = fig
        ax = axs[axis_id]
        ax.plot(x, y, **options)
        ax.legend(loc="upper left")

    # make the dates axes pretty
    for a in axs.values():
        a.grid(True)
        a.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
        for label in a.get_xticklabels(which='major'):
            label.set(rotation=20, horizontalalignment='right')
    
    for f in figs.values():
        f.tight_layout()
    
    return figs, axs
