"""Raport biznesowy (Markdown) z wynikow analizy: jezyk decyzji, nie statystyki.

Wszystkie werdykty ("oplaca sie / nie oplaca sie", ktory wariant lepszy) wynikaja z liczb, nie sa wpisane na sztywno.
"""

import numpy as np

from .assumptions import PARAMS
from .economics import WORKDAY_SHARE


def zl(x, digits=0):
    if x is None or not np.isfinite(x):
        return "–"
    s = f"{abs(x):,.{digits}f}".replace(",", " ").replace(".", ",")
    return ("−" if x < 0 else "") + s + " zł"


def num(x, digits=0):
    if x is None or not np.isfinite(x):
        return "–"
    s = f"{abs(x):,.{digits}f}".replace(",", " ").replace(".", ",")
    return ("−" if x < 0 else "") + s


def mln(x):
    return num(x / 1e6, 2) + " mln zł"


def tys(x):
    return num(x / 1e3, 0) + " tys. zł"


def aut(k):
    """Polska odmiana: 1 auto, 2-4 auta, 5+ aut."""
    k = int(k)
    if k == 1:
        return "1 auto"
    return f"{k} auta" if k % 10 in (2, 3, 4) and k % 100 not in (12, 13, 14) else f"{k} aut"


def _times(n, one, few, many):
    n = int(n)
    if n == 1:
        return f"1 {one}"
    return f"{n} {few}" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else f"{n} {many}"


def _short(label):
    return label.split(",")[0]


def _land_spread(R, buy=False):
    v = [o["npv"] for o in R["land_options"] if (o["upfront"] > 0) == buy]
    lane = R["land_options"][0]["npv"]
    return max(abs(x - lane) for x in v)


def render(R, fl, stn, marg, a, days, seeds):
    f, price, sq = R["fares"], R["price_per_trip_today"], R["status_quo"]
    ch, none, be = R["recommended"], R["none"], R["break_even"]
    cheap, quality = R["cheapest_same_service"], R["quality"]
    st = {r["scenario"]: r for r in R["stations"]}
    wil, best, bikes = st["stacje_wilanow"], st["stacje_najlepsze"], st["rowery_300"]
    fee_cover = f["revenue_per_day"] * a.season_days / (a.contract_per_season / 1.23)
    value_trip = price + f["fee_per_trip"]
    runs_txt = f"{_times(len(days), 'dzień', 'dni', 'dni')} × {_times(len(seeds), 'powtórzenie', 'powtórzenia', 'powtórzeń')}"
    marg_ok = marg[(marg["trucks"] > 0) & (marg["extra_trips_season"] > 0)
                   & (marg["cost_per_extra_trip_marg"] <= value_trip)]
    trucks_ok = int(marg_ok["trucks"].max()) if len(marg_ok) else 0
    strat_name = _short(marg[marg["trucks"] > 0]["label"].iloc[0])
    wil_per_station = wil["d_rentals_day"] / 4
    best_per_station = best["d_rentals_day"] / 4

    def station_verdict(r):
        if r["npv_city"] < 0:
            return "nie opłaca się"
        low = (r["d_rentals_day"] - r["d_rentals_ci"]) / 4
        return "opłaca się, ale na granicy" if low < be["station_trips_day"] else "opłaca się"
    L = []
    w = L.append

    w("# Veturilo w liczbach: co symulacja mówi o pieniądzach\n")
    w(f"*Analiza biznesowa projektu. Dane: {f['days']} pełnych dób sezonu 2026 (23.10–30.11), {num(f['trips'])} przejazdów. "
      f"Symulacja: każdy wariant to {runs_txt} (dni walidacyjne, których model nie widział przy kalibracji). Wszystkie warianty "
      f"dostają tych samych klientów (wspólne liczby losowe), więc różnice wynikają z decyzji, a nie z losowania. "
      f"Odtworzenie: `python -m src.business`.*\n")

    # ------------------------------------------------------------------ streszczenie
    w("## Streszczenie dla zarządu\n")
    w(f"1. **Klient prawie nie płaci – płaci miasto.** {num(100 * (1 - f['paid_share']))}% przejazdów mieści się w darmowych "
      f"20 minutach, średni przejazd daje **{zl(f['fee_per_trip'], 2)}** z opłat, a miasto płaci operatorowi ok. "
      f"**{zl(price, 2)} netto za przejazd**. Opłaty pokrywają ok. {num(100 * fee_cover)}% kosztu systemu. "
      f"Każdą decyzję mierzymy więc jednym pytaniem: **ile kosztuje jeden dodatkowy przejazd** i czy to mniej niż "
      f"{zl(value_trip, 2)} (kontrakt + opłata), które przejazd jest wart dziś.")
    if ch is not None:
        w(f"2. **Lepsza obsługa i {mln(ch['savings_year'])} mniej na sezon.** Strategia „{_short(ch['label'])}” z flotą "
          f"liczącą **{aut(ch['trucks'])}** traci {num(ch['lost_per_day'])} klientów na dobę zamiast {num(sq['lost_per_day'])} "
          f"(o {num(100 * (1 - ch['lost_per_day'] / sq['lost_per_day']))}% mniej) przy ok. 10 autach operatora dziś – po koszcie "
          f"wdrożenia oprogramowania. Wynik jest odporny: wygrywa nawet z operatorem dwa razy skuteczniejszym, niż widzimy w danych.")
    else:
        w("2. **Żaden testowany algorytm z mniejszą flotą nie dorównał operatorowi** – nie rekomendujemy redukcji floty.")
    w(f"3. **Auto relokacyjne kosztuje ok. {tys(be['truck_cost_year'])} na sezon** (2 kierowców + leasing + paliwo). "
      f"Zwraca się dopiero, gdy uratuje **≥ {num(be['truck_trips_day'])} przejazdów dziennie**. Przy strategii "
      + (f"„{strat_name}” próg spełnia{'ją' if trucks_ok > 1 else ''} tylko pierwsze {aut(trucks_ok)}; każde kolejne "
         "kosztuje więcej, niż daje." if trucks_ok else
         f"„{strat_name}” nie spełnia go żadne auto: flota to koszt utrzymania jakości z umowy, nie inwestycja. "
         "Dlatego właściwe pytanie brzmi: jak osiągnąć wymaganą jakość najmniejszą liczbą aut (punkt 2)."))
    w(f"4. **Nowa stacja zwraca się, gdy da ≥ {num(be['station_trips_day'])} nowych przejazdów dziennie.** "
      f"Stacja w Wilanowie daje ok. {num(wil_per_station)} → 4 stacje: NPV **{zl(wil['npv_city'])}** w {int(a.horizon_years)} lat "
      f"({station_verdict(wil)}). Stacja w luce gęstej zabudowy daje ok. {num(best_per_station)} → NPV "
      f"**{zl(best['npv_city'])}** ({station_verdict(best)}). Ta sama kwota, różnica {tys(best['npv_city'] - wil['npv_city'])}.")
    w(f"5. **Teren to nie problem, problemem jest popyt.** 4 stacje zajmują {num(4 * a.station_area_m2)} m²; nawet dzierżawa "
      f"w Starym Wilanowie pogarsza NPV tylko o {tys(_land_spread(R))}. Kupno działek to zły pomysł: małych skrawków nikt "
      f"nie sprzedaje, a 4 działki budowlane zamrażają {mln(R['land_options'][-1]['upfront'])} i obniżają NPV o "
      f"{tys(_land_spread(R, buy=True))}. Stawiamy stacje w pasie drogowym, a o lokalizacji decyduje liczba klientów.\n")

    # ------------------------------------------------------------------ 1
    w("## 1. Jak zarabia system rowerowy (unit economics)\n")
    w("| Wskaźnik | Wartość | Skąd |\n|---|---|---|")
    w(f"| Przejazdów na dobę (jesień) | {num(f['trips_per_day'])} | nasze dane, {f['days']} dób |")
    w(f"| Przejazdy płatne (> 20 min) | {num(100 * f['paid_share'], 1)}% | cennik Veturilo 3.0 × czasy przejazdów |")
    w(f"| Przychód z opłat na przejazd | {zl(f['fee_per_trip'], 2)} (e-rower {zl(f['fee_per_trip_ebike'], 2)}, zwykły {zl(f['fee_per_trip_standard'], 2)}) | jw. |")
    w(f"| Przychód z opłat na dobę | {zl(f['revenue_per_day'])} | jw. |")
    w(f"| Koszt kontraktu na przejazd | {zl(price, 2)} netto | kontrakt ok. {mln(a.contract_per_season)} brutto / sezon (założenie) |")
    w(f"| Flota operatora | ok. {num(R['operator_fleet']['concurrent_max_median'])} aut naraz, {num(R['operator_fleet']['jobs_per_day'])} kursów i {num(R['operator_fleet']['bikes_per_day'])} przewiezionych rowerów dziennie | nasze dane (przewozy ≥ 4 rowerów) |")
    w(f"| Koszt floty relokacyjnej (10 aut) | {mln(sq['cost_year'])} / sezon | założenia kosztowe (załącznik) |")
    w(f"| Utraceni klienci dziś (model) | {num(sq['lost_per_day'])} na dobę ({num(100 * sq['lost_share'], 1)}% chętnych) | symulacja |")
    w(f"| Utraceni klienci bez żadnego rozwożenia | {num(none['lost_per_day'])} na dobę | symulacja |\n")
    w(f"**Wniosek.** E-rowery to {num(100 * f['ebike_share'])}% przejazdów, ale {num(100 * f['ebike_share'] * f['fee_per_trip_ebike'] / f['fee_per_trip'])}% "
      f"przychodu z opłat – to jedyny segment, w którym cennik realnie zarabia. Dla operatora największą dźwignią jest koszt "
      f"obsługi (auta i kierowcy to ok. {num(100 * sq['cost_year'] / (a.contract_per_season / 1.23))}% wartości kontraktu), "
      f"dla miasta – ile przejazdów kupuje za każdą złotówkę kontraktu.\n")

    # ------------------------------------------------------------------ 2
    w("## 2. Decyzja: ile aut i jaki algorytm rozwożenia rowerów\n")
    w("![Utraceni klienci a liczba aut](flota_utraceni.png)\n")
    w("![Koszt a jakość](flota_koszt_jakosc.png)\n")
    w("| Wariant | Utraceni klienci / doba | Koszt floty / sezon | Oszczędność vs dziś / sezon |\n|---|---|---|---|")
    order = {"operator": 0, "none": 1}
    for r in fl.assign(o=fl["strategy"].map(order).fillna(2)).sort_values(["o", "strategy", "trucks"]).itertuples():
        w(f"| {r.label} | {num(r.lost_per_day)} | {mln(r.cost_year)} | {mln(r.savings_year) if r.strategy != 'operator' else '–'} |")
    w("")
    w("**Trzy warianty do wyboru** (każdy z algorytmem dyspozytora zamiast ręcznego planowania):\n")
    w("| Wariant | Strategia i flota | Utraceni / doba | Zmiana vs dziś | Oszczędność / sezon | Ryzyko |\n|---|---|---|---|---|---|")
    menu = [("Oszczędny", cheap, "opiera się na odtworzeniu operatora, które go zaniża – ryzykowny"),
            ("**Rekomendowany**", ch, "lepszy nawet od operatora 2× skuteczniejszego niż w danych"),
            ("Jakościowy", quality, "najmniej utraconych klientów, najmniejsza oszczędność")]
    for name, o, risk in menu:
        if o is None:
            continue
        w(f"| {name} | {o['label']} | {num(o['lost_per_day'])} | {num(100 * (o['lost_per_day'] / sq['lost_per_day'] - 1))}% | "
          f"{mln(o['savings_year'])} | {risk} |")
    w("")
    if ch is not None:
        w(f"**Rekomendacja.** Zastąpić ręczne planowanie kursów strategią „{_short(ch['label'])}” i zostawić w relokacji "
          f"**{aut(ch['trucks'])}**. Klienci zyskują ({num(ch['lost_per_day'])} zamiast "
          f"{num(sq['lost_per_day'])} utraconych na dobę), a koszt spada o **{mln(ch['savings_year'])} na sezon**, ok. "
          f"{mln(ch['savings_year'] * a.horizon_years)} w okresie umowy. Dlaczego nie wariant „oszczędny”? Odtworzenie "
          f"operatora w modelu ratuje tylko {num(none['lost_per_day'] - sq['lost_per_day'])} klientów na dobę względem braku "
          f"rozwożenia, bo nie widzimy jego małych przewozów. Dlatego wymagamy, żeby rekomendacja była lepsza od operatora "
          f"dwa razy skuteczniejszego (≤ {num(R['robust_target'])} utraconych na dobę). Zwolnione auta i kierowców operator "
          f"może przesunąć do serwisu i wymiany baterii e-rowerów.\n")
    w("**Dlaczego algorytm wygrywa z większą flotą?** Operator dowozi rowery po fakcie (mediana ok. 50 min po opróżnieniu "
      "stacji) i głównie nocą oraz przed południem. Algorytm co 5 minut sprawdza sygnały stacji i wysyła najbliższe wolne "
      "auto (przetarg między autami), więc mniej aut robi więcej przydatnych kursów. **Nie każdy algorytm działa:** "
      "„pole ciśnienia” przy większej flocie nie poprawia obsługi – wybór algorytmu jest ważniejszy niż liczba aut.\n")
    w("**Zastrzeżenie.** W danych widzimy tylko przewozy ≥ 4 rowerów, a auta operatora wykonują też serwis. Dlatego "
      "oszczędność to górne oszacowanie; decyzję potwierdza pilotaż w jednej dzielnicy (3 miesiące).\n")

    # ------------------------------------------------------------------ 3
    w("## 3. Decyzja: czy kupić (wyleasingować) kolejne auto\n")
    w(f"Auto relokacyjne kosztuje ok. **{tys(be['truck_cost_year'])} na sezon** (leasing {zl(a.van_lease_month)}/mies., "
      f"{num(a.drivers_per_van)} kierowców po {zl(a.driver_cost_month)}/mies., ok. {num(be['km_per_truck_day'])} km dziennie). "
      f"Opłaca się, jeśli uratuje co najmniej **{num(be['truck_trips_day'])} przejazdów dziennie** "
      f"(koszt auta / wartość przejazdu {zl(value_trip, 2)}).\n")
    w(f"Strategia „{strat_name}”, kolejne auta:\n")
    w("| Aut | Utraceni / doba | Uratowane przejazdy / sezon (vs auto mniej) | Dodatkowy koszt / sezon | Koszt uratowanego przejazdu | Werdykt |\n|---|---|---|---|---|---|")
    for r in marg.itertuples():
        if r.trucks == 0:
            w(f"| 0 (bez rozwożenia) | {num(r.lost_per_day)} | – | – | – | punkt odniesienia |")
            continue
        c = r.cost_per_extra_trip_marg
        ok = np.isfinite(c) and r.extra_trips_season > 0 and c <= value_trip
        w(f"| {int(r.trucks)} | {num(r.lost_per_day)} | {num(r.extra_trips_season)} | {tys(r.extra_cost_year)} | "
          f"{zl(c, 2) if np.isfinite(c) and r.extra_trips_season > 0 else 'brak efektu'} | {'opłaca się' if ok else 'nie opłaca się'} |")
    w(f"\n**Wniosek.** Pierwsze auta ratują najwięcej klientów, bo jadą do najbardziej pustych stacji. Każde następne "
      f"wyrównuje już drobne braki, a kosztuje tyle samo (malejące korzyści, hipoteza H3). "
      + (f"Opłacalne są {aut(trucks_ok)} – kolejne to strata. " if trucks_ok else
         "Przy tej wartości przejazdu żadne auto nie zwraca się samo – flota jest kosztem jakości, nie inwestycją. ")
      + "Jeśli miasto chce mniej pustych stacji, niż wynika z rachunku, musi to zapisać w umowie (kara za pustą stację) – "
        "inaczej operatorowi nie opłaca się dokładać aut.\n")

    # ------------------------------------------------------------------ 4
    w("## 4. Decyzja: nowe stacje – Wilanów czy luki w gęstej zabudowie\n")
    w("![Mapa kandydatów](nowe_stacje_mapa.png)\n")
    w(f"Lokalizacje wybiera model popytu z otoczenia stacji (hipoteza H6: mieszkańcy, biura, lokale, uczelnie, metro, "
      f"drogi rowerowe; walidacja krzyżowa R² = {num(R['h6']['cv_r2'], 2)} na {R['h6']['n']} stacjach). Kandydaci leżą "
      f"≥ 500 m od istniejącej stacji – bliżej nowa stacja głównie zabiera klientów sąsiadom. Ostrożnie zakładamy, "
      f"że 35% wypożyczeń nowej stacji to klienci przejęci od stacji w promieniu 1 km. Symulacja dokłada stacje do "
      f"sieci (przy flocie „{R['station_base']}”, która obsługuje też nowe stacje) i liczy, ile przejazdów naprawdę przybywa.\n")
    w(f"**Próg opłacalności:** jedna stacja (stojaki {zl(a.station_capex)}, {num(a.bikes_per_new_station)} rowerów po "
      f"{zl(a.bike_capex)}, teren, utrzymanie) kosztuje ok. {tys(be['station_cost_year'])} rocznie, więc musi dać "
      f"**≥ {num(be['station_trips_day'])} nowych przejazdów dziennie**.\n")
    w("| Wariant | Nowych przejazdów / doba (cała sieć) | Wypożyczeń na nowych stacjach / doba | Koszt roczny | Inwestycja | Koszt dodatkowego przejazdu | NPV 5 lat (miasto) |\n|---|---|---|---|---|---|---|")
    for r in (wil, best, bikes):
        w(f"| {r['label']} | {num(r['d_rentals_day'])} ± {num(r['d_rentals_ci'])} | {num(r.get('rentals_new_stations', np.nan))} | "
          f"{tys(r['extra_cost_year'])} | {tys(r['capex'])} | {zl(r['cost_per_extra_trip'], 2)} | **{zl(r['npv_city'])}** |")
    w("")
    w("**Teren: pas drogowy, dzierżawa czy zakup?** 4 stacje w Wilanowie, różne sposoby pozyskania gruntu:\n")
    w("| Teren | Koszt terenu / rok | Wydatek na start | NPV 4 stacji |\n|---|---|---|---|")
    for o in R["land_options"]:
        w(f"| {o['option']} | {zl(o['land_year'])} | {zl(o['upfront'])} | {zl(o['npv'])} |")
    w(f"\nCzynsz za 100 m² to mały ułamek kosztu (stojaki i rowery to {tys(4 * (a.station_capex + a.bikes_per_new_station * a.bike_capex))}). "
      f"Zakup jest inny: skrawka 25 m² nikt nie sprzeda, a działka budowlana w Wilanowie to zwykle ok. 1 000 m² "
      f"(np. oferta 1 006 m² na otodom). Nawet jeśli po 5 latach sprzedamy ją za tyle samo, tracimy procent od "
      f"zamrożonego kapitału. **Rekomendujemy pas drogowy** (bez transakcji na gruncie, najszybciej), a o lokalizacji "
      f"decyduje popyt.\n")
    w(f"Przy pasie drogowym i dzierżawie za 1 000 zł/m² koszt terenu wychodzi przypadkiem taki sam: 1 000 zł × "
      f"{num(100 * a.land_yield)}% = {num(a.land_price_m2 * a.land_yield)} zł/m² rocznie, tyle co przyjęta opłata za pas.\n")
    better = "stacje w lukach gęstej zabudowy" if best["npv_city"] > wil["npv_city"] else "stacje w Wilanowie"
    w(f"**Wniosek.** W Wilanowie zabudowa jest rozproszona, a metro daleko: prognoza ok. "
      f"{num(np.mean([c['demand_per_day'] for c in R['candidates_wilanow']]))} wypożyczeń na stację dziennie. "
      f"Kandydaci w lukach sieci ({', '.join(sorted({c['district'] for c in R['candidates_best']}))}) mają prognozę ok. "
      f"{num(np.mean([c['demand_per_day'] for c in R['candidates_best']]))}. Lepszy wynik dają **{better}**. "
      + ("Żaden wariant nie przekracza progu opłacalności – **nowe stacje warto stawiać jako element polityki miejskiej "
         "(dostępność dzielnicy), a nie jako inwestycję**, albo przy niższym koszcie stacji (wykres wrażliwości)."
         if max(wil["npv_city"], best["npv_city"]) < 0 else
         ("Wynik jest na granicy progu, więc **rozbudowę zaczynamy pilotażowo od luk w gęstej zabudowie** i po sezonie "
          "sprawdzamy rzeczywistą liczbę wypożyczeń." if "granicy" in station_verdict(best) else
          "Rozbudowę zaczynamy od lokalizacji o dodatnim NPV.")) + "\n")
    w(f"**Więcej rowerów:** +300 rowerów daje {_times(round(bikes['d_rentals_day']), 'przejazd', 'przejazdy', 'przejazdów')} więcej dziennie, a dodatkowy przejazd "
      f"kosztuje wtedy {zl(bikes['cost_per_extra_trip'], 2)} – "
      f"{'drożej' if bikes['cost_per_extra_trip'] > value_trip else 'taniej'} niż dziś. "
      + ("Brakuje nie tyle rowerów, ile rowerów we właściwym miejscu – to zadanie dla algorytmu, nie dla zakupów.\n"
         if bikes['cost_per_extra_trip'] > value_trip else "Dokupienie rowerów jest opłacalne.\n"))
    w("![Wrażliwość: Wilanów](tornado_wilanow.png)\n")

    # ------------------------------------------------------------------ 5
    w("## 5. Gdzie klienci sami pokazują, że brakuje stacji\n")
    w("Rowery zostawiane poza stacją (opłata 15 zł) daleko od najbliższej stacji to klienci, dla których stacji nie ma. "
      "Najczęstsze miejsca (po wykluczeniu magazynu operatora przy ul. Staniewickiej):\n")
    w("| Dzielnica | Zdarzeń / dobę | Do najbliższej stacji | Współrzędne |\n|---|---|---|---|")
    for h in R["hotspots"][:8]:
        w(f"| {h['district']} | {num(h['per_day'], 1)} | {num(h['dist_station_m'])} m | {h['lat']:.4f}, {h['lon']:.4f} |")
    w("\nSygnał jest słaby (pojedyncze zdarzenia dziennie), ale darmowy – spływa z publicznego feedu i może co miesiąc "
      "zasilać listę kandydatów do symulacji.\n")

    # ------------------------------------------------------------------ 6
    w("## 6. Jak pewne są te liczby\n")
    w(f"- **Symulacja:** {runs_txt} na wariant, te same losowania klientów we wszystkich wariantach; ± w tabelach to "
      f"przedział 95%. Model przewiduje zapełnienie stacji lepiej niż prosty punkt odniesienia (walidacja na dniach, "
      f"których nie widział przy kalibracji).")
    w("- **Wrażliwość:** wykresy tornado pokazują, które założenie mogłoby zmienić decyzję.\n")
    w("![Wrażliwość: flota](tornado_flota.png)\n")
    w("- **Ograniczenia:** dane tylko z jesieni (latem popyt wyższy – wyniki dla stacji są ostrożne); relokacje widoczne "
      "od 4 rowerów; brak tożsamości klientów; koszty budowy stacji i wartość obecnej umowy to szacunki z widełkami "
      "(załącznik). Model wypożycza w tych dniach średnio ok. 15% więcej niż w rzeczywistości (najbardziej w weekendy – "
      "pod koniec sezonu popyt spada szybciej, niż tłumaczy pogoda), więc **bezwzględne** liczby utraconych klientów są "
      "raczej zawyżone. Decyzje opieramy na **różnicach** między wariantami, liczonych na tych samych klientach.\n")

    # ------------------------------------------------------------------ 7
    w("## 7. Produkt: jak to sprzedać\n")
    w("**Symulator decyzji dla miejskich systemów rowerowych** – cyfrowy bliźniak systemu zbudowany wyłącznie z publicznego "
      "feedu GBFS (bez współpracy operatora):\n")
    w("- **Operator (Nextbike i inni):** moduł dyspozytora planujący kursy aut co 5 minut. Argument: "
      + (f"ok. {mln(ch['savings_year'])} oszczędności na sezon w Warszawie" if ch is not None else "lepsza obsługa tą samą flotą")
      + "; rozliczenie jako udział w oszczędności (np. 20%).")
    w("- **Miasto (ZDM, zarządy transportu):** ocena wniosków o nowe stacje przed wydaniem pieniędzy (próg "
      f"≥ {num(be['station_trips_day'])} przejazdów/dobę), miesięczny raport „gdzie brakuje stacji i rowerów”, argumenty do "
      "negocjacji kontraktu (koszt przejazdu, kary za puste stacje).")
    w("- **Skala:** w formacie GBFS publikowane są setki systemów na świecie – ten sam kod zbiera dane i buduje model "
      "dla innego miasta w kilka tygodni.\n")

    # ------------------------------------------------------------------ zalacznik
    w("## Załącznik: założenia ekonomiczne\n")
    w("| Założenie | Bazowo | Zakres | Źródło |\n|---|---|---|---|")
    for k, p in PARAMS.items():
        fmt = (lambda v: num(v, 2)) if p.base < 10 else num
        w(f"| `{k}` | {fmt(p.base)} {p.unit} | {fmt(p.low)}–{fmt(p.high)} | {p.source} |")
    w(f"\nSezon: {num(100 * WORKDAY_SHARE)}% dni roboczych. Cennik: veturilo.waw.pl/cennik (od 30.10.2023).")
    return "\n".join(L) + "\n"
