from boatwright.LiveExecution import LiveExecution
from boatwright.Logging import SignalLogger, OrderLogger
from boatwright.Visualization.live_execution_visualization2 import LiveExecutionVisualizer
from boatwright.Data.Collection.Live.AlpacaPyBars import AlpacaPyBars
from boatwright.Data.Collection.Historical.AlpacaPyCollector import AlpacaPyCollector
from boatwright.Brokers.BacktestBroker import BacktestBroker
from boatwright.Brokers.AlpacaPyBroker import AlpacaPyBroker
from MACD import MACD
import asyncio
from datetime import datetime, timedelta


# Yeahhhhhh. This is broken. Have fun future Jon

broker = BacktestBroker(maker_fee=0, taker_fee=0, slippage=0, quote_symbol="USD", starting_aum=1000)
# broker = AlpacaPyBroker(broker_name="ALPACA_PAPER", paper=True, debug=True)

strategy = MACD(fast_period=2, slow_period=4, symbol="BTC")
datastream = AlpacaPyBars(symbols="BTC/USD", granularity="1-min", crypto=True, debug=False)
collector = AlpacaPyCollector(crypto=True)
live_execution = LiveExecution(strategy=strategy, broker=broker, debug=True)

start = datetime.now() - timedelta(weeks=1)
end = datetime.now()
data = collector.collect(strategy.symbol, start, end, granularity="MINUTE")
live_execution.set_prerequisite_data(data)

signal_logger = SignalLogger(strategy=strategy, debug=False)
live_execution.register_listener(signal_logger)
order_logger = OrderLogger(debug=False)
broker.register_listener(order_logger)
visualizer = LiveExecutionVisualizer(live_executor=live_execution, update_interval=20, debug=True)

async def main():
    live_execution_task = asyncio.create_task(live_execution.run())
    datastream_task = asyncio.create_task(datastream.run(live_execution.queue))
    await asyncio.gather(live_execution_task, datastream_task)
    
if __name__ == "__main__":
    asyncio.run(main())
    
    