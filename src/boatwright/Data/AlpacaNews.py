from alpaca.data.historical.news import NewsClient
from alpaca.data.requests import NewsRequest
from ..config import config_data
import pandas as pd
from datetime import datetime, timedelta


def get_alpaca_news(ticker: str, start_date: datetime, end_date: datetime, sort:str="DESC", limit:int=1000, api_key: str=None, api_secret: str=None , debug: bool = False):
    """
    Uses AlpacaPy to collect news data for a specific stock ticker over a date range from the Alpaca API news endpoint: https://docs.alpaca.markets/reference/news-3
    
    Parameters:
        ticker (str): Stock ticker symbol/s to search for, e.g. "AAPL" or "AAPL,GOOGL,MSFT"
        start_date (datetime): Start date for the search
        end_date (datetime): End date for the search
        sort (str): Sort the results by date ("ASC" or "DESC")
        limit (int): Maximum number of articles to return
        api_key (str): Alpaca API key (optional, will use config if not provided)
        api_secret (str): Alpaca API secret (optional, will use config if not provided
        debug (bool): Print debug messages

    Returns:
        pd.DataFrame: DataFrame with date and news columns
    """

    if debug:
        print(f"Collecting Alpaca news data for {ticker} from {start_date} to {end_date}")
    
    # Initialize Alpaca News Client
    client = NewsClient(
        api_key=api_key or config_data["ALPACA"]["key"],
        secret_key=api_secret or config_data["ALPACA"]["secret"]
    )
    
    # Fetch news data
    news_request = NewsRequest(
        symbol_or_symbols=ticker,
        start=start_date.strftime('%Y-%m-%d'),
        end=end_date.strftime('%Y-%m-%d'),
        sort=sort,
        limit=limit
    )

    news_data = client.get_news(news_request)
    
    return news_data.df