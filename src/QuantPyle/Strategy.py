from .Brokers.Broker import Broker
from decimal import *
import pandas as pd
import numpy as np
import itertools
from abc import ABC, abstractmethod
from scipy.signal import argrelextrema


class Strategy(ABC):
    """
    Strategy class

    :param base_symbols: list of symbols being to be traded by the strategy, i.e. ["AAPL"] or ["BTC", "ETH"]
    :param strategy_id: optional strategy ID, defaults to the class name
    """

    def __init__(self, base_symbol:str, broker:Broker, strategy_id=None):
        self.p = {} 
        self.base_symbol = base_symbol
        self.broker = broker
        if strategy_id is None: self.strategy_id = self.__class__.__name__
        else: self.strategy_id = strategy_id
    
    @abstractmethod
    def calc_prerequisite_data_length(self):
        """
        calculates the prerequiste data length required to generate all signals
        """
        pass

    @abstractmethod
    def calculate_signals(self, data:pd.DataFrame):
        """
        takes a dataframe and returns an updated dataframe with additional columns for any technical inidcator signals required for the strategy

        :param data: dataframe of timestamp open high low close volume 
        """
        pass
    
    @abstractmethod
    def step(self, index, row):
        """
        step by step
        """
        pass

    @abstractmethod
    def plot_info(self):
        """
        returns a dictionary of information specifying how technical indicators should be plotted
        """
        return None

    # @abstractmethod
    # def stop_strategy_trigger(self, total_aum_change):
    #     # developed to handle "global stop loss/gain" 
    #     # returns True to discontinue the execution of buy/sell triggers
    #     return False

    def strat_in_position(self):
        # returns a pandas series with values -1,0,1
        # 1 if buy_trigger=True was most recent
        # -1 if sell_trigger=True was most recent
        # 0 if theres been no triggers

        # Expects to be run after signal_update

        in_position = np.zeros(len(self.df.index))
        for index, row in self.df.iterrows():
            if index > (self.minPeriod):
                buy_trigger, orders = self.buy_trigger(index)
                sell_trigger, orders = self.sell_trigger(index)
                if buy_trigger:
                    in_position[index] = 1
                elif sell_trigger:
                    in_position[index] = -1
                else:
                    in_position[index] = in_position[index - 1]
        return pd.Series(in_position)

    def strat_buysells(self):
        # returns a pandas series with values -1,0,1
        # 1 if buy_trigger=True 
        # -1 if sell_trigger=True
        # 0 if theres been no triggers

        # Expects to be run after signal_update
        in_position = np.zeros(len(self.df.index))
        for index, row in self.df.iterrows():
            if index > (self.minPeriod):
                buy_trigger, orders = self.buy_trigger(index)
                sell_trigger, orders = self.sell_trigger(index)
                if buy_trigger:
                    in_position[index] = 1
                elif sell_trigger:
                    in_position[index] = -1
        return pd.Series(in_position)

    

    def calc_std(self, inputs=[], period=3):
        return self.df[inputs[0]].rolling(period).std()

    def calc_sma(self, inputs=[], period=30):
        return self.df[inputs[0]].rolling(period).mean()

    def calc_ema(self, inputs=[], period=30):
        return self.df[inputs[0]].ewm(span=period, adjust=False).mean()

    def calc_poly_fit(self, inputs=[], period=141, poly_order=3, weight=1, look_forward=0):
        x = np.arange(-period, 0, 1)
        w = [i**weight for i in range(len(x))]

        def polyFit(y):
            fit = np.poly1d(np.polyfit(x, y, poly_order, w=w))
            return fit(look_forward)
        savGol = self.df[inputs[0]].rolling(period).apply(polyFit)
        return savGol

    def calc_derivative_poly_fit(self, inputs=[], period=141, poly_order=3, weight=1, look_forward=0):
        x = np.arange(-period, 0, 1)
        w = [i**weight for i in range(len(x))]

        def polyFit(y):
            vals = np.array(y)
            diffs = [i - vals[-1] for i in vals]
            derivs = np.divide(diffs, x)
            fit = np.poly1d(np.polyfit(x, derivs, poly_order, w=w))
            return fit(look_forward)

        savGol = self.df[inputs[0]].rolling(period).apply(polyFit)
        # print(f'savgol: {savGol}')
        return savGol

    def calc_and(self, inputs=["close", "close"]):
        a = self.df[inputs[0]]
        b = self.df[inputs[1]]
        return a and b

    def calc_or(self, inputs=["close", "close"]):
        a = self.df[inputs[0]]
        b = self.df[inputs[1]]
        return a or b

    def greater_than_less_than(self, inputs=["close", "close"]):
        a = self.df[inputs[0]]
        a = np.array(a)

        # handle comparing a line to set value
        if isinstance(inputs[1], (int, float)):
            val = inputs[1]
            b = np.empty(a.size)
            b.fill(val)
        else:
            b = self.df[inputs[1]]
            b = np.array(b)

        greater = np.zeros(len(a))
        for i in range(len(a)):
            if a[i] > b[i]:
                greater[i] = 1
            elif a[i] < b[i]:
                greater[i] = -1
            else:
                greater[i] = 0
        # print(greater)
        return greater

    def calc_crossover(self, inputs=[]):
        """
        1 if line1 crosses over line2
        -1 if line1 crosses under line2
        0 otherwise
        """
        line1 = np.array(self.df[inputs[0]])
        
        # handle comparing a line to set value
        if isinstance(inputs[1], (int, float)):
            val = inputs[1]
            line2 = np.empty(line1.size)
            line2.fill(val)
        else:
            line2 = np.array(self.df[inputs[1]])

        crossover = np.zeros(line1.size)
        for i in range(1, line1.size):
            if (line1[i - 1] < line2[i - 1]) and (line1[i] > line2[i]):
                crossover[i] = 1
            elif (line1[i - 1] > line2[i - 1]) and (line1[i] < line2[i]):
                crossover[i] = -1

        return pd.Series(crossover)

    def calc_min(self, inputs=[], period=50):
        return self.df[inputs[0]].rolling(period, min_periods=1).min()

    def calc_max(self, inputs=[], period=50):
        return self.df[inputs[0]].rolling(period, min_periods=1).max()

    def calc_increasing_decreasing(self, inputs=[], period=1):
        # returns "boolean" signal indicating if the input line is increasing or decreasing
        # 1 if increasing, -1 if decreasing
        # expects intermittantly constant data, ie a min or max signal

        # Note:
        # maintains a reference previous value of the last 'constant' value in the signal
        # used as reference for Increasing or Decreasing decision

        line = self.df[inputs[0]]
        IncDec = np.zeros(line.size)
        prevVal = line[0]
        ID_bool = 0
        for i in range(period, line.size):
            if line[i] > prevVal:
                ID_bool = 1
            elif line[i] < prevVal:
                ID_bool = -1
            # else:
            #     ID_bool = 0
            IncDec[i] = ID_bool

            # detects line is constant, updates the new reference value
            # if line[i] == line[i - period]:
            prevVal = line[i]
        return IncDec

    def calc_recent_increasing_decreasing(self, inputs=[], period=1):
        # returns signal indicating if the input line has recently (within period) changed
        #  1 if increased, -1 if decreased, 0 if unchanged
        # expects intermittantly constant data, ie a min or max signal

        line = self.df[inputs[0]]
        IncDec = np.zeros(line.size)
        for i in range(period, line.size):
            if line[i] > min(line[i - period:i]):
                IncDec[i] = 1
            elif line[i] < max(line[i - period:i]):
                IncDec[i] = -1
        return IncDec

    def calc_macd(self, inputs=[], fast_period=12, slow_period=26):
        # Moving Average Concergience Divergience (MACD)
        # EMA 12
        exp1 = self.df[inputs[0]].ewm(span=fast_period, adjust=False).mean()
        # EMA 26
        exp2 = self.df[inputs[0]].ewm(span=slow_period, adjust=False).mean()
        macd = exp1 - exp2
        return macd

    def calc_stochastic_oscillator(self, inputs=[], period=14):
        data = self.df[inputs[0]].rolling(period)
        high = data.max()
        low = data.min()
        return 100 * (self.df[inputs[0]] - low) / (high - low)

    def calc_aroon_up(self, inputs=[], period=25):
        def max_dex(x):
            return np.argmax(np.array(x))
        max_dexs = self.df[inputs[0]].rolling(period).apply(max_dex)
        aroon_up = 100 * (max_dexs / period)
        return aroon_up

    def calc_aroon_down(self, inputs=[], period=25):
        def min_dex(x):
            return np.argmin(np.array(x))
        min_dexs = self.df[inputs[0]].rolling(period).apply(min_dex)
        aroon_down = 100 * (min_dexs / period)
        return aroon_down

    def calc_chande_momentum_indicator(self, inputs=[], period=9):
        def chande(x):
            array = np.array(x)
            sH = 0
            sL = 0
            for i in range(1, len(array)):
                diff = array[i] - array[i-1]
                if diff > 0:
                    sH += diff
                else:
                    sL += -diff
            return 100 * (sH - sL) / (sH + sL)
        chande_momentum_indicator = self.df[inputs[0]].rolling(period).apply(chande)
        return chande_momentum_indicator

    def calc_vwap(self, inputs=[], period=200):
        # Volume Weighted Average Price (VWAP)
        return (self.df["volume"] * ((self.df["high"] + self.df["low"]) / 2)).rolling(period, min_periods=1).sum() / self.df["volume"].rolling(period, min_periods=1).sum()

    def calc_rsi(self, inputs=[], avg='ema', period=3):
        delta = self.df[inputs[0]].diff()
        up = delta.clip(lower=0)
        down = -1*delta.clip(upper=0)
        ema_up = up.ewm(com = period - 1, adjust=True, min_periods = period).mean()
        ema_down = down.ewm(com = period - 1, adjust=True, min_periods = period).mean()
        rs = ema_up/ema_down
        rsi = 100 - (100/(1 + rs))
        return rsi

        # # Relative Strength Index (RSI)
        # close = self.df[inputs[0]]
        # # get the difference in price from previous step
        # delta = close.diff()
        # # remove NaN
        # delta = delta[1:]
        # up = delta.copy()  # make the positive gains (up)
        # down = delta.copy()  # negative gains (down)
        # up[up < 0] = 0
        # down[down > 0] = 0
        # if avg == 'sma':
        #     # calculate the SMA
        #     roll_up = up.rolling(period).mean()
        #     roll_down = down.abs().rolling(period).mean()
        # elif avg == 'ema':
        #     # calculate the EWMA
        #     roll_up = up.ewm(span=period).mean()
        #     roll_down = down.abs().ewm(span=period).mean()
        # else:
        #     return
        # # Calculate the RSI
        # RS = roll_up / roll_down
        # rsi = 100.0 - (100.0 / (1.0 + RS))
        # return rsi

    def calc_gauss(self, inputs=[], period=10, std=0.5):
        return self.df[inputs[0]].rolling(window=period, win_type='gaussian', center=True).mean(std=std)
    
    def calc_hindsight_optimal_position(self, period=10, fee_percent=1, debug=False):
        # not true 'optimal' trading which requires foresight
        # rather this just looks backwards for the most recent 'percent fee price change' and returns the appropriate position
        # if no significant change defaults to out of market
        
        def find_percent_change_intersections(window):
            reversed_window = np.flip(np.array(window))
            for c in reversed_window[1:]:
                percent_diff = 100 * (reversed_window[0] - c) / c
                if debug: print(percent_diff)
                if percent_diff > fee_percent:
                    if debug: print('in position')
                    return 1
                elif percent_diff < -fee_percent:
                    if debug: print('out position')
                    return 0
            return 0.5

        close = self.df["close"]
        hindsight_position = close.rolling(window=period).apply(func=find_percent_change_intersections)
        hindsight_position.fillna(0)
        # if hindsight_position.iloc[0] == np.NaN: hindsight_position.iloc[0] = 0
        hindsight_position = [p:=e if not e == 0.5 else p for e in hindsight_position]  # replaces None values with previous values (hopefully)
        return hindsight_position



    # def normalize(self, arr, t_min, t_max):
    #     norm_arr = []
    #     diff = t_max - t_min
    #     diff_arr = max(arr) - min(arr)
    #     for i in arr:
    #         temp = (((i - min(arr)) * diff) / diff_arr) + t_min
    #         norm_arr.append(temp)
    #     return norm_arr

    def calc_relextrema_min(self, inputs=[], n=250):
        # print('CALC_LOCAL_MIN_MAX')
        # data['min'] = df.close[(df.close.shift(1) > df.close) & (df.close.shift(-1) > df.close)]
        # data['max'] = df.close[(df.close.shift(1) < df.close) & (df.close.shift(-1) < df.close)]
        return self.df.iloc[argrelextrema(self.df[inputs[0]].values, np.less_equal,
                                          order=n)[0]][id]

    def calc_relextrema_max(self, inputs=[], n=250):
        return self.df.iloc[argrelextrema(self.df[inputs[0]].values, np.greater_equal,
                                          order=n)[0]][id]
