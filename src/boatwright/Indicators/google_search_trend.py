from ..Data.GoogleTrends import get_google_search_volume
import pandas as pd

def google_search_volume(ticker, datetime_series, geo='US', verbose=False):
    """
    Get Google search volume for a ticker over a specified date range.
    
    Parameters:
        ticker (str): Stock ticker symbol to search for
        datetime_series (pd.Series): datetime series of candle bar data
        geo (str): Geographic location (default 'US')
        verbose (bool): Print progress messages
    
    Returns:
        pd.Series: Series of search volume data, preserving shape of given datetime_series
    """

    # Convert dates to strings if they're datetime objects
    start_date = datetime_series.iloc[0].strftime('%Y-%m-%d')
    end_date = datetime_series.iloc[-1].strftime('%Y-%m-%d')

    data = get_google_search_volume(ticker, start_date, end_date, geo=geo, verbose=verbose)

    # Reindex to match datetime_series, filling missing values with NaN
    # Assume datetime_series is a pd.Series or pd.DatetimeIndex
    if isinstance(datetime_series, pd.Series):
        dt_index = pd.to_datetime(datetime_series)
    else:
        dt_index = pd.to_datetime(datetime_series)
    # Set data index to datetime for alignment
    data.set_index('date', inplace=True)
    data.index = pd.to_datetime(data.index)
    # Reindex to match datetime_series, using forward fill for missing values
    search_volume_series = data['search_volume'].reindex(dt_index, method='ffill')
    search_volume_series.index = datetime_series  # preserve original index