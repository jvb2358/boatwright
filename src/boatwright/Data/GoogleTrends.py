from pytrends.request import TrendReq
import pandas as pd
from datetime import datetime

def get_google_search_volume(ticker:str, start_date:datetime, end_date:datetime, geo='US', verbose=False):
    """
    Get Google search volume for a ticker over a specified date range.
    
    Parameters:
        ticker (str): Stock ticker symbol to search for
        start_date (datetime): Start date for the search
        end_date (datetime): End date for the search
        geo (str): Geographic location (default 'US')
        verbose (bool): Print progress messages
    
    Returns:
        pd.DataFrame: dataframe with date and search volume columns
    """
    
    print(f"Collecting Google search data for {ticker} from {start_date} to {end_date}") if verbose else None
    
    # Initialize pytrends
    pytrends = TrendReq(hl='en-US', tz=360)
    
    try:
        # Convert start_date and end_date to string if they are datetime objects
        if isinstance(start_date, (datetime, pd.Timestamp)):
            start_date_str = start_date.strftime('%Y-%m-%d')
        else:
            start_date_str = str(start_date)
        if isinstance(end_date, (datetime, pd.Timestamp)):
            end_date_str = end_date.strftime('%Y-%m-%d')
        else:
            end_date_str = str(end_date)

        # Build payload
        pytrends.build_payload([ticker], cat=0, timeframe=f'{start_date_str} {end_date_str}', geo=geo, gprop='')
        
        # Get interest over time
        data = pytrends.interest_over_time()
        # data = pytrends.get_historical_interest(
        #     [ticker], 
        #     year_start=str(start_date.year), 
        #     month_start=str(start_date.month), 
        #     day_start=str(start_date.day), 
        #     hour_start=str(start_date.hour), 
        #     year_end=str(end_date.year), 
        #     month_end=str(end_date.month), 
        #     day_end=str(end_date.day), 
        #     hour_end=str(end_date.hour), 
        #     cat=0, geo='', gprop='', sleep=60
        # )
        if data.empty:
            print(f"No search data found for {ticker}") if verbose else None
            return None
        # Reset index to get date as column
        data = data.reset_index()
        data = data.rename(columns={'date': 'date', ticker: 'search_volume'})
        data = data[['date', 'search_volume']]
        print(f"Collected {len(data)} data points") if verbose else None

        return data

    except Exception as e:
        if "429" in str(e):
            print("Google Trends API rate limit exceeded (HTTP 429). Please wait before making more requests.") if verbose else None
        else:
            print(f"Error collecting Google Trends data: {e}") if verbose else None
        return None