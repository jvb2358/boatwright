from boatwright.Strategy import Strategy
from boatwright.Orders.Order import *
import datetime as dt

class StopMACD(Strategy):
    """
    """

    def __init__(self, fast_period:int=5, slow_period:int=30, base_symbol:str="BTC", strategy_id=None):
        super().__init__(base_symbol, strategy_id)
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period
        self.position = False

    def calculate_signals(self, df):
        self.df = df
        self.df["slow"] = self.calc_ema(inputs=["close"], period=self.p['slow_period'])
        self.df["fast"] = self.calc_ema(inputs=["close"], period=self.p['fast_period'])
        self.df["macd"] = self.df["fast"] - self.df["slow"]
        self.df["trigger"] = self.calc_crossover(inputs=["macd", 0])

        return self.df
    
    def calc_prerequisite_data_length(self):
        return self.p["slow_period"]
    
    def step(self, index, row):
        trigger = self.df["trigger"].iat[index]
        now = self.df["datetime"].iat[index]
        price = row["close"]

        new_orders = []
        if trigger == 1 and not self.position:
            time_in_force = now + dt.timedelta(minutes=15)
            buy_order = MarketOrder(base_symbol=self.base_symbol, side="BUY", time_opened=now, frac=0.95)
            stop_order = StopOrder(buy_order, price+25, False, now, time_in_force=time_in_force)
            new_orders.append(stop_order)
            self.position = True
        if trigger == -1 and self.position:
            time_in_force = now + dt.timedelta(minutes=15)
            sell_order = MarketOrder(base_symbol=self.base_symbol, side="SELL", time_opened=now, frac=1)
            stop_order = StopOrder(sell_order, price-25, False, now, time_in_force=time_in_force)
            new_orders.append(stop_order)
            self.position = False
        return new_orders
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C1"},
            "slow": {"ax_n": 2, "color":"C2"},
            "macd": {"ax_n": 3, "color":"C0"},
            "trigger": {"ax_n": 4, "color":"magenta"},
        }
        return info
