from .Strategy import Strategy
from .Brokers.Broker import Broker
from .Data.Collection.Live.DataStream import DataStream
from .LiveExecution import LiveExecution
from .Orders import Order
import numpy as np
import pandas as pd
from datetime import datetime
import asyncio
import os
import json

class SignalLogger():
    """
    Saves the data dataframe, from a Backtest or Live Execution, as a csvfile

    :param file_path: filepath/name to log data to
    :param Strategy: Strategy object, for recording meta data of strategy and parameters
    :param debug: boolean toggle for printing debugging information to terminal
    """
    def __init__(self, strategy: Strategy, file_path: str="./Logs/data.csv", debug: bool = False):
        self.file_path = file_path
        self.file_exists = os.path.exists(self.file_path)
        if not self.file_exists: self.write_metadata(strategy)
        self.queue = asyncio.Queue()
        self.running = False
        self.debug = debug

    def write_metadata(self, strategy:Strategy):
        """
        writes metadata for strategy paramters, and symbol etc to the file
        """
        params = ", ".join([f"{param}: {value}" for param, value in strategy.p.items()])
        metadata = {
            "strategy_file": f"{strategy.__module__}.py",
            "strategy_class": strategy.__class__.__name__,
            "strategy_params": params,
            "symbol": strategy.symbol,
        }

        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        with open(self.file_path, 'w') as f:
            for key, value in metadata.items():
                f.write(f"{key}: {value}\n")
            f.write("\n")

    async def run(self):
        """
        executes SignalLogger to listen for data, and then write it to the data log file
        """
        if self.debug: print("started SignalLogger")
        self.queue._loop = asyncio.get_event_loop()
        
        self.running = True
        while self.running:
            try:
                bar = await self.queue.get()
                # Convert bar to a single-row DataFrame
                bar_df = pd.DataFrame([bar])
                if self.debug: print(f"Signal Logger received:\n {bar}")

                # Ensure datetime is in the correct format
                bar_df['datetime'] = pd.to_datetime(bar_df['datetime'])

                # Write the single-row DataFrame to CSV
                bar_df.to_csv(self.file_path, mode='a', header=(not self.file_exists), index=False)
                if not self.file_exists: self.file_exists = True  # update file exists
            except asyncio.CancelledError:
                self.running = False
                break
    
    async def stop(self):
        """
        stop
        """
        self.running = False

def readSignalLog(file:str="./Logs/data.csv"):
    """
    Reads the metadata and CSV data from the log file.

    :param file: Path to the log file
    :return: Tuple containing metadata dictionary and DataFrame with the log data
    """
    metadata = {}
    with open(file, 'r') as f:
        for line in f:
            if line.strip() == "":
                break
            key, value = line.strip().split(": ", 1)
            metadata[key] = value

    # Convert strategy_params from string to dictionary
    if "strategy_params" in metadata:
        params = metadata["strategy_params"]
        params_dict = {}
        for param in params.split(", "):
            key, value = param.split(": ")
            params_dict[key] = int(value)  # Assuming all params are integers
        metadata["strategy_params"] = params_dict

    # Read the CSV data starting from the line after the metadata
    data = pd.read_csv(file, skiprows=len(metadata) +1)
    data['datetime'] = pd.to_datetime(data['datetime'])
    return metadata, data


# ----------------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------

class OrderLogger():
    """
    Logs order data from a Broker object to separate JSON files for each order type.

    :param broker: Broker object to log
    :param log_dir: directory path to save order files
    :param debug: boolean toggle for printing debugging information to terminal
    """
    def __init__(self, log_dir: str="./Logs/", debug: bool = False):
        self.log_dir = log_dir
        self.queue = asyncio.Queue()  # queue to put orders in
        self.running = False
        self.debug = debug

        # Create the directory if it doesn't exist
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

    async def run(self):
        """
        executes Orderlogger to listner for orders, and then write them to the appropriate order log file
        """
        if self.debug: print("starting order logger")
        self.queue._loop = asyncio.get_event_loop()
        
        self.running = True
        while self.running:
            try:
                order = await self.queue.get()
                order_type = order.status

                if self.debug:
                    print(f"order logger received a new {order_type} order")
                    print(order.order_dict())

                file_name = f"{order_type.lower()}_orders.json"
                file_path = os.path.join(self.log_dir, file_name)

                # Create the file if it doesn't exist
                if not os.path.exists(file_path):
                    with open(file_path, 'w') as f:
                        pass
                
                with open(file_path, 'a') as f:
                    json.dump(self.serialize_order(order.order_dict()), f)
                    f.write('\n')

            except asyncio.CancelledError:
                self.running = False
                break

    async def stop(self):
        """
        stop
        """
        self.running = False

    def serialize_order(self, order_dict):
        """
        Convert order dictionary to a JSON-serializable format.
        """
        for key, value in order_dict.items():
            if isinstance(value, pd.Timestamp):
                order_dict[key] = value.isoformat()
            elif isinstance(value, datetime):
                order_dict[key] = value.isoformat()
            elif isinstance(value, dict):
                order_dict[key] = self.serialize_order(value)
        return order_dict

def readOrderLogs(log_dir:str="./Logs/"):
    """
    Reads the metadata and JSON data from the order log files.

    :param log_dir: Path to the directory containing the order log files
    :return: dictionary with the order data as {"FILLED": {"order_id": order, ...}, ...} corresponding to Broker.orders
    """

    def deserialize_order(order_dict):
        """
        Convert order dictionary from JSON-serializable format to original format.
        """
        for key, value in order_dict.items():
            if isinstance(value, str):
                try:
                    order_dict[key] = pd.to_datetime(value)
                except ValueError:
                    pass
            elif isinstance(value, dict):
                order_dict[key] = deserialize_order(value)
        return order_dict

    order_data = {}
    for order_type in ["filled", "partially_filled", "cancelled", "failed"]:
        file_name = f"{order_type}_orders.json"
        order_file_path = os.path.join(log_dir, file_name)
        order_data[order_type.upper()] = {}
        if os.path.exists(order_file_path):
            with open(order_file_path, 'r') as f:
                for line in f:
                    order = json.loads(line)
                    order = deserialize_order(order)
                    order = Order(**order)
                    order_data[order_type.upper()][order.order_id] = order
    return order_data
