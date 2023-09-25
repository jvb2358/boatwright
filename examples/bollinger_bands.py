import QuantPyle
from QuantPyle.Brokers import Broker, BacktestBroker
from QuantPyle.Orders import MarketOrder, TrailingOrder
from QuantPyle.Indicators import bollinger_bands, crossover
from datetime import datetime
import matplotlib.pyplot as plt


class BollingerBands(QuantPyle.Strategy):
    """
    Bollinger Bands (BB) trading
    """

    def __init__(self, period:int=7, std_devs:int=2, symbol:str="BTC", broker:Broker=BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD"), strategy_id="BollingerBands"):
        super().__init__(symbol, broker, strategy_id)
        self.p["period"] = period
        self.p["std_devs"] = std_devs

    def calculate_signals(self, df):
        self.df = df
        self.df["avg"], self.df["lower"], self.df["upper"] = bollinger_bands(df["close"], period=self.p["period"], n_std_dev=self.p["std_devs"])
        self.df["buy_trigger"] = crossover(self.df["close"], self.df["lower"])
        self.df["sell_trigger"] = crossover(self.df["close"], self.df["upper"])
        return self.df
    
    def calc_prerequisite_data_length(self):
        return self.p['period']
    
    def step(self, row):
        buy_trigger = row["buy_trigger"]
        sell_trigger = row["sell_trigger"]
        datetime = row["datetime"]
        price = row["close"]

        if buy_trigger == -1:
            market_buy = MarketOrder(symbol=self.symbol, side="BUY", time_opened=datetime, frac=0.25)
            # buy_order = TrailingOrder(market_buy, target_pct=0.2, less_than=False, min=True, price=price, time_opened=datetime, time_in_force="gtc")
            self.broker.place_order(market_buy)
        if sell_trigger == 1:
            market_sell = MarketOrder(symbol=self.symbol, side="SELL", time_opened=datetime, frac=0.5)
            # sell_order = TrailingOrder(market_sell, target_pct=0.2, less_than=False, min=True, price=price, time_opened=datetime, time_in_force="gtc")
            self.broker.place_order(market_sell)
    
    def plot_info(self):
        info = {
            "avg": {"ax_n": 2, "color":"C0", "linestyle":"-"},
            "lower": {"ax_n": 2, "color":"C0", "linestyle":"--"},
            "upper": {"ax_n": 2, "color":"C0", "linestyle":"--"},
            "buy_trigger": {"ax_n": 3, "color":"lime"},
            "sell_trigger": {"ax_n": 3, "color":"red"},
        }
        return info

# -------------------------------------------------------

# 1. define the backtest broker model
broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")

# 2. define the strategy
strategy = BollingerBands(period=60, std_devs=2, symbol="BTC", broker=broker)

# 3. load data for the backtet (including prequisite data for necessary for signal generation)
database = QuantPyle.Data.DatabaseInterface(source="COINBASE", debug=False)
start = datetime(year=2023, month=8, day=1, hour=1, minute=0)
end = datetime(year=2023, month=8, day=15, hour=12, minute=0)
data = database.load(symbol=strategy.symbol, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), interval=1, interval_unit="min")

# 4. declare and run the backtest
backtest = QuantPyle.Backtest(strategy=strategy, data=data, debug=False)
backtest.run()

# 5. analyze results
QuantPyle.Visualization.plot_backtest(backtest)
plt.show()
