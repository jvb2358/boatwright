import pandas as pd
import numpy as np

def hindsight_optimal_position(price:pd.Series, period:int=10, percent_change:float=1, debug=False):
    """
    searches backwards for the most recent 'percent fee price change' and returns the appropriate position
        - 1: in the market
        - -1: out of the market
        - 0: no significant price change, uncertain optimal position
    
    :param price: price data
    :param period: max number of indexs back to look for a price change
    :param percent_change: change in price to look for, given as a percent
    """

    def find_percent_change_intersections(window):
        reversed_window = np.flip(np.array(window))
        for c in reversed_window[1:]:
            percent_diff = 100 * (reversed_window[0] - c) / c
            if debug: print(percent_diff)
            if percent_diff > percent_change:
                if debug: print('in position')
                return 1
            elif percent_diff < -percent_change:
                if debug: print('out position')
                return -1
        return 0

    hindsight_position = price.rolling(window=period).apply(func=find_percent_change_intersections)
    hindsight_position.fillna(0)
    # hindsight_position = [p:=e if not e == 0 else p for e in hindsight_position]  # replaces None values with previous values (hopefully)
    return hindsight_position