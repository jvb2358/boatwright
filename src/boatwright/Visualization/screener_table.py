from ..Screener import Screener
import matplotlib.pyplot as plt


def plot_screener_table(screener:Screener, figsize=None):
    """
    Plots a table of screener results using matplotlib.

    Rows correspond to each asset in the screener universe. Columns are grouped by
    strategy, with Buy and Sell sub-columns for each strategy. Non-zero Buy values are
    highlighted green; non-zero Sell values are highlighted red.

    :param screener: A boatwright.Screener object that has already had .screen() called.
    :param figsize: Optional (width, height) tuple. Auto-sized by default.
    :return: (fig, ax) matplotlib Figure and Axes.
    """
    if not hasattr(screener, "results"):
        raise RuntimeError(
            "Screener has no results. Call screener.screen() before plotting."
        )

    df = screener.results
    assets = list(df.index)

    # Parse unique strategy names, preserving column order.
    # Columns are named like "MACD_buys", "MACD_sells", "RSI_buys", "RSI_sells".
    strategies = []
    seen = set()
    for col in df.columns:
        if col.endswith("_buys") or col.endswith("_sells"):
            name = col.rsplit("_", 1)[0]
            if name not in seen:
                strategies.append(name)
                seen.add(name)

    n_strategies = len(strategies)
    n_assets = len(assets)
    n_cols = n_strategies * 2  # Buy + Sell per strategy

    _header0_bg = (1.0, 1.0, 1.0, 1.0)  # white - no fill on strategy name row
    _header1_bg = (1.0, 1.0, 1.0, 1.0)  # white - no fill on Buy/Sell sub-header row

    # ── Header row 0: strategy group names (visually span Buy+Sell pair) ──────
    header0_text   = []
    header0_colors = []
    for s in strategies:
        header0_text.extend([s, ""])
        header0_colors.extend([_header0_bg, _header0_bg])

    # ── Header row 1: "Buy" / "Sell" labels ───────────────────────────────────
    header1_text   = []
    header1_colors = []
    for _ in strategies:
        header1_text.extend(["Buys", "Sells"])
        header1_colors.extend([_header1_bg, _header1_bg])

    # ── Data rows ─────────────────────────────────────────────────────────────
    cell_text = []
    cell_colors = []
    _green = (0.80, 1.00, 0.80, 1.0)
    _red   = (1.00, 0.80, 0.80, 1.0)
    _white = (1.00, 1.00, 1.00, 1.0)

    for asset in assets:
        row_text = []
        row_colors = []
        for s in strategies:
            buys  = int(df.loc[asset, f"{s}_buys"])
            sells = int(df.loc[asset, f"{s}_sells"])
            row_text.extend([str(buys), str(sells)])
            row_colors.append(_green if buys  > 0 else _white)
            row_colors.append(_red   if sells > 0 else _white)
        cell_text.append(row_text)
        cell_colors.append(row_colors)

    # Combine: 2 header rows + data rows
    all_text   = [header0_text, header1_text] + cell_text
    all_colors = [header0_colors, header1_colors] + cell_colors

    # Row labels: blank for header rows, asset names for data rows
    row_labels = ["", ""] + [str(a) for a in assets]

    # ── Figure ────────────────────────────────────────────────────────────────
    # Extra top space reserves room for the 45-degree strategy name labels.
    _header_row_height = 0.15
    if figsize is None:
        width  = max(5, n_cols * 1.5 + 2.0)
        height = max(2, (n_assets + 2) * 0.55 + 1.0 + _header_row_height * 6)
        figsize = (width, height)

    fig, ax = plt.subplots(figsize=figsize, layout="constrained")
    ax.axis("off")

    the_table = ax.table(
        cellText=all_text,
        rowLabels=row_labels,
        cellColours=all_colors,
        loc="center",
        cellLoc="center",
    )
    the_table.auto_set_font_size(False)
    the_table.set_fontsize(10)

    # Set a uniform width for every data column so Buy and Sell stay equal.
    col_width = 0.055
    data_row_height = 0.09   # taller rows for the stock data
    header1_height  = 0.05   # compact height for the Buys/Sells label row
    for (row, col), cell in the_table.get_celld().items():
        if col >= 0:  # skip the row-label column (col == -1)
            cell.set_width(col_width)
        if row >= 2:  # data rows
            cell.set_height(data_row_height)

    # ── Cell styling ──────────────────────────────────────────────────────────
    for i, s in enumerate(strategies):
        buy_col  = i * 2      # 0-indexed column for Buy
        sell_col = i * 2 + 1  # 0-indexed column for Sell

        # Row 0: no borders; rotated strategy name overflows upward.
        buy_cell  = the_table[0, buy_col]
        sell_cell = the_table[0, sell_col]
        buy_cell.set_text_props(fontweight="bold", fontsize=10,
                                rotation=45, ha="left", va="bottom")
        buy_cell.get_text().set_clip_on(False)
        sell_cell.set_text_props(fontsize=10)
        buy_cell.set_height(_header_row_height)
        sell_cell.set_height(_header_row_height)
        buy_cell.visible_edges  = ""   # no borders
        sell_cell.visible_edges = ""   # no borders

        # Row 1: compact height, text bottom-aligned, only a bottom border.
        for col in (buy_col, sell_col):
            cell = the_table[1, col]
            cell.set_text_props(fontweight="bold", fontstyle="italic",
                                fontsize=9, va="bottom")
            cell.set_height(header1_height)
            cell.visible_edges = "B"

    # Data rows: bold asset name in row-label column (col index -1)
    for row_idx in range(2, 2 + n_assets):
        the_table[row_idx, -1].set_text_props(fontweight="bold")

    # Hide the row-label cells for the two header rows; also match their heights.
    for row_idx in range(2):
        lc = the_table[row_idx, -1]
        lc.set_edgecolor((0, 0, 0, 0))
        lc.set_facecolor((0, 0, 0, 0))
        if row_idx == 0:
            lc.set_height(_header_row_height)
        else:
            lc.set_height(header1_height)

    title = "Strategy screening for past {screener.trade_period} {screener.data_granularity} period returns".format(screener=screener)
    fig.suptitle(title, fontsize=13, fontweight="bold", y=0.95)

    return fig, ax
