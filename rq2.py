import plotly.graph_objects as go
from shared import (migration, by_citizenship, filter_sex, ORIGIN_COLORS, EVENTS,
                    IMMIGRANT_COLOR, EMIGRANT_COLOR, FIRST_YEAR, LAST_YEAR)

# Shared by both charts
YEARS = list(range(FIRST_YEAR, LAST_YEAR + 1))
BRUSH_HINT = "Drag across years to choose the period for the whole dashboard"


def common_layout(fig, title, start, end):
    fig.add_vrect(x0=start - 0.5, x1=end + 0.5, fillcolor="#f2f2f2", line_width=0, layer="below")
    fig.update_layout(template="simple_white", height=440, hovermode="x unified",
                      title=dict(text=f"{title}<br><sup>{BRUSH_HINT}</sup>"),
                      dragmode="select", selectdirection="h",    
                      margin=dict(l=10, r=10, t=90, b=10))

# Visualization 1: moving in and out per year 

MORE_IN_FILL = "rgba(0, 114, 178, 0.20)"   
MORE_OUT_FILL = "rgba(120, 120, 120, 0.35)"  


def timeline_figure(municipality, sex, start, end):
    rows = migration[(migration["municipality"] == municipality) & (migration["sex"] == sex)]
    rows = rows.set_index("year").reindex(YEARS)
    imm = rows["immigrants"].tolist()
    emi = rows["emigrants"].tolist()
    top = [max(i, e) for i, e in zip(imm, emi)]
    net = [i - e for i, e in zip(imm, emi)]

    fig = go.Figure()
    for lower, color, name in [(emi, MORE_IN_FILL, "More moved in"), (imm, MORE_OUT_FILL, "More moved out")]:
        fig.add_trace(go.Scatter(x=YEARS, y=lower, mode="lines", line_width=0, showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=YEARS, y=top, mode="lines", line_width=0, fill="tonexty",
                                 fillcolor=color, name=name, hoverinfo="skip"))

    fig.add_trace(go.Scatter(x=YEARS, y=imm, name="Immigrants", mode="lines+markers", marker_size=5,
                             line=dict(color=IMMIGRANT_COLOR, width=3), customdata=net,
                             hovertemplate="Immigrants: %{y:,}<br>Net: %{customdata:+,}<extra></extra>"))
    fig.add_trace(go.Scatter(x=YEARS, y=emi, name="Emigrants", mode="lines+markers", marker_size=5,
                             line=dict(color=EMIGRANT_COLOR, width=3, dash="dot"),
                             hovertemplate="Emigrants: %{y:,}<extra></extra>"))

    for year, text in EVENTS.items():
        fig.add_vline(x=year, line_dash="dash", line_color="#bbbbbb", line_width=1)
        side = "right" if year == 2020 else "left"
        fig.add_annotation(x=year, y=1, yref="paper", text=text, showarrow=False, yanchor="bottom",
                           xanchor=side, font=dict(size=11, color="#555555"))

    common_layout(fig, "Moving in and out per year", start, end)
    fig.update_layout(yaxis=dict(title="Persons per year", rangemode="tozero"),
                      legend=dict(orientation="h", y=-0.12, traceorder="normal"))
    return fig

# Visualization 2: who arrives

UKRAINE_OUTLINE = "#8C7E00"
DANISH_PATTERN = dict(shape="/", fgcolor="#555555", bgcolor="#e6e6e6", solidity=0.4)


def bars_figure(municipality, sex, start, end):
    table = filter_sex(by_citizenship[by_citizenship["municipality"] == municipality], sex)
    table = table.pivot_table(index="year", columns="group", values="immigrants", aggfunc="sum")
    table = table.reindex(index=YEARS, columns=list(ORIGIN_COLORS), fill_value=0)

    fig = go.Figure()
    for group, color in ORIGIN_COLORS.items():     
        outline = UKRAINE_OUTLINE if group == "Ukraine" else "white"
        pattern = DANISH_PATTERN if group == "Danish citizens" else None
        fig.add_trace(go.Bar(x=YEARS, y=table[group], name=group, marker_color=color,
                             marker_line=dict(color=outline, width=1), marker_pattern=pattern,
                             hovertemplate=group + ": %{y:,}<extra></extra>"))

    common_layout(fig, "Who arrives: immigrants by citizenship", start, end)
    fig.update_layout(barmode="stack", bargap=0.15, yaxis_title="Immigrants per year",
                      legend=dict(traceorder="reversed"))   
    return fig

# Called by app.py

def rq2_figures(municipality, sex, start, end):
    return timeline_figure(municipality, sex, start, end), bars_figure(municipality, sex, start, end)


if __name__ == "__main__":
    fig_line, fig_bars = rq2_figures("Horsens", "All", 2021, 2025)
    fig_line.show()
    fig_bars.show()
