from abc import ABC
import uuid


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

    def __init__(self, product_id, side, type, configuration, time_opened, expiration="gtc", order_id=None):
        self.product_id = product_id  # i.e. BTC-USD
        symbols = product_id.split("-")
        self.base_symbol = symbols[0]
        self.product_symbol = symbols[1]
        self.side = side.upper() # buy, sell
        assert (self.side in ["BUY", "SELL"]), f"invalid order.side: {self.side}, must be \"BUY\" or \"SELL\""
        self.type = type.upper()  # market, stop, limit, stop_limit
        assert (self.type in ["MARKET", "STOP", "LIMIT", "STOP_LIMIT"]),f"invalid order.type: {self.type}, must be one of MARKET, STOP, LIMIT, STOP_LIMIT"
        self.configuration = configuration  # dict of order type details
        self.time_opened = time_opened
        self.time_closed = None
        self.status = "OPEN"  # either OPEN, FILLED, CANCELLED or FAILED
        self.info = None  # populated with details cooresponing to status. i.e filled order info will have avg_price, fee etc

        self.expiration = expiration
        if order_id is None:
            self.order_id = uuid.uuid4().hex  # unique identifier
        else:
            self.order_id = order_id

    def expired(self, date):
        if self.expiration == "gtc":
            # doesnt expire, until manually closed
            return False
        elif date >= self.expiration:
            # anticipating that date, and expiration are datetime objects, or perhaps UNIX ISOstamps. 
            # either way I think that logic would work?
            return True
        else:
            return False

    def print_order(self):
        # helpful for debugging / testing purposes.
        order_dict = {
            "product_id": self.product_id,
            "side": self.side,
            "type": self.type,
            "configuration": self.configuration,
            "status": self.status,
            "time_opened": self.time_opened,
            "time_closed": self.time_closed,
            "expiration": self.expiration,
            "order_id": self.order_id,
            "info": self.info
        }
        print(order_dict)


class marketOrder(Order):
    def __init__(self, product_id, side, time_opened, size=None, frac=1, order_id=None):
        if size is not None:
            configuration = {"size": size}
        elif frac is not None:
            configuration = {"frac": frac}
        super().__init__(product_id, side, "market", configuration, time_opened, order_id=order_id)


# class limitOrder(Order):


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
        super().__init__(product_id=order.product_id, side=order.side, type="stop", configuration=configuration)

    def triggered(self, price):
        if self.configuration["less_than"]:
            return price <= self.configuration["target_price"]
        else:
            return price >= self.configuration["target_price"]


class closeOutOrder(Order):
    def __init__(self, product_id):
        sell_order = marketOrder(product_id, side="SELL", size=None, frac=1)
        configuration = {
            "sell_order": sell_order,
        }
        super().__init__(product_id, side="SELL", type="CLOSE_OUT", configuration=configuration, expiration="gtc")

