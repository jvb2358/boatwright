from alpaca.data.live import StockDataStream, CryptoDataStream
# from DataStream import DataStream


class Alpaca_Stock_DataStream():
    def __init__(self, api_key, api_secret_key, symbol):
        self.wss_client = StockDataStream(api_key, api_secret_key)
        self.symbol = symbol
    
    async def quote_data_handler(self, data):
        print(data)
    
    def subscribe(self):
        self.wss_client.subscribe_quotes(self.quote_data_handler, self.symbol)
        self.wss_client.run()


class Alpaca_Crypto_DataStream():
    def __init__(self, api_key, api_secret_key, symbol):
        self.wss_client = CryptoDataStream(api_key, api_secret_key)
        self.symbol = symbol
    
    async def quote_data_handler(self, data):
        print(data)
    
    def subscribe(self):
        # self.wss_client.subscribe_quotes(self.quote_data_handler, self.symbol)

        # there is no Suscribe bars. only quotes. Make my own it is.
        self.wss_client.subscribe_bars(self.quote_data_handler, self.symbol)
        self.wss_client.run()
