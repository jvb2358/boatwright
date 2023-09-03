import requests
from .....Brokers.broker_APIs.Alpaca_Trading_API import AlpacaAuth
import time
import hmac
import hashlib
import json
import uuid
from datetime import datetime, timezone # day month year hour minute seconds
from datetime import date # day month year
import pytz

class Alpaca_Market_Data_API():
	def __init__(self, api_key, api_secret, debug=False):
		self.api_url = "https://data.alpaca.markets/"
		self.timeout = 10
		self.session = requests.Session()
		self.auth = AlpacaAuth(api_key, api_secret)
		self.debug = debug


	def get(self, path_url, params=None):
		""""generic post request structure"""
		if self.debug:
			print("Alpaca Market API interface get request")
			print("path_url: ", path_url)
			print("params: ", params)
		response = self.session.request(
			method='GET',
			url=self.api_url + path_url,
			timeout=self.timeout,
			auth=self.auth,
			params=params
		).json()
		return response

	def timeframe(self, interval:int, timeframe:str):
		"""
		Ensure timeframe is consistent with Alpaca requirements
		"""
		timeframes = ["Min","T","Hour","H","Day", "D", "Week", "W", "Month", "M"]
		assert(timeframe in timeframes), f"Alpaca_Market_Data_API.get_bars(): timeframe must be one of {timeframes}"
		if timeframe == "Min" or "T":
			assert (interval >=1 and interval <= 59), "Alpaca_Market_Data_API.get_bars(): minute interval must be 1 <= interval <= 59"
		elif timeframe == "Hour" or "H":
			assert (interval >=1 and interval <= 23), "Alpaca_Market_Data_API.get_bars(): hour interval must be 1 <= interval <= 23"
		elif timeframe == "Day" or "D":
			assert (interval == 1), "Alpaca_Market_Data_API.get_bars(): day interval must be 1"
		elif timeframe == "Week" or "W":
			assert (interval == 1), "Alpaca_Market_Data_API.get_bars(): week interval must be 1"
		elif timeframe == "Month" or "M":
			months = [1,2,3,4,6,12]
			assert (interval in months), f"Alpaca_Market_Data_API.get_bars(): week interval must be one of {months}"
		return str(interval) + timeframe
	
	# -----------------------------------------------------------------------------------
    # ----------------- STOCKS ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

	def get_stock_bars(self, symbols:str, interval:int, timeframe:str, start:datetime=None, end:datetime=None, limit:int=None, adjustment:str=None, asof:date=None, feed:str="iex", currency:str="USD", page_token:str=None):
		"""
		The historical stock bars API provides aggregates for a list of stock symbols between the specified dates.

		The returned results are sorted by symbol first then by bar timestamp.
		This means that you are likely to see only one symbol in your first response if there are enough bars for that symbol to hit the limit you requested on that request.

		In these situations if you keep requesting again with the next_page_token you will eventually reach the next symbols if any bars were found for them.

		https://docs.alpaca.markets/reference/stockbars
		"""
		
		# Gets the params, and clear out any which are None
		params = locals()
		params.pop('self', None)
		args = {}
		for key, item in params.items():
			if item is not None:
				args[key] = item
			if key in ["start", "end"]:
				# convert datetime to RFC-3339 format
				args[key] = item.astimezone().isoformat()
		
		if "asof" in args:
			args["asof"] = asof.isoformat()
		
		# convert interval / timframe to the alpaca consistent timeframe parameter
		args["timeframe"] = self.timeframe(interval, timeframe)
		args.pop("interval", None)

		path_url = "v2/stocks/bars"
		return self.get(path_url, args)
	
	# -----------------------------------------------------------------------------------
    # ----------------- CRYPTO ----------------------------------------------------------
    # -----------------------------------------------------------------------------------
	
	def get_crypto_bars(self, symbols:str, interval:int, timeframe:str, start:datetime=None, end:datetime=None, limit:int=None, page_token:str=None, loc:str="us"):
		"""
		The crypto bars API provides historical aggregates for a list of crypto symbols between the specified dates.
		https://docs.alpaca.markets/reference/v1beta3cryptobars
		"""
		
		# Gets the params, and clear out any which are None
		params = locals() 
		params.pop('self', None)
		args = {}
		for key, item in params.items():
			if item is not None:
				args[key] = item
			if key in ["start", "end"]:
				# convert datetime to RFC-3339 format
				args[key] = item.astimezone().isoformat()

		# convert interval / timframe to the alpaca consistent timeframe parameter
		args["timeframe"] = self.timeframe(interval, timeframe)
		args.pop("interval", None)

		path_url = f"v1beta3/crypto/{loc}/bars"
		args.pop("loc", None)
		return self.get(path_url, args)
	
	# -----------------------------------------------------------------------------------
    # ----------------- FOREX -----------------------------------------------------------
    # -----------------------------------------------------------------------------------
	
	def get_forex_rates(self, currency_pairs:str, timeframe:str="1Min", start:datetime=None, end:datetime=None, limit:int=1000, page_token:str=None):
		"""
		Get historical forex rates for the given currency pairs in the given time interval, and at the given timeframe (snapshot frequency).
		https://docs.alpaca.markets/reference/rates
		"""
		
		path_url = "v1beta1/forex/rates"
		timeframes = ["5Sec", "5S", "1Min", "1T"]
		assert (timeframe in timeframes), f"timeframe must be one of {timeframes}"
		args = {}
		if start is not None:
			args["start"] = start.astimezone().isoformat()
		if end is not None:
			args["end"] = end.astimezone().isoformat() 
		if limit is not None:
			args["limit"] = limit
		if page_token is not None:
			args["page_token"] = page_token
		
		return self.get(path_url, args)

		

