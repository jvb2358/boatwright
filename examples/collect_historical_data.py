from boatwright.Data.OHLCV.Historical import AlpacaPyCollector
from boatwright.Data.OHLCV.CSVdatabase import CSVdatabase
from datetime import datetime

start = datetime(year=2025, month=1, day=1, hour=0, minute=0)
end = datetime(year=2025, month=12, day=31, hour=0, minute=0)

database = CSVdatabase(source="ALPACA", debug=False, dir="./quickstart_data/")

# Collect data from Alpaca
collector = AlpacaPyCollector()
crypto_collector = AlpacaPyCollector(crypto=True)

for granularity_unit in ["MINUTE", "HOUR", "DAY"]:
    print(f"Collecting {granularity_unit} data")
    
    print("Collecting AAPL data")
    data = collector.collect("AAPL", start, end, granularity_unit) # retrieves data via Alpaca API 
    database.save("AAPL", data, granularity_unit) # saves data as .csv files
    
    print("Collecting BTC data")
    data = crypto_collector.collect("BTC/USD", start, end, granularity_unit) # retrieves data via Alpaca API 
    database.save("BTC", data, granularity_unit) # saves data as .csv files

