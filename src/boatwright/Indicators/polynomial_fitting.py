import logging
import pandas as pd
import numpy as np

strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
def polynomial_fit(series:pd.Series, period:int=10, poly_order:int=3, weight:float=1, x:int=0):
    """
    Calculate the polynomial fit f(x) = A + Bx + Cx^2 ... Dx^n for the rolling window of a series. 

    :param s: input series
    :param period: length of rolling window
    :param poly_order: highest order polynomial x^n in the fit
    :param weight: weight to bias the most recent data by, with w=1 equally weighting all data
    :param x: value input to solved fit, f(x=0) will calculate the polynomial at the current index, positive values like f(x=5), will extrapolate a value 5 bars ahead
    """
    xs = np.arange(-period, 0, 1)
    w = [i**weight for i in range(len(xs))]

    def polyFit(y):
        fit = np.poly1d(np.polyfit(xs, y, poly_order, w=w))
        strudel.info('Return fit( x)')
        return fit(x)
    fit = series.rolling(period).apply(polyFit)
    strudel.info('Method "polynomial_fit" returns "fit"')
    return fit

def derivative_polynomial_fit(series:pd.Series, period:int=10, poly_order:int=3, weight:float=1, x:int=0):
    """
    Calculate the polynomial fit for d/dx f(x) = B + 2Cx ... nDx^(n-1) of a series

    :param s: input series
    :param period: length of rolling window
    :param poly_order: highest order polynomial x^n in the fit
    :param weight: weight to bias the most recent data by, with w=1 equally weighting all data
    :param x: value input to solved fit, f(x=0) will calculate the polynomial at the current index, positive values like f(x=5), will extrapolate a value 5 bars ahead
    """
    xs = np.arange(-period, 0, 1)
    w = [i**weight for i in range(len(xs))]

    def polyFit(y):
        vals = np.array(y)
        diffs = [i - vals[-1] for i in vals]
        derivs = np.divide(diffs, xs)
        fit = np.poly1d(np.polyfit(xs, derivs, poly_order, w=w))
        strudel.info('Return fit( x)')
        return fit(x)

    d_fit = series.rolling(period).apply(polyFit)
    strudel.info('Method "derivative_polynomial_fit" returns "d_fit"')
    return d_fit
