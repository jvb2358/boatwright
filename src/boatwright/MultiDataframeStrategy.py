from .Strategy import Strategy


class MultiDataframeStrategy(Strategy):
    """Trade one symbol using bars or indicators from several named frames.

    Implement step(row) to act on a single aligned row. Both signal hooks
    can add columns and must preserve the input rows and columns. Use only
    observations available through each row when calculating its signals.
    """

    def calc_prerequisite_data_length(self):
        """Return initial rows to skip per frame. Omitted keys default to zero."""
        return {}

    def calculate_frame_signals(self, key, frame):
        """Add indicators at this frame's native cadence, before alignment."""
        return frame

    def calculate_signals(self, data):
        """Add cross-frame signals on the stepframe clock, before warm-up trimming."""
        return data

    def plot_info(self):
        """Map aligned column names or native (frame, column) pairs to plot options."""
        return {}
