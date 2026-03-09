from ..Order import MarketOrder
from ...Brokers.Broker import Broker

class BuyPctSellPct():
    """
    buy B% of funds, sell S% of asset via market orders

    :param b_pct: B%
    :param s_pct: S%
    :param symbol: asset being bought and sold, i.e. BTC or APPL
    :param broker: broker for placeing orders
    """

    def __init__(self, b_pct:float, s_pct:float, symbol:str, broker:Broker):
        self.b_pct = b_pct / 100
        self.s_pct = s_pct / 100
        self.symbol = symbol
        self.broker = broker
    
    def buy(self):
        self.broker.place_order(MarketOrder(symbol=self.symbol, side="BUY", frac=self.b_pct))
    
    def sell(self):
        self.broker.place_order(MarketOrder(symbol=self.symbol, side="SELL", frac=self.s_pct))
    
    def step(self):
        pass

    