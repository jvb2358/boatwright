import logging
from abc import ABC, abstractmethod
import datetime
import pandas as pd

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class Collector(ABC):
    """
    collects candlestick data from somewhere and saves it to the local database

    :param source: e.g. "ALPACA" or "COINBASE"
    :param debug: boolean toggle to print debugging information
    """

    def __init__(self, source:str, debug=False):
        self.source = source
        self.debug = debug
    
    @abstractmethod
    def collect(symbol:str, start:datetime.date, end:datetime.date, granularity:str="MINUTE"):
        """ 
        returns dataframe with columns: timestamp, open, low, high, close, volume
        """
        pass

    def make_time_chunks(self, start:datetime.datetime, end:datetime.datetime, max_size:int, granularity:str="MINUTE"):
        """
        breaks the date range into a set of smaller date ranges of max_size or smaller
        returns a list of start and end datetime objects

        :param start: start date
        :param end: end date
        :param max_size: chunk size, in number of bars
        :param granularity: "MINUTE", "HOUR", or "DAY"
        """
        if self.debug:
            print("Collector.make_time_chunks()")
        
        max_size = max_size-1
        timedelta = end - start
        
        granularity = granularity.upper()
        if granularity == "MINUTE":
            tchunk = datetime.timedelta(minutes=max_size)
            tstep = datetime.timedelta(minutes=1)
            total_time = timedelta.total_seconds() / 60
        if granularity == "HOUR":
            tchunk = datetime.timedelta(hours=max_size)
            tstep = datetime.timedelta(hours=1)
            total_time = timedelta.total_seconds() / (60*60)
        if granularity == "DAY":
            tchunk = datetime.timedelta(days=max_size)
            tstep = datetime.timedelta(days=1)
            total_time = timedelta.total_seconds() / (60*60*24)

        if total_time <= max_size:
            strudel.info(' Return list of length 1. because total_time <= max_size')
            return [{"start":start, "end":end}]
        
        date_ranges = [{"start":start, "end":start + tchunk}]

        next_start = date_ranges[-1]["end"] + tstep
        next_end = next_start + tchunk
        while date_ranges[-1]["end"] + tchunk <= end:
            date_ranges.append({"start":next_start, "end":next_end})
            next_start = date_ranges[-1]["end"] + tstep
            next_end = next_start + tchunk
        
        date_ranges.append({"start":next_start, "end":end})
        
        if self.debug:
            print(f"start: {start}, end:{end}")
            for d in date_ranges:
                print(d)
        
        strudel.info('Method "make_time_chunks" returns "date_ranges"')
        return date_ranges
    
    def fill_missing_data(self, data):
        """
        It is not uncommon to find missing bars of data from external sources. 
        This method fills missing rows of data with an approximation based on the bars on either side.
        """
        print("Caution: filling missing data from API")
        i=0
        while i < len(data.index)-1:
            timestamp = data.iloc[i]["timestamp"]
            next_timestamp = data.iloc[i+1]["timestamp"]
            if next_timestamp - timestamp != 60:
                new_row = {}
                new_row["timestamp"] = [data.iloc[i]["timestamp"] + 60]
                new_row["open"] = [data.iloc[i]["close"]]
                new_row["close"] = [data.iloc[i+1]["open"]]
                new_row["high"] = [max([data.iloc[i]["high"],data.iloc[i+1]["high"]])]
                new_row["low"] = [min([data.iloc[0]["low"],data.iloc[i+1]["low"]])]
                new_row["volume"] = [0.5*(data.iloc[i]["volume"] + data.iloc[i+1]["volume"])]
                new_row = pd.DataFrame.from_dict(new_row)

                data = pd.concat([data,new_row])
                data.sort_values(by=['timestamp'], inplace=True)
                data.reset_index(drop=True, inplace=True)
            else:
                i += 1
        strudel.info('Method "fill_missing_data" returns "data"')
        return data
