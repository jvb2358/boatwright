from boatwright.Strategy import Strategy
from boatwright.Screener import Screener
from boatwright.PortfolioBacktest import PortfolioBacktest
from boatwright.Brokers import BacktestBroker
from boatwright.Data.OHLCV.Historical import *
from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase
from boatwright.config import config_data
from boatwright.Visualization import plot_screener_table
from boatwright.Visualization.screener_table_plotly import (
    plot_screener_table_plotly,
    show_screener_table_plotly,
)
import matplotlib.pyplot as plt

def screen_stocks(strategy_file:str, universe:str, data_granularity:str="DAY", trade_period:int=1, verbose:bool=False):
    """
    boatwright command line interface for screening stocks based on a given strategy file and universe.

    Parameters:
    - strategy_file: path to the strategy file.
    - universe: csv file containing the universe of stocks to screen, or a comma separated list of stock tickers (e.g. "AAPL,MSFT,GOOG")
    - data_granularity: data granularity (e.g. DAY, HOUR, MINUTE)
    - trade_period: trade period for screening
    - verbose: boolean toggle to print out additional information during the screening process.
    """

    if universe.endswith(".csv"):
        universe = Screener.load_universe(universe)
    else:
        universe = [s.strip().upper() for s in universe.split(",")]
    
    strategy = Screener.load_strategies(strategy_file)
    
    screener = Screener(universe=universe, strategy=strategy, data_granularity=data_granularity, trade_period=trade_period, debug=verbose)
    screener.collect_data()
    screener.screen(verbose=verbose)

    # plot_screener_table(screener)
    # plt.show()

    fig = plot_screener_table_plotly(screener)
    show_screener_table_plotly(fig)
    