from abc import ABC
import uuid
from datetime import datetime


class Order(ABC):
    """
    general class for order types

    :note:
        The expected lifecycle for an order is:
        1. A strategy creates an order (say when a buy is triggered)
        2. A backtest or live execution process receives the order/s, and passes them to a broker
        3. The broker will process the order accordingly:
            if its a live execution the broker will reformat the order into the cooresponding API call to a live broker
            if its a backtest, this will "execute" the order based on the BacktestBroker order type logics
    """

    def __init__(self, base_symbol:str, side:str, type:str, configuration:dict, time_opened:datetime, time_in_force:str="gtc", order_id:str=None):
        self.base_symbol = base_symbol  # i.e. BTC or AAPL
        self.side = side.upper() # buy, sell
        assert (self.side in ["BUY", "SELL"]), f"invalid order.side: {self.side}, must be \"BUY\" or \"SELL\""
        self.type = type.upper()  # market, stop, limit, stop_limit
        assert (self.type in ["MARKET", "STOP", "LIMIT", "STOP_LIMIT"]),f"invalid order.type: {self.type}, must be one of MARKET, STOP, LIMIT, STOP_LIMIT"
        self.configuration = configuration  # dict of order type details
        self.time_opened = time_opened
        self.time_closed = None
        self.status = "OPEN"  # either OPEN, FILLED, CANCELLED or FAILED
        self.info = None  # populated with details cooresponing to status. i.e filled order info will have avg_price, fee etc

        self.time_in_force = time_in_force
        if order_id is None:
            self.order_id = uuid.uuid4().hex  # unique identifier
        else:
            self.order_id = order_id

    def expired(self, date):
        if self.time_in_force == "gtc":
            # doesnt expire, until manually closed
            return False
        elif date >= self.time_in_force:
            # anticipating that date, and time_in_force are datetime objects, or perhaps UNIX ISOstamps. 
            # either way I think that logic would work?
            return True
        else:
            return False

    def print_order(self):
        # helpful for debugging / testing purposes.
        order_dict = {
            "base_symbol": self.base_symbol,
            "side": self.side,
            "type": self.type,
            "configuration": self.configuration,
            "status": self.status,
            "time_opened": self.time_opened,
            "time_closed": self.time_closed,
            "time_in_force": self.time_in_force,
            "order_id": self.order_id,
            "info": self.info
        }
        print(order_dict)


class marketOrder(Order):
    """
    Market Order
    https://www.investopedia.com/terms/m/marketorder.asp
    """
    def __init__(self, base_symbol:str, side:str, time_opened:datetime, size:float=None, frac:float=1, order_id:str=None):
        if size is not None: configuration = {"size": size}
        elif frac is not None: configuration = {"frac": frac}
        super().__init__(base_symbol, side, "market", configuration, time_opened, order_id=order_id)

class limitOrder(Order):
    """
    Limit Order
    https://www.investopedia.com/terms/l/limitorder.asp
    """
    def __init__(self, base_symbol:str, side:str, limit_price:float, time_opened:datetime, time_in_force, size:float=None, frac:float=1, order_id:str=None):
        if size is not None: configuration = {"size": size}
        elif frac is not None: configuration = {"frac": frac}
        configuration["limit_price"] = limit_price
        configuration["time_in_force"] = time_in_force
        super().__init__(base_symbol, side, "limit", configuration, time_opened, order_id=order_id)




class stopOrder(Order):
    # an order composed of a target_price and an order
    # the passed order will trigger when the price exceeds the target price (above or below depending on order side)
    def __init__(self, order, target_price=None, target_percent=None, less_than=True):
        if target_price is not None:
            # directly specify the stop price in quote currency to trigger the order
            configuration = {
                "order": order,
                "target_price": target_price,
                "less_than": less_than
            }
        elif target_percent is not None:
            # specify % change of from the current price to trigger the order
            # configuration["target_price"] is set by the broker when order is placed
            configuration = {
                "order": order,
                "target_percent": target_percent,
                "less_than": less_than
            }
        super().__init__(base_symbol=order.base_symbol, side=order.side, type="stop", configuration=configuration)

    def triggered(self, price):
        if self.configuration["less_than"]:
            return price <= self.configuration["target_price"]
        else:
            return price >= self.configuration["target_price"]


class closeOutOrder(Order):
    def __init__(self, base_symbol):
        sell_order = marketOrder(base_symbol, side="SELL", size=None, frac=1)
        configuration = {
            "sell_order": sell_order,
        }
        super().__init__(base_symbol, side="SELL", type="CLOSE_OUT", configuration=configuration, time_in_force="gtc")

