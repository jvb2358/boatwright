from abc import ABC
import uuid
from datetime import datetime, timedelta


class Order(ABC):
    """
    :param symbol: e.g. "BTC" or "AAPL"
    :param side: "BUY" or "SELL"
    :param type: "MARKET", "LIMIT", "STOP", or "TRAILING"
    :param configuration: dict indicating order details according to order type
    :param time_opened: indicating when the order is created
    :param time_in_force: "gtc" good till cancelled, "gfd" good for day, or datetime object indicating good till date
    :param order_id: unique identifier

    """

    def __init__(self, symbol:str, side:str, type:str, configuration:dict, time_opened:datetime, time_closed:datetime=None, time_in_force="gtc", order_id:str=None, status:str=None, info:dict=None, ):
        self.symbol = symbol  # i.e. BTC or AAPL
        self.side = side.upper() # buy, sell
        assert (self.side in ["BUY", "SELL"]), f"invalid order.side: {self.side}, must be \"BUY\" or \"SELL\""
        self.type = type.upper()  # market, limit, stop, trailing
        assert (self.type in ["MARKET", "LIMIT", "STOP", "TRAILING"]),f"invalid order.type: {self.type}, must be one of \"MARKET\", \"LIMIT\", \"STOP\", \"TRAILING\""
        self.configuration = configuration  # dict of order type details
        self.time_opened = time_opened
        self.time_closed = time_closed
        if status is None: self.status = "OPEN"  # either OPEN, PARTIALLY_FILLED, FILLED, CANCELLED or FAILED 
        else: self.status = status
        self.info = info  # populated with details cooresponing to status. i.e filled order info will have avg_price, fee etc
        self.time_in_force = time_in_force # "gtc" good till cancelled, "gfd" good for day, or datetime object indicating good till date
        if order_id is None: self.order_id = uuid.uuid4().hex  # unique identifier
        else: self.order_id = order_id

    def expired(self, date):
        if self.time_in_force == "gtc":
            # doesnt expire, until manually closed
            return False
        elif self.time_in_force == "gfd" and date >= self.time_opened + timedelta(days=1):
            # handle good for day
            return True
        elif date >= self.time_in_force:
            # anticipating that date, and time_in_force are datetime objects, or perhaps UNIX ISOstamps. 
            # either way I think that logic would work?
            return True
        else:
            return False
        
    def order_dict(self):
        """
        returns order as a dictionary
        """
        order_dict = {
            "symbol": self.symbol,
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
        return order_dict

    def print_order(self):
        # helpful for debugging / testing purposes.
        print(self.order_dict())


class MarketOrder(Order):
    """
    Market Order
    
    :param symbol: i.e. BTC or AAPL
    :param side: "BUY" or "SELL"
    :param time_opened: when the order is created
    :param size: amount of base asset to be bought or sold
    :param frac: alternative to size, 0-1 indicating the fractional amount of the base asset to be bought or sold
    :param order_id: unique identifier for the order, defaults to random uuid
    """
    def __init__(self, symbol:str, side:str, time_opened:datetime, size:float=None, frac:float=1, order_id:str=None):
        if size is not None: configuration = {"size": size}
        elif frac is not None: configuration = {"frac": frac}
        super().__init__(symbol, side, "market", configuration, time_opened, order_id=order_id)

class LimitOrder(Order):
    """
    Limit orders execute trades at the specified price or better. They may not execute immediately. 

    :param symbol: i.e. BTC or AAPL
    :param side: "BUY" or "SELL"
    :param limit_price: price which asset is bought or sold for
    :param time_opened: when the order is created
    :param time_in_force: either "gtc" good till cancelled, "gfd" good for day, or a datetime object indicating "gtd" good till date
    :param size: amount of base asset to be bought or sold
    :param frac: alternative to size, 0-1 indicating the fractional amount of the base asset to be bought or sold
    :param order_id: unique identifier for the order, defaults to random uuid
    """
    def __init__(self, symbol:str, side:str, limit_price:float, time_opened:datetime, time_in_force="gtc", size:float=None, frac:float=1, order_id:str=None):
        if size is not None: configuration = {"size": size}
        elif frac is not None: configuration = {"frac": frac}
        configuration["limit_price"] = limit_price
        configuration["time_in_force"] = time_in_force
        super().__init__(symbol, side, "limit", configuration, time_opened, order_id=order_id)
    
    def triggered(self, open, high, low, close, volume):
        """
        Checks if limit order could potentially execute at the given OHLCV bar
        """
        if self.side == "BUY":
            # limit buys execute at the limit price or lower
            # so triggers when limit price is greater than low
            return self.configuration["limit_price"] > low
        elif self.side == "SELL":
            # limit sells execute at the limit price or higher
            # so triggers when limit price is less than high
            return self.configuration["limit_price"] < high

class StopOrder(Order):
    """
    Stop orders are executed once the price of an asset hits the target price

    :param order: the market or limit order to be executed at the target price
    :param target_price: the target price which the order will be executed
    :param less_than: if True, than order executes when price dips below, else, when price rises above the target price
    :param time_opened: when the order is created
    :param time_in_force: either "gtc" good till cancelled, "gfd" good for day, or a datetime object indicating "gtd" good till date
    :param order_id: unique identifier for the order, defaults to random uuid
    """
    def __init__(self, order:Order, target_price:float, less_than:bool, time_opened:datetime, time_in_force="gtc", order_id:str=None):
        configuration = {
            "order": order,
            "target_price": target_price,
            "less_than": less_than
        }
        super().__init__(symbol=order.symbol, side=order.side, type="stop", configuration=configuration, time_opened=time_opened, time_in_force=time_in_force, order_id=order_id)

    def triggered(self, price):
        """
        Checks if stop order would be triggered for the given price
        """
        if self.configuration["less_than"]:
            return price <= self.configuration["target_price"]
        else:
            return price >= self.configuration["target_price"]


class TrailingOrder(Order):
    """
    a trailing order initiates an order based on price action relative to the min or max price since time opened.
    e.g. a trailing stop loss order initiates a sell order when the price drops some percent below the maximum price.

    :param order: the market or limit order to be executed when trailing stop is triggered
    :param price: current asset price, which is used as the first min & max values
    :param time_opened: when the order is created
    :param pct_greater_than_min: order is triggered if 100*(price - min) / min > pct_greater_than_min
    :param pct_less_than_max: order is triggered if 100*(price - max) / max < pct_greater_than_min
    :param time_in_force: either "gtc" good till cancelled, "gfd" good for day, or a datetime object indicating "gtd" good till date
    :param order_id: unique identifier for the order, defaults to random uuid
    """

    def __init__(self, order:Order, price:float, time_opened:datetime, pct_greater_than_min:float=None, pct_less_than_max:float=None, time_in_force="gtc", order_id:str=None):
        configuration = {
            "order": order,
            "pct_greater_than_min": pct_greater_than_min,
            "pct_less_than_max": pct_less_than_max
        }
        super().__init__(symbol=order.symbol, side=order.side, type="trailing", configuration=configuration, time_opened=time_opened, time_in_force=time_in_force, order_id=order_id)
        self.min = price
        self.max = price

    def triggered(self, price):
        # update min and max price
        if price < self.min: self.min = price
        if price > self.max: self.max = price

        # check if percent price change triggers order
        if self.configuration["pct_greater_than_min"] is not None:
            if 100*(price - self.min)/self.min > self.configuration["pct_greater_than_min"]:
                return True
        if self.configuration["pct_less_than_max"] is not None:
            if 100*(self.max - price)/self.max > self.configuration["pct_less_than_max"]:
                return True
        return False
        
