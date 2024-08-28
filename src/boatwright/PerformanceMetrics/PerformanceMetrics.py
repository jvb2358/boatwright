import logging
from decimal import *
import os
import numpy as np
import pandas as pd
import math
import datetime as dt
from scipy.stats import skewnorm
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from ..Trade import Trade

# get Django settings
strudel = logging.getLogger(__name__)
strudel.addHandler(logging.StreamHandler())
strudel.setLevel(logging.INFO)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mw_api.settings')
getcontext().prec = 16


class PerformanceMetrics():
    def __init__(self, debug=False):
        self.debug = debug

    def buy_and_hold_percent(self, close):
        profit = 100 * (close.iat[-1] - close.iat[0]) / close.iat[0]
        strudel.info('Method "buy_and_hold_percent" returns "profit"')
        return profit

    def return_on_investment(self, aum):
        # return the simple ROI
        # aum = pd.Series(aum)
        # if self.debug: 
        #     print("return_on_investment")
        #     print(type(aum))
        #     print(aum.iat[-1])

        roi = ((aum.iat[-1] - aum.iat[0]) / aum.iat[0]) * 100
        strudel.info('Method "return_on_investment" returns "roi"')
        return roi

    def max_drawdown(self, aum):
        if all(x == aum[0] for x in aum):
            strudel.info(' Return 0 because all( list of True/False values in which "x == aum[0]" for every item in "aum")')
            return 0
        # if (aum == aum[0]).all():
        #     return 0
        i = np.argmax(np.maximum.accumulate(aum) - aum)  # end of the period
        if i:
            j = np.argmax(aum[:i])  # start of period
            start = aum[j]
            stop = aum[i]
            perc = (1 - (stop / start)) * 100

            # plt.figure()
            # plt.plot(aum)
            # plt.plot([i, j], [aum[i], aum[j]], 'o', color='Red', markersize=10)
            # plt.show()
            return perc
        strudel.info('Return 0')
        return 0

    def sharpe_ratio(self, aum):
        if all(x == aum[0] for x in aum):
            strudel.info(' Return None because all( list of True/False values in which "x == aum[0]" for every item in "aum")')
            return None
        # if (aum == aum[0]).all():
        #     return None
        # portfolio_returns = (aum - aum[0]) / aum[0]
        portfolio_returns = pd.Series([(x - aum[0]) / aum[0] for x in aum])
        portfolio_std = portfolio_returns.std()
        sharpe = portfolio_returns / portfolio_std

        # print(f'Sharp: {sharpe[-1]}')

        # plt.figure()
        # plt.plot(aum)
        # plt.show()

        return sharpe.iat[-1]

    def calmar_ratio(self, aum):
        if all(x == aum[0] for x in aum):
            strudel.info(' Return None because all( list of True/False values in which "x == aum[0]" for every item in "aum")')
            return None
        # if (aum == aum[0]).all():
        #     return None
        md = self.max_drawdown(aum)
        if md:
            # portfolio_returns = (aum - aum[0]) / aum[0]
            portfolio_returns = pd.Series([(x - aum[0]) / aum[0] for x in aum])
            calmar = portfolio_returns / md
            # print(f'Calmar: {calmar[-1]}')
            # print(f'MD: {md}')

            # plt.figure()
            # plt.plot(aum)
            # plt.show()

            return calmar.iat[-1]
        strudel.info('Return 0')
        return 0

    def volatility(self, aum):
        if all(x == aum[0] for x in aum):
            strudel.info(' Return 0 because all( list of True/False values in which "x == aum[0]" for every item in "aum")')
            return 0
        # if (aum == aum[0]).all():
        #     return 0
        _aum = np.array(aum)
        data_norm = (_aum - _aum.min()) / (_aum.max() - _aum.min())
        vol = np.std(data_norm)
        # print(f'Volatility: {vol}')
        strudel.info('Method "volatility" returns "vol"')
        return vol

    def percent_profit_distribution(self, list_of_trades, plot=False):
        if (len(list_of_trades) == 0):
            strudel.info(' Return Dict in If condition. because Length of list_of_trades={len(list_of_trades)} == 0')
            return {"n_trades": 0}

        percent_profits = [t.percent_profit() for t in list_of_trades]
        # percent_profits = [round(num,1) for num in percent_profits]
        SkewNormDistParams = skewnorm.fit(percent_profits)
        mean, variance, skew, kurtosis = skewnorm.stats(SkewNormDistParams[0], loc=SkewNormDistParams[1], scale=SkewNormDistParams[2], moments='mvsk')
        trade_list = [t.trades_obj() for t in list_of_trades]
        trade_times = []
        frequency_list = []
        profit_norms = []
        profit_norm_ranges = []
        bin_value = ((math.ceil(max(percent_profits)) - math.floor(min(percent_profits))))
        frequency = np.histogram(percent_profits, 
                    range=(math.floor(min(percent_profits)), math.ceil(max(percent_profits))),
                    bins=(bin_value if bin_value > 0 else 5),
                    density=True)
        # range=(math.floor(min(percent_profits)), math.ceil(max(percent_profits)))

        for i, array in enumerate(frequency):
            if i == 0:
                strudel.info(' i({i}) == 0')
                for item in array:
                    frequency_list.append(item)
            else:
                for item in array:
                    profit_norms.append(item)
        for i, item in enumerate(profit_norms):
            if i > 0:
                left_border = profit_norms[i-1]
                right_border = profit_norms[i]
                current_range = f'{left_border} - {right_border}%'
                profit_norm_ranges.append(current_range)
        for trade in trade_list:
            trade_times.append(trade['sell_date'])

        distribution_info = {
            "n_trades": len(list_of_trades),
            "trade_times": trade_times,
            "trade_profits": percent_profits,
            "profit_norms": profit_norms,
            "profit_norm_ranges": profit_norm_ranges,
            "frequency": frequency_list,
            "min_profit": float(min(percent_profits)),
            "max_profit": float(max(percent_profits)),
            "mean": float(mean),
            "variance": float(variance),
            "skew": float(skew),
            "kurtosis": float(kurtosis),
        }
        x = np.linspace(distribution_info["min_profit"], distribution_info["max_profit"], 100)
        p = skewnorm.pdf(x, *SkewNormDistParams)
        # print(f'SkewNormDistParams: {SkewNormDistParams}')
        # print(f'X: {x}')
        # print(f'P: {p}')
        # killed plotting backend support. see client backtest_analysis.plot_profit_distribution

        if plot is True:
            distribution = distribution_info
            n_trades = distribution["n_trades"]
            mean = distribution["mean"]
            variance = distribution["variance"]
            skew = distribution["skew"]
            x = np.linspace(distribution["min_profit"], distribution["max_profit"], 100)
            SkewNormDistParams = skewnorm.fit(distribution["trade_profits"])
            p = skewnorm.pdf(x, *SkewNormDistParams)

            fig, ax = plt.subplots(figsize=(8, 6))
            stats = "num(trades): {n_trades}, mean: {mean:.2f} %,\n variance: {variance:.2f}, skew: {skew:.2f}".format(n_trades=n_trades, mean=mean, variance=variance, skew=skew)
            title = "Precent Profit Distribution\n" + stats
            ax.hist(distribution["trade_profits"], bins=25, density=True, color='C0')
            ax.plot(x, p, color='black', label='skewnorm fit')
            ax.set_xlabel("% profit")
            ax.set_ylabel("frequency")
            ax.set_title(title)
            ax.legend(loc='best')

        strudel.info('Method "percent_profit_distribution" returns "distribution_info"')
        return distribution_info
    
    def trade_length_distribution(self, list_of_trades):
        if (len(list_of_trades) == 0):
            strudel.info(' Return Dict in If condition. because Length of list_of_trades={len(list_of_trades)} == 0')
            return {"n_trades": 0}

        trade_lengths = [t.length_of_trade() for t in list_of_trades]
        SkewNormDistParams = skewnorm.fit(trade_lengths)
        mean, variance, skew, kurtosis = skewnorm.stats(SkewNormDistParams[0], loc=SkewNormDistParams[1], scale=SkewNormDistParams[2], moments='mvsk')
        trade_list = [t.trades_obj() for t in list_of_trades]
        trade_times = []
        trade_norms = []
        trade_norm_ranges = []
        frequency_list = []
        for trade in trade_list:
            trade_times.append(trade['sell_date'])
        frequency = np.histogram(trade_lengths, 
                    range=(0, round(max(trade_lengths), -1)),
                    bins=(5),
                    density=True)
        for i, array in enumerate(frequency):
            if i == 0:
                strudel.info(' i({i}) == 0')
                for item in array:
                    frequency_list.append(item)
            else:
                for item in array:
                    trade_norms.append(item)
        for i, item in enumerate(trade_norms):
            if i > 0:
                left_border = round((trade_norms[i-1] / 60), 1)
                right_border = round((trade_norms[i] / 60), 1)
                current_range = f'{left_border} - {right_border}h'
                trade_norm_ranges.append(current_range)

        distribution_info = {
            "n_trades": len(list_of_trades),
            "trade_times": trade_times,
            "trade_lengths": trade_lengths,
            "trade_norms": trade_norms,
            "trade_norm_ranges": trade_norm_ranges,
            "frequency": frequency_list,
            "min_length": float(min(trade_lengths)),
            "max_length": float(max(trade_lengths)),
            "mean": float(mean),
            "variance": float(variance),
            "skew": float(skew),
            "kurtosis": float(kurtosis),
        }
        # killed plotting backend support. see client backtest_analysis.plot_trade_length_distribution
        strudel.info('Method "trade_length_distribution" returns "distribution_info"')
        return distribution_info

    def optimal_trading_comparison(self, time, close, list_of_trades, fee_percent=1, smoothing_window=21, plot=False, debug=False):
        # calculates the optimal trades to optimize profit for given close data, and broker fee
        # compares strategy trades to these optimal trades

        if debug:
            print("Beginning Optimal Trading Analysis")
            print("percent fee: "+str(fee_percent))

        if fee_percent == 0:
            print("can't resolve optimal trading with 0 fee, setting fee to 1 percent")
            fee_percent = 1

        # apply smoothing to close data, or else end up with unrealistic goal capable of catching 1 bar peaks n valleys
        # bad goal function = bad neural net
        close_copy = close
        close = pd.Series(savgol_filter(close, smoothing_window, 3, mode='mirror'))  # window size, polynomial order 3, Savitzky-Golay filter

        def find_percent_change_intersections(dex_start):
            # at the given index, step forward until a price occurs either below or above the fee percent (or the end of the data)
            # returns that index, and whether the price is increasing or decreasing
            # does the same for the backwards direction

            reference_price = close.iat[dex_start]

            # find forward intersection:
            for i in range(len(close.index)):
                if dex_start+i >= len(close.index):
                    # end of data
                    forward_intersection_dex = None
                    forward_increase = False
                    break

                price = close.iat[dex_start+i]
                if price < reference_price * (1-(fee_percent/100)):
                    # negative intersection, price is decreasing
                    forward_intersection_dex = dex_start+i
                    forward_increase = False
                    break

                elif price > reference_price * (1+(fee_percent/100)):
                    # positive intersection, price is increasing
                    forward_intersection_dex = dex_start+i
                    forward_increase = True
                    break

            # find backwards intersection:
            for i in range(len(close.index)):
                if dex_start-i <= 0:
                    # end of data
                    backward_intersection_dex = None
                    backward_increase = False
                    break

                price = close.iat[dex_start-i]
                if price < reference_price * (1-(fee_percent/100)):
                    # negative intersection, price is increasing
                    backward_intersection_dex = dex_start-i
                    backward_increase = True
                    break

                elif price > reference_price * (1+(fee_percent/100)):
                    # positive intersection, price is decreasing
                    backward_intersection_dex = dex_start-i
                    backward_increase = False
                    break

            if forward_increase == True and backward_increase == False:
                strudel.info(' Assign trend_type="valley" because forward_increase({forward_increase}) == True BoolOp backward_increase({backward_increase}) == False')
                trend_type = "valley"
            elif forward_increase == False and backward_increase == True:
                strudel.info(' Assign trend_type="peak" because forward_increase({forward_increase}) == False BoolOp backward_increase({backward_increase}) == True')
                trend_type = "peak"
            elif forward_increase == True and backward_increase == True:
                strudel.info(' Assign trend_type="increasing" because forward_increase({forward_increase}) == True BoolOp backward_increase({backward_increase}) == True')
                trend_type = "increasing"
            elif forward_increase == False and backward_increase == False:
                strudel.info(' Assign trend_type="decreasing" because forward_increase({forward_increase}) == False BoolOp backward_increase({backward_increase}) == False')
                trend_type = "decreasing"

            return forward_intersection_dex, backward_intersection_dex, trend_type
        # end find_percent_change_intersections

        # backwards through close
        # look for next instance above or below fee percent
        # valley is the minimum point where the fee percent intersections on either side are positive
        # peak is the maximum point where the fee percent intersections on either side are negative
        # generate trades from valley to peak
        optimal_trades = []
        i = 0
        while i < len(close.index):
            if debug:
                print("step:"+str(i)+"/"+str(len(close.index)))

            forward_intersection_dex, backward_intersection_dex, trend_type = find_percent_change_intersections(i)
            if forward_intersection_dex == None and backward_intersection_dex == None:
                strudel.info(' Break from loop because forward_intersection_dex({forward_intersection_dex}) == None BoolOp backward_intersection_dex({backward_intersection_dex}) == None')
                if debug:
                    print("flat data handling")
                # flat data handling
                break

            elif backward_intersection_dex == None and trend_type == "valley":
                # first data is increasing, treat first index as 'buy' position
                if debug:
                    print("first data is increasing, set buy at first bar")
                buy_price = close.iat[0]
                buy_time = time.iat[0]
                i = forward_intersection_dex
                continue

            elif forward_intersection_dex == None and trend_type == "peak":
                # last data is incresing, treat last index as 'sell' position
                # also end the loop
                sell_price = close.iat[-1]
                sell_time = time.iat[-1]
                trade = Trade(buy_time, sell_time, buy_price, sell_price)
                optimal_trades.append(trade)
                if debug:
                    print("last data is increasing, set sell at last bar")
                if debug:
                    strudel.info(' Call trade.print_trade() because debug')
                    trade.print_trade()
                break

            elif forward_intersection_dex == None and trend_type == "decreasing":
                strudel.info(' Break from loop because forward_intersection_dex({forward_intersection_dex}) == None BoolOp trend_type({trend_type}) == "decreasing"')
                # last data is decreasing, break the loop
                break

            elif trend_type == "increasing":
                if debug:
                    print("increasing, continue")
                i = forward_intersection_dex
                continue

            elif trend_type == "decreasing":
                if debug:
                    print("decreasing, continue")
                i = forward_intersection_dex
                continue

            elif trend_type == "valley":
                # buy the valley
                close_slice = close.iloc[backward_intersection_dex:forward_intersection_dex]
                dex = np.argmin(list(close_slice))
                buy_dex = list(close_slice.index)[dex]
                buy_price = close.iat[buy_dex]
                buy_time = time.iat[buy_dex]
                i = forward_intersection_dex
                if debug:
                    print("valley idenitified, buy")
                continue

            elif trend_type == "peak":
                # sell the peak
                close_slice = close.iloc[backward_intersection_dex:forward_intersection_dex]
                dex = np.argmax(list(close_slice))
                sell_dex = list(close_slice.index)[dex]
                sell_price = close.iat[sell_dex]
                sell_time = time.iat[sell_dex]
                trade = Trade(buy_time, sell_time, buy_price, sell_price)
                optimal_trades.append(trade)
                i = forward_intersection_dex
                if debug:
                    print("peak idenitified, sell")
                    trade.print_trade()
                continue
        # end optimal trades generation

        # compare optimal trades to strategy trades
        # number of trades
        # average time between buy and nearest optimal buy
        # average time between sell and nearest optimal sell

        def time_diff(t1, t2):
            diff = dt.datetime.fromtimestamp(t2) - dt.datetime.fromtimestamp(t1)
            diff_min = abs(int(round(diff.total_seconds() / 60)))
            strudel.info('Method "time_diff" returns "diff_min"')
            return diff_min

        nearest_buys = []
        nearest_sells = []
        for trade in list_of_trades:
            buy_diffs = [time_diff(trade.buy_date, t.buy_date) for t in optimal_trades]
            nearest_buys.append(min(buy_diffs))
            sell_diffs = [time_diff(trade.sell_date, t.sell_date) for t in optimal_trades]
            nearest_sells.append(min(sell_diffs))

        avg_buy_diff = np.mean(nearest_buys)
        avg_sell_diff = np.mean(nearest_sells)
        optimal_number_of_trades = len(optimal_trades)
        number_of_trades = len(list_of_trades)

        optimal_percent_profits = [100*(t.sell_price - t.buy_price)/t.sell_price for t in optimal_trades]
        optimal_percent_profit = sum(optimal_percent_profits)

        optimal_trading_comparison = {
            "optimal_number_of_trades": optimal_number_of_trades,
            "number_of_trades": number_of_trades,
            "avg_buy_time_diff": avg_buy_diff,
            "avg_sell_time_diff": avg_sell_diff,
            "optimal_percent_profit": optimal_percent_profit
        }

        if plot or debug:
            fig, ax = plt.subplots(figsize=(8, 5))
            plt.subplots_adjust(bottom=0.2)
            stats = "Optimal Trading Profit: {optimal_percent_profit:.2f}%\n".format(optimal_percent_profit=optimal_percent_profit)
            stats = stats + "num(Trades)={number_of_trades}, num(Optimal Trades)={optimal_number_of_trades}\n".format(number_of_trades=number_of_trades,
                                                                                                                      optimal_number_of_trades=optimal_number_of_trades)
            stats = stats + "avg(time from optimal buy)={avg_buy_diff:.2f}, avg(time from optimal sell)={avg_sell_diff:.2f}".format(avg_buy_diff=avg_buy_diff, avg_sell_diff=avg_sell_diff)
            ax.set_title(stats)
            ax.set_ylabel("Price [$]")
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))

            dates = [dt.datetime.fromtimestamp(ts) for ts in time]
            ax.plot(dates, close_copy, color='black', zorder=0)
            ax.plot(dates, close, color='grey', zorder=1)

            # plot trades from strategy
            buy_dates = [dt.datetime.fromtimestamp(t.buy_date) for t in list_of_trades]
            buy_prices = [t.buy_price for t in list_of_trades]
            ax.scatter(buy_dates, buy_prices, color='lime', zorder=2, label='buy')
            sell_dates = [dt.datetime.fromtimestamp(t.sell_date) for t in list_of_trades]
            sell_prices = [t.sell_price for t in list_of_trades]
            ax.scatter(sell_dates, sell_prices, color='red', zorder=2, label='sell')

            # plot optimal trades
            buy_dates = [dt.datetime.fromtimestamp(t.buy_date) for t in optimal_trades]
            buy_prices = [t.buy_price for t in optimal_trades]
            ax.scatter(buy_dates, buy_prices, color='green', marker='s', zorder=5, label='optimal buy')
            sell_dates = [dt.datetime.fromtimestamp(t.sell_date) for t in optimal_trades]
            sell_prices = [t.sell_price for t in optimal_trades]
            ax.scatter(sell_dates, sell_prices, color='maroon', marker='s', zorder=5, label='optimal sell')
            ax.legend(loc='best')

            for label in ax.get_xticklabels(which='major'):
                label.set(rotation=30, horizontalalignment='right')

            if debug:
                strudel.info(' Call plt.show() because debug')
                plt.show()

        strudel.info('Method "optimal_trading_comparison" returns "optimal_trading_comparison"')
        return optimal_trading_comparison
