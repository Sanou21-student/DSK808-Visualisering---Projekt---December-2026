
# Run:  python data_prep.py   (once)
#       python app.py         -> open http://127.0.0.1:8050/
#
# Main RQ: How can a municipal planner see how many people move to their municipality from abroad,
#          how this changes over time, and how the municipality compares to similar municipalities?
#   rq1.py     -> Salma: where do immigrants go, and where do we rank?
#   rq2.py     -> Ana:   development since 2007 and known events
#   rq3.py     -> Zorka: age and citizenship of newcomers compared with a similar municipality


import dash
from dash import Dash, dcc, html, Input, Output, callback_context
import dash_bootstrap_components as dbc

from shared import municipality_names, group_of, compare_options, FIRST_YEAR, LAST_YEAR
from rq1 import rq1_figures
from rq2 import rq2_figures
from rq3 import rq3_figure


# IDs
municipality_dropdown = "municipality"
period_slider = "period"
sex_radio = "sex"
rq1_map = "rq1-map"
rq1_ranking = "rq1-ranking"
rq1_measure = "rq1-measure"
rq2_timeline = "timeline"
rq2_origin_bars = "origin-bars"
rq3_compare_dropdown = "compare"
rq3_group_text = "group-text"
rq3_chart = "rq3-chart"


app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
app.title = "Immigration in Danish municipalities"


# Colours and card style
COLORS = {
    "dark": "#263445",
    "muted": "#687385",
    "background": "#F8F9FB",
    "border": "#E8ECF1",
}

CARD_STYLE = {
    "backgroundColor": "white",
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "10px",
    "height": "100%",
}


# Shared filters: same municipality, period and sex in every view
filters = dbc.Card(dbc.CardBody(dbc.Row([
    dbc.Col([html.Small("MUNICIPALITY", className="text-muted"),
             dcc.Dropdown(id=municipality_dropdown, options=municipality_names, value="Odense", clearable=False)], md=3),
    dbc.Col([html.Small("TIME PERIOD", className="text-muted"),
             dcc.RangeSlider(id=period_slider, min=FIRST_YEAR, max=LAST_YEAR, step=1, value=[2021, 2025],
                             marks={y: str(y) for y in range(FIRST_YEAR, LAST_YEAR + 1, 3)},
                             tooltip={"placement": "bottom"})], md=6),
    dbc.Col([html.Small("SEX", className="text-muted"),
             dbc.RadioItems(id=sex_radio, value="All", inline=True, options=["All", "Men", "Women"])], md=3),
], align="center")), className="mb-4", style=CARD_STYLE)


# Section headings
def section_title(title, subtitle):
    return html.Div([html.H4(title, className="mb-1", style={"color": COLORS["dark"], "fontWeight": "600"}),
                     html.P(subtitle, className="text-muted mb-2")], className="mt-4")

# RQ1 (Salma): where?
rq1_section = html.Div([
    section_title("Immigration by municipality",
                  "Click a circle or a bar to select that municipality in every view."),
    dbc.Row([
        dbc.Col([html.Small("RANK BY  ", className="text-muted"),
                 dbc.RadioItems(id=rq1_measure, value="immigrants", inline=True,
                                options=[{"label": "Number of immigrants", "value": "immigrants"},
                                         {"label": "Per 1,000 residents", "value": "rate"}])],
                md={"size": 5, "offset": 7}),
    ], className="mb-2"),
    dbc.Row([
        dbc.Col(dbc.Card(dcc.Graph(id=rq1_map), style=CARD_STYLE), md=7),
        dbc.Col(dbc.Card(dcc.Graph(id=rq1_ranking), style=CARD_STYLE), md=5),
    ], className="g-3"),
])

# RQ2 (Ana): when?
rq2_section = html.Div([
    section_title("Immigration over time",
                  "Dashed lines mark known events; the grey band is the selected period."),
    dbc.Row([
        dbc.Col(dbc.Card(dcc.Graph(id=rq2_timeline), style=CARD_STYLE), md=6),
        dbc.Col(dbc.Card(dcc.Graph(id=rq2_origin_bars), style=CARD_STYLE), md=6),
    ], className="g-3"),
])

# RQ3 (Zorka): compared to whom?
rq3_section = html.Div([
    section_title("Immigration compared with similar municipalities",
                  "Press Play to see how the age and citizenship mix changes over the selected years."),
    dbc.Row([
        dbc.Col([html.Small("COMPARE WITH", className="text-muted"),
                 dcc.Dropdown(id=rq3_compare_dropdown, clearable=False)], md=4),
        dbc.Col(html.Div(id=rq3_group_text, className="text-muted small mt-3"), md=8),
    ], align="center", className="mb-3"),
    dbc.Card(dcc.Graph(id=rq3_chart), style=CARD_STYLE),
])


# Main layout
app.layout = dbc.Container([
    html.Div([
        html.H2("Immigration in Danish municipalities, 2007–2025", className="mb-1",
                style={"fontWeight": "700", "color": COLORS["dark"]}),
        html.P("How many people move to our municipality from abroad, how does this change over time, and is it "
               "normal for a municipality like ours? Choose a municipality and a period.", className="text-muted mb-3"),
    ], className="pt-4"),
    filters,
    rq1_section,
    rq2_section,
    rq3_section,
    html.Hr(className="mt-4"),
    html.P("Data: Statistics Denmark (VAN1AAR, VAN2AAR, FOLK1A, BEF1A07, AULKP01, INDKP101, "
           "municipality groups v1:2018). Map points: GeoNames (CC BY 4.0).", className="text-muted small mb-4"),
], fluid=True, style={"backgroundColor": COLORS["background"], "minHeight": "100vh",
                      "paddingLeft": "4%", "paddingRight": "4%"})


# Callbacks

# RQ1 -> rq1.py
@app.callback(
    Output(rq1_map, "figure"),
    Output(rq1_ranking, "figure"),
    Input(period_slider, "value"),
    Input(sex_radio, "value"),
    Input(municipality_dropdown, "value"),
    Input(rq1_measure, "value"),
)
def update_rq1(period, sex, municipality, measure):
    return rq1_figures(period[0], period[1], sex, municipality, measure)


# Click map or ranking to select municipality
@app.callback(
    Output(municipality_dropdown, "value"),
    Input(rq1_map, "clickData"),
    Input(rq1_ranking, "clickData"),
    prevent_initial_call=True,  # stops rq3 from crashing, DONT TOUCH!
)
def select_from_rq1(map_click, ranking_click):
    triggered_id = callback_context.triggered[0]["prop_id"].split(".")[0] if callback_context.triggered else ""
    if triggered_id == rq1_map:
        click = map_click
    else:
        click = ranking_click
    if click is None or "customdata" not in click["points"][0]:
        return dash.no_update
    return click["points"][0]["customdata"][0]


# RQ2 -> rq2.py
@app.callback(
    Output(rq2_timeline, "figure"),
    Output(rq2_origin_bars, "figure"),
    Input(municipality_dropdown, "value"),
    Input(sex_radio, "value"),
    Input(period_slider, "value"),
)
def update_rq2(municipality, sex, period):
    return rq2_figures(municipality, sex, period[0], period[1])


# RQ2: drag across years on the timeline or the bars to choose the period (brushing)
@app.callback(
    Output(period_slider, "value"),
    Input(rq2_timeline, "selectedData"),
    Input(rq2_origin_bars, "selectedData"),
    prevent_initial_call=True,
)
def select_period_from_rq2(timeline_selection, bars_selection):
    triggered_id = callback_context.triggered[0]["prop_id"].split(".")[0] if callback_context.triggered else ""
    if triggered_id == rq2_timeline:
        selection = timeline_selection
    else:
        selection = bars_selection
    if selection is None or "range" not in selection:
        return dash.no_update
    start, end = selection["range"]["x"]
    return [max(FIRST_YEAR, round(start)), min(LAST_YEAR, round(end))]


# RQ3: the comparison dropdown lists all other municipalities, those of the same type first
@app.callback(
    Output(rq3_compare_dropdown, "options"),
    Output(rq3_compare_dropdown, "value"),
    Output(rq3_group_text, "children"),
    Input(municipality_dropdown, "value"),
)
def update_compare_options(municipality):
    options, first = compare_options(municipality)
    return options, first, f"({municipality} is a {group_of[municipality].lower()} municipality; same type listed first)"


# RQ3 -> rq3.py (the animation runs through the selected period)
@app.callback(
    Output(rq3_chart, "figure"),
    Input(municipality_dropdown, "value"),
    Input(rq3_compare_dropdown, "value"),
    Input(sex_radio, "value"),
    Input(period_slider, "value"),
)
def update_rq3(municipality, compare, sex, period):
    if compare is None:
        return dash.no_update
    return rq3_figure(municipality, compare, sex, period[0], period[1])


if __name__ == "__main__":
    app.run(debug=False)
