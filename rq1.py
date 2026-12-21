# RQ1 (Salma): Which municipalities receive the most immigrants, and where does the selected municipality rank?

import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from shared import period_table, period_text, SELECTED_COLOR

MAX_CIRCLE = 45          
QUANTILE_COUNT = 5

NICE_NUMBERS = [100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000]

MEASURES = {
    "rate": "Immigrants per 1,000 residents per year",
    "immigrants": "Immigrants (number of people)",
}


def add_quantile_colors(table):
    """Quantile classes of the rate, as in TP_Color_Encoding.
    pd.qcut(...) divides the municipalities into 5 groups with the same number of municipalities."""
    _, quantile_edges = pd.qcut(table["rate"], q=QUANTILE_COUNT, retbins=True, duplicates="drop")
    quantile_labels = []
    for i in range(1, len(quantile_edges)):
        quantile_labels.append(f"Q{i}: {quantile_edges[i - 1]:.1f}–{quantile_edges[i]:.1f}")
    table["quantile"] = pd.cut(table["rate"], bins=quantile_edges, labels=quantile_labels, include_lowest=True).astype(str)

    positions = [i / max(len(quantile_labels) - 1, 1) for i in range(len(quantile_labels))]
    quantile_colors = sample_colorscale("Viridis", positions)
    color_map = dict(zip(quantile_labels, quantile_colors))
    table["color"] = table["quantile"].map(color_map)
    return table, color_map


def add_ranks(table):
    """Rank 1 = highest value. Both ranks are shown in the hover.
    method="min": municipalities with the same shown rate (one decimal) share a rank, as in a sports table."""
    table["rank_rate"] = table["rate"].rank(ascending=False, method="min").astype(int)
    table["rank_immigrants"] = table["immigrants"].rank(ascending=False, method="min").astype(int)
    return table


def hover_data(rows):
    """customdata for the hover. The first value is the municipality name, app.py reads it on click."""
    return list(zip(rows["municipality"], rows["immigrants"], rows["rate"], rows["rank_immigrants"],
                    rows["rank_rate"], rows["unemployment"], rows["income"], rows["group"]))


HOVER = ("<b>%{customdata[0]}</b> (%{customdata[7]})<br>"
         "Immigrants: %{customdata[1]:,} (no. %{customdata[3]} of 98)<br>"
         "Per 1,000 residents per year: %{customdata[2]:.1f} (no. %{customdata[4]} of 98)<br>"
         "Unemployment: %{customdata[5]:.1f}%<br>"
         "Disposable income: %{customdata[6]:,.0f} DKK<extra></extra>")


def nice_number(value):
    """The largest round number that is not bigger than value, e.g. 114,869 -> 100,000."""
    result = NICE_NUMBERS[0]
    for number in NICE_NUMBERS:
        if number <= value:
            result = number
    return result


def build_rq1_map(table, color_map, municipality, title):
    """Proportional symbol map. One trace per quantile class, so the legend shows the 5 classes."""
    fig = go.Figure()
    size_ref = 2.0 * table["immigrants"].max() / (MAX_CIRCLE ** 2)   # Plotly's formula for sizemode="area"

    for label, color in color_map.items():
        rows = table[table["quantile"] == label]
        rows = rows.sort_values("immigrants", ascending=False)
        line_colors = []
        line_widths = []
        for name in rows["municipality"]:
            if name == municipality:
                line_colors.append(SELECTED_COLOR)
                line_widths.append(4)
            else:
                line_colors.append("white")
                line_widths.append(0.5)
        fig.add_trace(go.Scattergeo(
            lon=rows["lon"], lat=rows["lat"], mode="markers", name=label,
            marker=dict(size=rows["immigrants"], sizemode="area", sizeref=size_ref, sizemin=3,
                        color=color, opacity=0.7, line=dict(color=line_colors, width=line_widths)),
            customdata=hover_data(rows), hovertemplate=HOVER))


    selected = table[table["municipality"] == municipality]
    fig.add_trace(go.Scattergeo(
        lon=selected["lon"], lat=selected["lat"], mode="text", text=selected["municipality"],
        textposition="top right", textfont=dict(color=SELECTED_COLOR, size=14), showlegend=False,
        hoverinfo="skip"))

    # size legend: three grey reference circles in the sea north-west of Jutland, same scale as the map
    biggest = table["immigrants"].max()
    reference = [nice_number(biggest), nice_number(biggest / 10), nice_number(biggest / 100)]
    fig.add_trace(go.Scattergeo(
        lon=[8.3, 8.85, 9.2], lat=[57.5, 57.5, 57.5], mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(size=reference, sizemode="area", sizeref=size_ref, sizemin=3,
                    color="rgba(0,0,0,0)", line=dict(color="grey", width=1))))
    fig.add_trace(go.Scattergeo(
        lon=[8.3, 8.85, 9.2], lat=[57.3, 57.38, 57.42], mode="text", showlegend=False, hoverinfo="skip",
        text=[f"{number:,}" for number in reference], textfont=dict(size=10, color="grey")))
    fig.add_trace(go.Scattergeo(
        lon=[8.75], lat=[57.72], mode="text", showlegend=False, hoverinfo="skip",
        text=["Circle area = immigrants"], textfont=dict(size=11, color="grey")))

    fig.update_geos(
        projection_type="mercator",
        resolution=50, # detailed coastlines (because the default 110 hides Funen and Zealand)
        lonaxis_range=[7.8, 15.4],
        lataxis_range=[54.5, 57.85],
        showcoastlines=True,
        showland=True,
        landcolor="rgb(242, 242, 242)",
        showocean=True,
        oceancolor="rgb(228, 238, 247)",
        showlakes=True,
        lakecolor="rgb(220, 235, 247)",
    )
    fig.update_layout(
        template="plotly_white", height=520, title=title,
        legend=dict(title="Per 1,000 residents<br>(5 classes, same<br>number in each)", y=0.95,
                    itemclick=False, itemdoubleclick=False),   # the legend only explains, it does not filter
        margin={"l": 0, "r": 0, "t": 60, "b": 0},
    )
    return fig


def build_rq1_ranking(table, municipality, measure):
    """All 98 municipalities sorted from most to fewest. Same colours as the map.
    Only the selected municipality is named; the others are shown when you hover."""
    table = table.sort_values(measure, ascending=False)
    # same outline rule as in the map but with a thinner outline for bars
    line_colors = []
    line_widths = []
    for name in table["municipality"]:
        if name == municipality:
            line_colors.append(SELECTED_COLOR)
            line_widths.append(3)
        else:
            line_colors.append("white")
            line_widths.append(0)

    fig = go.Figure(go.Bar(
        x=table["municipality"], y=table[measure],
        marker=dict(color=table["color"], line=dict(color=line_colors, width=line_widths)),
        customdata=hover_data(table), hovertemplate=HOVER))

    selected = table[table["municipality"] == municipality].iloc[0]
    if measure == "rate":
        rank_column = "rank_rate"
        value_text = f"{selected['rate']:.1f} per 1,000"
    else:
        rank_column = "rank_immigrants"
        value_text = f"{selected['immigrants']:,} people"
    fig.add_annotation(x=municipality, y=selected[measure],
                       text=f"<b>{municipality}</b><br>no. {selected[rank_column]} of 98<br>{value_text}",
                       showarrow=True, arrowcolor=SELECTED_COLOR, ax=40, ay=-60,
                       font=dict(color=SELECTED_COLOR, size=13), align="left")

    fig.update_layout(
        template="plotly_white", height=520, bargap=0.1, showlegend=False,
        title="Ranking of all 98 municipalities",
        xaxis=dict(showticklabels=False, title="Municipalities, sorted (hover to see names)"),
        yaxis=dict(title=MEASURES[measure], rangemode="tozero"),
        margin={"l": 10, "r": 10, "t": 60, "b": 40},
    )
    return fig


def rq1_figures(start, end, sex, municipality, measure="immigrants"):
    """Called by app.py. measure = "immigrants" or "rate" (what the ranking is sorted by)."""
    table = period_table(start, end, sex)
    table, color_map = add_quantile_colors(table)
    table = add_ranks(table)
    title = f"Immigrants per municipality, {period_text(start, end, sex)}<br><sup>Circle area = number of immigrants, colour = per 1,000 residents</sup>"
    if sex != "All":
        title = title.replace("per 1,000 residents</sup>", f"{sex.lower()} per 1,000 residents (men and women)</sup>")
    left = build_rq1_map(table, color_map, municipality, title)
    right = build_rq1_ranking(table, municipality, measure)
    return left, right


if __name__ == "__main__":
    fig_map, fig_ranking = rq1_figures(2021, 2025, "All", "Odense")
    fig_map.show()
    fig_ranking.show()