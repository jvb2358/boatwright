# from parallel_pandas import ParallelPandas
from .moving_averages import *
from .logical_comparisons import *
from .min_and_max import *
from .polynomial_fitting import *
from .traditional_indicators import *
from .hindsight_optimal_position import *

#initialize parallel-pandas
# ParallelPandas.initialize(n_cpu=16, split_factor=4, disable_pr_bar=False)



# def normalize(self, arr, t_min, t_max):
    #     norm_arr = []
    #     diff = t_max - t_min
    #     diff_arr = max(arr) - min(arr)
    #     for i in arr:
    #         temp = (((i - min(arr)) * diff) / diff_arr) + t_min
    #         norm_arr.append(temp)
    #     return norm_arr

    # def calc_relextrema_min(self, inputs=[], n=250):
    #     # print('CALC_LOCAL_MIN_MAX')
    #     # data['min'] = df.close[(df.close.shift(1) > df.close) & (df.close.shift(-1) > df.close)]
    #     # data['max'] = df.close[(df.close.shift(1) < df.close) & (df.close.shift(-1) < df.close)]
    #     return self.df.iloc[argrelextrema(self.df[inputs[0]].values, np.less_equal,
    #                                       order=n)[0]][id]

    # def calc_relextrema_max(self, inputs=[], n=250):
    #     return self.df.iloc[argrelextrema(self.df[inputs[0]].values, np.greater_equal,
    #                                       order=n)[0]][id]
