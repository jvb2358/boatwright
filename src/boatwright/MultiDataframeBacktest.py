from numbers import Integral

import pandas as pd

from .Backtest import Backtest
from .MultiDataframeStrategy import MultiDataframeStrategy


def _time_index(values, key, column):
    """Normalize timestamps for comparison across frames.

    :param values: Series or index containing timestamps from one frame.
    :param key: Frame name to include in validation errors.
    :param column: Timestamp field being validated, such as ``available_at``.
    :return: Nanosecond DatetimeIndex, in UTC for aware inputs or naive for naive inputs.
    """
    try:
        if pd.api.types.is_datetime64_any_dtype(values.dtype):
            times = pd.DatetimeIndex(values)
        else:
            # Inspect individual offsets before conversion: DST can change the
            # offset within one aware series, but mixing aware and naive is ambiguous.
            stamps = [pd.Timestamp(value) for value in values]
            aware = {stamp.tzinfo is not None for stamp in stamps if pd.notna(stamp)}
            if len(aware) > 1:
                raise ValueError("mixed timezone-aware and timezone-naive timestamps")
            times = pd.DatetimeIndex(pd.to_datetime(stamps, utc=any(aware)))
        if times.hasnans:
            raise ValueError("missing timestamp")
        if times.tz is not None:
            return times.tz_convert("UTC").astype("datetime64[ns, UTC]")
        return times.astype("datetime64[ns]")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Frame {key!r}, column {column!r}: {exc}") from exc


def _add_signals(frame, hook, *args):
    """Run a strategy hook and verify that it only adds signal columns.

    :param frame: Prepared native or aligned data to enrich.
    :param hook: Strategy method that accepts a dataframe and returns the enriched dataframe.
    :param args: Positional arguments passed before the dataframe, such as the native frame key.
    :return: The hook's dataframe with its added signals.
    """
    # Give the hook a copy so in-place edits can be checked against the input.
    result = hook(*args, frame.copy())
    if not isinstance(result, pd.DataFrame) or not result.columns.is_unique:
        raise ValueError(f"{hook.__name__} must return a dataframe with unique columns")
    if not frame.columns.isin(result.columns).all() or not frame.equals(result[frame.columns]):
        raise ValueError(f"{hook.__name__} must preserve the original rows and columns")
    return result


class MultiDataframeBacktest(Backtest):
    """
    Run one strategy and broker account on a designated frame's clock.

    At each step, the broker uses the stepframe's OHLCV and the strategy
    sees the latest available row from each secondary frame.

    :ivar data: Aligned rows used by the execution loop after signal preparation.
    :ivar signal_frames: Prepared frames with native signals, keyed by frame name.
    """

    def __init__(self, strategy, data, broker, stepframe=None, allocated_frac=1, debug=False):
        """Select the execution frame and bind the strategy to the broker.

        :param strategy: MultiDataframeStrategy trading one symbol across the named frames.
        :param data: Dictionary mapping string keys to dataframes for that symbol.
            Supply bar labels in a ``datetime`` column or DatetimeIndex. If a
            label marks a bar's opening, put its completion time in ``available_at``.
        :param broker: Backtest broker that processes orders using the stepframe's OHLCV.
        :param stepframe: Key of the frame that drives execution. Defaults to the first key in data.
        :param allocated_frac: Fraction of broker equity allocated to the symbol, from 0 to 1.
        :param debug: Enable debug output from the inherited backtest routines.
        """
        if not isinstance(strategy, MultiDataframeStrategy):
            raise TypeError("strategy must be a MultiDataframeStrategy")
        if not isinstance(data, dict) or not data:
            raise ValueError("data must be a nonempty dictionary of frames")
        if not all(isinstance(key, str) for key in data):
            raise TypeError("Frame keys must be strings")
        self.stepframe = next(iter(data)) if stepframe is None else stepframe
        if self.stepframe not in data:
            raise ValueError(f"Unknown stepframe {self.stepframe!r}")
        self.frames = data.copy()
        self.signal_frames = {}
        # The parent binds the broker now; calculate_signals supplies its execution table later.
        super().__init__(strategy, None, broker, allocated_frac, debug)

    def _prepare_frame(self, key):
        """Build one frame's time columns and calculate its native-frequency indicators.

        :param key: Name of the input dataframe in ``self.frames``.
        :return: Signal-enriched frame sorted by availability time, with a fresh integer index.
        """
        source = self.frames[key]
        if not isinstance(source, pd.DataFrame) or not source.columns.is_unique:
            raise ValueError(f"Frame {key!r} must be a dataframe with unique columns")
        if len(source.index) == 0:
            raise ValueError(f"No eligible step: frame {key!r} is empty")
        # Capture the source label before replacing the index with row numbers.
        if "datetime" in source:
            labels = source["datetime"]
        elif isinstance(source.index, pd.DatetimeIndex):
            labels = source.index
        else:
            raise ValueError(f"Frame {key!r} needs a datetime column or DatetimeIndex")

        frame = source.reset_index(drop=True)
        frame["datetime"] = _time_index(labels, key, "datetime")
        # A bar can be labeled at its open but become usable only at its close.
        # Without an explicit availability time, the label serves both purposes.
        if "available_at" in frame:
            frame["available_at"] = _time_index(frame["available_at"], key, "available_at")
            if frame["datetime"].dt.tz != frame["available_at"].dt.tz:
                raise ValueError(f"Frame {key!r} mixes timezone-aware and timezone-naive timestamps")
        else:
            frame["available_at"] = frame["datetime"]
        if frame["available_at"].duplicated().any():
            raise ValueError(f"Frame {key!r} has duplicate availability times")
        frame = frame.sort_values("available_at").reset_index(drop=True)
        # A rolling window here counts this frame's bars before alignment can repeat or skip them.
        return _add_signals(frame, self.strategy.calculate_frame_signals, key)

    def calculate_signals(self):
        """Align native signals to decision times and prepare the rows for execution.

        Stores full native histories in ``signal_frames``. The broker loop and
        strategy share the eligible aligned rows through ``data`` and ``strategy.df``.
        """
        # Each warm-up count is measured in bars of the named frame.
        warmup = self.strategy.calc_prerequisite_data_length()
        if not isinstance(warmup, dict):
            raise TypeError("Warm-up lengths must be a dictionary keyed by frame")
        for key, count in warmup.items():
            if key not in self.frames:
                raise ValueError(f"Unknown warm-up frame {key!r}")
            if isinstance(count, bool) or not isinstance(count, Integral) or count < 0:
                raise ValueError(f"Frame {key!r} needs a nonnegative integer warm-up length")

        def first_ready(key, frame):
            """Find the availability time of the first bar past this frame's warm-up.

            :param key: Frame name used to look up its warm-up count (default zero).
            :param frame: Native frame sorted by availability time.
            :return: Earliest timestamp at which this frame is ready for trading.
            """
            skip = warmup.get(key, 0)
            if skip >= len(frame):
                raise ValueError(f"No eligible step: frame {key!r} has no rows past warm-up")
            return frame["available_at"].iloc[skip]

        aligned = self._prepare_frame(self.stepframe)
        signal_frames = {self.stepframe: aligned}
        missing = {"open", "high", "low", "close", "volume"} - set(aligned.columns)
        if missing:
            raise ValueError(f"Stepframe {self.stepframe!r} is missing {sorted(missing)}")
        if "bar_datetime" in aligned:
            raise ValueError(f"Stepframe {self.stepframe!r} already has a bar_datetime column")
        ready = first_ready(self.stepframe, aligned)
        # Preserve the source label for inspection. The broker reads datetime as its decision clock.
        aligned = aligned.assign(bar_datetime=aligned["datetime"], datetime=aligned["available_at"])

        for key in self.frames:
            if key == self.stepframe:
                continue
            frame = self._prepare_frame(key)
            signal_frames[key] = frame
            if frame["available_at"].dt.tz != aligned["datetime"].dt.tz:
                raise ValueError(f"Frame {key!r} and stepframe {self.stepframe!r} mix aware and naive timestamps")
            # Execution can begin only once the last frame finishes warming up.
            ready = max(ready, first_ready(key, frame))
            # Qualify secondary columns so the broker still sees the stepframe's unprefixed OHLCV.
            frame = frame.add_prefix(f"{key}__")
            conflicts = aligned.columns.intersection(frame.columns).union(
                frame.columns[frame.columns.duplicated()]
            )
            if len(conflicts):
                raise ValueError(f"Frame {key!r} has colliding prefixed columns: {list(conflicts)}")
            # A backward match includes a bar completing exactly at the step
            # and carries its values forward until another bar becomes available.
            aligned = pd.merge_asof(
                aligned, frame, left_on="datetime", right_on=f"{key}__available_at",
                direction="backward", allow_exact_matches=True,
            )

        eligible = aligned["datetime"] >= ready
        if not eligible.any():
            raise ValueError(f"No eligible step on frame {self.stepframe!r} after all frames are ready")
        # Cross-frame indicators can use the warm-up history before execution rows are trimmed.
        aligned = _add_signals(aligned, self.strategy.calculate_signals)
        conflicts = aligned.columns.intersection(["aum", "quote_amount", "base_amount"])
        if len(conflicts):
            raise ValueError(f"Signal columns collide with broker result columns: {list(conflicts)}")
        self.data = aligned.loc[eligible].reset_index(drop=True)
        self.signal_frames = signal_frames
        self.strategy.df = self.data
