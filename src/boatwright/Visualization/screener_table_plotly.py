from ..Screener import Screener
import plotly.graph_objects as go
import json
import tempfile
from pathlib import Path
import webbrowser


def _blend_white_to_color(value: int, max_value: int, target_rgb: tuple[int, int, int]) -> str:
    """Linearly blend from white to target colour for table heat shading."""
    if max_value <= 0:
        return "white"

    ratio = max(0.0, min(1.0, float(value) / float(max_value)))
    r = int(round(255 + (target_rgb[0] - 255) * ratio))
    g = int(round(255 + (target_rgb[1] - 255) * ratio))
    b = int(round(255 + (target_rgb[2] - 255) * ratio))
    return f"rgba({r}, {g}, {b}, 1.0)"


def plot_screener_table_plotly(screener: Screener) -> go.Figure:
    """
    Plots an interactive table of screener results using Plotly.

    Rows correspond to each asset in the screener universe. Columns include total
    buys/sells for each asset and grouped strategy columns with Buys and Sells
    sub-columns. Per-strategy buys/sells use up/down triangles.

    :param screener: A boatwright.Screener object that has already had .screen() called.
    :return: A plotly Figure containing the table.
    """
    if not hasattr(screener, "results"):
        raise RuntimeError(
            "Screener has no results. Call screener.screen() before plotting."
        )

    df = screener.results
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

    # Add total columns and sort rows by max(total_buys, total_sells), descending.
    total_buys = df.filter(like="_buys").sum(axis=1).astype(int)
    total_sells = df.filter(like="_sells").sum(axis=1).astype(int)
    sort_score = total_buys.combine(total_sells, max)
    assets = list(sort_score.sort_values(ascending=False).index)

    max_total_buys = int(total_buys.max()) if len(total_buys) else 0
    max_total_sells = int(total_sells.max()) if len(total_sells) else 0

    # Plotly's table trace has one native header row. We keep Buys/Sells as the
    # real header and draw merged group headers above it with layout shapes.
    header_labels = ["Asset", "<i>Total Buys</i>", "<i>Total Sells</i>"]
    for _ in strategies:
        header_labels.extend(["<i>Buys</i>", "<i>Sells</i>"])

    # Build column data and per-cell styles.
    col_values = [
        [str(a) for a in assets],
        [str(int(total_buys.loc[a])) for a in assets],
        [str(int(total_sells.loc[a])) for a in assets],
    ]
    col_fill_colors = [
        ["white"] * len(assets),
        [_blend_white_to_color(int(total_buys.loc[a]), max_total_buys, (170, 235, 170)) for a in assets],
        [_blend_white_to_color(int(total_sells.loc[a]), max_total_sells, (245, 180, 180)) for a in assets],
    ]
    col_font_colors = [
        ["black"] * len(assets),
        ["black"] * len(assets),
        ["black"] * len(assets),
    ]

    _green = "#00ff44"
    _red = "#ff0000"

    for s in strategies:
        buy_vals = [int(df.loc[a, f"{s}_buys"]) for a in assets]
        sell_vals = [int(df.loc[a, f"{s}_sells"]) for a in assets]

        buy_symbols = ["▲" if v > 0 else "" for v in buy_vals]
        sell_symbols = ["▼" if v > 0 else "" for v in sell_vals]

        col_values.append(buy_symbols)
        col_values.append(sell_symbols)

        col_fill_colors.append(["white"] * len(assets))
        col_fill_colors.append(["white"] * len(assets))

        col_font_colors.append([_green if v > 0 else "rgba(0,0,0,0)" for v in buy_vals])
        col_font_colors.append([_red if v > 0 else "rgba(0,0,0,0)" for v in sell_vals])

    title = (
        f"Orders triggered in the past {screener.trade_period} "
        f"{screener.data_granularity}'s" 
    )

    # Use pixel-based widths so long strategy names fit their merged header cells.
    asset_col_px = 180
    total_col_px = 110
    col_widths = [asset_col_px, total_col_px, total_col_px]
    for strategy_name in strategies:
        # Rotated strategy headers need less horizontal room than horizontal text.
        strategy_group_px = max(110, 5 * len(strategy_name) + 26)
        sub_col_px = int(round(strategy_group_px / 2))
        col_widths.extend([sub_col_px, sub_col_px])

    # Explicit width allows the figure to overflow small windows and be scrolled.
    fig_width = int(sum(col_widths) + 40)
    row_height_px = 28
    table_header_px = 32
    merged_header_px = 76
    title_and_margins_px = 120
    fig_height = int(
        max(
            420,
            title_and_margins_px + merged_header_px + table_header_px + (len(assets) * row_height_px),
        )
    )

    fig = go.Figure(
        data=[
            go.Table(
                columnwidth=col_widths,
                domain=dict(x=[0.0, 1.0], y=[0.0, 0.88]),
                header=dict(
                    values=header_labels,
                    fill_color="white",
                    align="center",
                    font=dict(size=11, color="black"),
                    line_color="darkgray",
                ),
                cells=dict(
                    values=col_values,
                    fill_color=col_fill_colors,
                    align="center",
                    font=dict(size=14, color=col_font_colors),
                    line_color="lightgray",
                ),
            )
        ]
    )

    # Compute x positions for merged strategy headers in paper coordinates.
    total_width = float(sum(col_widths))
    edges = [0.0]
    acc = 0.0
    for w in col_widths:
        acc += w / total_width
        edges.append(acc)

    merged_y0 = 0.88
    merged_y1 = 0.985
    # Draw a merged "Totals" header across total buy/sell columns.
    totals_x0 = edges[1]
    totals_x1 = edges[3]
    fig.add_shape(
        type="rect",
        xref="paper",
        yref="paper",
        x0=totals_x0,
        x1=totals_x1,
        y0=merged_y0,
        y1=merged_y1,
        fillcolor="white",
        line=dict(color="rgba(0,0,0,0)", width=0),
        layer="above",
    )
    fig.add_annotation(
        x=(totals_x0 + totals_x1) / 2,
        y=merged_y0 + 0.006,
        xref="paper",
        yref="paper",
        text="<b>Totals</b>",
        showarrow=False,
        xanchor="center",
        yanchor="bottom",
        font=dict(size=14, color="black"),
    )

    for i, strategy_name in enumerate(strategies):
        buy_col = 3 + (i * 2)
        sell_col = buy_col + 1
        x0 = edges[buy_col]
        x1 = edges[sell_col + 1]

        fig.add_shape(
            type="rect",
            xref="paper",
            yref="paper",
            x0=x0,
            x1=x1,
            y0=merged_y0,
            y1=merged_y1,
            fillcolor="white",
            line=dict(color="rgba(0,0,0,0)", width=0),
            layer="above",
        )
        fig.add_annotation(
            x=(x0 + x1) / 2,
            y=merged_y0 + 0.008,
            xref="paper",
            yref="paper",
            text=f"<b>{strategy_name}</b>",
            showarrow=False,
            xanchor="center",
            yanchor="bottom",
            textangle=-60,
            font=dict(size=13, color="black"),
        )

    fig.update_layout(
        autosize=False,
        width=fig_width,
        height=fig_height,
        title=dict(text=title, font=dict(size=18), x=0.0, xanchor="left", y=0.995),
        margin=dict(l=20, r=20, t=90, b=20),
    )

    return fig


def show_screener_table_plotly(
        fig: go.Figure,
        viewport_width_ratio: float = 0.94,
        viewport_height_ratio: float = 0.86,
) -> Path:
        """
        Render the screener table in a browser with viewport-proportional size and
        both horizontal/vertical scrolling.

        :param fig: A plotly Figure returned by plot_screener_table_plotly.
        :param viewport_width_ratio: Fraction of browser width used by the frame.
        :param viewport_height_ratio: Fraction of browser height used by the frame.
        :return: Path to the generated temporary HTML file.
        """
        width_ratio = max(0.2, min(1.0, float(viewport_width_ratio)))
        height_ratio = max(0.2, min(1.0, float(viewport_height_ratio)))

        base_layout = fig.to_plotly_json().get("layout", {})
        min_plot_width = int(base_layout.get("width", 1200))
        min_plot_height = int(base_layout.get("height", 600))
        fig_json = json.dumps(fig.to_plotly_json())

        html = f"""<!doctype html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>Boatwright Screener Table</title>
    <script src=\"https://cdn.plot.ly/plotly-2.35.2.min.js\"></script>
    <style>
        html, body {{
            margin: 0;
            width: 100%;
            height: 100%;
            background: #f7f8fa;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}
        #frame {{
            margin: 2vh auto;
            border: 1px solid #d9dde3;
            background: white;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
            overflow: auto;
            resize: both;
        }}
        #plot {{
            min-width: {min_plot_width}px;
            min-height: {min_plot_height}px;
        }}
    </style>
</head>
<body>
    <div id=\"frame\"> 
        <div id=\"plot\"></div>
    </div>

    <script>
        const fig = {fig_json};
        const frame = document.getElementById('frame');
        const plot = document.getElementById('plot');
        const widthRatio = {width_ratio};
        const heightRatio = {height_ratio};
        const minWidth = {min_plot_width};
        const minHeight = {min_plot_height};

        function render() {{
            const frameWidth = Math.max(320, Math.floor(window.innerWidth * widthRatio));
            const frameHeight = Math.max(260, Math.floor(window.innerHeight * heightRatio));
            frame.style.width = `${{frameWidth}}px`;
            frame.style.height = `${{frameHeight}}px`;

            const plotWidth = Math.max(minWidth, frameWidth);
            const plotHeight = Math.max(minHeight, frameHeight);
            plot.style.width = `${{plotWidth}}px`;
            plot.style.height = `${{plotHeight}}px`;

            const layout = Object.assign({{}}, fig.layout, {{ width: plotWidth, height: plotHeight }});
            Plotly.react(plot, fig.data, layout, {{ responsive: false, displaylogo: false }});
        }}

        window.addEventListener('resize', render);
        render();
    </script>
</body>
</html>
"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as tmp:
                tmp.write(html)
                html_path = Path(tmp.name)

        webbrowser.open(html_path.as_uri())
        return html_path
