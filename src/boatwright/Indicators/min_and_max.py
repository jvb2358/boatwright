import logging
import pandas as pd
import numpy as np

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
def s_min(s:pd.Series, period:int=10):
    """
    :param s: input series
    :param period: period
    """
    strudel.info('Return s.rolling( period).min()')
    return s.rolling(period, min_periods=1).min()

def s_max(s:pd.Series, period:int=10):
    """
    :param s: input series
    :param period: period
    """
    strudel.info('Return s.rolling( period).max()')
    return s.rolling(period, min_periods=1).max()

def increasing_decreasing(s:pd.Series, period=1):
    """
    1 if series is increasing
    -1 if series decreasing

    .. note::
        maintains a reference previous value of the last 'constant' value in the signal used as reference for Increasing or Decreasing decision and thus expects intermittantly constant data, e.g. a min or max signal
    """

    IncDec = np.zeros(s.size)
    prevVal = s.iat[0]
    ID_bool = 0
    for i in range(period, s.size):
        if s.iat[i] > prevVal:
            strudel.info(' Assign ID_bool=1 because s.iat[i] > prevVal')
            ID_bool = 1
        elif s.iat[i] < prevVal:
            strudel.info(' Assign ID_bool=-1 because s.iat[i] < prevVal')
            ID_bool = -1
        IncDec[i] = ID_bool
        # detects line is constant, updates the new reference value
        if s.iat[i] == s.iat[i - period]:
            strudel.info(' Assign prevVal=s.iat[i] because s.iat[i] == s.iat[i({i}) BinOp period({period})]')
            prevVal = s.iat[i]
    strudel.info('Return pd.Series( IncDec)')
    return pd.Series(IncDec)

def recent_increasing_decreasing(s:pd.Series, period=1):
    """
    signal indicating if the input series has changed recently (within period) 
    1 if increased, -1 if decreased, 0 if unchanged
    expects intermittantly constant data, e.g. a min or max signal
    """

    IncDec = np.zeros(s.size)
    for i in range(period, s.size):
        if s.iat[i] > min(s.iloc[i - period:i]):
            strudel.info(' Assign IncDec[i]=1 because s.iat[i] > min( s.iloc[Slice in If condition.])')
            IncDec[i] = 1
        elif s.iat[i] < max(s.iloc[i - period:i]):
            strudel.info(' Assign IncDec[i]=-1 because s.iat[i] < max( s.iloc[Slice in If condition.])')
            IncDec[i] = -1
    strudel.info('Method "recent_increasing_decreasing" returns "IncDec"')
    return IncDec
