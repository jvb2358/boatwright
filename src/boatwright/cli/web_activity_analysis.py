from ..Data.GoogleTrends import get_google_search_volume
from ..Data.RedditActivity import RedditDataCollector
from ..Data.AlpacaNews import get_alpaca_news
from ..Data.OHLCV.Historical import *
from ..Visualization.candles_and_volume import plot_candles, plot_volume
from datetime import datetime
import pandas as pd
from ..config import config_data
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import matplotlib.dates as mdates


def web_activity_analysis(ticker:str, start_date:datetime, limit=1000, verbose:bool=False):
    """
    Analyze Google search volume and Reddit activity data for a given stock

    Parameters:
        ticker (str): Stock ticker symbol to analyze, if crypto currency, enter ticker as "BTC/USD"
        start_date (datetime): Start date for the analysis
        limit (int): Maximum number of Reddit/Alpaca submissions to fetch (default 1000)
        verbose (bool): Whether to print verbose output (default False)
    """

    if "/" in ticker: crypto=True 
    else: crypto=False

    source = config_data["DEFAULT_DATA_SOURCE"]
    
    api_key = config_data[source]["key"]
    secret_key = config_data[source]["secret"]
    if source == "ALPACA":
        collector = AlpacaPyCollector(api_key, secret_key, crypto=crypto)
    elif source == "COINBASE":
        collector = CoinbaseCollector(api_key, secret_key, crypto=crypto)
    elif source == "POLYGON":
        collector = PolygonCollector(api_key, crypto=crypto)

    if verbose: print(f"Analyzing web activity for {ticker} from {start_date}...")

    if datetime.now() - start_date >= pd.Timedelta(days=365): 
        reddit_time_filter = "year"
        granularity = "DAY"
    elif datetime.now() - start_date >= pd.Timedelta(days=30): 
        reddit_time_filter = "month"
        granularity = "DAY"
    elif datetime.now() - start_date >= pd.Timedelta(days=7): 
        reddit_time_filter = "week"
        granularity = "HOUR"
    else: 
        reddit_time_filter = "day"
        granularity = "HOUR"
    
    end_date = datetime.now()
    
    if verbose: print(f"Collecting OHLCV data from {start_date} to {end_date}...")
    candle_data = collector.collect(ticker, start_date, end_date, granularity)
    if verbose:
        print("Candle data collected:")
        print(candle_data)
    
    if crypto: ticker = ticker.split("/")[0] # get the "BTC" from "BTC/USD"
    if verbose: print(f"Collecting Google search volume data for {ticker}...")
    google_data = get_google_search_volume(ticker, start_date, end_date, verbose=True)
    if verbose:
        print("Google search volume data collected:")
        print(google_data)
    
    if verbose: print(f"Collecting Reddit activity data for {ticker}...")
    # reddit_data = get_reddit_activity(ticker, candle_data["datetime"], time_filter=reddit_time_filter, limit=reddit_limit, verbose=True)
    reddit_collector = RedditDataCollector()
    reddit_data = reddit_collector.multi_subreddit_activity(ticker, list_of_subreddits=None, time_filter="all", limit=limit, verbose=verbose)
    if verbose:
        print("Reddit data collected:")
        print(reddit_data)
    
    if verbose: print(f"Collecting Alpaca news data for {ticker}...")
    news_data = get_alpaca_news(ticker, start_date, end_date, sort="DESC", limit=limit, debug=verbose)
    if verbose:
        print("Alpaca news data collected:")
        print(news_data)
        print(type(news_data))
        print(news_data.head())
        print(news_data['created_at'])
        print(len(news_data))

    # ---------------------------------------------------------------
    # Plot Results
    # ---------------------------------------------------------------

    # fig, [ax_price, ax_google, ax_reddit, ax_news] = plt.subplots(4, 1, figsize=(10, 13), sharex=True)
    figsize = (8,5)
    fig_price, ax_price = plt.subplots(figsize=figsize, layout="constrained")

    # Price axis
    # ax_price.plot(candle_data['datetime'], candle_data['close'], color='black', linewidth=1, label='Close Price')
    plot_candles(candle_data, ax=ax_price)
    ax_price.set_ylabel(f"{ticker} Price ($)", color='black')
    ax_price.tick_params(axis='y', labelcolor='black')
    ax_price.legend(loc='upper left')
    ax_price.grid(True)
    plt.setp(ax_price.get_xticklabels(), visible=False)
    
    bar_widths = 0.9

    fig_volume, ax_volume = plt.subplots(figsize=figsize, layout="constrained")
    plot_volume(candle_data, ax=ax_volume)
    ax_volume.set_ylabel("Volume", color='black')
    ax_volume.tick_params(axis='y', labelcolor='black')
    ax_volume.grid(True)

    # Google search volume axis
    if google_data is not None:
        fig_google = plt.figure(figsize=figsize, layout="constrained")
        ax_google = fig_google.add_subplot(sharex=ax_price)

        # ax_google.bar(google_data['date'], google_data['search_volume'], width=bar_width, color='blue', alpha=0.7, label='Google Search Volume')
        ax_google.plot(google_data['date'], google_data['search_volume'], marker="o", color='blue', alpha=0.7, label='Google Search Volume')
        ax_google.set_ylabel("Google Search")
        # ax_google.set_yscale('log')
        ax_google.set_ylim(bottom=0)  # Set lower bound of y-axis
        ax_google.grid(True)
        plt.setp(ax_google.get_xticklabels(), visible=False)

    # Reddit activity axis
    if isinstance(reddit_data, dict):
        fig_reddit = plt.figure(figsize=figsize, layout="constrained")
        ax_reddit = fig_reddit.add_subplot(sharex=ax_price)
        reddit_data = reddit_data["net"] # just analyze the net activity across all subreddits searched
        if isinstance(reddit_data, pd.DataFrame) and not reddit_data.empty:
            ax_reddit.bar(reddit_data["date"], reddit_data['upvotes'], width=bar_widths, label='Upvotes', alpha=0.7, color='C1')
            ax_reddit.bar(reddit_data["date"], reddit_data['comments'], width=bar_widths, label='Comments', alpha=0.8, color='C0')
            ax_reddit.bar(reddit_data["date"], reddit_data['posts'], width=bar_widths, label='Posts', alpha=0.9, color='C2')
            ax_reddit.bar(reddit_data["date"], reddit_data['downvotes'], width=bar_widths, label='Downvotes', alpha=1.0, color='C3')
        ax_reddit.set_ylabel("Reddit Activity")
        ax_reddit.set_yscale('log')
        ax_reddit.set_ylim(bottom=0.5)  # Set lower bound of y-axis
        ax_reddit.legend(loc='upper left')
        ax_reddit.grid(True)
        ax_reddit.set_xlim((start_date, end_date))
        ax_reddit.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
        for label in ax_reddit.get_xticklabels(which='major'):
            label.set(rotation=20, horizontalalignment='right')

    # Alpaca news axis
    if isinstance(news_data, pd.DataFrame) and not news_data.empty:
        fig_news = plt.figure(figsize=figsize, layout="constrained")
        ax_news = fig_news.add_subplot(sharex=ax_price)

        ones_series = pd.Series([1] * len(news_data), index=news_data.index)
        ax_news.bar(news_data['created_at'], ones_series, width=bar_widths, alpha=0.7, color='gold')
        ax_news.set_ylabel("number of articles in Alpaca Newsfeed")
        # ax_news.set_yscale('log')
        ax_news.set_ylim(bottom=0)  # Set lower bound of y-axis
        # ax_news.legend(loc='upper left')
    else:
        ax_news.set_visible(False)  # Hide the news axis if no data is available

    plt.show()