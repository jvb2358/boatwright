from boatwright.Strategy import Strategy
from boatwright.Brokers.Broker import Broker
from boatwright.Orders.OrderFlows.StopLossTakeProfit import StopLossTakeProfit
from boatwright.Indicators import sma, crossover

class StopLoss_TakeProfit_MACD(Strategy):
    """
    example MACD strategy utlizing an order flow for order generation
    """

    def __init__(self, fast_period:int=5, slow_period:int=30, stop_loss_pct:float=5, take_profit_pct:float=5, symbol:str="BTC", strategy_id=None):
        super().__init__(symbol=symbol, strategy_id=strategy_id)
        self.p["fast_period"] = fast_period
        self.p["slow_period"] = slow_period
        self.p["stop_loss_pct"] = stop_loss_pct
        self.p["take_profit_pct"] = take_profit_pct

    def calculate_signals(self, df):
        self.order_flow = StopLossTakeProfit(broker=self.broker, stop_loss_pct=self.p["stop_loss_pct"], take_profit_pct=self.p["take_profit_pct"])
        self.df = df
        df["fast"] = sma(df["close"], period=self.p['fast_period'])
        df["slow"] = sma(df["close"], period=self.p['slow_period'])
        df["macd"] = df["fast"] - df["slow"]
        df["trigger"] = crossover(df["macd"], 0)
        return self.df
    
    def calc_prerequisite_data_length(self):
        return self.p["slow_period"]
    
    def step(self, row):
        trigger = row["trigger"]
        price = row["close"]
        now = row["datetime"]
        self.order_flow.step()

        if trigger == 1:
            self.order_flow.buy(price=price, symbol=self.symbol, time=now)
        if trigger == -1:
            self.order_flow.sell(symbol=self.symbol, time=now)
    
    def plot_info(self):
        info = {
            "fast": {"ax_n": 2, "color":"C1"},
            "slow": {"ax_n": 2, "color":"C2"},
            "macd": {"ax_n": 3, "color":"C0"},
            "trigger": {"ax_n": 4, "color":"magenta"},
        }
        return info
