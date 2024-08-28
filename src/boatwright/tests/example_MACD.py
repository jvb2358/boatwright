import logging
import sys
strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
sys.path.append('../..')
from src.Strategy import Strategy
from src.Orders.Order import *

class MACD(Strategy):
    def __init__(self, fast_period:int, slow_period:int, product_id:str):
        super().__init__(prequisite_data_length=slow_period, strategy_id="example_MACD")
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period
        self.product_id = product_id
    
    def calculate_signals(self, df):
        self.df = df
        self.df["fast"] = self.calc_poly_fit(inputs=["close"], period=self.p["fast_period"], poly_order=1, weight=1, look_forward=0)
        self.df["slow"] = self.calc_ema(inputs=["close"], period=self.p["slow_period"])
        self.df["trigger"] = self.calc_crossover(inputs=["fast", "slow"])

    def step(self, index):
        row = self.df.iloc[index]
        new_orders = []
        if row["trigger"] == 1:
            strudel.info(' row["trigger"] == 1')
            buy_order = marketOrder(product_id=self.product_id, side="BUY", time_opened=row["timestamp"], frac=0.9)
            new_orders.append(buy_order)
        if self.df.iloc[index]["trigger"] == -1:
            strudel.info(' self.df.iloc[index]["trigger"] == -1')
            sell_order = marketOrder(product_id=self.product_id, side="SELL", time_opened=row["timestamp"], frac=1)
            new_orders.append(sell_order)
        if new_orders:
            strudel.info(' Return new_orders because new_orders')
            return new_orders
        else: 
            strudel.info(' Return None because Variable new_orders is evaluated to False')
            return None
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 1, "color":"C0"},
            "slow": {"ax_n": 1, "color":"C1"},
            "trigger": {"ax_n": 2, "color":"magenta"},
        }
        strudel.info('Method "plot_info" returns "info"')
        return info
