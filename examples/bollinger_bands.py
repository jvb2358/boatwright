from QuantPyle import Strategy, Backtest
from QuantPyle.Data import CSVdatabase
from QuantPyle.Brokers import Broker, BacktestBroker
from QuantPyle.Orders  import MarketOrder, TrailingOrder
from QuantPyle.Indicators import bollinger_bands, crossover
from QuantPyle.Visualization import plot_backtest
from datetime import datetime, timedelta
import matplotlib.pyplot as plt


class BollingerBands(Strategy):
    """
    An example strategy using Bollinger Bands (BB) as a technical indicator and Trailing Orders
    """

    def __init__(self, period:int=7, std_devs:int=2, symbol:str="BTC", broker:Broker=BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD"), strategy_id="BollingerBands"):
        super().__init__(symbol, broker, strategy_id)
        self.p["period"] = period
        self.p["std_devs"] = std_devs
        self.position = False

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
            # This trailing orders will execute the market order when the price increases 1% with respect to the minimum price (since order placement)
            # This should help avoid entering a trade if the price is continueing to swing down
            buy_order = TrailingOrder(market_buy, price=price, time_opened=datetime, pct_greater_than_min=0.25, time_in_force=datetime+timedelta(minutes=30))
            self.broker.place_order(buy_order)
        if sell_trigger == 1:
            market_sell = MarketOrder(symbol=self.symbol, side="SELL", time_opened=datetime, frac=0.5)
            # This trailing orders will execute the market order when the price decreases 1% with respect to the maximum price (since order placement)
            # This should help avoid exiting a trade if the price is continueing to swing up
            sell_order = TrailingOrder(market_sell, price=price, time_opened=datetime, pct_less_than_max=-0.25, time_in_force=datetime+timedelta(minutes=30))
            self.broker.place_order(sell_order)
    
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
database = CSVdatabase(source="COINBASE", debug=False)
start = datetime(year=2023, month=8, day=1, hour=1, minute=0)
end = datetime(year=2023, month=8, day=15, hour=12, minute=0)
data = database.load(symbol=strategy.symbol, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), granularity=1, granularity_unit="MINUTE")

# 4. declare and run the backtest
backtest = Backtest(strategy=strategy, data=data, debug=False)
backtest.run(verbose=True)

# 5. analyze results
plot_backtest(backtest)
plt.show()
