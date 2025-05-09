from .Brokers.Broker import Broker
import pandas as pd
from abc import ABC, abstractmethod
import asyncio

class PortfolioManager(ABC):
    """
    PortfolioManager is a parent class for defining how a portfolio of strategies and assets are managed.

    :param broker: broker to be used for trading
    :ivar asset_info: dictionary information on each asset in the portfolio as 
    ::
        assets_info = { 
        "symbol1": {"portfolio_frac": float, "allocated_cash": float}}

    """

    def __init__(self, broker:Broker):
        self.broker = broker
        self.assets_info = {}
    
    @abstractmethod
    def calc_qty(self, symbol:str, frac:float):
        """
        calculate the quantity of an asset to buy or sell
        
        :param symbol: symbol of the asset
        :param frac: fraction of the portfolio to buy or sell
        :return: quantity of the asset
        """
    
    @abstractmethod
    def calc_frac(self, symbol:str, qty:float):
        """
        calculate the fraction of the available cash to buy or sell
        
        :param symbol: symbol of the asset
        :param qty: quantity of the asset
        :return: fraction of the portfolio
        """