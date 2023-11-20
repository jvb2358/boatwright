from QuantPyle.Data.Collection.Historical.CoinbaseCollector import CoinbaseCollector
from QuantPyle.Data.CSVdatabase import CSVdatabase
from datetime import datetime

collector = CoinbaseCollector(debug=False)
database = CSVdatabase(source="COINBASE")

start = datetime(year=2023, month=6, day=1, hour=0, minute=0)
end = datetime(year=2023, month=11, day=1, hour=0, minute=0)
symbol="ETH"

for granularity_unit in ["MINUTE", "HOUR", "DAY"]:
    data = collector.collect(symbol, start, end, granularity_unit, verbose=True) # retrieves data via Coinbase API 
    database.save(symbol, data, granularity_unit, verbose=True) # saves data as .csv files