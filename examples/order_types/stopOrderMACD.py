from boatwright import Strategy
from boatwright.Orders.Order import MarketOrder, StopOrder
from boatwright.Indicators import sma, crossover

class StopMACD(Strategy):
    """
    Moving Average Convergance Divergance (MACD) strategy with Stop Losses and Take Profits
    """

    def __init__(self, fast_period:int=7, slow_period:int=14, stop_loss_pct:float=1, take_profit_pct:float=2, symbol:str="BTC", strategy_id="example_MACD"):
        super().__init__(symbol, strategy_id)
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period
        self.p["stop_loss"] = stop_loss_pct / 100
        self.p["take_profit"] = take_profit_pct / 100
        self.in_position = False

    def calculate_signals(self, df):
        df["fast"] = sma(df["close"], period=self.p['fast_period'])
        df["slow"] = sma(df["close"], period=self.p['slow_period'])
        df["macd"] = df["fast"] - df["slow"]
        df["trigger"] = crossover(df["macd"], 0)
        return df
    
    def calc_prerequisite_data_length(self):
        return self.p['slow_period']
    
    def step(self, row):
        trigger = row["trigger"]
        datetime = row["datetime"]

        if trigger == 1 and not self.in_position:
            # buy
            buy_order = MarketOrder(symbol=self.symbol, side="BUY", time_opened=datetime, frac=0.95)
            self.broker.place_order(buy_order)

            sell_order = MarketOrder(symbol=self.symbol, side="Sell", time_opened=datetime, frac=1)
            # set stop loss
            stop_loss_price = row["close"] * (1-self.p["stop_loss"])
            self.stop_loss = StopOrder(order=sell_order, target_price=stop_loss_price, less_than=True, time_opened=datetime, time_in_force="gtc")
            self.broker.place_order(self.stop_loss)

            # set take profit
            take_profit_price = row["close"] * (1+self.p["take_profit"])
            self.take_profit = StopOrder(order=sell_order, target_price=take_profit_price, less_than=False, time_opened=datetime, time_in_force="gtc")
            self.broker.place_order(self.take_profit)
            self.in_position = True

        if self.in_position:
            # check if stop orders have been triggered
            # if triggered, cancel the other stop order
            if self.stop_loss.status == "FILLED":
                self.broker.cancel_order(self.take_profit.order_id)
                self.in_position = False
            elif self.take_profit.status == "FILLED":
                self.broker.cancel_order(self.stop_loss.order_id)
                self.in_position = False

    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C0"},
            "slow": {"ax_n": 2, "color":"C1"},
            "trigger": {"ax_n": 3, "color":"magenta"},
        }
        return info
