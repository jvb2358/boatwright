from ..Backtest import Backtest
from ..Brokers.BacktestBroker import BacktestBroker
from ..Visualization.plot_backtest import plot_backtest
from .collect import collect_historical_data
import importlib.util
import os
import inspect
import matplotlib.pyplot as plt

def run_backtest(strategy_file: str, data_source: str=None, debug: bool = False):
    """
    boatwright command line interface for running a backtest with a specified strategy file.
    """

    print(f"Running backtest with strategy file: {strategy_file}")
    
    if not os.path.isfile(strategy_file):
        raise FileNotFoundError(f"Strategy file not found: {strategy_file}")

    # Dynamic loading of the strategy module
    spec = importlib.util.spec_from_file_location("strategy", strategy_file)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load strategy module from file: {strategy_file}")
    
    strategy_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(strategy_module)

    # Find strategy classes in the module
    strategy_classes = []
    for name, obj in inspect.getmembers(strategy_module):
        if inspect.isclass(obj) and hasattr(obj, 'calculate_signals') and hasattr(obj, 'step'):
            strategy_classes.append((name, obj))

    if not strategy_classes:
        raise ValueError("No strategy class found in the file")
    
    # If multiple classes, let user choose
    if len(strategy_classes) > 1:
        print("Multiple strategy classes found:")
        for i, (name, _) in enumerate(strategy_classes):
            print(f"{i}: {name}")
        choice = int(input("Select strategy class: "))
        strategy_class_name, strategy_class = strategy_classes[choice]
    else:
        strategy_class_name, strategy_class = strategy_classes[0]

    print(f"Selected strategy: {strategy_class_name}")

    # Get constructor parameters
    sig = inspect.signature(strategy_class.__init__)
    params = {}
    
    for param_name, param in sig.parameters.items():
        if param_name == 'self' or param_name == 'symbol':
            continue
            
        # Get parameter info
        param_type = param.annotation if param.annotation != inspect.Parameter.empty else str
        default_value = param.default if param.default != inspect.Parameter.empty else None
        
        # Prompt user for parameter value
        if default_value is not None:
            user_input = input(f"{param_name} ({param_type.__name__}) [default: {default_value}]: ").strip()
            if user_input == "":
                params[param_name] = default_value
            else:
                # Convert to appropriate type
                if param_type == int:
                    params[param_name] = int(user_input)
                elif param_type == float:
                    params[param_name] = float(user_input)
                elif param_type == bool:
                    params[param_name] = user_input.lower() in ('true', 't', 'yes', 'y', '1')
                else:
                    params[param_name] = user_input
        else:
            user_input = input(f"{param_name} ({param_type.__name__}): ").strip()
            if param_type == int:
                params[param_name] = int(user_input)
            elif param_type == float:
                params[param_name] = float(user_input)
            elif param_type == bool:
                params[param_name] = user_input.lower() in ('true', 't', 'yes', 'y', '1')
            else:
                params[param_name] = user_input

    
    
    # Collect historical data for the symbol
    symbol, data = collect_historical_data(source=data_source)

    # Create strategy instance
    strategy = strategy_class(**params, symbol=symbol)
    
    # Create broker and backtest
    maker_fee = input("Enter maker fee (default 0.4): ") or 0.4
    taker_fee = input("Enter taker fee (default 0.6): ") or 0.6
    slippage = input("Enter slippage (default 25): ") or 25
    broker = BacktestBroker(maker_fee=maker_fee, taker_fee=taker_fee, slippage=slippage, order_pf_factor=1, debug=debug)
    
    backtest = Backtest(strategy=strategy, data=data, broker=broker, debug=debug)
    
    # Run the backtest
    backtest.run(verbose=True)
    
    print(f"Backtest completed in {backtest.runtime:.2f} seconds")
    print(f"Final AUM: ${backtest.data['aum'].iloc[-1]:.2f}")

    plot_backtest(backtest)
    plt.show()
    
    return backtest
