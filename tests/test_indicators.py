import numpy as np
import pandas as pd

from boatwright.Indicators.logical_comparisons import crossover
from boatwright.Indicators.moving_averages import sma


def test_sma_returns_expected_shape_and_nans():
    s = pd.Series([1, 2, 3, 4, 5])
    out = sma(s, period=3)

    assert len(out) == len(s)
    assert np.isnan(out.iloc[0])
    assert out.iloc[-1] == 4


def test_crossover_detects_up_and_down_crosses():
    a = pd.Series([0, 2, 0, 2, 0])
    b = pd.Series([1, 1, 1, 1, 1])

    result = crossover(a, b)

    assert 1 in result.values
    assert -1 in result.values
