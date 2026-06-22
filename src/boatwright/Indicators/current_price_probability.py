import pandas as pd


def current_price_probability(close: pd.Series, period: int = 30, two_tailed: bool = False):
	"""
	Probability of the current period return under the in-period distribution
	of one-step price movements.

	For each index t, the current period move is:
		close[t] / close[t - period + 1] - 1

	The reference distribution is built from one-step percent changes inside
	the same period window:
		close[k] / close[k - 1] - 1, for k in [t - period + 2, ..., t]

	The output is an empirical CDF probability of the period move under that
	one-step movement distribution.

	:param close: input close-price series
	:param period: number of prices in the start-to-end period window
	:param two_tailed: if True returns a two-tailed probability centered at 0.5
	:return: probability series in [0, 1]
	"""
	if period < 2:
		raise ValueError("period must be >= 2")

	step_changes = close.pct_change()
	cdf_probability = pd.Series(index=close.index, dtype=float)

	for i in range(len(close)):
		start = i - period + 1
		if start < 0:
			continue

		period_change = close.iloc[i] / close.iloc[start] - 1
		distribution = step_changes.iloc[start + 1 : i + 1]

		if distribution.empty:
			continue

		cdf_probability.iloc[i] = (distribution <= period_change).mean()

	if two_tailed:
		# Converts percentile distance from the median into a two-tailed probability.
		return (1 - 2 * (cdf_probability - 0.5).abs()).clip(lower=0, upper=1)

	return cdf_probability
