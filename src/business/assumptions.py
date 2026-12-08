"""Zalozenia ekonomiczne analizy biznesowej: kazda liczba ma zrodlo albo jest jawnie oznaczona jako szacunek.

Trzy wartosci: low / base / high. Wynik liczymy dla base, a analiza wrazliwosci (tornado) pokazuje, ktore
zalozenie najbardziej zmienia decyzje. Kwoty w zl netto, ceny 2025/2026.
"""

from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Param:
    base: float
    low: float
    high: float
    unit: str
    source: str


# Cennik Veturilo 3.0 (od 30.10.2023), https://www.veturilo.waw.pl/cennik/ - pewny, z oficjalnej strony.
TARIFF = {
    "standard": [(20, 0.0), (60, 1.0), (120, 3.0), (180, 5.0)],  # (do minuty, oplata za ten przedzial)
    "standard_next_hour": 7.0,
    "ebike": [(20, 0.0), (60, 6.0)],
    "ebike_next_hour": 14.0,
}

PARAMS = {
    # --- przychody i wartosc przejazdu ---
    "contract_per_season": Param(
        14.15e6, 12e6, 20e6, "zl brutto / sezon",
        "Oferta Nextbike Polska na Veturilo 2021: 14,15 mln zl brutto (money.pl, 2021). Wartosc umowy "
        "Veturilo 3.0 (2023-2028) nie jest publiczna w znalezionych zrodlach - przyjmujemy rzad wielkosci."),
    "season_days": Param(275, 245, 275, "dni", "Sezon 1.03-30.11 (Veturilo 3.0); low = krotszy sezon."),
    "season_level": Param(1.0, 0.9, 1.6, "x poziom jesienny",
                          "Nasze dane sa z jesieni (23.10-30.11). Latem jezdzi sie wiecej (szacunek); base = "
                          "ostroznie, jak jesienia."),
    "value_of_time": Param(25.0, 15.0, 40.0, "zl / h",
                           "Wartosc czasu w podrozy: rzad wielkosci z wytycznych CBA (CUPT, Niebieska Ksiega); "
                           "publikacja PAN podaje 24,29 zl/h. Szacunek."),
    "lost_trip_substitute_min": Param(15.0, 8.0, 25.0, "min",
                                      "Klient, ktory odchodzi z niczym, traci czas na inny srodek transportu "
                                      "(czekanie na autobus, spacer). Szacunek."),
    "churn_per_lost_trip": Param(0.02, 0.0, 0.05, "udzial",
                                 "Prawdopodobienstwo, ze klient po pustej stacji przestaje korzystac z systemu "
                                 "na reszte sezonu. Szacunek (literatura: 'service failure' w bike sharing)."),
    "trips_per_active_user_season": Param(40.0, 20.0, 80.0, "przejazdy",
                                          "Ile przejazdow w sezonie robi aktywny klient. Szacunek."),
    # --- ciezarowka relokacyjna ---
    "van_lease_month": Param(3300.0, 2600.0, 4200.0, "zl netto / mies.",
                             "Leasing Iveco Daily 3,5 t: oferty 2100-3250 zl netto/mies. (autocentrum.pl, "
                             "otomoto.pl, 2025/2026) + zabudowa/przyczepa na ok. 20 rowerow (szacunek)."),
    "driver_cost_month": Param(10200.0, 8400.0, 12600.0, "zl / mies. / etat",
                               "Kierowca dostawczego: mediana 7 750 zl brutto (wynagrodzenia.pl), Warszawa "
                               "7-10 tys. zl brutto (pracuj.pl) + ok. 20% kosztow pracodawcy."),
    "drivers_per_van": Param(2.0, 1.5, 2.0, "etaty",
                             "Operator pracuje ok. 13 h na dobe (operator_shifts) -> 2 zmiany."),
    "fuel_per_km": Param(0.85, 0.7, 1.1, "zl / km", "12 l/100 km x ok. 6,5-7 zl/l (szacunek)."),
    # --- nowa stacja ---
    "station_capex": Param(35000.0, 15000.0, 80000.0, "zl netto",
                           "Stacja Veturilo 3.0 to glownie stojaki + oznakowanie + prace ziemne (czesc stacji "
                           "jest wirtualna). Publicznych cen jednostkowych brak - szacunek z przetargow "
                           "(Torun 2013: 10 stacji + 70 rowerow za 780 tys. zl)."),
    "bike_capex": Param(3500.0, 2500.0, 5000.0, "zl netto / rower", "Rower miejski klasy Nextbike (szacunek)."),
    "bikes_per_new_station": Param(8.0, 6.0, 12.0, "rowery", "Jak mediana malych stacji w danych."),
    "station_area_m2": Param(25.0, 15.0, 40.0, "m2", "Stojaki na 10-12 rowerow + strefa manewru."),
    "road_lane_fee_m2_year": Param(60.0, 0.0, 150.0, "zl / m2 / rok",
                                   "Oplata za zajecie pasa drogowego (Uchwala XXXI/666/2004 Rady m.st. Warszawy "
                                   "z pozn. zm.); stawka dla urzadzen jest roczna. Dokladnej kwoty nie "
                                   "potwierdzilismy; low = zwolnienie dla systemu miejskiego."),
    "land_price_m2": Param(1000.0, 700.0, 4500.0, "zl / m2",
                           "Grunt w Wilanowie: oferty 705-1 400 zl/m2 (duze dzialki), do 5 900 zl/m2 w "
                           "Starym Wilanowie (otodom.pl, domiporta.pl, 2025)."),
    "land_yield": Param(0.06, 0.04, 0.08, "rocznie",
                        "Czynsz dzierzawny jako % wartosci gruntu (typowa stopa zwrotu z gruntu, szacunek)."),
    "station_opex_year": Param(6000.0, 3000.0, 12000.0, "zl / rok",
                               "Serwis, sprzatanie, odsniezanie, ubezpieczenie stacji (szacunek)."),
    # --- finanse ---
    "discount_rate": Param(0.06, 0.04, 0.09, "rocznie", "Stopa dyskontowa dla projektu publicznego (szacunek)."),
    "horizon_years": Param(5.0, 3.0, 8.0, "lat", "Okres umowy Veturilo 3.0 (2023-2028)."),
    "software_capex": Param(150000.0, 80000.0, 300000.0, "zl",
                            "Wdrozenie algorytmu dyspozytora w systemie operatora (ok. 6-12 osobomiesiecy). "
                            "Szacunek."),
    "software_opex_year": Param(30000.0, 15000.0, 60000.0, "zl / rok", "Utrzymanie i serwery (szacunek)."),
}


@dataclass
class Assumptions:
    values: dict = field(default_factory=lambda: {k: p.base for k, p in PARAMS.items()})

    def __getattr__(self, name):
        try:
            return self.__dict__["values"][name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def with_(self, **changes):
        return replace(self, values={**self.values, **changes})

    @staticmethod
    def variants(name):
        p = PARAMS[name]
        return Assumptions().with_(**{name: p.low}), Assumptions().with_(**{name: p.high})


def fee(minutes, ebike=False):
    """Oplata za przejazd wg cennika Veturilo 3.0 (zl): kazdy rozpoczety przedzial placony w calosci."""
    steps = TARIFF["ebike"] if ebike else TARIFF["standard"]
    next_hour = TARIFF["ebike_next_hour"] if ebike else TARIFF["standard_next_hour"]
    total, prev = 0.0, 0
    for limit, price in steps:
        if minutes > prev:
            total += price
        prev = limit
    if minutes > prev:
        total += next_hour * int(-(-(minutes - prev) // 60))
    return total
