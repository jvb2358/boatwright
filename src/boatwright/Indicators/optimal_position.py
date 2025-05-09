import numpy as np
import pandas as pd
from scipy.signal import savgol_filter
from quantyle_lib.Trade import Trade
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime as dt

def calculate_optimal_trading(time, close, fee_percent=1, smoothing_window=21, plot=False, debug=False):
        # calculates the optimal trades to optimize profit for given close data, and broker fee
        # returns:
        # - list of trades
        # - in/out position boolean signal

        if debug:
            print("Beginning Optimal Trading Analysis")
            print("percent fee: "+str(fee_percent))

        if fee_percent == 0:
            print("can't resolve optimal trading with 0 fee, setting fee to 1 percent")
            fee_percent = 1

        # apply smoothing to close data, or else end up with unrealistic goal capable of catching 1 bar peaks n valleys
        # bad goal function = bad neural net
        close_copy = close
        close = pd.Series(savgol_filter(close, smoothing_window, 3, mode='mirror')) # window size, polynomial order 3, Savitzky-Golay filter
        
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
                trend_type = "valley"
            elif forward_increase == False and backward_increase == True:
                trend_type = "peak"
            elif forward_increase == True and backward_increase == True:
                trend_type = "increasing"
            elif forward_increase == False and backward_increase == False:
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
                if debug: print("flat data handling")
                # flat data handling
                break

            elif backward_intersection_dex == None and trend_type == "valley":
                # first data is increasing, treat first index as 'buy' position
                if debug: print("first data is increasing, set buy at first bar")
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
                if debug: print("last data is increasing, set sell at last bar")
                if debug: trade.print_trade()
                break
            
            elif forward_intersection_dex == None and trend_type == "decreasing":
                # last data is decreasing, break the loop
                break  
            
            elif trend_type == "increasing":
                if debug: print("increasing, continue")
                i = forward_intersection_dex
                continue
            
            elif trend_type == "decreasing":
                if debug: print("decreasing, continue")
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
                if debug: print("valley idenitified, buy")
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

        # generate in/out position series and buy_sell signal
        buy_sell_signal = np.zeros(len(close.index))
        in_position = np.zeros(len(close.index))
        for t in optimal_trades:
            buy_dex = time[time == t.buy_date].index[0]
            sell_dex = time[time == t.sell_date].index[0]
            buy_sell_signal[buy_dex] = 1
            buy_sell_signal[sell_dex] = -1
            # set buy_dex:sell_dex to 1 (in position)
            for i in range(buy_dex, sell_dex+1):
                in_position[i] = 1

        if plot or debug:
            fig, ax = plt.subplots(figsize=(8, 5))
            plt.subplots_adjust(bottom=0.2)
            ax.set_ylabel("Price [$]")
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))

            dates=[dt.datetime.fromtimestamp(ts) for ts in time]
            ax.plot(dates,close_copy,color='black',zorder=0)
            ax.plot(dates,close,color='grey',zorder=1)

            # plot optimal trades
            buy_dates = [dt.datetime.fromtimestamp(t.buy_date) for t in optimal_trades]
            buy_prices = [t.buy_price for t in optimal_trades]
            ax.scatter(buy_dates,buy_prices,color='green',marker='s',zorder=5,label='optimal buy')
            sell_dates = [dt.datetime.fromtimestamp(t.sell_date) for t in optimal_trades]
            sell_prices = [t.sell_price for t in optimal_trades]
            ax.scatter(sell_dates,sell_prices,color='maroon',marker='s',zorder=5,label='optimal sell')
            ax.legend(loc='best')

            fig2 = plt.figure(figsize=(8, 5))
            ax2 = fig2.add_subplot(sharex=ax)
            plt.subplots_adjust(bottom=0.2)
            plt.grid(color='grey')
            ax2.plot(dates, in_position, c='purple')
            ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
            ax2.set_ylabel('in position')

            for a in [ax,ax2]:
                for label in a.get_xticklabels(which='major'):
                    label.set(rotation=30, horizontalalignment='right')
        
            if debug: plt.show()

        return optimal_trades, in_position, buy_sell_signal
