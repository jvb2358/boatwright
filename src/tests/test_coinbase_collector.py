import sys
sys.path.append('../..')
from src.Candles.Collecting import CoinbaseCollector
from datetime import datetime

collector = CoinbaseCollector(debug=True)

start = datetime(year=2023, month=3, day=4, hour=11, minute=0)
end = datetime(year=2023, month=3, day=4, hour=12, minute=0)
df = collector.collect("BTC-USD", start, end)