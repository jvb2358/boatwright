from boatwright.LiveExecution import LiveExecution
from boatwright.Visualization.live_execution_visualization2 import LiveExectutionVisualizer
from boatwright.Data.Collection.Live.CoinbaseDataStream import CoinbaseDataStream
from boatwright.Data.Collection.Live.AlpacaCryptoBars import AlpacaCryptoBars
from boatwright.Data.Collection.Live.AlpacaStockBars import AlpacaStockBars
from boatwright.Brokers.BacktestBroker import BacktestBroker
from MACD import MACD
import asyncio

broker = BacktestBroker(maker_fee=0, taker_fee=0, slippage=0, quote_symbol="USD", starting_aum=1000)
strategy = MACD(fast_period=2, slow_period=4, symbol="BTC")
# datastream = CoinbaseDataStream("BTC")
datastream = AlpacaCryptoBars("BTC", granularity="1-min", debug=True)
# datastream = AlpacaStockBars("AAPL", granularity="1-min", debug=True)

live_execution = LiveExecution(strategy=strategy, broker=broker, debug=True)
visualizer = LiveExectutionVisualizer(live_executor=live_execution, update_interval=20, debug=True)

async def main():
    visualizer_task = asyncio.create_task(visualizer.run())
    live_execution_task = asyncio.create_task(live_execution.run())
    datastream_task = asyncio.create_task(datastream.run(live_execution.queue))
    await asyncio.gather(live_execution_task, datastream_task, visualizer_task)
    # await asyncio.gather(live_execution_task)
    # await asyncio.gather(visualizer_task)

if __name__ == "__main__":
    asyncio.run(main())
    
    