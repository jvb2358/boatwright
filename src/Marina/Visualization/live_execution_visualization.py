from ..LiveExecution import LiveExecution
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.dates as mdates
import time


class LiveExectutionVisualizer():
    """
    matplotlib plotting of live execution of a trading strategy. 
    matplotlib 'FuncAnimation' figures runs a function every 'interval' milliseconds, which is utilized to update figures with the latest live executor data
    """

    def __init__(self, live_executor:LiveExecution, update_interval:int=1000, figsize=(7.5,4), debug:bool=False):
        self.live_executor = live_executor
        self.update_interval = update_interval
        self.figsize = figsize
        self.debug = debug
        print("initializing live_execution_visualization")
    
    def start(self):
        """
        launches figures
        """

        if self.debug: print("launching live_execution_visualization")

        # plt.ion()
        
        figs = []
        axs = []

        # AUM and buy/hold reference -------------------------------------------
        fig_aum, ax_aum = plt.subplots(figsize=self.figsize)
        # figs.append(fig)
        axs.append(ax_aum)

        def update_aum(i):
            if self.debug: print("updating aum figure")
            ax_aum.clear()
            dates = self.live_executor.cumulative_data["datetime"]
            ax_aum.plot(dates, self.live_executor.cumulative_data["aum"], label="aum", color="blue")
            buy_and_hold = (self.live_executor.strategy.broker.starting_aum / self.live_executor.cumulative_data["close"].iloc[0]) * self.live_executor.cumulative_data["close"]
            ax_aum.plot(dates, buy_and_hold, label="buy & hold", color="black")
            ax_aum.set_ylabel(self.live_executor.strategy.broker.quote_symbol)
            ax_aum.legend(loc="best")
            ax_aum.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
            for label in ax_aum.get_xticklabels(which='major'):
                label.set(rotation=20, horizontalalignment='right')
            fig_aum.tight_layout()
        aum_ani = animation.FuncAnimation(fig_aum, update_aum, interval=self.update_interval, cache_frame_data=False)
        # animation.FuncAnimation(fig_aum, update_aum, interval=self.update_interval)

        # Asset ----------------------------------------------------------------
        fig_asset = plt.figure(figsize=self.figsize)
        ax_asset = fig_asset.add_subplot(sharex=axs[0])
        # figs.append(fig)
        # axs.append(ax)

        def update_assets(i):
            if self.debug: print("updating asset figure")
            ax_asset.clear()
            dates = self.live_executor.cumulative_data["datetime"]
            quote_fraction = self.live_executor.cumulative_data["quote_amount"] / self.live_executor.cumulative_data["aum"]
            base_fraction = self.live_executor.cumulative_data["base_amount"] * self.live_executor.cumulative_data["close"] / self.live_executor.cumulative_data["aum"]
            ax_asset.plot(dates, quote_fraction, color="black", label=self.live_executor.strategy.broker.quote_symbol)
            ax_asset.plot(dates, base_fraction, color="blue", label=self.live_executor.strategy.symbol)
            ax_asset.set_ylabel("fraction")
            ax_asset.legend(loc="best")
            ax_asset.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
            for label in ax_asset.get_xticklabels(which='major'):
                label.set(rotation=20, horizontalalignment='right')
            fig_asset.tight_layout()
        asset_ani = animation.FuncAnimation(fig_asset, update_assets, interval=self.update_interval, cache_frame_data=False)

        # Close ----------------------------------------------------------------
        fig_close = plt.figure(figsize=self.figsize)
        ax_close = fig_close.add_subplot(sharex=axs[0])
        # figs.append(fig)
        # axs.append(ax)

        def update_close(i):
            if self.debug: print("updating close figure")
            ax_close.clear()
            dates = self.live_executor.cumulative_data["datetime"]
            ax_close.plot(dates, self.live_executor.cumulative_data["close"], label=self.live_executor.strategy.symbol, color="black")
            ax_close.set_ylabel(f"close price [{self.live_executor.strategy.broker.quote_symbol}]")
            ax_close.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d, %H:%M'))
            for label in ax_close.get_xticklabels(which='major'):
                label.set(rotation=20, horizontalalignment='right')
            fig_close.tight_layout()
        close_ani = animation.FuncAnimation(fig_close, update_close, interval=self.update_interval, cache_frame_data=False)

        plt.show(block=False)






# fig = plt.figure()
# ax1 = fig.add_subplot(1,1,1)

# def animate(i):
#     pullData = open("sampleText.txt","r").read()
#     dataArray = pullData.split('\n')
#     xar = []
#     yar = []
#     for eachLine in dataArray:
#         if len(eachLine)>1:
#             x,y = eachLine.split(',')
#             xar.append(int(x))
#             yar.append(int(y))
#     ax1.clear()
#     ax1.plot(xar,yar)

# ani = animation.FuncAnimation(fig, animate, interval=1000)
# plt.show()