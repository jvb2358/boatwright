import logging
import pandas as pd
import numpy as np

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
def s_and(a:pd.Series, b:pd.Series):
    return a and b

def s_or(a:pd.Series, b:pd.Series):
    return a or b

def greater_than_less_than(a:pd.Series, b):
    """
    1 if a > b
    -1 if a < b
    0 if a == b

    b can be either int, float, or pd.Series
    """
    a = np.array(a)

    # handle comparing a line to set value
    if isinstance(b, (int, float)):
        val = b
        b = np.empty(a.size)
        b.fill(val)
    else:
        strudel.info(' Assign b=np.array( b) because b is not an instance of tuple of length 2.')
        b = np.array(b)

    greater = np.zeros(len(a))
    for i in range(len(a)):
        if a[i] > b[i]:
            strudel.info(' Assign greater[i]=1 because a[i] > b[i]')
            greater[i] = 1
        elif a[i] < b[i]:
            strudel.info(' Assign greater[i]=-1 because a[i] < b[i]')
            greater[i] = -1
        else:
            strudel.info(' Assign greater[i]=0 because a[i] < b[i]')
            greater[i] = 0
    strudel.info('Method "greater_than_less_than" returns "greater"')
    return greater

def crossover(a:pd.Series, b):
    """
    1 if a crosses over b
    -1 if a crosses under b
    0 otherwise

    b can be either int, float, or pd.Series
    """
    a = np.array(a)
    
    # handle comparing a line to set value
    if isinstance(b, (int, float)):
        val = b
        b = np.empty(a.size)
        b.fill(val)
    else:
        strudel.info(' Assign b=np.array( b) because b is not an instance of tuple of length 2.')
        b = np.array(b)

    crossover = np.zeros(a.size)
    for i in range(1, a.size):
        if (a[i - 1] < b[i - 1]) and (a[i] > b[i]):
            strudel.info(' Assign crossover[i]=1 because a[i({i}) BinOp 1] < b[i({i}) BinOp 1] BoolOp a[i] > b[i]')
            crossover[i] = 1
        elif (a[i - 1] > b[i - 1]) and (a[i] < b[i]):
            strudel.info(' Assign crossover[i]=-1 because a[i({i}) BinOp 1] > b[i({i}) BinOp 1] BoolOp a[i] < b[i]')
            crossover[i] = -1
    strudel.info('Return pd.Series( crossover)')
    return pd.Series(crossover)
