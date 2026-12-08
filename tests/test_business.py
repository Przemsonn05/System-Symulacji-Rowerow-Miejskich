import numpy as np
import pandas as pd
import pytest

from src.business.assumptions import Assumptions, fee
from src.business.economics import (annuity, break_even_trips_per_day, land_options, npv, station_cost_year,
                                    truck_cost_year, value_of_scenario)
from src.business.report import aut
from src.business.scenarios import ExtendedDemand, ExtendedOD, with_extra_bikes
from src.simulation.demand import HourlyDemand
from src.simulation.engine import SimulationParams
from src.simulation.network import build_network


# --------------------------------------------------------------------------- cennik Veturilo 3.0

@pytest.mark.parametrize("minutes, expected", [(5, 0), (20, 0), (21, 1), (60, 1), (61, 4), (121, 9), (181, 16), (250, 23)])
def test_fee_standard_bike(minutes, expected):
    assert fee(minutes) == pytest.approx(expected)


def test_fee_ebike_is_more_expensive_and_monotone():
    assert fee(21, ebike=True) == pytest.approx(6)
    assert fee(61, ebike=True) == pytest.approx(20)
    prices = [fee(m, ebike=e) for e in (False, True) for m in range(0, 300, 7)]
    assert all(p >= 0 for p in prices)
    for e in (False, True):
        seq = [fee(m, ebike=e) for m in range(0, 300)]
        assert all(b >= a for a, b in zip(seq, seq[1:]))


# --------------------------------------------------------------------------- finanse

def test_annuity_repays_capex_at_discount_rate():
    a = Assumptions()
    rate = annuity(100_000, a)
    assert npv(rate, 100_000, a) == pytest.approx(0, abs=1e-6)
    assert annuity(100_000, a.with_(discount_rate=0.0)) == pytest.approx(100_000 / a.horizon_years)


def test_truck_cost_grows_with_fleet_and_km():
    a = Assumptions()
    assert truck_cost_year(2, 0, a) == pytest.approx(2 * truck_cost_year(1, 0, a))
    assert truck_cost_year(1, 300, a) > truck_cost_year(1, 100, a)


def test_station_cost_and_break_even():
    a = Assumptions()
    cost, capex = station_cost_year(4, a)
    assert capex == pytest.approx(4 * (a.station_capex + a.bikes_per_new_station * a.bike_capex))
    one = station_cost_year(1, a)[0]
    assert cost == pytest.approx(4 * one)
    trips = break_even_trips_per_day(one, a, price=6.0, fare=0.6)
    # przy progu wartosc dodatkowych przejazdow w sezonie rowna sie kosztowi rocznemu
    assert trips * a.season_days * a.season_level * 6.6 == pytest.approx(one)


def test_land_options_buying_plots_is_worst_and_lease_scales_with_price():
    a = Assumptions()
    land = land_options(4, a, npv_lane=-100_000.0)
    assert land.loc[0, "npv"] == -100_000.0
    leases = land[land["option"].str.startswith("dzierżawa")]
    assert leases["npv"].is_monotonic_decreasing  # drozszy grunt -> wyzszy czynsz -> nizsze NPV
    assert land["npv"].idxmin() == land.index[-1]  # zakup dzialek zamraza najwiecej kapitalu


def test_value_of_scenario_cost_per_extra_trip():
    a = Assumptions()
    row = {"d_rentals_work": 10.0, "d_rentals_weekend": 10.0, "d_lost_work": -10.0, "d_lost_weekend": -10.0,
           "d_walk_min_work": 0.0, "d_walk_min_weekend": 0.0}
    v = value_of_scenario(row, a, fare=0.6, trips_per_day=7000, extra_cost_year=27_500.0)
    assert v["d_trips_season"] == pytest.approx(10 * a.season_days)
    assert v["cost_per_extra_trip"] == pytest.approx(27_500 / (10 * a.season_days))
    assert v["customer_time"] > 0  # mniej utraconych klientow to zysk dla klientow


@pytest.mark.parametrize("k, text", [(1, "1 auto"), (2, "2 auta"), (4, "4 auta"), (5, "5 aut"), (12, "12 aut"), (22, "22 auta")])
def test_polish_plural(k, text):
    assert aut(k) == text


# --------------------------------------------------------------------------- scenariusze

class _Base:
    def rates(self, stations, context):
        return np.full(len(stations), 2.0)


def test_extended_demand_moves_stolen_customers_to_new_station():
    steal = np.array([[0.35], [0.0]])  # stara stacja 0 oddaje 35% popytu nowej stacji
    d = ExtendedDemand(_Base(), [24.0], {h: 1 / 24 for h in range(24)}, steal)
    stations = pd.DataFrame({"station_id": ["A", "B", "N"]})
    r = d.rates(stations, {"local_hour": 8})
    assert r.tolist() == pytest.approx([2.0 - 0.35, 2.0, 1.0])


def test_extended_od_rows_are_distributions_and_new_station_attracts_arrivals():
    P = np.array([[0.0, 1.0], [1.0, 0.0]])
    Q = ExtendedOD(P, nearest=[1], arrival_share=[0.5]).matrix({})
    assert Q.shape == (3, 3)
    assert Q.sum(axis=1) == pytest.approx(np.ones(3))
    assert Q[0, 2] == pytest.approx(0.5)  # polowa przyjazdow do sasiadki trafia do nowej stacji
    assert Q[2, :2].tolist() == pytest.approx([1.0, 0.0])  # nowa stacja jezdzi jak jej sasiadka


def test_with_extra_bikes_adds_exactly_n_proportionally_to_capacity():
    stations = pd.DataFrame({"station_id": ["A", "B", "C"], "capacity": [10, 20, 30], "initial_bikes": [0, 0, 0],
                             "lat": [52.23, 52.231, 52.232], "lon": [21.0, 21.001, 21.002]})
    p = SimulationParams(stations=stations, network=build_network(stations),
                         demand_model=HourlyDemand(np.array([1.0, 1.0, 1.0])), duration_min=60)
    out = with_extra_bikes(p, 12).stations["initial_bikes"].tolist()
    assert sum(out) == 12 and out == [2, 4, 6]
