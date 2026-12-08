"""Scenariusze biznesowe w silniku symulacji: nowe stacje, wiecej rowerow, inna flota i algorytm dyspozytora.

Kazdy scenariusz to zmiana SimulationParams jednego dnia; porownujemy go z 'stanem obecnym' na tych samych
dniach i ziarnach (wspolne liczby losowe), wiec roznica nie jest szumem losowania klientow.
"""

from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..simulation.engine import Simulation
from ..simulation.inputs import load_inputs, prepare_inputs
from ..simulation.network import StationNetwork, geometric_distances

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "results" / "business" / "inputs"
CANNIBAL_RADIUS_KM = 1.0
STATUS_QUO = ("operator", 10)  # odtworzenie operatora: ok. 9-10 aut naraz w danych (market.operator_fleet)


@dataclass(frozen=True)
class Scenario:
    name: str
    strategy: str = "operator"
    trucks: int = 10
    new_stations: tuple = ()      # krotki (station_id, name, lat, lon, capacity, bikes, demand_per_day)
    extra_bikes: int = 0
    cannibalization: float = 0.35
    label: str = ""
    shift: tuple = (5, 21)        # 2 zmiany kierowcow (16 h) - tak liczymy koszt auta; operator: odtworzenie godzin z danych


def day_inputs(day):
    """Wejscia symulacji na dzien (z modeli Osoby 2), liczone raz i trzymane w results/business/inputs."""
    path = INPUTS / day
    if not (path / "metadata.json").exists():
        prepare_inputs(path, day=day)
    return path


@lru_cache(maxsize=16)
def _base_params(day):
    return load_inputs(day_inputs(day))


# --------------------------------------------------------------------------- nowe stacje

class ExtendedDemand:
    """Popyt z dodatkowymi stacjami: istniejace stacje jak w modelu, nowe z prognozy H6 rozlozonej na godziny
    profilem systemu. Czesc popytu nowej stacji (kanibalizacja) to klienci odebrani sasiadom do 1 km."""

    def __init__(self, base, extra_daily, profile, steal):
        self.base, self.extra_daily, self.profile, self.steal = base, np.asarray(extra_daily, float), profile, steal

    def for_seed(self, seed):
        base = self.base.for_seed(seed) if hasattr(self.base, "for_seed") else self.base
        return ExtendedDemand(base, self.extra_daily, self.profile, self.steal)

    def rates(self, stations, context):
        n_new = len(self.extra_daily)
        base = np.asarray(self.base.rates(stations.iloc[:-n_new] if n_new else stations, context), float)
        share = self.profile.get(int(context["local_hour"]), 1 / 24)
        new = self.extra_daily * share
        taken = self.steal @ new  # [stare x nowe] @ [nowe]: ilu klientow na godzine przejmuje nowa stacja
        return np.concatenate([np.maximum(base - taken, 0.0), new])


class ExtendedOD:
    """Cele podrozy z nowymi stacjami: nowa stacja jezdzi jak jej najblizsza sasiadka i dzieli z nia przyjazdy
    w proporcji popytu (nowa stacja przyciaga tyle, ile wypozycza)."""

    def __init__(self, base, nearest, arrival_share):
        self.base, self.nearest, self.share = base, list(nearest), np.asarray(arrival_share, float)

    def matrix(self, context):
        P = np.asarray(self.base.matrix(context) if hasattr(self.base, "matrix") else self.base, float)
        n, k = P.shape[0], len(self.nearest)
        Q = np.zeros((n + k, n + k))
        Q[:n, :n] = P
        for a, j in enumerate(self.nearest):
            Q[n + a, :n] = P[j]
        for a, j in enumerate(self.nearest):
            moved = Q[:, j] * self.share[a]
            Q[:, j] -= moved
            Q[:, n + a] += moved
        return Q / Q.sum(axis=1, keepdims=True)


def _extend_network(net, stations_old, stations_new):
    old_n = len(net.ids)
    allst = pd.concat([stations_old, stations_new], ignore_index=True)
    straight = geometric_distances(allst)
    off = ~np.eye(old_n, dtype=bool)
    detour_bike = float(np.median(net.bike_km[off] / np.maximum(straight[:old_n, :old_n][off], 1e-6)))
    detour_truck = float(np.median(net.truck_km[off] / np.maximum(straight[:old_n, :old_n][off], 1e-6)))
    min_per_km = float(np.median(net.truck_minutes[off] / np.maximum(net.truck_km[off], 1e-6)))
    n = len(allst)

    def grow(old, factor):
        m = straight * factor
        m[:old_n, :old_n] = old
        np.fill_diagonal(m, 0.0)
        return m

    truck_km = grow(net.truck_km, detour_truck)
    truck_min = truck_km * min_per_km
    truck_min[:old_n, :old_n] = net.truck_minutes
    source = dict(net.source, new_stations=f"haversine x {detour_bike:.2f} (rower), x {detour_truck:.2f} (auto)")
    return StationNetwork(allst["station_id"].astype(str).tolist(), grow(net.bike_km, detour_bike), truck_km,
                          truck_min, source).validate()


def hourly_profile():
    """Udzial godziny w dobowym popycie systemu (wszystkie pelne dni, z danych)."""
    from .market import user_trips

    t = user_trips()
    s = t.groupby("local_hour").size()
    return (s / s.sum()).to_dict()


@lru_cache(maxsize=1)
def _profile():
    return hourly_profile()


def with_new_stations(params, new, cannibalization):
    """Dodaje stacje (lista krotek Scenario.new_stations) do parametrow symulacji."""
    if not new:
        return params
    old = params.stations
    new_df = pd.DataFrame(list(new), columns=["station_id", "name", "lat", "lon", "capacity", "initial_bikes", "demand"])
    d_all = geometric_distances(pd.concat([old[["lat", "lon"]], new_df[["lat", "lon"]]], ignore_index=True))
    d_new_old = d_all[len(old):, :len(old)]
    nearest = d_new_old.argmin(axis=1)
    rows = old.iloc[nearest].copy().reset_index(drop=True)
    for c in ["station_id", "name", "lat", "lon", "capacity", "initial_bikes"]:
        rows[c] = new_df[c].to_numpy()
    rows["station_id"] = rows["station_id"].astype(str)
    stations = pd.concat([old, rows], ignore_index=True)
    network = _extend_network(params.network, old, rows)
    # kanibalizacja: nowa stacja przejmuje czesc swojego popytu od sasiadow w zasiegu dojscia pieszego (1 km;
    # w modelu klienci podchodza do ok. 0,8 km), proporcjonalnie do bliskosci
    steal = np.zeros((len(old), len(new_df)))
    for a in range(len(new_df)):
        near = np.where(d_new_old[a] <= CANNIBAL_RADIUS_KM)[0]
        if len(near):
            w = 1 / np.maximum(d_new_old[a, near], 0.05)
            steal[near, a] = cannibalization * w / w.sum()
    extra = new_df["demand"].to_numpy(float)
    demand = ExtendedDemand(params.demand_model, extra, _profile(), steal)
    share = extra / (extra + np.maximum(1.0, _neighbour_daily(params, nearest)))
    od = ExtendedOD(params.od_matrix, nearest, share)
    return replace(params, stations=stations, network=network, demand_model=demand, od_matrix=od)


def _neighbour_daily(params, nearest):
    """Przyblizony dobowy popyt najblizszych sasiadow (do podzialu przyjazdow)."""
    from .market import station_daily_departures

    d = station_daily_departures()
    ids = params.stations["station_id"].astype(str).to_numpy()
    return np.array([float(d.get(ids[j], 10.0)) for j in nearest])


def with_extra_bikes(params, n):
    """+n rowerow rozlozonych na stacje proporcjonalnie do ich pojemnosci (jak operator na poczatku dnia)."""
    if n <= 0:
        return params
    st = params.stations.copy()
    w = st["capacity"].to_numpy(float)
    add = np.floor(n * w / w.sum()).astype(int)
    add[np.argsort(-w)[: n - add.sum()]] += 1
    st["initial_bikes"] = st["initial_bikes"].to_numpy(int) + add
    return replace(params, stations=st)


# --------------------------------------------------------------------------- uruchamianie

def scenario_params(day, sc):
    p = _base_params(day)
    p = with_new_stations(p, sc.new_stations, sc.cannibalization)
    p = with_extra_bikes(p, sc.extra_bikes)
    shift = None if sc.strategy == "operator" else tuple(sc.shift)
    return replace(p, n_trucks=int(sc.trucks), truck_shift_hours=shift, audit_every_event=False, output_dir=None)


def run_one(day, sc, seed):
    p = scenario_params(day, sc)
    res = Simulation(p, sc.strategy, seed).run()
    k = res.kpis
    out = {"scenario": sc.name, "label": sc.label or sc.name, "strategy": sc.strategy, "trucks": sc.trucks,
           "day": day, "seed": seed, "requests": k["requests"], "rentals": k["rentals"], "lost": k["lost_demand"],
           "walk_min": k["extra_user_minutes"], "truck_km": k["truck_km"], "relocated": k["relocated_bikes"],
           "empty_share": k["empty_station_share"], "n_new": len(sc.new_stations)}
    if sc.new_stations:
        new_ids = [str(s[0]) for s in sc.new_stations]
        trips = res.trips[res.trips["type"] == "user"]
        out["rentals_new_stations"] = int(trips["from_station"].isin(new_ids).sum())
    return out


def run_grid(scenarios, days, seeds, n_jobs=4):
    from joblib import Parallel, delayed

    for d in days:  # wejscia przygotowane raz, zanim procesy zaczna je czytac
        day_inputs(d)
    tasks = [(d, sc, s) for sc in scenarios for d in days for s in seeds]
    rows = Parallel(n_jobs=n_jobs, verbose=0)(delayed(run_one)(*t) for t in tasks)
    return pd.DataFrame(rows)
