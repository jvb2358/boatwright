from QuantPyle.LiveExecution import LiveExecution
from QuantPyle.Data.Collection.Live.CoinbaseDataStream import CoinbaseDataStream
from QuantPyle.Brokers.BacktestBroker import BacktestBroker
from MACD import MACD
import asyncio


broker = BacktestBroker(maker_fee=0, taker_fee=0, slippage=0, quote_symbol="USD", starting_aum="1000")
strategy = MACD(fast_period=2, slow_period=4, symbol="BTC", broker=broker)
datastream = CoinbaseDataStream("BTC")

if __name__ == "__main__":
    # datastream.start()
    live_execution = LiveExecution(strategy=strategy, data_stream=datastream, visualizer=None, debug=True)
    asyncio.run(live_execution.start())
    