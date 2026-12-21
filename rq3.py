# rq3.py  (Zorka)
# RQ3: How does the demographic composition of incoming immigrants differ between similar Danish
#      municipalities, and how has it changed over time?


import plotly.graph_objects as go
from plotly.subplots import make_subplots

from shared import (by_age, by_citizenship, filter_sex, AGE_ORDER, ORIGIN_ORDER, SELECTED_COLOR, COMPARE_COLOR, FIRST_YEAR, LAST_YEAR,)

MAX_PERCENT = 70    # fixed axis, so bars compare across years

def shares(table, column, order, municipality, year):
    """% and number of people per category."""

    rows = table[
        (table["municipality"] == municipality)& (table["year"] == year)]

    counts = (rows.groupby(column)["immigrants"].sum().reindex(order, fill_value=0))
    total = counts.sum()

    if total == 0:
        percents = counts * 0
    else:
        percents = counts / total * 100

    return percents, counts

def make_bars(age_table, cit_table, municipality, compare, year):
    """4 bars for one year: age and citizenship, selected and comparison."""

    bars = []
    charts = [(age_table, "age_group", AGE_ORDER, "x", "y"), (cit_table, "group", ORIGIN_ORDER, "x2", "y2"),]

    for table, column, order, xaxis, yaxis in charts:

        municipalities = [(municipality, -1, SELECTED_COLOR, "selected"),(compare, 1, COMPARE_COLOR, "comparison"),]   # -1 = left side

        for name, side, color, label in municipalities:

            percents, counts = shares(table, column, order, name, year,)

            bars.append(go.Bar(y=order,x=side * percents,orientation="h",name=f"{name} ({label})",marker_color=color,xaxis=xaxis,yaxis=yaxis,showlegend=(xaxis == "x"),text=[f"{p:.0f}%" for p in percents],
                    textposition="outside",cliponaxis=False, customdata=list(zip(percents, counts)),
                    hovertemplate=(name + ", %{y}: %{customdata[0]:.1f}% "+ "(%{customdata[1]:,} people)" + "<extra></extra>"),) )
    return bars

def rq3_figure(municipality, compare, sex, period_start, period_end,):
    """Called by app.py. Both charts, animated over the selected period."""

    # years as whole numbers
    period_start = int(period_start)
    period_end = int(period_end)

    # stay inside 2007-2025
    period_start = max(period_start, FIRST_YEAR)
    period_end = min(period_end, LAST_YEAR)

    # start before end
    if period_start > period_end:
        period_start, period_end = period_end, period_start

    # sex filter
    age_table = filter_sex(by_age, sex)
    cit_table = filter_sex(by_citizenship, sex)

    # selected years only
    years = list(range(period_start, period_end + 1))

    # start on the last year
    initial_year = years[-1]

    # two charts side by side
    fig = make_subplots( rows=1,cols=2,horizontal_spacing=0.22,
        subplot_titles=["Age distribution of newcomers (%)","Citizenship distribution of newcomers (%)", ],)

    # first view
    initial_bars = make_bars( age_table, cit_table, municipality, compare,initial_year, )

    for bar in initial_bars:
        fig.add_trace(bar)

    # one frame per year
    fig.frames = [go.Frame(name=str(year),data=make_bars(age_table,cit_table,municipality,compare,year,),traces=[0, 1, 2, 3],)for year in years]

    # slider steps
    steps = [dict( label=str(year),method="animate", args=[ [str(year)],{ "mode": "immediate","frame": {"duration": 0, "redraw": True,},"transition": {"duration": 0,},
                },],) for year in years]

    # slider + Play button
    fig.update_layout(
        sliders=[
            dict(active=len(years) - 1, steps=steps, x=0.08,len=0.9, y=-0.08,currentvalue={ "prefix": "Year: ",},)],
        updatemenus=[dict(type="buttons", x=0, y=-0.14,showactive=False,
                buttons=[dict(label="▶ Play",method="animate",args=[None, { "frame": {"duration": 700,"redraw": True, },"transition": {"duration": 0,},"fromcurrent": True,},],)],)],)


    # same % scale on both sides
    ticks = dict( range=[-MAX_PERCENT, MAX_PERCENT], tickvals=[-50, -25, 0, 25, 50,70],ticktext=["50%", "25%", "0", "25%", "50%","70%"],zeroline=True,zerolinecolor="#555555", )

    fig.update_xaxes(**ticks)
    fig.update_yaxes(autorange="reversed")      # first category on top

    # look
    fig.update_layout(barmode="relative",template="simple_white",height=560,
        font=dict( size=12,family="Arial",color="#344054",),
        legend=dict(orientation="h",y=1.08, x=0.5,xanchor="center",font=dict(size=13),bgcolor="rgba(255,255,255,0)",),
        margin=dict(l=25,r=25,t=105, b=110,),
        paper_bgcolor="white",plot_bgcolor="white", )

    fig.update_annotations(font=dict(size=15,color="#344054",),yshift=8,)

    return fig

if __name__ == "__main__":

    rq3_figure("Odense", "Aarhus","All", 2021, 2025,).show()
