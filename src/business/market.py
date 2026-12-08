"""Dane rynkowe z naszych pomiarow: przychod z przejazdu, flota operatora, gdzie brakuje stacji, popyt nowej stacji.

Wszystko liczone z processed/ (dni pelne), bez symulacji.
"""

import numpy as np
import pandas as pd

from ..data.config import PROCESSED
from .assumptions import fee

TZ = "Europe/Warsaw"
# czas przejazdu odtwarzamy z pomiarow co 5 min, wiec jest zawyzony srednio o ok. 5 min (rozdzial 2 raportu)
DURATION_BIAS_MIN = 5.0


def full_days(kind=None):
    dc = pd.read_parquet(PROCESSED / "daily_check.parquet")
    dc = dc[dc["full_day"] & ~dc["wind_down"]]
    if kind == "workday":
        dc = dc[dc["day_type"] == "workday"]
    elif kind == "weekend":
        dc = dc[dc["day_type"] != "workday"]
    return [str(d) for d in dc["local_date"]]


def user_trips():
    t = pd.read_parquet(PROCESSED / "trips.parquet")
    t = t[(t["type"] == "user") & ~t["is_flicker"] & ~t["too_fast"] & ~t["is_long"]].copy()
    loc = pd.to_datetime(t["t_departure"], utc=True).dt.tz_convert(TZ)
    t["local_date"] = loc.dt.date.astype(str)
    t["local_hour"] = loc.dt.hour
    return t[t["local_date"].isin(set(full_days()))]


def fare_stats(trips=None):
    """Sredni przychod z przejazdu wg cennika Veturilo 3.0 i udzial platnych przejazdow."""
    t = user_trips() if trips is None else trips
    minutes = (t["duration_min"].to_numpy(float) - DURATION_BIAS_MIN).clip(min=1)
    ebike = t["is_ebike"].fillna(False).to_numpy(bool)
    fees = np.array([fee(m, e) for m, e in zip(minutes, ebike)])
    days = t["local_date"].nunique()
    return {"trips": int(len(t)), "days": int(days), "trips_per_day": float(len(t) / days),
            "fee_per_trip": float(fees.mean()), "paid_share": float((fees > 0).mean()),
            "ebike_share": float(ebike.mean()), "fee_per_trip_ebike": float(fees[ebike].mean()),
            "fee_per_trip_standard": float(fees[~ebike].mean()),
            "revenue_per_day": float(fees.sum() / days)}


def operator_fleet():
    """Ile ciezarowek operatora jezdzi naraz (dolne oszacowanie: widzimy tylko przewozy >= 4 rowerow)."""
    reb = pd.read_parquet(PROCESSED / "rebalancing_observed.parquet")
    reb["d"] = pd.to_datetime(reb["t_departure"], utc=True).dt.tz_convert(TZ).dt.date.astype(str)
    reb = reb[reb["d"].isin(set(full_days()))]
    peaks = []
    for _, g in reb.groupby("d"):
        ev = pd.concat([pd.Series(1, index=g["t_departure"]), pd.Series(-1, index=g["t_arrival"])]).sort_index()
        peaks.append(int(ev.cumsum().max()))
    per_day = reb.groupby("d").size()
    return {"concurrent_max_median": float(np.median(peaks)), "concurrent_max_p90": float(np.quantile(peaks, 0.9)),
            "jobs_per_day": float(per_day.mean()), "bikes_per_day": float(reb.groupby("d")["n_bikes"].sum().mean()),
            "km_per_job": float(reb["network_km"].median()) if "network_km" in reb else np.nan}


# magazyn operatora (Nextbike Polska, ul. Staniewicka 5): rowery "poza stacja" to tam serwis, nie klienci
DEPOT = (52.2735, 21.0275)

# cechy otoczenia stacji (src/data/features.py) uzywane w modelu popytu nowej stacji (hipoteza H6)
H6_FEATURES = ["population_500m", "n_office_300m", "n_restaurant_300m", "n_cafe_300m", "n_university_300m",
               "n_school_300m", "n_mall_300m", "n_park_300m", "departures_total_300m", "cycleway_m_300m",
               "dist_center_m", "dist_metro_m", "dist_university_m", "dist_train_station_m"]


def station_daily_departures():
    """Srednia liczba wypozyczen na dobe dla kazdej stacji (dni pelne, godziny z rowerem na stacji)."""
    h = pd.read_parquet(PROCESSED / "station_hourly.parquet")
    h["d"] = h["hour"].dt.tz_convert(TZ).dt.date.astype(str)
    h = h[h["d"].isin(set(full_days()))]
    g = h.groupby("station_id").agg(dep=("departures", "sum"), avail=("minutes_available", "sum"))
    hours = len(full_days()) * 24
    # popyt na godzine dostepnosci x 24 h: pusta stacja nie zaniza popytu (jak w modelu Osoby 2)
    g["per_day"] = g["dep"] / (g["avail"] / 60).clip(lower=hours * 0.2) * 24
    return g["per_day"]


def _features(st):
    x = st.reindex(columns=H6_FEATURES).astype(float)
    for c in x:
        x[c] = np.log1p(x[c].clip(lower=0))
    return x.fillna(x.median())


class StationDemandModel:
    """H6: popyt stacji z jej otoczenia. Regresja grzbietowa na log(1 + wypozyczenia/dobe), cechy w log(1 + x).
    Uzywana do oceny nowej stacji, ktora nie ma historii."""

    def fit(self, stations=None):
        from sklearn.linear_model import RidgeCV
        from sklearn.model_selection import cross_val_predict
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        st = pd.read_parquet(PROCESSED / "stations.parquet") if stations is None else stations
        y = station_daily_departures().reindex(st["station_id"].astype(str)).to_numpy(float)
        ok = np.isfinite(y)
        X = _features(st)[ok]
        self.train_median = X.median()
        self.model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30)))
        target = np.log1p(y[ok])
        pred = cross_val_predict(self.model, X, target, cv=10)
        self.cv_r2 = float(1 - ((target - pred) ** 2).sum() / ((target - target.mean()) ** 2).sum())
        self.cv_mape = float(np.median(np.abs(np.expm1(pred) - y[ok]) / np.maximum(y[ok], 1)))
        self.model.fit(X, target)
        coef = self.model[-1].coef_
        self.effects = pd.Series(coef, index=H6_FEATURES).sort_values(key=np.abs, ascending=False)
        self.n = int(ok.sum())
        return self

    def predict(self, stations):
        X = _features(stations).fillna(self.train_median)
        return np.expm1(self.model.predict(X)).clip(min=0)


def _metric_xy(lat, lon):
    lat0 = np.radians(52.23)
    return np.column_stack([np.asarray(lon, float) * 111_320 * np.cos(lat0), np.asarray(lat, float) * 110_540])


def off_station_hotspots(min_dist_m=300.0, cell_m=250.0, top=15):
    """Gdzie klienci zostawiaja rowery poza stacjami daleko od najblizszej stacji: sygnal brakujacej stacji.
    Siatka cell_m x cell_m; liczymy konce i poczatki przejazdow poza stacjami na dzien."""
    from scipy.spatial import cKDTree

    t = pd.read_parquet(PROCESSED / "trips.parquet")
    t = t[(t["type"] == "user") & ~t["is_flicker"] & ~t["too_fast"]].copy()
    loc = pd.to_datetime(t["t_departure"], utc=True).dt.tz_convert(TZ)
    t = t[loc.dt.date.astype(str).isin(set(full_days()))]
    ends = t.loc[t["to_loose"], ["to_lat", "to_lon"]].set_axis(["lat", "lon"], axis=1).assign(kind="koniec")
    starts = t.loc[t["from_loose"], ["from_lat", "from_lon"]].set_axis(["lat", "lon"], axis=1).assign(kind="start")
    pts = pd.concat([ends, starts]).dropna()
    st = pd.read_parquet(PROCESSED / "stations.parquet").dropna(subset=["lat", "lon"])
    tree = cKDTree(_metric_xy(st["lat"], st["lon"]))
    xy = _metric_xy(pts["lat"], pts["lon"])
    pts["dist_station_m"] = tree.query(xy)[0]
    depot = np.hypot(*(xy - _metric_xy([DEPOT[0]], [DEPOT[1]])[0]).T)
    pts = pts[(pts["dist_station_m"] >= min_dist_m) & (depot > 400)].copy()
    cells = (_metric_xy(pts["lat"], pts["lon"]) // cell_m).astype(int)
    pts["cell"] = list(zip(cells[:, 0], cells[:, 1]))
    n_days = len(full_days())
    g = pts.groupby("cell").agg(lat=("lat", "mean"), lon=("lon", "mean"), n=("kind", "size"),
                                ends=("kind", lambda s: (s == "koniec").sum()),
                                dist_station_m=("dist_station_m", "median")).reset_index(drop=True)
    g["per_day"] = g["n"] / n_days
    g = g.sort_values("n", ascending=False).head(top).reset_index(drop=True)
    g["district"] = assign_district(g["lat"], g["lon"])
    return g


def assign_district(lat, lon):
    try:
        import geopandas as gpd
        from shapely.geometry import Point

        from ..data.config import OSM_DIR

        d = gpd.read_file(OSM_DIR / "districts.geojson")
        name = next(c for c in d.columns if c.lower() in ("name", "district", "nazwa"))
        pts = gpd.GeoDataFrame(geometry=[Point(x, y) for x, y in zip(lon, lat)], crs="EPSG:4326").to_crs(d.crs)
        j = gpd.sjoin(pts, d[[name, "geometry"]], how="left", predicate="within")
        return j[name].groupby(level=0).first().reindex(range(len(pts))).fillna("poza granicami").tolist()
    except Exception:  # brak geopandas albo granic: nie blokujemy analizy
        return ["?"] * len(lat)


def candidate_locations(model, district=None, n=4, step_m=200.0, min_dist_m=350.0, max_dist_m=1500.0,
                        min_gap_m=400.0, min_population=1500):
    """Najlepsze miejsca na n nowych stacji: siatka punktow (w dzielnicy albo w calym miescie) poza zasiegiem
    pieszym obecnych stacji, cechy otoczenia jak dla stacji, popyt z modelu H6, wybor zachlanny z odstepem.
    min_population: punkt musi miec mieszkancow w promieniu 500 m (bez lasow, pol i terenow przemyslowych)."""
    import geopandas as gpd
    from scipy.spatial import cKDTree

    from ..data.config import OSM_DIR
    from ..data.features import add_station_features

    d = gpd.read_file(OSM_DIR / "districts.geojson")
    area = d[d["name"] == district] if district else d
    poly = area.geometry.union_all()
    minx, miny, maxx, maxy = poly.bounds
    lat0 = np.radians((miny + maxy) / 2)
    dlat, dlon = step_m / 110_540, step_m / (111_320 * np.cos(lat0))
    lats, lons = np.meshgrid(np.arange(miny, maxy, dlat), np.arange(minx, maxx, dlon))
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(lons.ravel(), lats.ravel()), crs=area.crs)
    pts = pts[pts.within(poly)]
    cand = pd.DataFrame({"lat": pts.geometry.y.to_numpy(), "lon": pts.geometry.x.to_numpy()})
    st = pd.read_parquet(PROCESSED / "stations.parquet").dropna(subset=["lat", "lon"])
    dist = cKDTree(_metric_xy(st["lat"], st["lon"])).query(_metric_xy(cand["lat"], cand["lon"]))[0]
    cand = cand[(dist >= min_dist_m) & (dist <= max_dist_m)].reset_index(drop=True)
    cand["dist_station_m"] = dist[(dist >= min_dist_m) & (dist <= max_dist_m)]
    cand["station_id"] = [f"cand{i}" for i in range(len(cand))]
    feats = add_station_features(cand, log=lambda *_: None)
    feats = feats[feats["population_500m"].fillna(0) >= min_population].reset_index(drop=True)
    feats["demand_per_day"] = model.predict(feats)
    chosen = []
    xy = _metric_xy(feats["lat"], feats["lon"])
    for i in feats["demand_per_day"].sort_values(ascending=False).index:
        if all(np.hypot(*(xy[i] - xy[j])) >= min_gap_m for j in chosen):
            chosen.append(i)
        if len(chosen) == n:
            break
    out = feats.loc[chosen].reset_index(drop=True)
    out["district"] = assign_district(out["lat"], out["lon"])
    return out
