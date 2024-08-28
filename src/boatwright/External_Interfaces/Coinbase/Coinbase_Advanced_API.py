import requests
from requests.auth import AuthBase
import time
import hmac
import hashlib
import json
import uuid
import datetime


class CoinbaseAdvancedAuth(AuthBase):
    """
    python requests authenitification class for Coinbase api v3
    https://docs.cloud.coinbase.com/advanced-trade-api/docs/rest-api-auth
    """
    def __init__(self, api_key, secret_key):
        self.api_key = api_key
        self.secret_key = secret_key

    def get_auth_headers(self, timestamp, message):
        # encodes message, aka signature, and puts it in the headers dict
        signature = hmac.new(self.secret_key.encode('utf-8'), message.encode('utf-8'), digestmod=hashlib.sha256).digest().hex()
        return {
            'accept': 'application/json',
            'CB-ACCESS-SIGN': signature,
            'CB-ACCESS-TIMESTAMP': timestamp,
            'CB-ACCESS-KEY': self.api_key,
        }

    def __call__(self, request):
        # formats the request per the Authentification requirements of Coinbase API v3:
        # request.method = GET or POST (Capitalized)
        # request.url = "https://api.coinbase.com/api/v3/brokerage/accounts" (example)
        # request.message = timestamp + request.method + path_url + body (and then encoded with api secret key as seed)
        # path_url = "/api/v3/brokerage/accounts" (example)

        # convenient to extract path_url from request.url by removing "https://api.coinbase.com" and any querying values, i.e. anything after "?"
        path_url = request.url.replace("https://api.coinbase.com", "").split('?')[0]
        timestamp = str(int(time.time()))  # Coinbase only takes timestamp as integer (aka +/- 30sec)
        message = timestamp + request.method + path_url + str(request.body or '')
        request.headers.update(self.get_auth_headers(timestamp, message))
        strudel.info('Method "__call__" returns "request"')
        return request


class CoinbaseAdvanced():
    """
    HTTP/REST Client for Coinbase api v3
    """

    def __init__(self, api_key, api_secret, debug=False):
        self.api_url = "https://api.coinbase.com"
        self.timeout = 10
        self.session = requests.Session()
        self.auth = CoinbaseAdvancedAuth(api_key, api_secret)
        self.debug = debug

    def get(self, path_url, params=None):
        """"generic post request structure"""
        if self.debug:
            print("Coinbase API interface get request")
            print("params: ", params)
        response = self.session.request(
            method='GET',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            params=params
        )
        try:
            response = response.json()
        except:
            print(response)
            raise ValueError("Coinbase API error")
        strudel.info('Method "get" returns "response"')
        return response

    def post(self, path_url, data):
        """"generic post request structure"""
        if self.debug:
            print("Coinbase API interface post request")
            print(data)
        data = json.dumps(data)
        response = self.session.request(
            method='POST',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            data=data
        ).json()
        strudel.info('Method "post" returns "response"')
        return response

    def format_date(self, date):
        """convert datetime objects to the Coinbase accepted date format: utc isoformat timestamps"""
        # Some outstanding confusion about v3 api datetime format:
        # https://forums.coinbasecloud.dev/t/create-order-request-body/2260/10
        # API actually expects it in the ISO_OFFSET_DATE_TIME format. example: 2022-12-27T04:16:47.571-05:00
        date = date.astimezone(datetime.timezone.utc).isoformat()
        if self.debug: 
            print("formatted date: ", date)
        strudel.info('Method "format_date" returns "date"')
        return date

    # -----------------------------------------------------------------------------------
    # --------------- ACCOUNTS ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def list_accounts(self):
        """lists your coinbase accounts, wallets etc"""
        path_url = "/api/v3/brokerage/accounts"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)

    def get_account(self, account_uuid):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getaccount

        Get a list of information about an account, given an account UUID.
        """
        path_url = "/api/v3/brokerage/accounts/" + account_uuid
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)

    # -----------------------------------------------------------------------------------
    # --------------- ORDERS ------------------------------------------------------------
    # -----------------------------------------------------------------------------------

    # --------------- create_orders ---------------------

    def create_order(self, product_id:str, side:str, order_configuration:dict, client_order_id:str=str(uuid.uuid1())):
        """
        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param client_order_id: unique uuid for the order
        :param order_configuration: specification of order type and info

        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_postorder

        parent function for all "create_order" requests - 
        
        * market_market_ioc
        * limit_limit_gtc
        * limit_limit_gtd
        * stop_limit_stop_limit_gtc
        * stop_limit_stop_limit_gtd

        """

        path_url = "/api/v3/brokerage/orders"
        data = {
            "client_order_id": client_order_id,
            "product_id": product_id,
            "side": side,
            "order_configuration": order_configuration
        }
        strudel.info('Return self.post( path_url data)')
        return self.post(path_url, data)

    def create_market_market_ioc(self, product_id:str, side:str, quote_size:float, base_size:float, client_order_id:str=str(uuid.uuid1())):
        """
        Create a market order

        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param quote_size: Amount of quote currency to spend on order. Required for BUY orders.
        :param base_size: Amount of base currency to spend on order. Required for SELL orders.
        :param client_order_id: unique uuid for the order
        """

        order_configuration = {"market_market_ioc": {}}
        if side == "BUY":
            strudel.info(' Assign order_configuration["market_market_ioc"]["quote_size"]=str( quote_size) because side({side}) == "BUY"')
            order_configuration["market_market_ioc"]["quote_size"] = str(quote_size)
        elif side == "SELL":
            strudel.info(' Assign order_configuration["market_market_ioc"]["base_size"]=str( base_size) because side({side}) == "SELL"')
            order_configuration["market_market_ioc"]["base_size"] = str(base_size)
        else:
            # raise error
            print("bad side")
            return None
        strudel.info('Return self.create_order( product_id side order_configuration client_order_id)')
        return self.create_order(product_id, side, order_configuration, client_order_id)

    def create_limit_limit_gtc(self, product_id:str, side:str, base_size:float, limit_price:float, post_only:bool=True, client_order_id:str=str(uuid.uuid1())):
        """
        Create a limit order, good till canceled (never expires)

        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param base_size: Amount of base currency to spend on order
        :param limit_price: Ceiling price for which the order should get filled
        :param post_only: The Post-Only Limit order option ensures that the limit order will be added to the order book and not match a pre-existing order. If your order would cause a match with a pre-existing order, your post-only limit order will be canceled
        :param client_order_id: unique uuid for the order

        """

        order_configuration = {"limit_limit_gtc": {}}
        order_configuration["limit_limit_gtc"]["base_size"] = str(base_size)
        order_configuration["limit_limit_gtc"]["limit_price"] = str(limit_price)
        order_configuration["limit_limit_gtc"]["post_only"] = post_only
        strudel.info('Return self.create_order( product_id side order_configuration client_order_id)')
        return self.create_order(product_id, side, order_configuration, client_order_id)

    def create_limit_limit_gtd(self, product_id:str, side:str, base_size:float, limit_price:float, end_time:datetime.date, post_only:bool=True, client_order_id:str=str(uuid.uuid1())):
        """
        Create a limit order, good till date

        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param base_size: Amount of base currency to spend on order
        :param limit_price: Ceiling price for which the order should get filled
        :param end_time: Time at which the order should be cancelled if it's not filled
        :param post_only: The Post-Only Limit order option ensures that the limit order will be added to the order book and not match a pre-existing order. If your order would cause a match with a pre-existing order, your post-only limit order will be canceled
        :param client_order_id: unique uuid for the order

        """

        if not isinstance(end_time, datetime.date):
            print("please pass end_time as a datetime object.")
            return None

        order_configuration = {"limit_limit_gtd": {}}
        order_configuration["limit_limit_gtd"]["base_size"] = str(base_size)
        order_configuration["limit_limit_gtd"]["limit_price"] = str(limit_price)
        order_configuration["limit_limit_gtd"]["end_time"] = self.format_date(end_time)
        order_configuration["limit_limit_gtd"]["post_only"] = post_only
        strudel.info('Return self.create_order( product_id side order_configuration client_order_id)')
        return self.create_order(product_id, side, order_configuration, client_order_id)

    def stop_limit_stop_limit_gtc(self, product_id:str, side:str, base_size:float, limit_price:float, stop_price:float, stop_direction:str, client_order_id:str=str(uuid.uuid1())):
        """
        Create a stop limit order, good till cancelled

        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param base_size: Amount of base currency to spend on order
        :param limit_price: Ceiling price for which the order should get filled
        :param stop_price: Price at which the order should trigger - if stop direction is Up, then the order will trigger when the last trade price goes above this, otherwise order will trigger when last trade price goes below this price.
        :param stop_direction: possible values - "UNKNOWN_STOP_DIRECTION", "STOP_DIRECTION_STOP_UP", "STOP_DIRECTION_STOP_DOWN"
        :param client_order_id: unique uuid for the order
        """

        order_configuration = {"stop_limit_stop_limit_gtc": {}}
        order_configuration["stop_limit_stop_limit_gtc"]["base_size"] = str(base_size)
        order_configuration["stop_limit_stop_limit_gtc"]["limit_price"] = str(limit_price)
        order_configuration["stop_limit_stop_limit_gtc"]["stop_price"] = str(stop_price)
        order_configuration["stop_limit_stop_limit_gtc"]["stop_direction"] = stop_direction
        strudel.info('Return self.create_order( product_id side order_configuration client_order_id)')
        return self.create_order(product_id, side, order_configuration, client_order_id)

    def stop_limit_stop_limit_gtd(self, product_id:str, side:str, base_size:float, limit_price:float, stop_price:float, stop_direction:str, end_time:datetime.date, client_order_id:str=str(uuid.uuid1())):
        """
        Create a stop limit order, good till date

        :param product_id: e.g. 'BTC-USD'
        :param side: possible values - "UNKNOWN_ORDER_SIDE", "BUY", "SELL"
        :param base_size: Amount of base currency to spend on order
        :param limit_price: Ceiling price for which the order should get filled
        :param stop_price: Price at which the order should trigger - if stop direction is Up, then the order will trigger when the last trade price goes above this, otherwise order will trigger when last trade price goes below this price.
        :param stop_direction: possible values - "UNKNOWN_STOP_DIRECTION", "STOP_DIRECTION_STOP_UP", "STOP_DIRECTION_STOP_DOWN"
        :param end_time: Time at which the order should be cancelled if it's not filled
        :param client_order_id: unique uuid for the order
        """

        if not isinstance(end_time, datetime.date):
            print("please pass end_date as a datetime object.")
            return None

        order_configuration = {"stop_limit_stop_limit_gtd": {}}
        order_configuration["stop_limit_stop_limit_gtd"]["base_size"] = str(base_size)
        order_configuration["stop_limit_stop_limit_gtd"]["limit_price"] = str(limit_price)
        order_configuration["stop_limit_stop_limit_gtd"]["stop_price"] = str(stop_price)
        order_configuration["stop_limit_stop_limit_gtd"]["stop_direction"] = stop_direction
        order_configuration["stop_limit_stop_limit_gtd"]["end_time"] = self.format_date(end_time)
        strudel.info('Return self.create_order( product_id side order_configuration client_order_id)')
        return self.create_order(product_id, side, order_configuration, client_order_id)

    def get_order(self, order_id):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_gethistoricalorder

        get a single order by order ID
        """
        
        path_url = "/api/v3/brokerage/orders/historical/" + order_id
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)

    def cancel_orders(self, order_ids:list):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_cancelorders

        Initiate cancel requests for one or more orders.
        
        :param order_ids: list of order_ids as strings
        """
        
        path_url = "/api/v3/brokerage/orders/batch_cancel"
        data = {
            "order_ids": order_ids,
        }
        strudel.info('Return self.post( path_url data)')
        return self.post(path_url, data)

    def list_orders(self, product_id=None, order_status=None, limit=None, start_date=None, end_date=None, user_native_currency=None, order_type=None, order_side=None, cursor=None, product_type=None, order_placement_source=None, debug=False):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_gethistoricalorders

        Get a list of orders filtered by optional query parameters (product_id, order_status, etc)
        """
        path_url = "/api/v3/brokerage/orders/historical/batch"

        possible_queries = ["product_id", "order_status", "limit", "start_date", "end_date", "user_native_currency", "order_type", "order_side", "cursor", "product_type", "order_placement_source"]
        params = {}
        for query in possible_queries:
            if eval(query) is not None:
                strudel.info(' eval( query) is not None')
                if query == "start_date" or query == "end_date":
                    strudel.info(' Assign params[query]=self.format_date( eval( query)) because query({query}) == "start_date" BoolOp query({query}) == "end_date"')
                    params[query] = self.format_date(eval(query))
                else:
                    strudel.info(' Assign params[query]=eval( query) because Condition: not (query({query}) == "start_date" BoolOp query({query}) == "end_date")')
                    params[query] = eval(query)

        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    def list_fills(self, order_id=None, product_id=None, start_sequence_timestamp=None, end_sequence_timestamp=None, limit=None, cursor=None):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getfills

        Get a list of fills filtered by optional query parameters (product_id, order_id, etc).
        """
        path_url = "/api/v3/brokerage/orders/historical/fills"

        possible_queries = ["order_id", "product_id", "limit", "start_sequence_timestamp", "end_sequence_timestamp", "limit", "cursor"]
        params = {}
        for query in possible_queries:
            if eval(query) is not None:
                strudel.info(' eval( query) is not None')
                if query == "start_sequence_timestamp" or query == "end_sequence_timestamp":
                    strudel.info(' Assign params[query]=self.format_date( eval( query)) because query({query}) == "start_sequence_timestamp" BoolOp query({query}) == "end_sequence_timestamp"')
                    params[query] = self.format_date(eval(query))
                else:
                    strudel.info(' Assign params[query]=eval( query) because Condition: not (query({query}) == "start_sequence_timestamp" BoolOp query({query}) == "end_sequence_timestamp")')
                    params[query] = eval(query)

        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    # -----------------------------------------------------------------------------------
    # ------------------------ PRODUCTS -------------------------------------------------
    # -----------------------------------------------------------------------------------

    def list_products(self, limit=None, offset=None, product_type=None):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getproducts

        Get a list of the available currency pairs for trading.
        """
        path_url = "/api/v3/brokerage/products"
        possible_queries = ["limit", "offset", "product_type"]

        params = {}
        for query in possible_queries:
            if self.debug: 
                print("coinbase api list products")
                print(query, eval(query))
            if eval(query) is not None:
                strudel.info(' Assign params[query]=eval( query) because eval( query) is not None')
                params[query] = eval(query)

        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    def get_product(self, product_id): 
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getproduct
        
        Get information on a single product by product ID.
        """
        path_url = "/api/v3/brokerage/products/" + product_id
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)

    def get_product_candles(self, product_id, start, end, granularity="UNKNOWN_GRANULARITY"):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getcandles
        """
        granularity_options = ["ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "TWO__HOUR", "SIX_HOUR", "ONE_DAY"]
        if granularity not in granularity_options:
            print("granularity must be one of: ")
            print(granularity_options)
            return None

        path_url = "/api/v3/brokerage/products/{product_id}/candles".format(product_id=product_id)
        
        # For some reason, get_product uses a different timestamp format.... grrrr
        params = {
            "start": int(datetime.datetime.timestamp(start)), 
            "end": int(datetime.datetime.timestamp(end)),
            "granularity": granularity
        }
        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    def get_market_trades(self, product_id, limit):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_getmarkettrades
        """
        path_url = "/api/v3/brokerage/products/{product_id}/ticker".format(product_id=product_id)
        params = {
            "limit": limit
        }
        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    # --------------------------------------------------------------------------------------------------
    # -------------------------------- FEES ------------------------------------------------------------
    # --------------------------------------------------------------------------------------------------

    def get_transactions_summary(self, start_date=None, end_date=None, user_native_currency=None, product_type=None):
        """
        https://docs.cloud.coinbase.com/advanced-trade-api/reference/retailbrokerageapi_gettransactionsummary
        """
        path_url = "/api/v3/brokerage/transaction_summary"
        possible_queries = ["start_date", "end_date", "user_native_currency", "product_type"]

        params = {}
        for query in possible_queries:
            if self.debug:
                print("coinbase api get transactions summary") 
                print(query, eval(query))
            if eval(query) is not None:
                strudel.info(' eval( query) is not None')
                if query == "start_date" or query == "end_date":
                    strudel.info(' Assign params[query]=self.format_date( eval( query)) because query({query}) == "start_date" BoolOp query({query}) == "end_date"')
                    params[query] = self.format_date(eval(query))
                else:
                    strudel.info(' Assign params[query]=eval( query) because Condition: not (query({query}) == "start_date" BoolOp query({query}) == "end_date")')
                    params[query] = eval(query)
        strudel.info('Return self.get( path_url)')
        return self.get(path_url, params=params)

    # --------------------------------------------------------------------------------------------------
    # --------------------------- additional methods ---------------------------------------------------
    # --------------------------------------------------------------------------------------------------

    def get_product_account(self, product:str):
        """
        gets account for a single product 
        :param product: e.g. "BTC"
        """
        accounts = self.list_accounts()["accounts"]
        if self.debug:
            print("accounts: ", accounts)
        account = next(account for account in accounts if account["currency"] == product)
        strudel.info('Return self.get_account( account["uuid"])')
        return self.get_account(account["uuid"])
