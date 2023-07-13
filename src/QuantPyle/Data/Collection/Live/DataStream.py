from abc import ABC, abstractmethod

class DataStream():
    def __init__(self, symbol):
        self.symbol = symbol
    
    @abstractmethod
    def start(self):
        pass

    @abstractmethod
    def close(self):
        pass
    
    @abstractmethod
    def data_handler(self):
        pass

