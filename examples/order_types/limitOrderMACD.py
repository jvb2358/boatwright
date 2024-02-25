from boatwright.Strategy import Strategy
from boatwright.Orders.Order import *
from boatwright.Indicators import sma, crossover
import datetime as dt


class LimitMACD(Strategy):
    """
    MACD strategy, using limit orders
    """

    def __init__(self, fast_period:int=5, slow_period:int=30, time_in_force=dt.timedelta(minutes=5), symbol:str="BTC", strategy_id=None):
        super().__init__(symbol, strategy_id)
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period
        self.p["time_in_force"] = time_in_force

    def calculate_signals(self, df):
        df["fast"] = sma(df["close"], period=self.p['fast_period'])
        df["slow"] = sma(df["close"], period=self.p['slow_period'])
        df["macd"] = df["fast"] - df["slow"]
        df["trigger"] = crossover(df["macd"], 0)
        return df
    
    def calc_prerequisite_data_length(self):
        return self.p["slow_period"]
    
    def step(self, row):
        trigger = row["trigger"]
        now = row["datetime"]
        close = row["close"]

        if trigger == 1:
            time_in_force = now + self.p["time_in_force"]
            buy_order = LimitOrder(symbol=self.symbol, side="BUY", limit_price=close, time_opened=now, time_in_force=time_in_force, frac=0.95)
            self.broker.place_order(buy_order)
        
        if trigger == -1:
            time_in_force = now + self.p["time_in_force"]
            sell_order = LimitOrder(symbol=self.symbol, side="SELL", limit_price=close, time_opened=now, time_in_force=time_in_force, frac=1)
            self.broker.place_order(sell_order)
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C1"},
            "slow": {"ax_n": 2, "color":"C2"},
            "macd": {"ax_n": 3, "color":"C0"},
            "trigger": {"ax_n": 4, "color":"magenta"},
        }
        return info
