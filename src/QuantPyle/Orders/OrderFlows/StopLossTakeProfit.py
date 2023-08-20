from ..Order import MarketOrder, StopOrder
from ...Brokers.Broker import Broker

class StopLossTakeProfit():
    """
    Order Flow for quickly generating stop loss & take profit orders relative to a given price.
    """

    def __init__(self, broker:Broker, stop_loss_pct=None, take_profit_pct=None):
        self.broker = broker
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.stop_orders = []
    
    def make_stop_orders(self, price, symbol, time):
        order = MarketOrder(base_symbol=symbol, side="SELL", time_opened=time, frac=1)
        stop_orders = []
        if self.stop_loss_pct is not None:
            stop_loss_order = StopOrder(order=order, target_price=price* (1-(self.stop_loss_pct/100)), time_opened=time)
            stop_orders.append(stop_loss_order)
            self.broker.place_order(stop_loss_order)
        if self.take_profit_pct is not None:
            take_profit_order = StopOrder(order=order, target_price=price* (1+(self.take_profit_pct/100)), time_opened=time)
            stop_orders.append(take_profit_order)
            self.broker.place_order(take_profit_order)
        self.stop_orders = stop_orders
    
    def buy(self, price, symbol, time):
        buy_order = MarketOrder(base_symbol=symbol, side="BUY", time_opened=time, frac=0.95)
        self.broker.place_order(buy_order)
        self.make_stop_orders(price, symbol, time)
    
    def sell(self, symbol, time):
        """ 
        strategy triggered sell
        """
        sell_order = MarketOrder(base_symbol=symbol, side="SELL", time_opened=time, frac=1)
        self.broker.place_order(sell_order)

        # cancel stop orders
        for order in self.stop_orders:
            self.broker.cancel_order(order_id=order.order_id)
        self.stop_orders = []

    def step(self):
        """
        if there is both a stop loss and take profit, and one gets executed, the other needs to be canceled
        """
        if len(self.stop_orders) < 2:
            # only one stop order, aka, no need to cancel the other
            return
        
        if self.stop_orders[0].status == "FILLED":
            self.broker.cancel_order(self.stop_orders[1].order_id)
            self.stop_orders = []
        elif self.stop_orders[1].status == "FILLED":
            self.broker.cancel_order(self.stop_orders[0].order_id)
            self.stop_orders = []


