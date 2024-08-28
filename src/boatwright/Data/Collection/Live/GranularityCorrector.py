import logging
from ....utils import *
from datetime import datetime, timedelta

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
class GranularityCorrector():
    """
    takes bars at higher resolution intervals and converts them to a bar of the desired granularity.
    handles the scenario where websocket subscriptions offer limited resolution data granularities.

    :param desired_granularity: desired, lower resolution, granularity
    :param input_granularity: granularity of input data
    """

    def __init__(self, desired_granularity:str, input_granularity:str):
        self.des_gran, self.des_unit = interpret_granularity(desired_granularity)
        self.in_gran, self.in_unit = interpret_granularity(input_granularity)
        if self.des_unit == "DAY":
            strudel.info(' Assign self.bar_length=timedelta() because self.des_unit == "DAY"')
            self.bar_length = timedelta(days=self.des_gran)
        elif self.des_unit == "HOUR":
            strudel.info(' Assign self.bar_length=timedelta() because self.des_unit == "HOUR"')
            self.bar_length = timedelta(hours=self.des_gran)
        else:
            strudel.info(' Assign self.bar_length=timedelta() because self.des_unit == "HOUR"')
            self.bar_length = timedelta(minutes=self.des_gran)
        self.bar = None
    
    def handle_bar(self, bar:dict):
        """
        takes a bar, updates 'cumulative' bar data until the datetime difference is greater than the desired granularity, then returns the cumulative bar    
        :param bar: {"datetime":dt,"open":o, "high":h, "low":l, "close":c, "volume":v}
        """
        if self.des_gran == self.in_gran and self.des_unit == self.in_unit:
            strudel.info(' self.des_gran == self.in_gran BoolOp self.des_unit == self.in_unit')
            # input granularity is the desired granularity, return the given bar
            return bar
        
        if self.bar is None:
            strudel.info(' self.bar is None')
            self.bar = bar
            return None

        # update bar:
        self.bar["high"] = max(bar["high"], self.bar["high"])
        self.bar["low"] = min(bar["low"], self.bar["low"])
        self.bar["close"] = bar["close"]
        self.bar["volume"] += bar["volume"]

        time_diff = bar["datetime"] - self.bar["datetime"]
        if time_diff >= self.bar_length:
            completed_bar = self.bar
            self.bar = None
            return completed_bar
        else:
            strudel.info(' Return None because time_diff >= self.bar_length')
            return None
