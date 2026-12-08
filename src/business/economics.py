"""Przeliczenie wynikow symulacji na pieniadze: sezon, koszty roczne, NPV, koszt dodatkowego przejazdu.

Dwa punkty widzenia:
* miasto (zleceniodawca): placi operatorowi kontrakt; kazdy przejazd kosztuje je dzis srednio X zl. Inwestycja
  ma sens, gdy dodatkowy przejazd kosztuje mniej niz X (lepsze wykorzystanie tych samych pieniedzy),
* operator (Nextbike): zarabia na oplatach (ok. 0,6 zl / przejazd) i na tym, ile wyda na obsluge kontraktu,
  wiec jego dzwignia to koszty (mniej aut przy tej samej jakosci), a nie liczba przejazdow.
"""

import numpy as np
import pandas as pd

from .assumptions import Assumptions

WORKDAY_SHARE = 0.71  # dni robocze w sezonie 1.03-30.11 (ok. 195 z 275)


def annuity(capex, a):
    """Roczny koszt inwestycji (rata kapitalowa) przy stopie dyskontowej i horyzoncie z zalozen."""
    r, n = a.discount_rate, a.horizon_years
    return capex * r / (1 - (1 + r) ** -n) if r > 0 else capex / n


def npv(annual_cashflow, capex, a):
    r, n = a.discount_rate, int(round(a.horizon_years))
    return -capex + sum(annual_cashflow / (1 + r) ** t for t in range(1, n + 1))


def season_value(per_day_workday, per_day_weekend, a):
    """Wartosc dobowa (dni robocze / wolne) -> sezon, z poprawka na poziom popytu poza jesienia."""
    days = a.season_days * a.season_level
    return days * (WORKDAY_SHARE * per_day_workday + (1 - WORKDAY_SHARE) * per_day_weekend)


def truck_cost_year(n_trucks, km_per_day, a):
    months = a.season_days / 30.4
    fixed = n_trucks * (a.van_lease_month * 12 + a.driver_cost_month * a.drivers_per_van * months)
    return fixed + km_per_day * a.season_days * a.fuel_per_km


def station_cost_year(n_stations, a, private_land=False):
    """Koszt roczny nowych stacji: rata za stacje i rowery + teren (pas drogowy albo dzierzawa) + utrzymanie."""
    capex = n_stations * (a.station_capex + a.bikes_per_new_station * a.bike_capex)
    land = n_stations * a.station_area_m2 * (a.land_price_m2 * a.land_yield if private_land else a.road_lane_fee_m2_year)
    return annuity(capex, a) + land + n_stations * a.station_opex_year, capex


def cost_per_trip_today(trips_per_day, a):
    """Ile miasto placi dzis za przecietny przejazd (kontrakt netto / przejazdy w sezonie)."""
    season_trips = trips_per_day * a.season_days * a.season_level
    return a.contract_per_season / 1.23 / season_trips


def daily_effects(runs, baseline):
    """Srednia roznica scenariusz - stan obecny na tych samych dniach i ziarnach, osobno dzien roboczy / wolny."""
    key = ["day", "seed"]
    b = runs[runs["scenario"] == baseline].set_index(key)
    out = []
    for name, g in runs.groupby("scenario", sort=False):
        d = g.set_index(key)
        diff = (d[["rentals", "lost", "walk_min", "truck_km", "requests"]] - b[["rentals", "lost", "walk_min", "truck_km", "requests"]]).dropna()
        level = d[["rentals", "lost", "walk_min", "truck_km", "requests", "empty_share"]]
        weekend = pd.to_datetime(diff.index.get_level_values("day")).dayofweek >= 5
        row = {"scenario": name, "label": g["label"].iloc[0], "strategy": g["strategy"].iloc[0],
               "trucks": int(g["trucks"].iloc[0]), "n_new": int(g["n_new"].iloc[0]),
               "n_runs": len(d), "lost_per_day": level["lost"].mean(), "rentals_per_day": level["rentals"].mean(),
               "lost_share": (level["lost"] / level["requests"]).mean(), "truck_km_per_day": level["truck_km"].mean(),
               "empty_share": level["empty_share"].mean()}
        for col in ["rentals", "lost", "walk_min", "truck_km"]:
            row[f"d_{col}_work"] = diff.loc[~weekend, col].mean() if (~weekend).any() else 0.0
            row[f"d_{col}_weekend"] = diff.loc[weekend, col].mean() if weekend.any() else row[f"d_{col}_work"]
            # przedzial 95% dla roznicy dobowej (rozne dni i ziarna; wspolne liczby losowe)
            row[f"d_{col}_ci"] = 1.96 * diff[col].std(ddof=1) / np.sqrt(len(diff)) if len(diff) > 1 else np.nan
        if "rentals_new_stations" in g:
            row["rentals_new_stations"] = g["rentals_new_stations"].mean()
        out.append(row)
    return pd.DataFrame(out)


def value_of_scenario(row, a, fare, trips_per_day, extra_cost_year=0.0, capex=0.0):
    """Wartosc roczna scenariusza w zl wzgledem stanu obecnego."""
    d_trips = season_value(row["d_rentals_work"], row["d_rentals_weekend"], a)
    d_lost = season_value(row["d_lost_work"], row["d_lost_weekend"], a)
    d_walk = season_value(row["d_walk_min_work"], row["d_walk_min_weekend"], a)
    price = cost_per_trip_today(trips_per_day, a)
    # klient utracony: czas na zastepczy srodek transportu + ryzyko, ze odejdzie na reszte sezonu
    lost_cost = a.value_of_time / 60 * a.lost_trip_substitute_min + a.churn_per_lost_trip * a.trips_per_active_user_season * fare
    out = {
        "d_trips_season": d_trips,
        "d_lost_season": d_lost,
        "fare_revenue": d_trips * fare,                  # operator: oplaty klientow
        "city_value": d_trips * price,                   # miasto: przejazd wart tyle, ile dzis za niego placi
        "customer_time": -d_lost * lost_cost - d_walk / 60 * a.value_of_time,
        "extra_cost_year": extra_cost_year,
        "capex": capex,
        "price_per_trip_today": price,
    }
    out["cost_per_extra_trip"] = extra_cost_year / d_trips if d_trips > 0 else np.inf
    out["net_city_year"] = out["city_value"] + out["fare_revenue"] - extra_cost_year
    out["net_social_year"] = out["net_city_year"] + out["customer_time"]
    out["npv_city"] = npv(out["net_city_year"] + annuity(capex, a), capex, a) if capex else npv(out["net_city_year"], 0.0, a)
    out["payback_years"] = capex / (out["net_city_year"] + annuity(capex, a)) if capex and out["net_city_year"] + annuity(capex, a) > 0 else np.nan
    return out


def break_even_trips_per_day(cost_year, a, price, fare):
    """Ile dodatkowych przejazdow na dobe musi dac inwestycja, zeby jej roczny koszt byl wart tyle, co dzis placi miasto."""
    return cost_year / (a.season_days * a.season_level * (price + fare))


def land_options(n_stations, a, npv_lane):
    """NPV 4 stacji przy roznych sposobach pozyskania terenu (wzgledem wariantu w pasie drogowym).

    dzierzawa: czynsz = cena gruntu x stopa zwrotu; zakup: cala dzialka budowlana (skrawkow 25 m2 nikt
    nie sprzedaje); grunt to kapital odzyskiwany po horyzoncie (sprzedaz po tej samej cenie), wiec kosztem jest
    utracony procent od zamrozonej kwoty.
    """
    area = n_stations * a.station_area_m2
    r, n = a.discount_rate, int(round(a.horizon_years))
    disc = sum((1 + r) ** -t for t in range(1, n + 1))
    lane = area * a.road_lane_fee_m2_year
    out = [{"option": "pas drogowy (opłata miejska)", "price_m2": np.nan, "land_year": lane, "upfront": 0.0, "npv": npv_lane}]
    for label, price in [("dzierżawa, Wilanów (ok. 1 000 zł/m²)", a.land_price_m2),
                         ("dzierżawa, Stary Wilanów (ok. 4 500 zł/m²)", 4500.0)]:
        rent = area * price * a.land_yield
        out.append({"option": label, "price_m2": price, "land_year": rent, "upfront": 0.0,
                    "npv": npv_lane - (rent - lane) * disc})
    # 25 m2 nikt nie sprzeda: na rynku sa dzialki budowlane od ok. 1 000 m2 (np. oferta 1 006 m2 w Wilanowie, otodom)
    for label, price in [("zakup działki ok. 1 000 m² na stację, Wilanów (ok. 1 000 zł/m²)", a.land_price_m2)]:
        cost = n_stations * PLOT_M2 * price
        out.append({"option": label, "price_m2": price, "land_year": 0.0, "upfront": cost,
                    "npv": npv_lane + lane * disc - cost + cost / (1 + r) ** n})
    return pd.DataFrame(out)


PLOT_M2 = 1000  # typowa najmniejsza dzialka budowlana w ofertach (Wilanow)


def tornado(fn, names, a=None):
    """Analiza wrazliwosci: fn(Assumptions) -> liczba; zmieniamy po jednym zalozeniu low/high."""
    a = a or Assumptions()
    base = fn(a)
    rows = []
    for name in names:
        lo, hi = Assumptions.variants(name)
        rows.append({"param": name, "low": fn(lo) - base, "high": fn(hi) - base})
    df = pd.DataFrame(rows)
    df["range"] = (df["high"] - df["low"]).abs()
    return base, df.sort_values("range", ascending=False)
