"""Analiza biznesowa: symulacja decyzji operatora i miasta, przeliczona na zlotowki.

    python -m src.business                 # pelna analiza (ok. 10-15 min, 4 rdzenie)
    python -m src.business --quick         # 2 dni x 1 ziarno - sprawdzenie lancucha

Wynik: docs/biznes/ (RAPORT_BIZNESOWY.md, wykresy PNG w jasnym motywie pod rzutnik, wyniki.json, przebiegi.csv).
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .assumptions import PARAMS, Assumptions
from .economics import (WORKDAY_SHARE, annuity, break_even_trips_per_day, cost_per_trip_today, daily_effects,
                        land_options, station_cost_year, tornado, truck_cost_year, value_of_scenario)
from .market import (StationDemandModel, candidate_locations, fare_stats, off_station_hotspots, operator_fleet)
from .report import aut, zl
from .scenarios import STATUS_QUO, Scenario, run_grid

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "biznes"
# dni walidacyjne (16-27.11): 4 robocze + sobota + niedziela; modele Osoby 2 kalibrowane na 23.10-15.11
DAYS = ["2026-11-17", "2026-11-18", "2026-11-19", "2026-11-25", "2026-11-21", "2026-11-22"]
SEEDS = [1000, 1001, 1002]
STRATEGIES = ["threshold", "pressure", "predictive", "operator_rule"]
TRUCKS = [1, 2, 3, 4, 6]
NAMES = {"operator": "operator dziś (odtworzenie)", "threshold": "progowa", "pressure": "pole ciśnienia",
         "predictive": "predykcyjna", "operator_rule": "reguła operatora", "night": "nocna", "none": "bez rozwożenia"}
# nowe stacje i rowery oceniamy przy flocie, ktora obsluguje tez nowe stacje (odtworzenie operatora ich nie zna)
STATION_BASE = ("threshold", 3)


LABELS = {"station_capex": "koszt budowy stacji", "bike_capex": "cena roweru", "contract_per_season": "wartość kontraktu",
          "season_level": "popyt poza jesienią", "road_lane_fee_m2_year": "opłata za pas drogowy",
          "station_opex_year": "utrzymanie stacji", "discount_rate": "stopa dyskontowa", "horizon_years": "horyzont (lata)",
          "season_days": "długość sezonu", "van_lease_month": "leasing auta", "driver_cost_month": "koszt kierowcy",
          "drivers_per_van": "kierowcy na auto", "fuel_per_km": "paliwo", "software_capex": "wdrożenie algorytmu",
          "software_opex_year": "utrzymanie algorytmu", "land_price_m2": "cena gruntu"}

# paleta (jasny motyw, kolejnosc stala): skill dataviz, references/palette.md
INK, INK2, GRID, SQ_GRAY = "#191919", "#666666", "#e6e6e6", "#8a8a8a"
SERIES = {"threshold": "#257de0", "pressure": "#f47230", "predictive": "#00b894", "operator_rule": "#6a4ce2"}


def log(t0, msg):
    print(f"[{time.time() - t0:5.0f} s] {msg}", flush=True)


# --------------------------------------------------------------------------- wykresy

def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=13, color=INK, pad=12, fontweight="bold")
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2)


def chart_fleet(eff, sq, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150, facecolor="white")
    none = eff[eff["strategy"] == "none"]
    for s in STRATEGIES:
        g = pd.concat([none, eff[eff["strategy"] == s]]).sort_values("trucks")
        ax.plot(g["trucks"], g["lost_per_day"], color=SERIES[s], lw=2, marker="o", ms=7, label=NAMES[s])
        last = g.iloc[-1]
        ax.annotate(NAMES[s], (last["trucks"], last["lost_per_day"]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=9)
    ax.axhline(sq["lost_per_day"], color=SQ_GRAY, lw=1.5, ls="--")
    ax.annotate(f"operator dziś (ok. 10 aut): {sq['lost_per_day']:.0f} / dobę", (4.9, sq["lost_per_day"]),
                xytext=(0, -6), textcoords="offset points", ha="right", va="top", color=INK2, fontsize=9)
    ax.set_xticks([0] + TRUCKS)
    ax.set_xlim(-0.3, max(TRUCKS) + 1.6)
    ax.set_ylim(bottom=0)
    _style(ax, "Ilu klientów tracimy przy pustej stacji (średnio na dobę)", "liczba ciężarówek", "utraceni klienci / doba")
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def chart_cost_service(rows, sq_row, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150, facecolor="white")
    for s in STRATEGIES:
        g = rows[rows["strategy"] == s].sort_values("trucks")
        ax.plot(g["cost_year"] / 1e6, g["lost_per_day"], color=SERIES[s], lw=2, marker="o", ms=7, label=NAMES[s])
    ax.scatter([sq_row["cost_year"] / 1e6], [sq_row["lost_per_day"]], s=90, color=SQ_GRAY, zorder=5,
               edgecolor="white", linewidth=2)
    ax.annotate("operator dziś", (sq_row["cost_year"] / 1e6, sq_row["lost_per_day"]), xytext=(-10, 10),
                textcoords="offset points", ha="right", color=INK, fontsize=10)
    ax.set_ylim(bottom=0)
    ax.set_xlim(left=0)
    _style(ax, "Koszt floty a jakość obsługi (lewo-dół = lepiej)", "koszt floty relokacyjnej [mln zł / sezon]",
           "utraceni klienci / doba")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def chart_tornado(df, base, title, path, unit=1e3, unit_label="tys. zł"):
    import matplotlib.pyplot as plt

    df = df.head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(df) + 1.6), dpi=150, facecolor="white")
    y = np.arange(len(df))
    ax.barh(y, df["low"] / unit, color="#257de0", height=0.55, label="założenie niskie")
    ax.barh(y, df["high"] / unit, color="#f47230", height=0.55, label="założenie wysokie")
    ax.axvline(0, color=INK2, lw=1)
    ax.set_yticks(y, [LABELS.get(p, p) for p in df["param"]], color=INK)
    _style(ax, title, f"zmiana wyniku względem wariantu bazowego ({zl(base)}) [{unit_label}]", "")
    ax.grid(axis="x", color=GRID)
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def chart_stations(cands, stations, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 8), dpi=150, facecolor="white")
    ax.scatter(stations["lon"], stations["lat"], s=6, color="#bdbdbd", label="obecne stacje")
    for name, color, marker in [("Wilanów", "#f47230", "s"), ("luki w gęstej zabudowie", "#257de0", "o")]:
        g = cands[cands["group"] == name]
        ax.scatter(g["lon"], g["lat"], s=110, color=color, marker=marker, edgecolor="white", linewidth=2,
                   label=f"{name}: {g['demand_per_day'].sum():.0f} wypożyczeń/dobę łącznie", zorder=5)
    ax.set_aspect(1 / np.cos(np.radians(52.23)))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Gdzie postawić 4 nowe stacje? (prognoza popytu z otoczenia, H6)", loc="left", fontsize=12,
                 color=INK, fontweight="bold")
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------- analiza

def station_tuple(prefix, df, capacity=12):
    return tuple((f"{prefix}{i}", f"{prefix} {i + 1}", float(r.lat), float(r.lon), capacity, 6, float(r.demand_per_day))
                 for i, r in enumerate(df.itertuples()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--from-runs", action="store_true",
                    help="bez symulacji: ekonomia, wykresy i raport z zapisanych docs/biznes/przebiegi.csv")
    args = ap.parse_args()
    t0 = time.time()
    days, seeds = (DAYS[:1] + DAYS[4:5], SEEDS[:1]) if args.quick else (DAYS, SEEDS)
    if args.from_runs:
        saved = pd.read_csv(OUT / "przebiegi.csv", dtype={"day": str})
        days, seeds = sorted(saved["day"].unique()), sorted(saved["seed"].unique().tolist())
    OUT.mkdir(parents=True, exist_ok=True)
    a = Assumptions()

    log(t0, "1/5 Dane rynkowe: przychod z przejazdu, flota operatora, miejsca bez stacji, model H6")
    fares = fare_stats()
    fleet = operator_fleet()
    hot = off_station_hotspots()
    h6 = StationDemandModel().fit()
    # luki w sieci: co najmniej 500 m od istniejacej stacji (blizej nowa stacja glownie przejmuje klientow sasiadow)
    wil = candidate_locations(h6, "Wilanów", n=4, min_dist_m=500)
    best = candidate_locations(h6, None, n=4, min_dist_m=500, max_dist_m=1200)
    price = cost_per_trip_today(fares["trips_per_day"], a)

    log(t0, f"2/5 Symulacje: {len(days)} dni x {len(seeds)} ziarna" + (" (zapisane)" if args.from_runs else ""))
    sq = Scenario("status_quo", *STATUS_QUO, label=NAMES["operator"])
    fleet_sc = [sq, Scenario("brak", "none", 0, label=NAMES["none"])]
    fleet_sc += [Scenario(f"{s}_{k}", s, k, label=f"{NAMES[s]}, {aut(k)}") for s in STRATEGIES for k in TRUCKS]
    base_name = f"{STATION_BASE[0]}_{STATION_BASE[1]}"
    station_sc = [Scenario("stacje_wilanow", *STATION_BASE, new_stations=station_tuple("Wilanów", wil), label="4 nowe stacje: Wilanów"),
                  Scenario("stacje_najlepsze", *STATION_BASE, new_stations=station_tuple("Nowa", best), label="4 nowe stacje: luki w gęstej zabudowie"),
                  Scenario("rowery_300", *STATION_BASE, extra_bikes=300, label="+300 rowerów")]
    if args.from_runs:
        runs = saved
    else:
        runs = run_grid(fleet_sc + station_sc, days, seeds, n_jobs=args.jobs)
        runs.to_csv(OUT / "przebiegi.csv", index=False)
    eff = daily_effects(runs, "status_quo")

    log(t0, "3/5 Ekonomia: flota i algorytm dyspozytora")
    sq_eff = eff[eff["scenario"] == "status_quo"].iloc[0]
    sq_cost = truck_cost_year(STATUS_QUO[1], sq_eff["truck_km_per_day"], a)
    soft_year = annuity(a.software_capex, a) + a.software_opex_year
    rows = []
    for r in eff[eff["scenario"].isin([s.name for s in fleet_sc])].itertuples():
        cost = truck_cost_year(r.trucks, r.truck_km_per_day, a) + (0 if r.strategy in ("operator", "none") else soft_year)
        v = value_of_scenario(eff.set_index("scenario").loc[r.scenario], a, fares["fee_per_trip"], fares["trips_per_day"],
                              extra_cost_year=cost - sq_cost)
        rows.append({"scenario": r.scenario, "label": r.label, "strategy": r.strategy, "trucks": r.trucks,
                     "lost_per_day": r.lost_per_day, "lost_share": r.lost_share, "rentals_per_day": r.rentals_per_day,
                     "truck_km_per_day": r.truck_km_per_day, "cost_year": cost, "savings_year": sq_cost - cost,
                     "d_lost_day": WORKDAY_SHARE * r.d_lost_work + (1 - WORKDAY_SHARE) * r.d_lost_weekend,
                     "d_lost_ci": r.d_lost_ci, **v})
    fl = pd.DataFrame(rows)
    alt = fl[fl["strategy"].isin(STRATEGIES)]
    # "ta sama jakosc": utraconych nie wiecej niz dzis takze na gornej granicy przedzialu 95%
    ci = alt["d_lost_ci"].fillna(0)
    same_service = alt[alt["d_lost_day"] + ci <= 0].sort_values(["trucks", "lost_per_day"])
    cheapest = same_service.iloc[0] if len(same_service) else None
    # wariant odporny: lepszy od operatora 2x skuteczniejszego niz to, co widzimy w danych (odtworzenie zaniza
    # operatora - nie widzimy przewozow < 4 rowerow), takze na granicy przedzialu 95%
    none_lost = fl.loc[fl["strategy"] == "none", "lost_per_day"].iloc[0]
    robust_target = sq_eff["lost_per_day"] - (none_lost - sq_eff["lost_per_day"])
    robust_ok = alt[alt["lost_per_day"] + ci <= robust_target].sort_values(["trucks", "lost_per_day"])
    robust = robust_ok.iloc[0] if len(robust_ok) else None
    quality = alt.sort_values("lost_per_day").iloc[0]
    best_value = alt.sort_values("net_social_year", ascending=False).iloc[0]
    recommended = robust if robust is not None else cheapest
    # krancowa wartosc auta dla strategii rekomendowanej
    best_strat = (recommended if recommended is not None else best_value)["strategy"]
    marg = pd.concat([fl[fl["strategy"] == "none"], alt[alt["strategy"] == best_strat]]).sort_values("trucks").reset_index(drop=True)
    marg["extra_trips_season"] = marg["d_trips_season"].diff()
    marg["extra_cost_year"] = marg["cost_year"].diff()
    marg["cost_per_extra_trip_marg"] = marg["extra_cost_year"] / marg["extra_trips_season"]

    log(t0, "4/5 Ekonomia: nowe stacje i rowery")
    eff_st = daily_effects(runs, base_name).set_index("scenario")
    st_rows = []
    for name in ["stacje_wilanow", "stacje_najlepsze", "rowery_300"]:
        r = eff_st.loc[name]
        if name.startswith("stacje"):
            cost, capex = station_cost_year(4, a)
        else:
            capex = 300 * a.bike_capex
            cost = annuity(capex, a) + 300 * 150  # serwis roweru ok. 150 zl / sezon (szacunek)
        v = value_of_scenario(r, a, fares["fee_per_trip"], fares["trips_per_day"], extra_cost_year=cost, capex=capex)
        st_rows.append({"scenario": name, "label": r["label"], "rentals_new_stations": r.get("rentals_new_stations", np.nan),
                        "d_rentals_day": WORKDAY_SHARE * r["d_rentals_work"] + (1 - WORKDAY_SHARE) * r["d_rentals_weekend"],
                        "d_lost_day": WORKDAY_SHARE * r["d_lost_work"] + (1 - WORKDAY_SHARE) * r["d_lost_weekend"],
                        "cost_year_per_station": cost / 4 if name.startswith("stacje") else np.nan,
                        "d_rentals_ci": r["d_rentals_ci"], **v})
    stn = pd.DataFrame(st_rows)
    wil_npv = stn.set_index("scenario").loc["stacje_wilanow", "npv_city"]
    land = land_options(4, a, wil_npv)
    one_station_year = station_cost_year(1, a)[0]
    km_per_truck = (alt["truck_km_per_day"] / alt["trucks"]).median()
    break_even = {"station_trips_day": break_even_trips_per_day(one_station_year, a, price, fares["fee_per_trip"]),
                  "station_cost_year": one_station_year,
                  "truck_trips_day": break_even_trips_per_day(truck_cost_year(1, km_per_truck, a), a, price, fares["fee_per_trip"]),
                  "truck_cost_year": truck_cost_year(1, km_per_truck, a), "km_per_truck_day": km_per_truck}

    def wilanow_npv(aa):
        r = eff_st.loc["stacje_wilanow"]
        cost, capex = station_cost_year(4, aa)
        return value_of_scenario(r, aa, fares["fee_per_trip"], fares["trips_per_day"], cost, capex)["npv_city"]

    def fleet_savings(aa):
        if recommended is None:
            return np.nan
        c = truck_cost_year(int(recommended["trucks"]), recommended["truck_km_per_day"], aa) + annuity(aa.software_capex, aa) + aa.software_opex_year
        return truck_cost_year(STATUS_QUO[1], sq_eff["truck_km_per_day"], aa) - c

    tor_names = ["station_capex", "bike_capex", "contract_per_season", "season_level", "road_lane_fee_m2_year",
                 "station_opex_year", "discount_rate", "horizon_years", "season_days"]
    w_base, w_tor = tornado(wilanow_npv, tor_names)
    f_base, f_tor = tornado(fleet_savings, ["van_lease_month", "driver_cost_month", "drivers_per_van", "fuel_per_km",
                                            "software_capex", "software_opex_year", "season_days"])

    log(t0, "5/5 Wykresy i raport")
    import matplotlib
    matplotlib.use("Agg")
    sq_row = fl[fl["strategy"] == "operator"].iloc[0]
    chart_fleet(eff[eff["scenario"].isin([s.name for s in fleet_sc])], sq_eff, OUT / "flota_utraceni.png")
    chart_cost_service(fl[fl["strategy"] != "operator"], sq_row, OUT / "flota_koszt_jakosc.png")
    st_all = pd.read_parquet(ROOT / "processed" / "stations.parquet")
    chart_stations(pd.concat([wil.assign(group="Wilanów"), best.assign(group="luki w gęstej zabudowie")]), st_all,
                   OUT / "nowe_stacje_mapa.png")
    chart_tornado(w_tor, w_base, "Co decyduje o opłacalności 4 stacji w Wilanowie (NPV)", OUT / "tornado_wilanow.png")
    if recommended is not None:
        chart_tornado(f_tor, f_base, "Co decyduje o oszczędności na flocie (zł / sezon)", OUT / "tornado_flota.png")

    results = {"fares": fares, "operator_fleet": fleet, "price_per_trip_today": price,
               "h6": {"cv_r2": h6.cv_r2, "cv_mdape": h6.cv_mape, "n": h6.n, "effects": h6.effects.to_dict()},
               "status_quo": {"lost_per_day": sq_eff["lost_per_day"], "lost_share": sq_eff["lost_share"],
                              "cost_year": sq_cost, "truck_km_per_day": sq_eff["truck_km_per_day"]},
               "cheapest_same_service": None if cheapest is None else cheapest.to_dict(),
               "robust": None if robust is None else robust.to_dict(), "robust_target": robust_target,
               "quality": quality.to_dict(),
               "recommended": None if recommended is None else recommended.to_dict(),
               "best_value": best_value.to_dict(), "stations": stn.to_dict("records"),
               "marginal_truck": marg[["label", "trucks", "lost_per_day", "extra_trips_season", "extra_cost_year",
                                       "cost_per_extra_trip_marg"]].to_dict("records"),
               "tornado_wilanow": {"base": w_base, "rows": w_tor.to_dict("records")},
               "tornado_fleet": {"base": f_base, "rows": f_tor.to_dict("records")},
               "candidates_wilanow": wil[["lat", "lon", "demand_per_day", "dist_station_m", "population_500m"]].to_dict("records"),
               "candidates_best": best[["lat", "lon", "demand_per_day", "dist_station_m", "population_500m", "district"]].to_dict("records"),
               "hotspots": hot.to_dict("records"), "days": days, "seeds": seeds, "break_even": break_even,
               "land_options": land.to_dict("records"), "station_base": NAMES[STATION_BASE[0]] + ", " + aut(STATION_BASE[1]),
               "none": fl[fl["strategy"] == "none"].iloc[0].to_dict()}
    (OUT / "wyniki.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    fl.to_csv(OUT / "flota.csv", index=False)
    stn.to_csv(OUT / "stacje.csv", index=False)
    write_report(results, fl, stn, marg, a, days, seeds)
    log(t0, f"Gotowe: {OUT / 'RAPORT_BIZNESOWY.md'}")


def write_report(R, fl, stn, marg, a, days, seeds):
    from .report import render

    (OUT / "RAPORT_BIZNESOWY.md").write_text(render(R, fl, stn, marg, a, days, seeds), encoding="utf-8")


if __name__ == "__main__":
    main()
