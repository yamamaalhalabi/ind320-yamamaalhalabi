"""Online forecasting of the weekly reservoir fill ratio with River (SNARIMAX).

The functions are used both by the Streamlit page 10_Forecast.py and by the
notebook, so the app and the report run exactly the same code. This module does
not import Streamlit.
"""
import pandas as pd
import requests
from river import linear_model, preprocessing, time_series

BASE = "https://biapi.nve.no/magasinstatistikk/api/Magasinstatistikk"


def load_fill_series(omr_type="EL", omrnr=3):
    """Weekly fill ratio for one Magasinstatistikk area (NO 0, EL 1-5, VASS 1-4).

    Returns a Series indexed by date (one value per week), named "fill_ratio".
    """
    resp = requests.get(f"{BASE}/HentOffentligData", timeout=30)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json())
    df = df[(df["omrType"] == omr_type) & (df["omrnr"] == omrnr)].copy()
    df["date"] = pd.to_datetime(df["dato_Id"])  # the API returns dates as text
    series = df.drop_duplicates("date").set_index("date")["fyllingsgrad"].sort_index()
    series.name = "fill_ratio"
    return series


def make_model(p=1, d=1, q=1, sp=0, sd=0, sq=0, m=1, lr=0.01):
    """River SNARIMAX with a standardised linear regressor trained by SGD.

    p, d, q: autoregressive order, differencing and moving-average order.
    sp, sd, sq, m: the same for the seasonal part, where m is the season length
    in weeks (52 = one year). lr: learning rate of the SGD optimiser.
    """
    from river import optim

    # Standardise the inputs first, then fit a linear model online with SGD
    regressor = preprocessing.StandardScaler() | linear_model.LinearRegression(
        optimizer=optim.SGD(lr), intercept_lr=lr
    )
    return time_series.SNARIMAX(
        p=p, d=d, q=q, m=m, sp=sp, sd=sd, sq=sq, regressor=regressor
    )


def _week_of_year(index):
    """ISO week number (1-53) for each date in a DatetimeIndex."""
    return index.isocalendar().week.astype(int)


def forecast(series, horizon=12, history_weeks=260, p=1, d=1, q=1,
             sp=0, sd=0, sq=0, m=1, lr=0.01, exog=None):
    """Train an online SNARIMAX on the last `history_weeks` weeks and forecast `horizon` weeks.

    exog: optional DataFrame indexed by date (weekly) with exogenous columns. The future
    values of these are not known, so the mean of the same week of the year is used.
    Only weather up to the last training week goes into that mean, so the forecast
    never uses the weather of the weeks it is predicting.
    """
    s = series.iloc[-history_weeks:]  # only the most recent weeks are used for training
    model = make_model(p, d, q, sp, sd, sq, m, lr)

    # "Climate" per week of the year, used as a stand-in for the unknown future weather
    climatology = None
    if exog is not None and not exog.empty:
        exog_known = exog[exog.index <= s.index[-1]]
        if not exog_known.empty:
            climatology = exog_known.groupby(_week_of_year(exog_known.index)).mean()

    # Online learning: the model sees one week at a time, in time order
    for date, y in s.items():
        x = None
        if exog is not None and not exog.empty:
            # Weather of the nearest week (at most 3 days away); missing values become 0
            row = exog.reindex([date], method="nearest", tolerance=pd.Timedelta("3D"))
            x = row.iloc[0].fillna(0).to_dict()
        model.learn_one(y, x)

    # The forecast starts one week after the last training week
    future = pd.date_range(s.index[-1] + pd.Timedelta(days=7), periods=horizon, freq="7D")
    xs = None
    if climatology is not None:
        weeks = _week_of_year(future)
        xs = [climatology.reindex([w]).iloc[0].fillna(0).to_dict() for w in weeks]

    values = model.forecast(horizon, xs=xs)
    return pd.Series(values, index=future, name="forecast")


def backtest(series, horizon=12, **kwargs):
    """Hide the last `horizon` weeks, forecast them and compare with the truth.

    Returns the forecast, the real values and the mean absolute error (MAE).
    """
    train, actual = series.iloc[:-horizon], series.iloc[-horizon:]
    fc = forecast(train, horizon=horizon, **kwargs)
    fc.index = actual.index  # same dates as the real weeks
    mae = (fc - actual).abs().mean()
    return fc, actual, mae