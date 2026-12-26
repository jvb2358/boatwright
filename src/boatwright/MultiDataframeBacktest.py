from numbers import Integral

import pandas as pd

from .Backtest import Backtest
from .MultiDataframeStrategy import MultiDataframeStrategy


def _time_index(values, key, column):
    """Give all merge keys a common resolution while preserving clock awareness."""
    try:
        if pd.api.types.is_datetime64_any_dtype(values.dtype):
            times = pd.DatetimeIndex(values)
        else:
            # Object columns can contain different UTC offsets across DST.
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
    """Keep the original clock and broker prices intact across strategy hooks."""
    result = hook(*args, frame.copy())
    if not isinstance(result, pd.DataFrame) or not result.columns.is_unique:
        raise ValueError(f"{hook.__name__} must return a dataframe with unique columns")
    if not frame.columns.isin(result.columns).all() or not frame.equals(result[frame.columns]):
        raise ValueError(f"{hook.__name__} must preserve the original rows and columns")
    return result


class MultiDataframeBacktest(Backtest):
    """Run one strategy and broker account on a designated frame's clock.

    :param data: Dictionary of named dataframes for the strategy's symbol.
        The stepframe supplies OHLCV. Each frame needs a datetime column or
        DatetimeIndex. For open-stamped bars, supply their completion times
        in an available_at column. Otherwise datetime is the availability time.
    :param stepframe: Key used for execution. Defaults to the first input key.
    :ivar signal_frames: Prepared frames with native signals, keyed by frame name.
    """

    def __init__(self, strategy, data, broker, stepframe=None, allocated_frac=1, debug=False):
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
        super().__init__(strategy, None, broker, allocated_frac, debug)

    def _prepare_frame(self, key):
        source = self.frames[key]
        if not isinstance(source, pd.DataFrame) or not source.columns.is_unique:
            raise ValueError(f"Frame {key!r} must be a dataframe with unique columns")
        if len(source.index) == 0:
            raise ValueError(f"No eligible step: frame {key!r} is empty")
        if "datetime" in source:
            labels = source["datetime"]
        elif isinstance(source.index, pd.DatetimeIndex):
            labels = source.index
        else:
            raise ValueError(f"Frame {key!r} needs a datetime column or DatetimeIndex")

        frame = source.reset_index(drop=True)
        frame["datetime"] = _time_index(labels, key, "datetime")
        if "available_at" in frame:
            frame["available_at"] = _time_index(frame["available_at"], key, "available_at")
            if frame["datetime"].dt.tz != frame["available_at"].dt.tz:
                raise ValueError(f"Frame {key!r} mixes timezone-aware and timezone-naive timestamps")
        else:
            frame["available_at"] = frame["datetime"]
        if frame["available_at"].duplicated().any():
            raise ValueError(f"Frame {key!r} has duplicate availability times")
        frame = frame.sort_values("available_at").reset_index(drop=True)
        return _add_signals(frame, self.strategy.calculate_frame_signals, key)

    def calculate_signals(self):
        """Prepare native indicators, align completed rows, and trim warm-up."""
        warmup = self.strategy.calc_prerequisite_data_length()
        if not isinstance(warmup, dict):
            raise TypeError("Warm-up lengths must be a dictionary keyed by frame")
        for key, count in warmup.items():
            if key not in self.frames:
                raise ValueError(f"Unknown warm-up frame {key!r}")
            if isinstance(count, bool) or not isinstance(count, Integral) or count < 0:
                raise ValueError(f"Frame {key!r} needs a nonnegative integer warm-up length")

        def first_ready(key, frame):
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
        aligned = aligned.assign(bar_datetime=aligned["datetime"], datetime=aligned["available_at"])

        for key in self.frames:
            if key == self.stepframe:
                continue
            frame = self._prepare_frame(key)
            signal_frames[key] = frame
            if frame["available_at"].dt.tz != aligned["datetime"].dt.tz:
                raise ValueError(f"Frame {key!r} and stepframe {self.stepframe!r} mix aware and naive timestamps")
            ready = max(ready, first_ready(key, frame))
            frame = frame.add_prefix(f"{key}__")
            conflicts = aligned.columns.intersection(frame.columns).union(
                frame.columns[frame.columns.duplicated()]
            )
            if len(conflicts):
                raise ValueError(f"Frame {key!r} has colliding prefixed columns: {list(conflicts)}")
            aligned = pd.merge_asof(
                aligned, frame, left_on="datetime", right_on=f"{key}__available_at",
                direction="backward", allow_exact_matches=True,
            )

        eligible = aligned["datetime"] >= ready
        if not eligible.any():
            raise ValueError(f"No eligible step on frame {self.stepframe!r} after all frames are ready")
        aligned = _add_signals(aligned, self.strategy.calculate_signals)
        conflicts = aligned.columns.intersection(["aum", "quote_amount", "base_amount"])
        if len(conflicts):
            raise ValueError(f"Signal columns collide with broker result columns: {list(conflicts)}")
        self.data = aligned.loc[eligible].reset_index(drop=True)
        self.signal_frames = signal_frames
        self.strategy.df = self.data
