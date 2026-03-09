import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import numpy as np

def plot_candles(data, ax=None, high_low_linecolor='black', positive_color='lime', negative_color='red'):
    """
    Plot OHLCV data as candlesticks

    Parameters:
        data (pd.DataFrame): DataFrame containing 'datetime', 'open', 'high', 'low', 'close', and 'volume' columns.
        ax (matplotlib.axes.Axes, optional): Axes to plot on. If None, a new figure and axes will be created.
    """

    # whereas mplfinance creates unique mpl artist objects for each candle, slowing down rendering,
    # This create a single line artist for the high/low range, positive bars, and negative bars
    # The data is repeated and then masked in such a way that the lines appear as candles

    if ax is None:
        fig, ax = plt.subplots()
    else:
        fig = ax.get_figure()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    for label in ax.get_xticklabels(which='major'):
        label.set(rotation=20, horizontalalignment='right')

    # Convert datetimes to matplotlib date numbers
    date_nums = mdates.date2num(data['datetime'].values)

    repeated_datetimes = np.empty(3 * len(data))
    repeated_datetimes[0::3] = date_nums
    repeated_datetimes[1::3] = date_nums
    repeated_datetimes[2::3] = date_nums

    # Create an array high_low: [high0, high0, low0, high1, high1, low1, ...]
    high_low = np.empty(3 * len(data))
    high_low[0::3] = data['high'].values
    high_low[1::3] = data['high'].values
    high_low[2::3] = data['low'].values

    mask = np.empty(3 * len(data), dtype=bool)
    mask[0::3] = True
    mask[1::3] = False
    mask[2::3] = False

    high_low_ma = np.ma.masked_array(high_low, mask=mask)
    dates_ma = np.ma.masked_array(repeated_datetimes, mask=mask)
    high_low_line, = ax.plot(dates_ma, high_low_ma, color=high_low_linecolor, linewidth=1, solid_capstyle='butt')

    # Positive bars
    positive_bars = data[data['close'] >= data['open']]
    pos_date_nums = mdates.date2num(positive_bars['datetime'].values)
    pos_bars = np.empty(3 * len(positive_bars))
    pos_bars[0::3] = positive_bars['open'].values
    pos_bars[1::3] = positive_bars['open'].values
    pos_bars[2::3] = positive_bars['close'].values

    pos_dates = np.empty(3 * len(positive_bars))
    pos_dates[0::3] = pos_date_nums
    pos_dates[1::3] = pos_date_nums
    pos_dates[2::3] = pos_date_nums

    pos_mask = np.empty(3 * len(positive_bars), dtype=bool)
    pos_mask[0::3] = True
    pos_mask[1::3] = False
    pos_mask[2::3] = False

    pos_bars_ma = np.ma.masked_array(pos_bars, mask=pos_mask)
    pos_dates_ma = np.ma.masked_array(pos_dates, mask=pos_mask)
    # ax.plot(pos_dates_ma, pos_bars_ma, color=positive_color, linewidth=3)

    # Negative bars
    negative_bars = data[data['close'] < data['open']]
    neg_date_nums = mdates.date2num(negative_bars['datetime'].values)
    neg_bars = np.empty(3 * len(negative_bars))
    neg_bars[0::3] = negative_bars['open'].values
    neg_bars[1::3] = negative_bars['open'].values
    neg_bars[2::3] = negative_bars['close'].values

    neg_dates = np.empty(3 * len(negative_bars))
    neg_dates[0::3] = neg_date_nums
    neg_dates[1::3] = neg_date_nums
    neg_dates[2::3] = neg_date_nums
    neg_mask = np.empty(3 * len(negative_bars), dtype=bool)
    neg_mask[0::3] = True
    neg_mask[1::3] = False
    neg_mask[2::3] = False

    neg_bars_ma = np.ma.masked_array(neg_bars, mask=neg_mask)
    neg_dates_ma = np.ma.masked_array(neg_dates, mask=neg_mask)
    # ax.plot(neg_dates_ma, neg_bars_ma, color=negative_color, linewidth=3)

    # Calculate appropriate bar width and line width based on date range and number of datapoints
    date_nums_all = mdates.date2num(data['datetime'].values)
    data_granularity = np.min(np.diff(np.sort(date_nums_all)))

    # Store line objects 
    pos_line = ax.plot(pos_dates_ma, pos_bars_ma, color=positive_color, alpha=0.9, linewidth=1, solid_capstyle='butt')[0]
    neg_line = ax.plot(neg_dates_ma, neg_bars_ma, color=negative_color, alpha=0.9, linewidth=1, solid_capstyle='butt')[0]

    # # Get position of main axes in figure coordinates
    # main_pos = ax.get_position()

    # overlay_pos = [
    #     main_pos.x0,
    #     main_pos.y0,
    #     (main_pos.x1 - main_pos.x0), 
    #     (main_pos.y0 + main_pos.height * 0.1)
    # ]

    ## 19/02/2026 - Removing volume bars because its too difficult to get them to scale and position correctly across zoom levels 

    # ax_vol = fig.add_axes(overlay_pos, sharex=ax, frameon=False)
    # ax_vol.set_facecolor('none')
    # ax_vol.tick_params(axis='x', which='both', bottom=False, top=False, labelbottom=False)
    # ax_vol.tick_params(axis='y', which='both', right=True, left=False, labelright=False, labelleft=False)
    # # ax_vol.tick_params(axis='y', labelright=True, labelleft=False)
    # # ax_vol.yaxis.set_label_position('right')
    # # ax_vol.yaxis.tick_right()
    
    # # Disable navigation on volume axes so clicks pass through to main axes
    # ax_vol.set_navigate(False)

    # # ax_vol.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    # bar_width = data_granularity * 0.8
    # ax_vol.bar(pos_date_nums, positive_bars['volume'].values, width=bar_width, color=positive_color, alpha=0.5, zorder=-1)
    # ax_vol.bar(neg_date_nums, negative_bars['volume'].values, width=bar_width, color=negative_color, alpha=0.5, zorder=-1)
    
    # fig.tight_layout()

    # --------------------------------------------------------------------------
    # Graph dynamics to keep candles, and volume bars reasonably sized
    
    # Calculate bar resolution
    bar_res = np.min(np.diff(data['datetime'].values))
    print("bar_res: ", bar_res)

    # Function to update linewidth based on zoom level
    def update_linewidth(event=None, debug=False):
        # Get current visible data range
        xlim = ax.get_xlim()
        if debug:
            print("xlim: ", xlim)
            print("mdates(xlim): ", mdates.num2date(xlim))

        date_width = mdates.num2date(xlim[1]) - mdates.num2date(xlim[0])
        if debug:
            print("date_width: ", date_width)
            print("type(date_width): ", type(date_width))
            print("type(bar_res): ", type(bar_res))

        # Convert both date_width and bar_res to seconds for division
        date_width_seconds = date_width.total_seconds()
        bar_res_seconds = bar_res / np.timedelta64(1, 's')
        n_bars = date_width_seconds / bar_res_seconds
        if debug:
            print("n_bars that can fit in view: ", n_bars)

        fig_width = fig.get_figwidth()
        ax_width = ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted()).width
        typographic_points_width = ax_width * 72  # convert to typographic points (1 inch = 72 points)
        if debug:
            print(f"Figure width in inches: {fig_width}")
            print("Axes width in inches:", {ax_width})
            print(f"Calculated typographic_points_width: {typographic_points_width}")
        
        unit_width = typographic_points_width / n_bars
        bar_linewidth = unit_width * 0.8
        highlow_linewidth = unit_width * 0.3
        if debug:
            print(f"Calculated unit_width: {unit_width}")
            print(f"Calculated bar_linewidth: {bar_linewidth}, highlow_linewidth: {highlow_linewidth}")
        
        pos_line.set_linewidth(bar_linewidth)
        neg_line.set_linewidth(bar_linewidth)
        high_low_line.set_linewidth(highlow_linewidth)
        ax.figure.canvas.draw_idle()
    # Initial call to set line widths
    update_linewidth()

    # # Update volume axes position to stay aligned with main axes
    # def update_ax_vol_position(event=None):
    #     main_pos = ax.get_position()
    #     overlay_pos = [
    #         main_pos.x0,
    #         main_pos.y0,
    #         (main_pos.x1 - main_pos.x0),
    #         (main_pos.y0 + main_pos.height * 0.1)
    #     ]
    #     ax_vol.set_position(overlay_pos)

    #     # update volume axes y-limits to fit data in current xlim
    #     start_date = mdates.num2date(ax.get_xlim()[0])
    #     end_date = mdates.num2date(ax.get_xlim()[1])

    #     # Ensure data["datetime"] is a DatetimeIndex or Series of datetime64[ns]
    #     # Convert start_date and end_date to numpy.datetime64 for comparison
    #     start_dt64 = np.datetime64(start_date)
    #     end_dt64 = np.datetime64(end_date)

    #     mask = (data["datetime"].values >= start_dt64) & (data["datetime"].values <= end_dt64)
    #     if np.any(mask):
    #         max_vol = data["volume"].values[mask].max()
    #         ax_vol.set_ylim(0, max_vol)
    #     else:
    #         ax_vol.set_ylim(0, 1)

    # Initial position set
    # update_ax_vol_position()

    # Connect to resize and draw events
    fig.canvas.mpl_connect('resize_event', update_linewidth)
    # fig.canvas.mpl_connect('resize_event', update_ax_vol_position)
    ax.callbacks.connect('xlim_changed', lambda ax: update_linewidth())
    # ax.callbacks.connect('xlim_changed', lambda ax: update_ax_vol_position())
    # fig.canvas.mpl_connect('draw_event', update_ax_vol_position)
    # fig.canvas.mpl_connect('draw_event', update_linewidth)

    # --- Force a draw and manual update after layout/constrained_layout ---
    fig.canvas.draw()
    # update_ax_vol_position()

    # # --- Force a draw to ensure correct initial sizing after layout/constrained_layout ---
    # fig.canvas.draw_idle()

def plot_volume(data, ax=None, positive_color='lime', negative_color='red'):
    """
    Plot volume bars for OHLCV data

    Parameters:
        data (pd.DataFrame): DataFrame containing 'datetime', 'open', 'high', 'low', 'close', and 'volume' columns.
        ax (matplotlib.axes.Axes, optional): Axes to plot on. If None, a new figure and axes will be created.
    """
    if ax is None:
        fig, ax = plt.subplots()
    else:
        fig = ax.get_figure()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    for label in ax.get_xticklabels(which='major'):
        label.set(rotation=20, horizontalalignment='right')
    
    # Convert datetimes to matplotlib date numbers
    date_nums = mdates.date2num(data['datetime'].values)

    positive_bars = data[data['close'] >= data['open']]
    negative_bars = data[data['close'] < data['open']]

    bar_width = np.min(np.diff(date_nums)) * 0.8

    ax.bar(mdates.date2num(positive_bars['datetime'].values), positive_bars['volume'].values, width=bar_width, color=positive_color, alpha=1)
    ax.bar(mdates.date2num(negative_bars['datetime'].values), negative_bars['volume'].values, width=bar_width, color=negative_color, alpha=1)


if __name__ == "__main__":
    import pandas as pd
    from boatwright.Data.OHLCV.Historical.PolygonCollector import PolygonCollector
    from datetime import datetime

    # Example data
    data = PolygonCollector().collect('AAPL', datetime(2024, 1, 1), datetime(2025, 2, 1), granularity='HOUR')
    print(data)

    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    ax.plot(data["datetime"], data["open"], alpha= 0.5, label='Open')
    ax.plot(data["datetime"], data["high"], alpha= 0.5, label='High')
    ax.plot(data["datetime"], data["low"], alpha= 0.5, label='Low')
    ax.plot(data["datetime"], data["close"], alpha= 0.5, label='Close')
    plot_candles(data, ax=ax)
    ax.legend(loc='upper left')

    fig = plt.figure(figsize=(8, 5), layout="constrained")
    ax = fig.add_subplot(sharex=ax)
    plot_volume(data, ax=ax)
    ax.set_ylabel(f"volume")
    plt.show()



