#Imports
from .Collector import Collector
from ....config import config_data
import datetime
from polygon import RESTClient
import pandas as pd
import time


class PolygonCollector(Collector):
    """
    Collects historical data via Polygon API

    :param debug: boolean toggle to print debugging information to the terminal
    :param key: Polygon API key, defaults to key specified in config.json
    :param secret_key: Polygon API secret key, defaults to secret key specified in config.json 
    """
    def __init__(self, debug:bool=False, key:str=None, secret_key:str=None):
        super().__init__(source="POLYGON", debug=debug)
        # load from auth_keys
        if key is None: key = config_data["POLYGON"]["key"]
        self.client = RESTClient(key)  # POLYGON_API_KEY environment variable is used
        None
        #TODO
    
    
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="Minute", verbose: bool=False):

        if self.debug:
            print("PolygonCollector.collect()")

        aggs = []
        for a in self.client.list_aggs(
            symbol, 
            1, # idk what this is
            granularity_unit, # make sure the granularity gets reformated for polygon 
            start, #convert datetime object to correct string format
            end, #convert datetime object to correct string format
            limit=50000, # make sure the limit makes for the request
        ):
            aggs.append(a)
        # Iterate over each agg object in the aggs list
        data = []
        for agg in aggs:
            # Extract the required attributes from each agg object
            row = [agg.open, agg.high, agg.low, agg.close, agg.volume]
            data.append(row)

        # Create a DataFrame from the data list
        df = pd.DataFrame(data, columns=['open', 'high', 'low', 'close', 'volume'])

        # Print the DataFrame
        # print(df)
        return data            

    """
    returns dataframe with columns: timestamp, open, low, high, close, volume

    :param symbol: e.g. "TSLA"
    :param start: collection start date
    :param end: collection end date
    :param granularity_unit: "MINUTE", "HOUR", or "DAY"
    :param verbose: boolean toggle for printing progress to terminal
    """

    #brake into date range chunks with respect to limit. 
    
        
    #TODO determine max number of candles
    # time_chunks = self.make_time_chunks(start,end, granularity=granularity_unit, maxsize=1000)