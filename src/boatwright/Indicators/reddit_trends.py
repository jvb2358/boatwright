import praw
from collections import defaultdict
import pandas as pd
import matplotlib.pyplot as plt
from boatwright.Data.Collection.Historical.PolygonCollector import PolygonCollector
from boatwright.Data.CSVdatabase import CSVdatabase
from datetime import datetime
from ..config import config_data


class RedditDataCollector():
    """
    A class to collect Reddit activity data related to a specific stock ticker.
    Uses PRAW (Python Reddit API Wrapper) to fetch posts and comments from specified subreddits.
    """
    def __init__(self, client_id:str=None, client_secret:str=None, user_agent:str=None):
        """ 
        Initialize the RedditDataCollector with PRAW client credentials.
        If credentials are not provided, it will use the defaults from config_data.
        """
        
        if client_id is None: client_id = config_data["REDDIT"]["client_id"]
        if client_secret is None: client_secret = config_data["REDDIT"]["client_secret"]
        if user_agent is None: user_agent = config_data["REDDIT"]["user_agent"]

        self.client_id = client_id
        self.client_secret = client_secret
        self.user_agent = user_agent
        self.reddit = praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)

    def subreddit_activity_timeseries(self, ticker:str, subreddit_name:str, time_filter:str="all", limit:int=1000, verbose:bool=False):
        assert time_filter in ["all", "day", "hour", "month", "week", "year"], "Invalid time filter specified."

        subreddit = self.reddit.subreddit(subreddit_name)

        # Use a dict to aggregate by date, then convert to DataFrame at the end
        data_dict = {}

        for submission in subreddit.search(ticker, sort="new", time_filter=time_filter, limit=limit):
            post_date = datetime.fromtimestamp(submission.created_utc).date()  # Get the date from the submission timestamp
            if post_date not in data_dict.keys():
                data_dict[post_date] = {'date': post_date, 'posts': 1, 'comments': submission.num_comments, 'upvotes': submission.ups, 'downvotes': submission.downs}
            else:
                data_dict[post_date]['posts'] += 1
                data_dict[post_date]['upvotes'] += submission.ups
                data_dict[post_date]['downvotes'] += submission.downs
                data_dict[post_date]['comments'] += submission.num_comments

            # More detailed comment analysis, but this proved to be slow, with limited value 

            # submission.comments.replace_more(limit=0)
            # for comment in submission.comments.list():
            #     if ticker in comment.body.upper():
            #         comment_date = datetime.utcfromtimestamp(comment.created_utc).date()
            #         if comment_date not in data_dict.keys():
            #             data_dict[comment_date] = {'date': comment_date, 'posts': 0, 'comments': 1, 'upvotes': comment.ups, 'downvotes': comment.downs}
            #         else:
            #             data_dict[comment_date]['comments'] += 1
            #             data_dict[comment_date]['upvotes'] += comment.ups
            #             data_dict[comment_date]['downvotes'] += comment.downs

        
        if not data_dict: return None

        # Convert dict to DataFrame
        data = pd.DataFrame(list(data_dict.values()))
        data = data.sort_values('date').reset_index(drop=True)
        return data

    def multi_subreddit_activity(self, ticker, list_of_subreddits, time_filter="all", limit=1000, verbose=False):
        assert time_filter in ["all", "day", "hour", "month", "week", "year"], "Invalid time filter specified."

        if list_of_subreddits is None:
            list_of_subreddits = [
                "wallstreetbets", 
                "pennystocks", 
                "TheRaceTo10Million", 
                "wallstreetbetsnew",
                "wallstreetbetselite", 
                "smallstreetbets",
                "RobinhoodPennyStocks",
                "valueinvesting",
                "PennyStocks",
                "investing",
                "StockMarket",
                "daytrading",
                "Shortsqueeze",
                "Wallstreetbetsnew",
                "10xPennyStocks",
            ]
        
        data = {}
        for subreddit_name in list_of_subreddits:
            print(f"Collecting data for subreddit: {subreddit_name}") if verbose else None
            dat = self.subreddit_activity_timeseries(ticker, subreddit_name, time_filter, limit, verbose)
            if dat is not None:
                data[subreddit_name] = dat
        if data == {}: return None

        # make a dataframe of the net reddit activity
        net_data = pd.DataFrame()
        for subreddit_name, subreddit_data in data.items():
            if not subreddit_data.empty:
                # Set date as index and drop the date column
                indexed_data = subreddit_data.set_index('date')
                
                if net_data.empty:
                    net_data = indexed_data.copy()
                else:
                    # Add dataframes together, filling missing values with 0
                    net_data = net_data.add(indexed_data, fill_value=0)
        
        # Reset index to get date back as a column
        if not net_data.empty:
            net_data = net_data.reset_index()
            net_data = net_data.sort_values('date').reset_index(drop=True)
        
        data["net"] = net_data
        
        return data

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

