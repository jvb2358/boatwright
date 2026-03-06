from boatwright import Strategy
from boatwright.Orders.Order import MarketOrder
from boatwright.Indicators import stochastic_oscillator, sma, crossover

class StochasticOscillator(Strategy):
    """
    Stochastic Oscillator strategy
    """

    def __init__(self, k_period:int=14, d_period:int=3, symbol:str="BTC", strategy_id="example_stochastic_oscillator"):
        super().__init__(symbol, strategy_id=strategy_id)
        self.p["k_period"] = k_period
        self.p["d_period"] = d_period

    def calculate_signals(self, df):
        df["k"] = stochastic_oscillator(df["high"], period=self.p['k_period'])
        df["d"] = sma(df["k"], period=self.p['d_period'])
        df["trigger"] = crossover(df["k"], df["d"])
        return df
    
    def calc_prerequisite_data_length(self):
        return self.p['k_period'] + self.p['d_period']
    
    def step(self, row):
        trigger = row["trigger"]

        if trigger == 1:
            buy_order = MarketOrder(symbol=self.symbol, side="BUY", frac=0.95)
            self.place_order(buy_order)
        if trigger == -1:
            sell_order = MarketOrder(symbol=self.symbol, side="SELL", frac=1)
            self.place_order(sell_order)
    
    def plot_info(self):
        info = {
            "k": {"ax_id": "stoch_osc", "color":"C0"},
            "d": {"ax_id": "stoch_osc", "color":"C1"},
        }
        return info
    
if __name__ == "__main__":
    from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase
    from boatwright.Backtest import Backtest
    from boatwright.Brokers import BacktestBroker
    import matplotlib.pyplot as plt
    from datetime import datetime
    from boatwright.Visualization import plot_backtest

    symbol = "AAPL"
    db = CSVdatabase(source="ALPACA", debug=False, dir="~/boatwright/examples/quickstart_data/")
    start = datetime(year=2025, month=1, day=1, hour=1, minute=0)
    end = datetime(year=2025, month=12, day=31, hour=1, minute=0)

    strategy = StochasticOscillator(k_period=14, d_period=3, symbol=symbol)
    data = db.load(symbol=symbol, start=start, end=end, prerequisite_data_length=strategy.calc_prerequisite_data_length(), granularity=1, granularity_unit="DAY", verbose=True)
    broker = BacktestBroker(taker_fee=0, maker_fee=0, slippage=0, quote_symbol="USD")
    backtest = Backtest(broker=broker, strategy=strategy, data=data, debug=False)
    backtest.run(verbose=True)

    plot_backtest(backtest, candles=False)
    plt.show()