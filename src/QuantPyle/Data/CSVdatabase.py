import numpy as np
import datetime
from dateutil.relativedelta import relativedelta
from datetime import timedelta
import pandas as pd
import json
import os
import warnings
from tqdm import tqdm
from ..config import config_data


class CSVdatabase():
    """
    Read and write candles (OHLCV) data to and from .csv files.

    :param source: e.g. COINBASE, ALPACA, YAHOO, etc
    :param dir: directory path, defaults to location specified in config.json "DATA_DIR"
    :param debug: boolean toggle for printing debugging information

    .. note::
        Candle Database Structure:

        - SOURCE
            - SYMBOL
                - YEAR
                    - MONTH
                        - data.csv
                        - DAY
                            - data.csv
                            - HOUR
                                - data.csv
    """

    def __init__(self, source:str, dir:str=None, debug:bool=False):
        self.source = source
        if dir is None: dir = config_data["DATA_DIR"]
        self.dir = dir
        self.debug = debug

    def save(self, symbol:str, data:pd.DataFrame, granularity_unit:str, verbose:bool=False):
        """
        save data to .csv

        :param symbol: i.e BTC or AAPL
        :param data: timestamp, datetime, open, high, low, close, volume data
        :param granularity: either "MINUTE", "HOUR", "DAY"
        :param verbose: boolean toggle to print progress to terminal
        """
        if self.debug:
            print("CSVdatabase.save()")
            print(data)
        
        data = data.sort_values(by='datetime', ignore_index=True)

        if granularity_unit == "MINUTE": level="hour"
        elif granularity_unit == "HOUR": level="day"
        elif granularity_unit == "DAY": level="month"

        chunks = self.make_date_chunks(data, granularity_unit)
        if verbose: 
            print("saving data to CSV database")
            chunks = tqdm(chunks)
        for chunk in chunks:
            self.write(symbol, chunk, level)
    
    def make_date_chunks(self, data:pd.DataFrame, granularity_unit:str):
        """
        takes a dataframe, and returns a list of dataframes, where each is a chunk of data with respect to the granularity_unit

        :param data: data to be chunked
        :param granularity_unit: "MINUTE", "HOUR", or "DAY"
        """
        granularity_unit = granularity_unit.upper()
        assert(granularity_unit in ["MINUTE", "HOUR", "DAY"])

        if self.debug: print(data)
        # df_start = data.at[0,"datetime"]
        # df_end = data.at[len(data),"datetime"]
        df_start = data.iloc[0].at["datetime"]
        df_end = data.iloc[-1].at["datetime"]
        if self.debug: print(f"start: {df_start}, end: {df_end}")

        if granularity_unit == "MINUTE": 
            # tdelta = datetime.timedelta(hours=1)
            def next_break(x): return x + datetime.timedelta(hours=1)
            first_break = datetime.datetime(year=df_start.year, month=df_start.month, day=df_start.day, hour=df_start.hour, minute=0)
        elif granularity_unit == "HOUR": 
            # tdelta = datetime.timedelta(days=1)
            def next_break(x): return x + datetime.timedelta(days=1)
            first_break = datetime.datetime(year=df_start.year, month=df_start.month, day=df_start.day, hour=0, minute=0)
        elif granularity_unit == "DAY":
            def next_break(x): return x+relativedelta(months=+1)
            first_break = datetime.datetime(year=df_start.year, month=df_start.month, day=1, hour=0, minute=0)
        
        # generate list of datetime objects, at each 'break' according to maxsize and granularity for maximum API call of data acquisition
        list_of_breaks = [first_break]
        while next_break(list_of_breaks[-1]) <= df_end:
            list_of_breaks.append(next_break(list_of_breaks[-1]))
        if self.debug: print(f"hour breaks: {list_of_breaks}")

        # find the indexs throughout the dataframe where data should be broken into chunks
        list_of_index_breaks = []
        for b in list_of_breaks:
            index_break = (data['datetime'] >= b).idxmax()
            list_of_index_breaks.append(index_break)

        if list_of_index_breaks[0] is not 0:
            list_of_index_breaks.insert(0,0)
        list_of_index_breaks.append(data.index[-1]+1)
    
        chunks = []
        for i in range(len(list_of_index_breaks)-1):
            start_dex = list_of_index_breaks[i]
            end_dex = list_of_index_breaks[i+1]
            if start_dex == end_dex: continue # protect against a 0 length chunk
            chunks.append(data.iloc[start_dex:end_dex])
        
        if self.debug:
            print("time chunks:")
            for c in chunks:
                start = c.iloc[0].at["datetime"]
                end = c.iloc[-1].at["datetime"]
                print(f"start: {start}, end: {end}")
        
        return chunks
    
    def write(self, symbol:str, data:pd.DataFrame, level:str):
        """
        writes data to the apporiate file. Assumes data is all part of the same chunk

        :param symbol: e.g. "AAPL" or "BTC"
        :param data: data, assumed to be one chunk of data to be appended to a single file
        :param level: file path level, either "month", "day", "hour"
        """
        if self.debug:
            print("CSVdatabase.write()")
            print(data)
        

        df_start = data.iloc[0].at["datetime"]
        df_end = data.iloc[-1].at["datetime"]

        data = data.drop("datetime", axis=1) # dont save the datetime objects
        
        path = self.get_filepath(symbol, df_start, level=level)
        
        if not os.path.exists(path):
            os.makedirs(path)
        
        if os.path.isfile(path+"data.csv"):
            # data already exists! 
            # combine existing data and new data
            if self.debug: print("COMBINING DATA")
            existing_data = pd.read_csv(path+"data.csv")
            if self.debug:
                print("existing data:")
                print(existing_data)
            data = pd.concat([existing_data, data], ignore_index=True) 
            data.drop_duplicates(subset=["timestamp"], inplace=True, keep="last") # remove any duplicate data, keeping the newly acquired data
            data.sort_values(by=['timestamp'], inplace=True) # sort sequentially
            if self.debug:
                print("combined data:")
                print(data)
        
        data.to_csv(path_or_buf=path+"data.csv", header=True, index=False)
                
    def get_filepath(self, symbol:str, date:datetime.date, level:str="hour"):
        """
        for the given product/date, returns the filepath at the specified level

        :param symbol: e.g. "AAPL" or "BTC"
        :param date: date to generate the filepath for
        :param level: "year", "month", "day", or "hour"
        """
        assert(level in ["year","month","day","hour"]),"CSVdatabase.get_filepath(): level must be [\"year\",\"month\",\"day\",\"hour\"]"

        year = date.year
        month = date.month
        day = date.day
        hour = date.hour

        levels_list = [self.dir, self.source, symbol]
        if level in ["year","month","day","hour"]:
            levels_list.append(str(year))
        if level in ["month","day","hour"]:
            levels_list.append(str(month))
        if level in ["day","hour"]:
            levels_list.append(str(day))
        if level in ["hour"]:
            levels_list.append(str(hour))
        
        path = "/".join(levels_list) + "/"
        path = os.path.expanduser(path)
        return path
    
    def calc_prerequisite_start(self, start:datetime, prerequisite_data_length:int, granularity:int, granularity_unit:str):
        """
        calculate the date such that the prequisite number of bars is loaded before the start date

        :param start: start date
        :param prerequisite_data_length: number of bars to be loaded before start date
        :param granularity: data granularity
        :param granularity_unit: "MINUTE", "HOUR" or "DAY"
        """
        granularity_unit = granularity_unit.upper()
        if granularity_unit == "DAY":
            delta = timedelta(days=prerequisite_data_length*granularity)
        elif granularity_unit == "HOUR":
            delta = timedelta(hours=prerequisite_data_length*granularity)
        elif granularity_unit == "MINUTE":
            delta = timedelta(minutes=prerequisite_data_length*granularity)
        prerequisite_start = start - delta
        return prerequisite_start
    
    def load(self, symbol:str, start:datetime.date, end:datetime.date, prerequisite_data_length:int=0, granularity:int=1, granularity_unit:str="MINUTE", verbose:bool=False):
        """
        load data from the 'database' and returns it as a pd.Dataframe with columns [timestamp, datetime, open, high, low, close, volume]
        
        .. note::
            granularity=5, granularity_unit="MINUTE" yields 5 minute bars

        :param product_id: e.g. BTC-USD
        :param start: start date of data to collect
        :param end: end date of data to collect
        :param prequisite_data_length: amount of extra data to load before start
        :param interval: time between each bar of data (in interval_units)
        :param granularity: data granularity
        :param granularity_unit: "DAY", "HOUR" or "MINUTE"
        :param verbose: boolean toggle for printing progress to terminal
        """
        if self.debug:
            print("CSVdatabase.load()")
        
        granularity_unit = granularity_unit.upper()
        assert(granularity_unit in ["DAY","HOUR","MINUTE"]),"CSVdatabase.load(): granularity_unit must be [\"DAY\",\"HOUR\",\"MINUTE\"]"
        
        prerequisite_data_length = int(prerequisite_data_length) # handle if int is bases as a np.int
        if prerequisite_data_length > 0:
            start = self.calc_prerequisite_start(start, prerequisite_data_length, granularity, granularity_unit)
        
        if granularity_unit == "MINUTE":
            def next_break(x): return x + datetime.timedelta(hours=1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=start.hour, minute=0)
            path_end = end
        elif granularity_unit == "HOUR":
            def next_break(x): return x + datetime.timedelta(days=1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=start.hour, minute=0)
            path_end = datetime.datetime(year=end.year, month=end.month, day=end.day, hour=end.hour, minute=0)
        elif granularity_unit == "DAY":
            def next_break(x): return x+relativedelta(months=+1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=0, minute=0)
            path_end = datetime.datetime(year=end.year, month=end.month, day=end.day, hour=0, minute=0)

        # generates list of dates, corresponding to each data path necessary
        path_dates = [path_start]
        while next_break(path_dates[-1]) <= path_end:
            path_dates.append(next_break(path_dates[-1]))
        
        # generate paths of data to load:
        if granularity_unit == "MINUTE": level = "hour"
        elif granularity_unit == "HOUR": level = "day"
        elif granularity_unit == "DAY": level = "month"
        paths = [self.get_filepath(symbol, d, level) for d in path_dates]
        if verbose:
            print("Loading data from CSV database")
            paths = tqdm(paths)

        # load the data in each path and concatinate into one DataFrame
        data = pd.DataFrame() # empty dataframe to fill
        for path in paths:
            if os.path.isfile(path+"data.csv") is False:
                # not uncommon for stocks, because closed market hours
                warnings.warn(f"Warning: {path}data.csv does not exist")
                continue

            data_chunk = pd.read_csv(path+"data.csv")
            if data_chunk.iloc[0]["timestamp"] < start.timestamp():
                # trim start
                data_chunk.drop(data_chunk[data_chunk["timestamp"] < start.timestamp()].index, inplace=True)
            if data_chunk.iloc[-1]["timestamp"] > end.timestamp():
                # trim end
                data_chunk.drop(data_chunk[data_chunk["timestamp"] > end.timestamp()].index, inplace=True)
            data = pd.concat([data, data_chunk])
        data.reset_index(inplace=True, drop=True)
        data["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in data["timestamp"]])

        # resample for different granularity
        if not granularity == 1:
            data = data.iloc[::granularity]
            data.reset_index(inplace=True, drop=True)

        return data


# --------------- DEPRECIATED META DATA ------------------

# def calc_meta_data(self, data:pd.DataFrame):
    #     """
    #     for the given data, returns a dict of start_timestamp, end_timestamp, open, high, low, close, volume, complete
    #     :note:
    #         complete = True if there are 60 data points, i.e the whole hour. as it is concievable to load the database with an incomplete hour
    #         if the hour is not yet over, meta_close will be the last close value
    #     """
    #     complete = len(data.index) == 60
    #     meta_data = {
    #         "start_timestamp": int(data.iloc[0]["timestamp"]),
    #         "end_timestamp": int(data.iloc[-1]["timestamp"]),
    #         "open": float(data.iloc[0]["open"]),
    #         "high": float(data['high'].max()),
    #         "low": float(data['low'].max()),
    #         "close": float(data.iloc[-1]["close"]),
    #         "volume": float(data['volume'].sum()),
    #         "complete": complete
    #     }
    #     return meta_data

    # def update_metadata(self, symbol:str, date:datetime.date, new_volume:float):
    #     """for a given date, update all the metadata from hour level to year level"""
    #     if self.debug:
    #         print("CSVdatabase.update_metadata()")

    #     path = self.get_filepath(symbol, date, level="hour")
    #     with open(path+"meta_data.json") as f:
    #         sub_meta_data = json.load(f)
    #     for level in ["day", "month", "year"]:
    #         path = self.get_filepath(symbol, date, level=level)
            
    #         # open the meta data at the level
    #         if os.path.isfile(path+"meta_data.json"):
    #             with open(path+"meta_data.json") as f:
    #                 meta_data = json.load(f)
    #             meta_data["volume"] = meta_data["volume"] + new_volume
    #         else:
    #             # if it doesnt exist use the sub_meta data
    #             meta_data = sub_meta_data
    #             meta_data["complete"] = False
            
    #         # update the meta data with any updates from the subdata level
    #         if sub_meta_data["start_timestamp"] < meta_data["start_timestamp"]:
    #             meta_data["start_timestamp"] = sub_meta_data["start_timestamp"]
    #             meta_data["open"] = sub_meta_data["open"]

    #         if sub_meta_data["end_timestamp"] > meta_data["end_timestamp"]:
    #             meta_data["end_timestamp"] = sub_meta_data["end_timestamp"]
    #             meta_data["close"] = sub_meta_data["close"]

    #         if sub_meta_data["high"] > meta_data["high"]:
    #             meta_data["high"] = sub_meta_data["high"]

    #         if sub_meta_data["low"] < meta_data["low"]:
    #             meta_data["low"] = sub_meta_data["low"]
            
    #         if sub_meta_data["complete"] == False:
    #             meta_data["complete"] = False
    #         else:
    #             # Check if the rest all subdata is complete
    #             start = datetime.datetime.fromtimestamp(meta_data['start_timestamp'])
    #             end = datetime.datetime.fromtimestamp(meta_data['end_timestamp'])
    #             if level == "day" and not (start + relativedelta(days=1, minutes=-1)) == end:
    #                 meta_data["complete"] = False
    #             elif level == "month" and not (start + relativedelta(months=1, minutes=-1)) == end:
    #                 meta_data["complete"] = False
    #             elif level == "year" and not (start + relativedelta(years=1, minutes=-1)) == end:
    #                 meta_data["complete"] = False
    #             else:
    #                 # check if each sub_data set is complete
    #                 # generates list of each meta_data.json files at the next sbudirectory level:
    #                 sub_meta_files = [path+name+"/meta_data.json" for name in os.listdir(path) if os.path.isdir(os.path.join(path, name))]
    #                 for file in sub_meta_files:
    #                     with open(file) as f:
    #                         meta = json.load(f)
    #                     if meta["complete"] is False:
    #                         meta_data["complete"] = False
    #                         break
    #                 meta_data["complete"] = True
            
    #         with open(path+"meta_data.json", 'w') as f:
    #             json.dump(meta_data, f, indent=4)
            
    #         sub_meta_data = meta_data