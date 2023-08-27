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
        self.b_pct = b_pct
        self.s_pct = s_pct
        self.symbol = symbol
        self.broker = broker
    
    def buy(self, time_opened):
        self.broker.place_order(MarketOrder(base_symbol=self.symbol, side="BUY", time_opened=time_opened, frac=self.b_pct/100))
    
    def sell(self, time_opened):
        self.broker.place_order(MarketOrder(base_symbol=self.symbol, side="SELL", time_opened=time_opened, frac=self.b_pct/100))
    
    def step(self):
        pass

    