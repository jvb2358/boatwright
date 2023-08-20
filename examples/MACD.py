from QuantPyle import Strategy
from QuantPyle.Brokers.Broker import Broker
from QuantPyle.Brokers.BacktestBroker import BacktestBroker
from QuantPyle.Orders.Order import MarketOrder

class MACD(Strategy):
    """
    Moving Average Convergance Divergance (MACD) strategy
    """

    def __init__(self, fast_period:int=7, slow_period:int=14, base_symbol:str="BTC", broker:Broker=BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD"), strategy_id="example_MACD"):
        super().__init__(base_symbol, broker, strategy_id)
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
        datetime = row["datetime"]

        if trigger == 1:
            buy_order = MarketOrder(base_symbol=self.base_symbol, side="BUY", time_opened=datetime, frac=0.95)
            self.broker.place_order(buy_order)
        if trigger == -1:
            sell_order = MarketOrder(base_symbol=self.base_symbol, side="SELL", time_opened=datetime, frac=1)
            self.broker.place_order(sell_order)
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C0"},
            "slow": {"ax_n": 2, "color":"C1"},
            "trigger": {"ax_n": 3, "color":"magenta"},
        }
        return info
