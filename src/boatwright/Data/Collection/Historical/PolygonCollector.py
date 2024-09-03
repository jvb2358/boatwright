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
        None
        #TODO
    def collect(self, symbol:str, start:datetime.date, end:datetime.date, granularity_unit:str="Minute", verbose: bool=False):
        None
        #TODO        

    """
    returns dataframe with columns: timestamp, open, low, high, close, volume

    :param symbol: e.g. "TSLA"
    :param start: collection start date
    :param end: collection end date
    :param granularity_unit: "MINUTE", "HOUR", or "DAY"
    :param verbose: boolean toggle for printing progress to terminal
    """

    #brake into date range chunks with respect to limit. 
    if self.debug:
        print("PolygonCollector.collect()")
        
    #TODO determine max number of candles
    time_chunks = self.make_time_chunks(start,end, granularity=granularity_unit, maxsize=1000)