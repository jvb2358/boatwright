from boatwright.LiveExecution import LiveExecution
from boatwright.Visualization.live_execution_visualization2 import LiveExectutionVisualizer
from boatwright.Data.Collection.Live.CoinbaseDataStream import CoinbaseDataStream
from boatwright.Brokers.BacktestBroker import BacktestBroker
from MACD import MACD
import asyncio

broker = BacktestBroker(maker_fee=0, taker_fee=0, slippage=0, quote_symbol="USD", starting_aum=1000)
strategy = MACD(fast_period=2, slow_period=4, symbol="BTC")
datastream = CoinbaseDataStream("BTC")

live_execution = LiveExecution(strategy=strategy, data_stream=datastream, broker=broker, visualizer=None, debug=True)
visualizer = LiveExectutionVisualizer(live_executor=live_execution, update_interval=1, debug=True)

async def main():
    visualizer_task = asyncio.create_task(visualizer.run())
    live_execution_task = asyncio.create_task(live_execution.run())
    await asyncio.gather(live_execution_task, visualizer_task)
    # await asyncio.gather(live_execution_task)
    # await asyncio.gather(visualizer_task)

if __name__ == "__main__":
    asyncio.run(main())
    
    