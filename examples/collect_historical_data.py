from QuantPyle.Data.Collection.Historical.CoinbaseCollector import CoinbaseCollector
from datetime import datetime

collector = CoinbaseCollector(debug=True)

start = datetime(year=2023, month=5, day=1, hour=0, minute=0)
end = datetime(year=2023, month=9, day=15, hour=0, minute=0)
df = collector.collect("BTC", start, end, )