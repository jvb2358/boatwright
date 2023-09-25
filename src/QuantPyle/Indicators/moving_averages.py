import pandas as pd

def sma(s:pd.Series, period=30):
    """
    Simple moving average (SMA), calculate the average of a rolling window 

    :param s: input series
    :param period: length of rolling window
    """
    return s.rolling(period).mean()

def ema(s:pd.Series, period=30):
    """
    Exponential moving average (EMA), calculate the average of a rolling window exponentially weighting the more recent data

    :param s: input series
    :param period: length of rolling window
    """
    return s.ewm(span=period, adjust=False).mean()

def vwap(close:pd.Series, volume:pd.Series, period=30):
    """
    Volume Weighted Average Price (VWAP), calculate the rolling average weighted with respect to volume
    :param close: signal
    :param volume: signal volume 
    :param period: length of rolling window
    """
    return (volume * close).rolling(period, min_periods=1).sum() / volume.rolling(period, min_periods=1).sum()

def gauss(s:pd.Series, period:int=10, std:float=0.5):
    """
    calculates the mean of a rolling gaussian type window, of data within the specified standard deviation

    :param s: input series
    :param period: length of rolling window
    :param std: standard deviation
    """
    return s.rolling(window=period, win_type='gaussian', center=True).mean(std=std)

