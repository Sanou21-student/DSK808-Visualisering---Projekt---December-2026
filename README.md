# Immigration in Danish municipalities, 2007–2025

DSK808 Visualization, Group 3: Ana Lazar, Salma Ibrahim Ahmed Nour, Zorka Anna Sipos

- An interactive dashboard for people who plan for their municipality.
- Main question: how many people move to a municipality from abroad, how does this change over time,
  and how does the municipality compare to similar ones?

## How to run

```
pip install -r requirements.txt
python data_prep.py
python app.py
```

- Open http://127.0.0.1:8050 in your browser.
- The app needs internet to load the map outlines and page style.
- You only need to run `data_prep.py` once. It makes the clean data the app uses.
- Each part can also be tested alone: `python rq1.py`, `python rq2.py`, `python rq3.py`.

## Files

- `data_prep.py` (all): cleans the raw data and saves it in `data/clean/`.
- `shared.py` (all): loads the clean data and holds the colours and small helpers all parts use.
- `rq1.py` (Salma): a map of Denmark where bigger circles mean more immigrants, and the colour shows
  how many per 1,000 residents. Next to it, a ranking of all 98 municipalities. Click a circle or bar
  to choose a municipality.
- `rq2.py` (Ana): how moving in and out has changed since 2007, with known events marked, and where
  newcomers come from. Drag across years to choose the period for the whole dashboard.
- `rq3.py` (Zorka): the age and citizenship of newcomers, compared with a similar municipality,
  year by year over the selected period.
- `app.py` (all): puts the three parts on one page and connects the filters and the linked views.
- `check_colours.py` (Ana and Zorka): an extra check that the RQ2 and RQ3 colours work for colour-blind
  people.

## Data

- All data comes from Statistics Denmark, except the map points, which come from GeoNames.
- `statbank/`: immigrants, emigrants, population, unemployment and income per municipality.
- `groups/`: the five types of municipality (capital, metropolitan, provincial, commuter, rural).
- `geonames/`: the centre point of each municipality, used to place the circles on the map.
- The raw files are never changed. All cleaning happens in `data_prep.py`.
- Each row is found by municipality name and year. This is how the data sources and the views are linked.
- All parts use the same yearly numbers for 2007–2025, so every view shows the same totals.
- Statistics Denmark data may be reused with the credit "Source: Statistics Denmark" (CC BY 4.0).