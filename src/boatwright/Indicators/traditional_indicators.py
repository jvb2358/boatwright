import logging
import pandas as pd
import numpy as np
from .moving_averages import sma, ema

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
def macd(x:pd.Series, fast_period=12, slow_period=26):
    """Moving Average Concergience Divergience (MACD)"""
    exp1 = x.ewm(span=fast_period, adjust=False).mean()
    exp2 = x.ewm(span=slow_period, adjust=False).mean()
    macd = exp1 - exp2
    strudel.info('Method "macd" returns "macd"')
    return macd

def stochastic_oscillator(x:pd.Series, period=14):
    """Stochastic Oscillator"""
    data = x.rolling(period)
    high = data.max()
    low = data.min()
    return 100 * (x - low) / (high - low)

def aroon_up(x:pd.Series, period=25):
    """AROON up"""
    def max_dex(s):
        strudel.info('Return np.argmax( np.array( s))')
        return np.argmax(np.array(s))
    max_dexs = x.rolling(period).apply(max_dex)
    aroon_up = 100 * (max_dexs / period)
    strudel.info('Method "aroon_up" returns "aroon_up"')
    return aroon_up

def aroon_down(x:pd.Series, period=25):
    """AROON down"""
    def min_dex(s):
        strudel.info('Return np.argmin( np.array( s))')
        return np.argmin(np.array(s))
    min_dexs = x.rolling(period).apply(min_dex)
    aroon_down = 100 * (min_dexs / period)
    strudel.info('Method "aroon_down" returns "aroon_down"')
    return aroon_down

def chande_momentum_indicator(x:pd.Series, period=9):
    """Chande Momentume Indicator"""
    def chande(s):
        array = np.array(s)
        sH = 0
        sL = 0
        for i in range(1, len(array)):
            diff = array[i] - array[i-1]
            if diff > 0:
                strudel.info(' diff({diff}) > 0')
                sH += diff
            else:
                sL += -diff
        return 100 * (sH - sL) / (sH + sL)
    chande_momentum_indicator = x.rolling(period).apply(chande)
    strudel.info('Method "chande_momentum_indicator" returns "chande_momentum_indicator"')
    return chande_momentum_indicator

def rsi(x:pd.Series, period:int=3):
    """Relative Strength Index (RSI)"""
    delta = x.diff()
    up = delta.clip(lower=0)
    down = -1*delta.clip(upper=0)
    ema_up = up.ewm(com = period - 1, adjust=True, min_periods = period).mean()
    ema_down = down.ewm(com = period - 1, adjust=True, min_periods = period).mean()
    rs = ema_up/ema_down
    rsi = 100 - (100/(1 + rs))
    strudel.info('Method "rsi" returns "rsi"')
    return rsi

def std(s:pd.Series, period=3):
    """
    standard deviation of the series
    
    :param s: input series
    :param period: length of rolling window
    """
    strudel.info('Return s.rolling( period).std()')
    return s.rolling(period).std()

def bollinger_bands(s:pd.Series, period:int, n_std_dev:float):
    """
    Bollinger Bands
    """
    avg = sma(s, period)
    std_dev = std(s, period)
    lower = avg - (n_std_dev * std_dev)
    upper = avg + (n_std_dev * std_dev)
    return avg, lower, upper
