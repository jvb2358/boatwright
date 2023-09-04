from abc import ABC, abstractmethod
# import queue
import asyncio

# class CandleQueue(queue.Queue):
#     """
#     Queue which handles getting new bars from a websocket stream
#     expects a bar as {timestamp, datetime, open, high, low, close, volume}
#     """
    
#     def __init__(self, maxsize=10):
#         super().__init__(maxsize)

#     def put(self, item, block=True, timeout=None):
#         # Execute your custom function here
#         # self.custom_function(item)
#         super().put(item, block, timeout)

#     def custom_function(self, item):
#         # Replace this with the custom function you want to execute
#         print(f"Custom function executed with item: {item}")


class DataStream(ABC):
    """
    a DataStream is an interface to an external websocket to stream live candle data, and make it available to the rest of the QuantPyle by placing it in a queue
    """

    def __init__(self, symbol, granularity:str="1-min", debug:bool=False):
        self.symbol = symbol
        [self.interval, self.interval_unit] = granularity.split("-")
        # self.queue = CandleQueue()
        # self.queue = queue.Queue()
        # self.queue = asyncio.Queue()
    
    @abstractmethod
    def start(self, queue):
        """
        launch websocket
        """
        pass

    @abstractmethod
    def close(self):
        pass
    
    @abstractmethod
    def data_handler(self):
        pass

