import logging
import requests
from requests.auth import AuthBase
import time
import hmac
import hashlib
import json
import uuid
import datetime


strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class AlpacaAuth(AuthBase):
    """
    https://docs.alpaca.markets/docs/authentication-1
    """
    def __init__(self, api_key, secret_key):
        self.api_key = api_key
        self.secret_key = secret_key

    def get_auth_headers(self):
        # is it just me or should they not be asking for the secret key??? isnt the whole point that it doesnt get distributed anywhere??
        return {
            'accept': 'application/json',
            'APCA-API-KEY-ID': self.api_key,
            'APCA-API-SECRET-KEY': self.secret_key,
        }

    def __call__(self, request):
        request.headers.update(self.get_auth_headers())
        strudel.info('Method "__call__" returns "request"')
        return request

class AlpacaTrading():
    """
    HTTP/REST Client for Alpaca Trading API
    The rate limit is 200 requests every minute per API key.
    """

    def __init__(self, api_key, api_secret, paper=False, debug=False):
        if paper:
            strudel.info(' Assign self.api_url="https://paper-api.alpaca.markets/v2/" because paper')
            self.api_url = "https://paper-api.alpaca.markets/v2/"
        else:
            strudel.info(' Assign self.api_url="https://api.alpaca.markets/v2/" because Variable paper is evaluated to False')
            self.api_url = "https://api.alpaca.markets/v2/"

        self.timeout = 10
        self.session = requests.Session()
        self.auth = AlpacaAuth(api_key, api_secret)
        self.debug = debug

    def get(self, path_url, params=None):
        """"generic post request structure"""
        if self.debug:
            print("Alpaca API interface get request")
            print("path_url: ", path_url)
            print("params: ", params)
        response = self.session.request(
            method='GET',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            params=params
        ).json()
        strudel.info('Method "get" returns "response"')
        return response

    def post(self, path_url, data):
        """"generic post request structure"""
        if self.debug:
            print("Alpaca API interface post request")
            print("path_url: ", path_url)
            print("data", data)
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

    def delete(self, path_url, params=None):
        """"generic delete request structure"""
        if self.debug:
            print("Alpaca API interface delete request")
            print("path_url: ", path_url)
            print("params: ", params)
        response = self.session.request(
            method='DELETE',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            params=params
        )
        strudel.info('Method "delete" returns "response"')
        return response
    
    # -----------------------------------------------------------------------------------
    # ---------------- ACCOUNT ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def retrieve_account(self):
        """
        https://docs.alpaca.markets/reference/retrieve-account
        """
        path_url = "account"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)
    
    # -----------------------------------------------------------------------------------
    # ----------------- ASSETS ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def get_assets(self):
        """
        https://docs.alpaca.markets/reference/retrieving-all-assets
        """
        path_url = "assets"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)
    
    def get_asset_by_id(self, symbol_or_asset_id):
        """
        https://docs.alpaca.markets/reference/retrieving-an-asset-by-id-or-symbol
        """
        path_url = f"assets/{symbol_or_asset_id}"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)


    # -----------------------------------------------------------------------------------
    # ----------------- POSITIONS -------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def get_an_open_position(self, symbol_or_asset_id):
        """
        Retrieves the account’s open position for the given symbol or assetId.
        https://docs.alpaca.markets/reference/getopenposition
        """
        path_url = f"positions/{symbol_or_asset_id}"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)

    def get_all_open_positions(self):
        """
        Retrieves a list of the account’s open positions
        https://docs.alpaca.markets/reference/getallopenpositions
        """
        path_url = "positions/"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)
    
    # -----------------------------------------------------------------------------------
    # ----------------- ORDERS ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def post_order(self, symbol:str, side:str, type:str, time_in_force:str, qty:str=None, notional:str=None, limit_price:str=None, stop_price:str=None, trail_price:str=None, trail_percent:str=None, extended_hours:bool=False, client_order_id:str=None, order_class:str=None, take_profit:dict=None, stop_loss:dict=None):
        """
        Places a new order for the given account. An order request may be rejected if the account is not authorized for trading, or if the tradable balance is insufficient to fill the order.
        https://docs.alpaca.markets/reference/submit-an-order
        https://docs.alpaca.markets/docs/orders-at-alpaca
        """
        params = locals()
        params.pop('self', None)
        path_url = "orders"
        # lil cheeky, but this populates data with any parameters that are not 'None'. Totally worth the googling it took to save 10 lines of code.
        data = {}
        for key, item in params.items():
            if item is not None:
                strudel.info(' Assign data[key]=item because item is not None')
                data[key] = item
        strudel.info('Return self.post( path_url data)')
        return self.post(path_url, data)
    
    def get_order_by_id(self, order_id):
        """
        gets order by broker order_id
        https://docs.alpaca.markets/reference/retrieve-an-order-by-id
        """
        path_url = f"orders/{order_id}"
        strudel.info('Return self.get( path_url)')
        return self.get(path_url)
    
    def get_order_by_client_id(self, client_order_id):
        """
        gets order by client order_id
        https://docs.alpaca.markets/reference/retrieve-an-order-by-id
        """
        path_url = "orders:by_client_order_id"
        params = {"client_order_id": client_order_id}
        strudel.info('Return self.get( path_url params)')
        return self.get(path_url, params)
    
    def cancel_order(self, order_id):
        """
        Attempts to cancel an open order. If the order is no longer cancelable (example: status = filled), the server will respond with status 422, and reject the request. Upon acceptance of the cancel request, it returns status 204.
        https://docs.alpaca.markets/reference/cancel-an-order-by-id
        """
        path_url = f"orders/{order_id}"
        strudel.info('Return self.delete( path_url)')
        return self.delete(path_url)
