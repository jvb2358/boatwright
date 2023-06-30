import requests
from requests.auth import AuthBase
import time
import hmac
import hashlib
import json
import uuid
import datetime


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
        return request

class AlpacaTrading():
    """
    HTTP/REST Client for Alpaca API
    The rate limit is 200 requests every minute per API key.

    ..note::
        License Note: 
        Quantyle is not responsible for USER Broker communications or interactions. 
        Quantyle is providing a Alpaca Rest API for user convenience to facilitate their broker communications, but does not gurantee accuracy.
        By using this library the USER accepts all responsibility for accurate broker communications, including any errors that may be introduced by this interface library.
    """

    def __init__(self, api_key, api_secret, paper=False, debug=False):
        if paper:
            self.api_url = "https://paper-api.alpaca.markets/v2/"
        else:
            self.api_url = "https://api.alpaca.markets/v2/"

        self.timeout = 10
        self.session = requests.Session()
        self.auth = AlpacaAuth(api_key, api_secret)
        self.debug = debug

    def get(self, path_url, params=None):
        """"generic post request structure"""
        if self.debug:
            print("Alpaca API interface get request")
            print("params: ", params)
        response = self.session.request(
            method='GET',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            params=params
        ).json()
        return response

    def post(self, path_url, data):
        """"generic post request structure"""
        if self.debug:
            print("Alpaca API interface post request")
            print(data)
        data = json.dumps(data)
        response = self.session.request(
            method='POST',
            url=self.api_url + path_url,
            timeout=self.timeout,
            auth=self.auth,
            data=data
        ).json()
        return response
    
    # -----------------------------------------------------------------------------------
    # --------------- ACCOUNTS ----------------------------------------------------------
    # -----------------------------------------------------------------------------------

    def get_all_accounts(self):
        """
        Retrieves all accounts found by the query'
        https://docs.alpaca.markets/reference/getallaccounts
        """
        path_url = "accounts"
        return self.get(path_url)

    def get_account(self, account_id):
        """
        You can query a specific account that you submitted to Alpaca by passing into the query the account_id associated with the account you’re retrieving.
        https://docs.alpaca.markets/reference/getaccount
        """
        path_url = f"accounts/{account_id}"
        return self.get(path_url)