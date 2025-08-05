from ..Data.RedditActivity import RedditDataCollector
import pandas as pd

def get_reddit_activity(ticker:str, datetime_series:pd.Series, subreddits:list=None, time_filter:str="all", limit:int=1000, verbose:bool=False, client_id:str=None, client_secret:str=None, user_agent:str=None):
    """
    Collect Reddit activity data for a specific stock ticker across multiple subreddits.

    Parameters:
        ticker: Stock ticker symbol to search for
        datetime_series: Series of datetime objects to align the data with
        subreddits: List of subreddit names to collect data from
        time_filter: Time filter for Reddit search: "all", "day", "hour", "month", "week", "year" (default 'all')
        limit: Maximum number of posts to retrieve per subreddit (default 1000)
        verbose: Print progress messages
    
    Returns:
        A dataframe containing Reddit activity data for the specified ticker and subreddits.
        The dataframe will have columns for date, upvotes, comments, posts, and downvotes.
        The index will be aligned with the provided datetime_series.
    """

    collector = RedditDataCollector(client_id, client_secret, user_agent)
    data = collector.multi_subreddit_activity(
        ticker, subreddits, time_filter=time_filter, limit=limit, verbose=verbose
    )
    if data is None:
        # Return a pd.Series of zeros with the same index as datetime_series
        return pd.Series(0, index=pd.to_datetime(datetime_series))
    
    if isinstance(datetime_series, pd.Series):
        dt_index = pd.to_datetime(datetime_series)
    else:
        dt_index = pd.to_datetime(datetime_series)
    # Set data index to datetime for alignment
    data = data['net']
    data.set_index('date', inplace=True)
    data.index = pd.to_datetime(data.index)
    # Reindex to match datetime_series, using forward fill for missing values
    data.reindex(dt_index, method='ffill')

    return data

