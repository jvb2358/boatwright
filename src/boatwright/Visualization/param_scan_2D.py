from ..Optimizations.ParameterScan import ParameterScan
from ..Backtest import Backtest
from ..PerformanceMetrics.PerformanceMetric import PerformanceMetric
import datetime as dt
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.colors as colors
import matplotlib.cm as cm
import mplcursors
import json

def param_scan_2D(parameter_scan: ParameterScan, metric_x: PerformanceMetric, metric_y: PerformanceMetric):
    """
    Plots a scatter plot of two performance metrics for each backtest in a ParameterScan.

    :param parameter_scan: boatwright.ParameterScan object
    :param metric_x: function that takes a backtest and returns a float (x-axis)
    :param metric_y: function that takes a backtest and returns a float (y-axis)
    """
    x_vals = []
    y_vals = []
    labels = []
    for bt in parameter_scan.backtests:
        x = metric_x.calculate(bt)
        y = metric_y.calculate(bt)
        x_vals.append(x)
        y_vals.append(y)
        # Format bt.strategy.p as multi-line string for hover
        labels.append("\n".join(f"{k}: {v}" for k, v in bt.strategy.p.items()))

    fig, ax = plt.subplots()
    scatter = ax.scatter(x_vals, y_vals)

    # Add hover tooltips for parameter sets
    cursor = mplcursors.cursor(scatter, hover=True)
    @cursor.connect("add")
    def on_add(sel):
        sel.annotation.set_text(labels[sel.index])

    ax.set_xlabel(metric_x.label)
    ax.set_ylabel(metric_y.label)
    ax.set_title(f"Parameter Scan: {metric_x.label} vs {metric_y.label}")
    plt.tight_layout()
    return fig, ax
