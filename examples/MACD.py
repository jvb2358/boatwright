from  QuantPyle import Strategy
from QuantPyle.Orders.Order import marketOrder

class MACD(Strategy):
    """
    A simple Moving Average Convergance Divergance (MACD) strategy
    """

    def __init__(self, fast_period:int=7, slow_period:int=14, base_symbol:str="BTC", strategy_id="example_MACD"):
        super().__init__(base_symbol, strategy_id)
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period

    def calculate_signals(self, df):
        self.df = df
        self.df["fast"] = self.calc_ema(inputs=["close"], period=self.p['fast_period'])
        self.df["slow"] = self.calc_ema(inputs=["close"], period=self.p['slow_period'])
        self.df["macd"] = self.df["fast"] - self.df["slow"]
        self.df["trigger"] = self.calc_crossover(inputs=["macd", 0])
        return self.df
    
    def calc_prerequisite_data_length(self):
        return self.p['slow_period']
    
    def step(self, index, row):
        trigger = row["trigger"]
        timestamp = row["timestamp"]

        new_orders = []
        if trigger == 1:
            buy_order = marketOrder(base_symbol=self.base_symbol, side="BUY", time_opened=timestamp, frac=0.95)
            new_orders.append(buy_order)
        if trigger == -1:
            sell_order = marketOrder(base_symbol=self.base_symbol, side="SELL", time_opened=timestamp, frac=1)
            new_orders.append(sell_order)
        return new_orders
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C0"},
            "slow": {"ax_n": 2, "color":"C1"},
            "trigger": {"ax_n": 3, "color":"magenta"},
        }
        return info
