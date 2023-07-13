import json
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../../../../')))
from src.Data.Collection.Historical.Market_Data_APIs.Alpaca_Market_Data_API import Alpaca_Market_Data_API
from datetime import datetime

def read_keys(exchange):
    with open('../../../../../../../config.json') as keys_file:
        return json.load(keys_file).get(exchange)

keys_json = read_keys('ALPACA')
api_key = keys_json['key']
api_secret = keys_json['secret']
alpaca_data = Alpaca_Market_Data_API(api_key, api_secret, debug=True)

start = datetime(year=2023, month=4, day=20, hour=11, minute=0)
end = datetime(year=2023, month=4, day=20, hour=12, minute=0)
timeframe = "Min"
interval = 5
symbols = "AAPL"

bars = alpaca_data.get_stock_bars(symbols, interval, timeframe, start=start, end=end)
print(bars, "\n")

symbols = "BTC/USD"
crypto_bars = alpaca_data.get_crypto_bars(symbols, interval, timeframe, start=start, end=end)
print(crypto_bars, "\n")

symbols = "USDJPY"
forex_rates = alpaca_data.get_forex_rates(symbols, timeframe="1Min", start=start, end=end)
print(forex_rates, "\n")
