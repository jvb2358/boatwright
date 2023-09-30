import numpy as np
import datetime
from dateutil.relativedelta import relativedelta
from datetime import timedelta
import pandas as pd
import json
import os
import warnings
from ..config import config_data


class CSVdatabase():
    """
    Read and write candles (OHLCV) data to and from .csv files.
    This system expects to recieve minute resolution bars.

    :param source: i.e. Coinbase, Alpaca, yahoo, etc
    :param dir: directory path
    :param debug: boolean toggle for printing debuging information

    .. note::
        Candle Database Structure:

        - SOURCE
            - SYMBOL
                - YEAR
                    - meta_data.json
                    - MONTH
                        - meta_data.json
                        - DAY
                            - meta_data.json
                            - HOUR
                                - meta_data.json
                                - data.csv
    """

    def __init__(self, source:str, dir:str=None, debug:bool=False):
        self.source = source
        if dir is None:
            dir = config_data["DATA_DIR"]
        self.dir = dir
        self.debug = debug

    def save(self, symbol:str, data:pd.DataFrame):
        """
        save data to .csv

        :param symbol: i.e BTC or AAPL
        :param data: timestamp, open, high, low, close, volume data
        """
        if self.debug:
            print("CSVdatabase.save()")
            print(data)
        
        df_start = datetime.datetime.fromtimestamp(data.iloc[0]['timestamp'])
        df_end = datetime.datetime.fromtimestamp(data.iloc[-1]['timestamp'])
        if df_start > df_end:
            # data in reverse order... flip it around
            data = data.reindex(index=data.index[::-1])
            data.reset_index(inplace=True, drop=True)
        hour_chunks = self.make_hour_chunks(data)
        for chunk in hour_chunks:
            self.write(symbol, chunk)
    
    def make_hour_chunks(self, data:pd.DataFrame):
        """
        takes a dataframe, and returns a list of dataframes, where each is a one hour chunk of data
        """

        if self.debug:
            print("CSVdatabase.make_hour_chunks()")

        df_start = datetime.datetime.fromtimestamp(data.iloc[0]['timestamp'])
        df_end = datetime.datetime.fromtimestamp(data.iloc[-1]['timestamp'])
        if self.debug: print(f"start: {df_start}, end: {df_end}")

        first_hour_break = datetime.datetime(year=df_start.year, month=df_start.month, day=df_start.day, hour=df_start.hour, minute=0)
        list_of_hour_breaks = [first_hour_break]
        while list_of_hour_breaks[-1] + datetime.timedelta(hours=1) <= df_end:
            next_hour = list_of_hour_breaks[-1] + datetime.timedelta(hours=1)
            list_of_hour_breaks.append(next_hour)
        if self.debug: print(f"hour breaks: {list_of_hour_breaks}")

        list_of_timestamp_breaks = [int(datetime.datetime.timestamp(t)) for t in list_of_hour_breaks]
        
        # bug: if bar of data is missing for the timestamp at an hour break, list_of_index_breaks is incomplete:
        # list_of_index_breaks = list(data.index[data["timestamp"].isin(list_of_timestamp_breaks)])

        # solution: search for the indexs where the next timestamp is greater than the timestamp break
        list_of_index_breaks = []
        for tsb in list_of_timestamp_breaks:
            index_break = (data['timestamp'] >= tsb).idxmax()
            list_of_index_breaks.append(index_break)

        if not first_hour_break.minute == 0:
            list_of_index_breaks.insert(0,0)
        list_of_index_breaks.append(data.index[-1]+1)
        
        chunks = []
        for i in range(len(list_of_index_breaks)-1):
            start_dex = list_of_index_breaks[i]
            end_dex = list_of_index_breaks[i+1]
            if start_dex == end_dex: continue # protect against a 0 length chunk
            chunks.append(data.iloc[start_dex:end_dex])
        
        if self.debug:
            # print(data)
            print("time chunks:")
            for c in chunks:
                start = datetime.datetime.fromtimestamp(c.iloc[0]['timestamp'])
                end = datetime.datetime.fromtimestamp(c.iloc[-1]['timestamp'])
                print(f"start: {start}, end: {end}")
        
        return chunks
    
    def write(self, symbol:str, data:pd.DataFrame):
        """
        writes data to the apporiate file. Assumes data is all part of the same "hour chunk"
        """
        if self.debug:
            print("CSVdatabase.write()")
            print(data)

        df_start = datetime.datetime.fromtimestamp(data.iloc[0]['timestamp'])
        df_end = datetime.datetime.fromtimestamp(data.iloc[-1]['timestamp'])
        assert (df_end.hour == df_start.hour),f"CSVdatabase.write(): Trying to write with data that belong in different hour chunks. start: {df_start}, end: {df_end}"
        path = self.get_filepath(symbol, df_start, level="hour")
        
        if not os.path.exists(path):
            os.makedirs(path)
        
        new_volume = data['volume'].sum()
        if os.path.isfile(path+"data.csv"):
            # data already exists! 
            # combine existing data and new data
            if self.debug: print("COMBINING DATA")
            existing_data = pd.read_csv(path+"data.csv")
            if self.debug:
                print("existing data:")
                print(existing_data)
            data = pd.concat([existing_data, data])
            data.drop_duplicates(subset=["timestamp"], inplace=True, keep="last") # remove any duplicate data, keeping the newly acquired data
            data.sort_values(by=['timestamp'], inplace=True) # sort sequentially
            new_volume = data['volume'].sum() - existing_data['volume'].sum()
            if self.debug:
                print("combined data:")
                print(data)
        
        # write metadata and data to file
        meta_dat = self.calc_meta_data(data)
        with open(path+"meta_data.json", 'w') as f:
            json.dump(meta_dat, f, indent=4)
        data.to_csv(path_or_buf=path+"data.csv", header=True, index=False)

        # update metadata
        self.update_metadata(symbol, df_start, new_volume)
    
    def calc_meta_data(self, data:pd.DataFrame):
        """
        for the given data, returns a dict of start_timestamp, end_timestamp, open, high, low, close, volume, complete
        :note:
            complete = True if there are 60 data points, i.e the whole hour. as it is concievable to load the database with an incomplete hour
            if the hour is not yet over, meta_close will be the last close value
        """
        complete = len(data.index) == 60
        meta_data = {
            "start_timestamp": int(data.iloc[0]["timestamp"]),
            "end_timestamp": int(data.iloc[-1]["timestamp"]),
            "open": float(data.iloc[0]["open"]),
            "high": float(data['high'].max()),
            "low": float(data['low'].max()),
            "close": float(data.iloc[-1]["close"]),
            "volume": float(data['volume'].sum()),
            "complete": complete
        }
        return meta_data

    def update_metadata(self, symbol:str, date:datetime.date, new_volume:float):
        """for a given date, update all the metadata from hour level to year level"""
        if self.debug:
            print("CSVdatabase.update_metadata()")

        path = self.get_filepath(symbol, date, level="hour")
        with open(path+"meta_data.json") as f:
            sub_meta_data = json.load(f)
        for level in ["day", "month", "year"]:
            path = self.get_filepath(symbol, date, level=level)
            
            # open the meta data at the level
            if os.path.isfile(path+"meta_data.json"):
                with open(path+"meta_data.json") as f:
                    meta_data = json.load(f)
                meta_data["volume"] = meta_data["volume"] + new_volume
            else:
                # if it doesnt exist use the sub_meta data
                meta_data = sub_meta_data
                meta_data["complete"] = False
            
            # update the meta data with any updates from the subdata level
            if sub_meta_data["start_timestamp"] < meta_data["start_timestamp"]:
                meta_data["start_timestamp"] = sub_meta_data["start_timestamp"]
                meta_data["open"] = sub_meta_data["open"]

            if sub_meta_data["end_timestamp"] > meta_data["end_timestamp"]:
                meta_data["end_timestamp"] = sub_meta_data["end_timestamp"]
                meta_data["close"] = sub_meta_data["close"]

            if sub_meta_data["high"] > meta_data["high"]:
                meta_data["high"] = sub_meta_data["high"]

            if sub_meta_data["low"] < meta_data["low"]:
                meta_data["low"] = sub_meta_data["low"]
            
            if sub_meta_data["complete"] == False:
                meta_data["complete"] = False
            else:
                # Check if the rest all subdata is complete
                start = datetime.datetime.fromtimestamp(meta_data['start_timestamp'])
                end = datetime.datetime.fromtimestamp(meta_data['end_timestamp'])
                if level == "day" and not (start + relativedelta(days=1, minutes=-1)) == end:
                    meta_data["complete"] = False
                elif level == "month" and not (start + relativedelta(months=1, minutes=-1)) == end:
                    meta_data["complete"] = False
                elif level == "year" and not (start + relativedelta(years=1, minutes=-1)) == end:
                    meta_data["complete"] = False
                else:
                    # check if each sub_data set is complete
                    # generates list of each meta_data.json files at the next sbudirectory level:
                    sub_meta_files = [path+name+"/meta_data.json" for name in os.listdir(path) if os.path.isdir(os.path.join(path, name))]
                    for file in sub_meta_files:
                        with open(file) as f:
                            meta = json.load(f)
                        if meta["complete"] is False:
                            meta_data["complete"] = False
                            break
                    meta_data["complete"] = True
            
            with open(path+"meta_data.json", 'w') as f:
                json.dump(meta_data, f, indent=4)
            
            sub_meta_data = meta_data
                
    def get_filepath(self, symbol:str, date:datetime.date, level:str="hour"):
        """
        for the given product/date, returns the filepath at the specified level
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
    
    def calc_prerequisite_start(self, start:datetime, prerequisite_data_length:int, interval_unit:str):
        """
        calculate the date such that the prequisite number of bars is loaded before the start date
        """
        if interval_unit == "year":
            delta = timedelta(years=prerequisite_data_length)
        elif interval_unit == "month":
            delta = timedelta(months=prerequisite_data_length)
        elif interval_unit == "day":
            delta = timedelta(days=prerequisite_data_length)
        elif interval_unit == "hour":
            delta = timedelta(hours=prerequisite_data_length)
        elif interval_unit == "min":
            delta = timedelta(minutes=prerequisite_data_length)
        prerequisite_start = start - delta
        return prerequisite_start
    
    def load(self, symbol:str, start:datetime.date, end:datetime.date, prerequisite_data_length:int=0, interval:int=1, interval_unit:str="min"):
        """
        load data from the 'database' and returns it as a pd.Dataframe with columns [timestamp, datetime, open, high, low, close, volume]

        :param product_id: i.e BTC-USD
        :param start: start date of data to collect
        :param end: end date of data to collect
        :param prequisite_data_length: amount of extra data to load before start
        :param interval: time between each bar of data (in interval_units)
        :param interval_unit: year, month, week, day, or min
        """
        if self.debug:
            print("CSVdatabase.load()")
        
        intervals = ["year","month","day","hour","min"]
        assert(interval_unit in intervals),"CSVdatabase.load(): interval_unit must be [\"year\",\"month\",\"day\",\"hour\",\"min\"]"
        
        prerequisite_data_length = int(prerequisite_data_length) # handle if int is bases as a np.int
        if prerequisite_data_length > 0:
            start = self.calc_prerequisite_start(start, prerequisite_data_length, interval_unit)

        if interval_unit == "year":
            timedelta = relativedelta(years=1)
            path_start = datetime.datetime(year=start.year, month=1, day=1, hour=0, minute=0)
            path_end = datetime.datetime(year=end.year, month=1, day=1, hour=0, minute=0)
        elif interval_unit == "month":
            timedelta = relativedelta(months=1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=1, hour=0, minute=0)
            path_end = datetime.datetime(year=end.year, month=end.month, day=1, hour=0, minute=0)
        elif interval_unit == "day":
            timedelta = relativedelta(days=1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=0, minute=0)
            path_end = datetime.datetime(year=end.year, month=end.month, day=end.day, hour=0, minute=0)
        elif interval_unit == "hour":
            timedelta = relativedelta(hours=1)
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=start.hour, minute=0)
            path_end = datetime.datetime(year=end.year, month=end.month, day=end.day, hour=end.hour, minute=0)
        else:
            path_start = datetime.datetime(year=start.year, month=start.month, day=start.day, hour=start.hour, minute=0)
            path_end = end
            timedelta = relativedelta(hours=1)

        # generates list of dates, corresponding to each data path necessary
        path_dates = [path_start]
        while path_dates[-1] + timedelta <= path_end:
            path_dates.append(path_dates[-1] + timedelta)
        
        level = interval_unit
        if level == "min": level = "hour"
        paths = [self.get_filepath(symbol, d, level) for d in path_dates]

        data = pd.DataFrame() # empty dataframe to fill
        for path in paths:
            # check for complete data:
            if os.path.exists(path+"meta_data.json"):
                with open(path+"meta_data.json") as f:
                    meta_data = json.load(f)
                if meta_data["complete"] is False:
                    print(path)
                    warnings.warn(f"Warning: Database does not include all the data for {self.source}, {symbol}, between {start}, and {end}")
            else:
                print(path)
                warnings.warn(f"Warning: Database does not include all the data for {self.source}, {symbol}, between {start}, and {end}")

            if interval_unit == "min":
                if os.path.isfile(path+"data.csv") is False:
                    # not uncommon for stocks, with closed market hours
                    warnings.warn(f"Warning: {path}data.csv does not exist")
                    continue

                data_chunk = pd.read_csv(path+"data.csv")
                if data_chunk.iloc[0]["timestamp"] < start.timestamp():
                    # trim start
                    data_chunk.drop(data_chunk[data_chunk["timestamp"] < start.timestamp()].index, inplace=True)
                if data_chunk.iloc[-1]["timestamp"] > end.timestamp():
                    # trim end
                    data_chunk.drop(data_chunk[data_chunk["timestamp"] > end.timestamp()].index, inplace=True)
            else:
                data_chunk = {
                    "timestamp": [meta_data["start_timestamp"]],
                    "low": [meta_data["low"]],
                    "high": [meta_data["high"]],
                    "open": [meta_data["open"]],
                    "close": [meta_data["close"]],
                    "volume": [meta_data["volume"]],
                }
                data_chunk = pd.DataFrame.from_dict(data_chunk)
            data = pd.concat([data, data_chunk])
        data.reset_index(inplace=True, drop=True)
        data["datetime"] = pd.Series([datetime.datetime.fromtimestamp(t) for t in data["timestamp"]])

        # need to add resample for intervals still... 

        return data
