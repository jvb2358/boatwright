import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

def plot_candles_and_volume(data, ax=None, high_low_linecolor='black', positive_color='lime', negative_color='red'):
    """
    Plot OHLCV data as candlesticks and volume bars.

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
    pos_line = ax.plot(pos_dates_ma, pos_bars_ma, color=positive_color, alpha=0.7, linewidth=1, solid_capstyle='butt')[0]
    neg_line = ax.plot(neg_dates_ma, neg_bars_ma, color=negative_color, alpha=0.7, linewidth=1, solid_capstyle='butt')[0]

    # Get position of main axes in figure coordinates
    main_pos = ax.get_position()  # returns a Bbox
    overlay_pos = [
        main_pos.x0,  # same left
        main_pos.y0,  # bottom = top 1/5 of main axes
        (main_pos.x1-main_pos.x0),  # same width
        (main_pos.y0 + main_pos.height * 0.1)  # top = bottom + height/5
    ]

    ax_vol = fig.add_axes(overlay_pos, sharex=ax, frameon=False)
    ax_vol.set_facecolor('none')
    ax_vol.tick_params(axis='x', which='both', bottom=False, top=False, labelbottom=False)
    ax_vol.tick_params(axis='y', labelright=True, labelleft=False)
    ax_vol.yaxis.set_label_position('right')
    ax_vol.yaxis.tick_right()
    
    # Disable navigation on volume axes so clicks pass through to main axes
    ax_vol.set_navigate(False)

    # ax_vol.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
    bar_width = data_granularity * 0.8
    ax_vol.bar(pos_date_nums, positive_bars['volume'].values, width=bar_width, color=positive_color, alpha=0.3, zorder=-1)
    ax_vol.bar(neg_date_nums, negative_bars['volume'].values, width=bar_width, color=negative_color, alpha=0.3, zorder=-1)
    
    # --------------------------------------------------------------------------
    # Graph dynamics to keep candles, and volume bars reasonably sized

    # Function to update linewidth based on zoom level
    def update_linewidth(event=None):
        # Get current visible data range
        xlim = ax.get_xlim()
        
        # Find visible data points
        visible_mask = (date_nums >= xlim[0]) & (date_nums <= xlim[1])
        visible_dates = date_nums[visible_mask]
        
        if len(visible_dates) > 1:
            # Calculate minimum spacing between consecutive visible points
            visible_spacing = np.min(np.diff(np.sort(visible_dates)))
            
            # Convert spacing from data units to points
            # Get the axis extent in data units and points
            axis_width_data = xlim[1] - xlim[0]
            bbox = ax.get_window_extent()
            axis_width_points = bbox.width
            
            # Convert data spacing to points
            spacing_points = (visible_spacing / axis_width_data) * axis_width_points
            
            # Set linewidth to be a fraction of the spacing in points
            # Use 60% of spacing to prevent overlap
            bar_linewidth = max(min(spacing_points * 0.6, 50), 0.5)
            highlow_linewidth = max(bar_linewidth * 0.1, 0.1)
        else:
            # Fallback values
            bar_linewidth = 2.0
            highlow_linewidth = 0.4
        
        pos_line.set_linewidth(bar_linewidth)
        neg_line.set_linewidth(bar_linewidth)
        high_low_line.set_linewidth(highlow_linewidth)
        ax.figure.canvas.draw_idle()
    
    # Connect to axis limit change events
    ax.callbacks.connect('xlim_changed', lambda ax: update_linewidth())
    
    # Force axis to autoscale to data, then call update_linewidth
    ax.relim()
    ax.autoscale()
    update_linewidth()

    fig.canvas.mpl_connect('resize_event', update_linewidth)

    # After creating ax_vol
    def update_ax_vol_position(event=None):
        main_pos = ax.get_position()
        overlay_pos = [
            main_pos.x0,
            main_pos.y0,
            (main_pos.x1-main_pos.x0),
            (main_pos.y0 + main_pos.height * 0.1)
        ]
        ax_vol.set_position(overlay_pos)

    # Initial position set
    update_ax_vol_position()

    # Connect to resize event
    fig.canvas.mpl_connect('resize_event', update_ax_vol_position)


if __name__ == "__main__":
    import pandas as pd
    from boatwright.Data.Collection.Historical.PolygonCollector import PolygonCollector
    from datetime import datetime

    # Example data
    data = PolygonCollector().collect('AAPL', datetime(2024, 1, 1), datetime(2025, 2, 1), granularity='HOUR')
    print(data)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(data["datetime"], data["open"], alpha= 0.5, label='Open')
    ax.plot(data["datetime"], data["high"], alpha= 0.5, label='High')
    ax.plot(data["datetime"], data["low"], alpha= 0.5, label='Low')
    ax.plot(data["datetime"], data["close"], alpha= 0.5, label='Close')
    plot_candles_and_volume(data, ax=ax)
    ax.legend(loc='upper left')
    plt.tight_layout()
    plt.show()
    plot_candles_and_volume(data, ax=ax)
    ax.legend(loc='upper left')
    plt.tight_layout()
    plt.show()

