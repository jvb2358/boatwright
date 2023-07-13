from abc import ABC, abstractmethod
import datetime
from ...DatabaseInterface import DatabaseInterface
import pandas as pd

class Collector(ABC):
    """
    collects candlestick data from somewhere and saves it to the local database
    """

    def __init__(self, source:str, dir=None, debug=False):
        self.source = source
        self.DB = DatabaseInterface(source=source, dir=dir, debug=debug)
        self.debug = debug
    
    @abstractmethod
    def collect(symbol:str, start:datetime.date, end:datetime.date):
        """ 
        rerurn dataframe with columns: timestamp, open, low, high, close, volume
        """
        pass

    def make_time_chunks(self, start:datetime.datetime, end:datetime.datetime, max_size):
        """
        breaks the date range into a set of smaller date ranges of max_size or smaller
        returns a list of start and end datetime objects, 
        """
        if self.debug:
            print("Collector.make_time_chunks()")

        timedelta = end - start
        total_minutes = timedelta.total_seconds() / 60
        if total_minutes <= max_size:
            return [{"start":start, "end":end}]
        
        date_ranges = [{"start":start, "end":start + datetime.timedelta(minutes=max_size-1)}]

        next_start = date_ranges[-1]["end"] + datetime.timedelta(minutes=1)
        next_end = next_start + datetime.timedelta(minutes=max_size-1)
        while date_ranges[-1]["end"] + datetime.timedelta(minutes=max_size-1) <= end:
            date_ranges.append({"start":next_start, "end":next_end})
            next_start = date_ranges[-1]["end"] + datetime.timedelta(minutes=1)
            next_end = next_start + datetime.timedelta(minutes=max_size-1)
        
        date_ranges.append({"start":next_start, "end":end})
        
        if self.debug:
            print(f"start: {start}, end:{end}")
            for d in date_ranges:
                print(d)
        
        return date_ranges
    
    def fill_missing_data(self, data):
        """
        so not to point fingers, but coinbase will return data with gaps of candle data missing. 
        This function fills those gaps. with "best guess" for that data based on the previous and next data.
        possible bug if the data that is missing is the first or last timestamp... 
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
        return data
