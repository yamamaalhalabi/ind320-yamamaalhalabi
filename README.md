# IND320 - Data to decision

Compulsory project for IND320 (NMBU) by Yamama Alhalabi.

**Streamlit app:** https://ind320-yamamaalhalabi.streamlit.app/

A Streamlit app that explores Norwegian reservoir filling together with weather and power-flow data, and forecasts the reservoir fill.

## What the project contains

| Part | Content |
|------|---------|
| 1 | Dashboard basics: first Streamlit pages and a Jupyter notebook |
| 2 | Data sources: ENTSO-E power flows via Spark and Cassandra, stored in MongoDB Atlas and shown in the app |
| 3 | Reservoir filling degree (STL, spectrogram) and weather analysis (SPC outliers, LOF anomalies) |
| 4 | Interactive map, sliding window correlation, River forecasting, Plotly figures and a grouped menu |

## Streamlit pages

| Group | Page | Description |
|---|---|---|
| Overview | Home | Introduction and page overview |
| Explore | Map | Price areas, water areas or the country, coloured by reservoir fill or a weather property. A click selects an area for all pages |
| Explore | Reservoir data | Weekly reservoir statistics as a plot and a first-month overview |
| Explore | ENTSO-E flows | Cross-border power flows stored in MongoDB Atlas |
| Analysis | STL & spectrogram | Seasonal decomposition and frequency content of the fill |
| Analysis | Weather anomalies | SPC outliers (DCT high-pass, robust limits) and LOF anomalies for a chosen weather property |
| Analysis | Sliding window correlation | Weather property vs reservoir fill with selectable lag and window length |
| Forecast | River forecast | Online SNARIMAX forecast with optional weather as exogenous variables and an animated plot |
| Info | About | Project information, sources and notes |

The area, year, weather property and time period chosen on the map are shared between pages with `st.session_state`.

## Part 4 summary

- Norges Bank exchange rate function (EUR and USD) and a time-zone investigation of all data sources. Hourly data are kept in UTC, and daily or weekly sources are joined on dates.
- GeoJSON for price areas, water areas (built from catchment polygons) and the country, in `geodata/`.
- River SNARIMAX forecasting module (`forecasting.py`), tested with several settings. Default: p=2, d=1, q=0, 260 weeks of history, learning rate 0.01, temperature and precipitation as exogenous variables.
- Sliding window correlation, Plotly figures, and a grouped menu with a shared theme.
- Bonus: spinners with caching, and error handling for failing APIs and missing data.

## Data sources

- NVE Magasinstatistikk API and NVE map services
- open-meteo ERA5 archive
- ENTSO-E (stored in MongoDB Atlas)
- Norges Bank open data

## Project structure

```
app.py                 router with grouped menu
pages/                 Streamlit pages
forecasting.py         River forecasting functions
weather_utils.py       weather download for areas
geodata/               simplified GeoJSON files
notebooks/             notebooks for parts 1-4
.streamlit/config.toml theme
```

## Run locally

```
pip install -r requirements.txt
streamlit run app.py
```

Secrets (MongoDB connection string, API keys) are read from `.streamlit/secrets.toml`, which is not committed.