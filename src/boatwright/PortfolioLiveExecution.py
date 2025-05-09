from .Strategy import Strategy
from .Brokers.Broker import Broker
from .Data.Collection.Live.DataStream import DataStream
from .Data.Collection.Historical.Collector import Collector
from .LiveExecution import LiveExecution
from .Logging import SignalLogger, OrderLogger
from datetime import datetime, timedelta
import asyncio

class PortfolioLiveExecution():
    """
    Executes multiple strategies in real time for a portfolio of assets.

    :param strategy_dict: dictionary with keys of asset symbols and values of Strategy objects
    :param datastream: DataStream object for collecting live data
    :param broker: Broker object for executing trades
    :param allocations: dictionary with asset symbols as keys and items of type float indicating the fraction of starting_aum to be assigned
    :param debug: boolean toggle to print debugging information to terminal

    ::

        allocations = {
            "symbol1": 0.5,
            "symbol2": 0.5
            ...
        }
    """

    def __init__(self, strategy_dict: dict, allocations: dict, datastream: DataStream, broker: Broker, debug: bool = False):
        self.strategy_dict = strategy_dict
        self.allocations = allocations
        self.datastream = datastream
        self.broker = broker
        self.debug = debug
        self.live_executions = {}
        self.symbols = list(strategy_dict.keys())

        assert(sum(list(allocations.values())) <= 1),"sum(allocations.values) must be <= 1"
        assert(allocations.keys() == strategy_dict.keys()),"allocations must have the same keys as strategy_dict"

        for symbol, strategy in strategy_dict.items():
            self.live_executions[symbol] = LiveExecution(strategy=strategy, broker=broker, allocated_frac=allocations[symbol], debug=debug)
    
    def collect_pre_req_data(self, collector:Collector, t_delta:timedelta):
        data = collector.collect(self.symbols, start=datetime.now() - t_delta, end=datetime.now(), granularity=self.datastream.granularity)
        for s in self.strategy_dict.values():
            s.set_prerequisite_data(data)
    
    def setup_logging(self, log_dir:str="./Logs", log_signals:bool=True, log_orders:bool=True, debug:bool=False):
        """
        Setup logging for live execution instance.
        """
        if log_signals:
            for symbol, live_execution in self.live_executions.items():
                clean_symbol = ''.join(e for e in symbol if e.isalnum())
                file_path =  f"{log_dir}/{clean_symbol}_data.csv"
                signal_logger = SignalLogger(strategy=live_execution.strategy, debug=debug, file_path=file_path)
                live_execution.register_listener(signal_logger)
        elif log_orders:    
            order_logger = OrderLogger(log_dir=log_dir, debug=debug)
            self.broker.register_listener(order_logger)

    async def run(self):
        """
        Asynchronously execute the datastream collection, broker, and LiveExecution tasks for each strategy.
        """
        tasks = []
        
        data_queues = {}
        for symbol, live_execution in self.live_executions.items():
            data_queues[symbol] = live_execution.queue

        # Start the datastream
        tasks.append(asyncio.create_task(self.datastream.run(data_queues)))

        # Start the broker
        tasks.append(asyncio.create_task(self.broker.run()))

        # Start LiveExecution for each strategy
        for symbol, live_execution in self.live_executions.items():
            tasks.append(asyncio.create_task(live_execution.run()))

        await asyncio.gather(*tasks)

    async def stop(self):
        """
        Stop all running tasks.
        """
        await self.datastream.stop()
        await self.broker.stop()
        for live_execution in self.live_executions.values():
            await live_execution.stop()
