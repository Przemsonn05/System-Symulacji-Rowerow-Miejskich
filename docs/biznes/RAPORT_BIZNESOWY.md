# Veturilo w liczbach: co symulacja mówi o pieniądzach

*Analiza biznesowa projektu. Dane: 38 pełnych dób sezonu 2026 (23.10–30.11), 261 318 przejazdów. Symulacja: każdy wariant to 6 dni × 3 powtórzenia (dni walidacyjne, których model nie widział przy kalibracji). Wszystkie warianty dostają tych samych klientów (wspólne liczby losowe), więc różnice wynikają z decyzji, a nie z losowania. Odtworzenie: `python -m src.business`.*

## Streszczenie dla zarządu

1. **Klient prawie nie płaci – płaci miasto.** 83% przejazdów mieści się w darmowych 20 minutach, średni przejazd daje **0,61 zł** z opłat, a miasto płaci operatorowi ok. **6,08 zł netto za przejazd**. Opłaty pokrywają ok. 10% kosztu systemu. Każdą decyzję mierzymy więc jednym pytaniem: **ile kosztuje jeden dodatkowy przejazd** i czy to mniej niż 6,70 zł (kontrakt + opłata), które przejazd jest wart dziś.
2. **Lepsza obsługa i 1,76 mln zł mniej na sezon.** Strategia „progowa” z flotą liczącą **2 auta** traci 308 klientów na dobę zamiast 385 (o 20% mniej) przy ok. 10 autach operatora dziś – po koszcie wdrożenia oprogramowania. Wynik jest odporny: wygrywa nawet z operatorem dwa razy skuteczniejszym, niż widzimy w danych.
3. **Auto relokacyjne kosztuje ok. 291 tys. zł na sezon** (2 kierowców + leasing + paliwo). Zwraca się dopiero, gdy uratuje **≥ 158 przejazdów dziennie**. Przy strategii „progowa” nie spełnia go żadne auto: flota to koszt utrzymania jakości z umowy, nie inwestycja. Dlatego właściwe pytanie brzmi: jak osiągnąć wymaganą jakość najmniejszą liczbą aut (punkt 2).
4. **Nowa stacja zwraca się, gdy da ≥ 12 nowych przejazdów dziennie.** Stacja w Wilanowie daje ok. 8 → 4 stacje: NPV **−124 799 zł** w 5 lat (nie opłaca się). Stacja w luce gęstej zabudowy daje ok. 13 → NPV **27 638 zł** (opłaca się, ale na granicy). Ta sama kwota, różnica 152 tys. zł.
5. **Teren to nie problem, problemem jest popyt.** 4 stacje zajmują 100 m²; nawet dzierżawa w Starym Wilanowie pogarsza NPV tylko o 88 tys. zł. Kupno działek to zły pomysł: małych skrawków nikt nie sprzedaje, a 4 działki budowlane zamrażają 4,00 mln zł i obniżają NPV o 986 tys. zł. Stawiamy stacje w pasie drogowym, a o lokalizacji decyduje liczba klientów.

## 1. Jak zarabia system rowerowy (unit economics)

| Wskaźnik | Wartość | Skąd |
|---|---|---|
| Przejazdów na dobę (jesień) | 6 877 | nasze dane, 38 dób |
| Przejazdy płatne (> 20 min) | 17,1% | cennik Veturilo 3.0 × czasy przejazdów |
| Przychód z opłat na przejazd | 0,61 zł (e-rower 1,27 zł, zwykły 0,44 zł) | jw. |
| Przychód z opłat na dobę | 4 208 zł | jw. |
| Koszt kontraktu na przejazd | 6,08 zł netto | kontrakt ok. 14,15 mln zł brutto / sezon (założenie) |
| Flota operatora | ok. 9 aut naraz, 57 kursów i 279 przewiezionych rowerów dziennie | nasze dane (przewozy ≥ 4 rowerów) |
| Koszt floty relokacyjnej (10 aut) | 2,40 mln zł / sezon | założenia kosztowe (załącznik) |
| Utraceni klienci dziś (model) | 385 na dobę (5,4% chętnych) | symulacja |
| Utraceni klienci bez żadnego rozwożenia | 433 na dobę | symulacja |

**Wniosek.** E-rowery to 20% przejazdów, ale 43% przychodu z opłat – to jedyny segment, w którym cennik realnie zarabia. Dla operatora największą dźwignią jest koszt obsługi (auta i kierowcy to ok. 21% wartości kontraktu), dla miasta – ile przejazdów kupuje za każdą złotówkę kontraktu.

## 2. Decyzja: ile aut i jaki algorytm rozwożenia rowerów

![Utraceni klienci a liczba aut](flota_utraceni.png)

![Koszt a jakość](flota_koszt_jakosc.png)

| Wariant | Utraceni klienci / doba | Koszt floty / sezon | Oszczędność vs dziś / sezon |
|---|---|---|---|
| operator dziś (odtworzenie) | 385 | 2,40 mln zł | – |
| bez rozwożenia | 433 | 0,00 mln zł | 2,40 mln zł |
| reguła operatora, 1 auto | 375 | 0,35 mln zł | 2,05 mln zł |
| reguła operatora, 2 auta | 342 | 0,64 mln zł | 1,77 mln zł |
| reguła operatora, 3 auta | 337 | 0,93 mln zł | 1,48 mln zł |
| reguła operatora, 4 auta | 340 | 1,21 mln zł | 1,19 mln zł |
| reguła operatora, 6 aut | 338 | 1,78 mln zł | 0,62 mln zł |
| predykcyjna, 1 auto | 364 | 0,36 mln zł | 2,05 mln zł |
| predykcyjna, 2 auta | 323 | 0,65 mln zł | 1,76 mln zł |
| predykcyjna, 3 auta | 322 | 0,94 mln zł | 1,47 mln zł |
| predykcyjna, 4 auta | 314 | 1,23 mln zł | 1,17 mln zł |
| predykcyjna, 6 aut | 313 | 1,81 mln zł | 0,59 mln zł |
| pole ciśnienia, 1 auto | 394 | 0,36 mln zł | 2,04 mln zł |
| pole ciśnienia, 2 auta | 392 | 0,66 mln zł | 1,74 mln zł |
| pole ciśnienia, 3 auta | 398 | 0,96 mln zł | 1,45 mln zł |
| pole ciśnienia, 4 auta | 400 | 1,26 mln zł | 1,15 mln zł |
| pole ciśnienia, 6 aut | 404 | 1,85 mln zł | 0,55 mln zł |
| progowa, 1 auto | 373 | 0,36 mln zł | 2,05 mln zł |
| progowa, 2 auta | 308 | 0,65 mln zł | 1,76 mln zł |
| progowa, 3 auta | 257 | 0,94 mln zł | 1,47 mln zł |
| progowa, 4 auta | 214 | 1,23 mln zł | 1,17 mln zł |
| progowa, 6 aut | 153 | 1,82 mln zł | 0,58 mln zł |

**Trzy warianty do wyboru** (każdy z algorytmem dyspozytora zamiast ręcznego planowania):

| Wariant | Strategia i flota | Utraceni / doba | Zmiana vs dziś | Oszczędność / sezon | Ryzyko |
|---|---|---|---|---|---|
| Oszczędny | predykcyjna, 1 auto | 364 | −5% | 2,05 mln zł | opiera się na odtworzeniu operatora, które go zaniża – ryzykowny |
| **Rekomendowany** | progowa, 2 auta | 308 | −20% | 1,76 mln zł | lepszy nawet od operatora 2× skuteczniejszego niż w danych |
| Jakościowy | progowa, 6 aut | 153 | −60% | 0,58 mln zł | najmniej utraconych klientów, najmniejsza oszczędność |

**Rekomendacja.** Zastąpić ręczne planowanie kursów strategią „progowa” i zostawić w relokacji **2 auta**. Klienci zyskują (308 zamiast 385 utraconych na dobę), a koszt spada o **1,76 mln zł na sezon**, ok. 8,79 mln zł w okresie umowy. Dlaczego nie wariant „oszczędny”? Odtworzenie operatora w modelu ratuje tylko 48 klientów na dobę względem braku rozwożenia, bo nie widzimy jego małych przewozów. Dlatego wymagamy, żeby rekomendacja była lepsza od operatora dwa razy skuteczniejszego (≤ 336 utraconych na dobę). Zwolnione auta i kierowców operator może przesunąć do serwisu i wymiany baterii e-rowerów.

**Dlaczego algorytm wygrywa z większą flotą?** Operator dowozi rowery po fakcie (mediana ok. 50 min po opróżnieniu stacji) i głównie nocą oraz przed południem. Algorytm co 5 minut sprawdza sygnały stacji i wysyła najbliższe wolne auto (przetarg między autami), więc mniej aut robi więcej przydatnych kursów. **Nie każdy algorytm działa:** „pole ciśnienia” przy większej flocie nie poprawia obsługi – wybór algorytmu jest ważniejszy niż liczba aut.

**Zastrzeżenie.** W danych widzimy tylko przewozy ≥ 4 rowerów, a auta operatora wykonują też serwis. Dlatego oszczędność to górne oszacowanie; decyzję potwierdza pilotaż w jednej dzielnicy (3 miesiące).

## 3. Decyzja: czy kupić (wyleasingować) kolejne auto

Auto relokacyjne kosztuje ok. **291 tys. zł na sezon** (leasing 3 300 zł/mies., 2 kierowców po 10 200 zł/mies., ok. 286 km dziennie). Opłaca się, jeśli uratuje co najmniej **158 przejazdów dziennie** (koszt auta / wartość przejazdu 6,70 zł).

Strategia „progowa”, kolejne auta:

| Aut | Utraceni / doba | Uratowane przejazdy / sezon (vs auto mniej) | Dodatkowy koszt / sezon | Koszt uratowanego przejazdu | Werdykt |
|---|---|---|---|---|---|
| 0 (bez rozwożenia) | 433 | – | – | – | punkt odniesienia |
| 1 | 373 | 16 297 | 355 tys. zł | 21,81 zł | nie opłaca się |
| 2 | 308 | 17 672 | 291 tys. zł | 16,45 zł | nie opłaca się |
| 3 | 257 | 14 257 | 292 tys. zł | 20,49 zł | nie opłaca się |
| 4 | 214 | 11 622 | 293 tys. zł | 25,20 zł | nie opłaca się |
| 6 | 153 | 17 190 | 590 tys. zł | 34,33 zł | nie opłaca się |

**Wniosek.** Pierwsze auta ratują najwięcej klientów, bo jadą do najbardziej pustych stacji. Każde następne wyrównuje już drobne braki, a kosztuje tyle samo (malejące korzyści, hipoteza H3). Przy tej wartości przejazdu żadne auto nie zwraca się samo – flota jest kosztem jakości, nie inwestycją. Jeśli miasto chce mniej pustych stacji, niż wynika z rachunku, musi to zapisać w umowie (kara za pustą stację) – inaczej operatorowi nie opłaca się dokładać aut.

## 4. Decyzja: nowe stacje – Wilanów czy luki w gęstej zabudowie

![Mapa kandydatów](nowe_stacje_mapa.png)

Lokalizacje wybiera model popytu z otoczenia stacji (hipoteza H6: mieszkańcy, biura, lokale, uczelnie, metro, drogi rowerowe; walidacja krzyżowa R² = 0,49 na 343 stacjach). Kandydaci leżą ≥ 500 m od istniejącej stacji – bliżej nowa stacja głównie zabiera klientów sąsiadom. Ostrożnie zakładamy, że 35% wypożyczeń nowej stacji to klienci przejęci od stacji w promieniu 1 km. Symulacja dokłada stacje do sieci (przy flocie „progowa, 3 auta”, która obsługuje też nowe stacje) i liczy, ile przejazdów naprawdę przybywa.

**Próg opłacalności:** jedna stacja (stojaki 35 000 zł, 8 rowerów po 3 500 zł, teren, utrzymanie) kosztuje ok. 22 tys. zł rocznie, więc musi dać **≥ 12 nowych przejazdów dziennie**.

| Wariant | Nowych przejazdów / doba (cała sieć) | Wypożyczeń na nowych stacjach / doba | Koszt roczny | Inwestycja | Koszt dodatkowego przejazdu | NPV 5 lat (miasto) |
|---|---|---|---|---|---|---|
| 4 nowe stacje: Wilanów | 33 ± 7 | 38 | 90 tys. zł | 252 tys. zł | 9,99 zł | **−124 799 zł** |
| 4 nowe stacje: luki w gęstej zabudowie | 52 ± 8 | 90 | 90 tys. zł | 252 tys. zł | 6,24 zł | **27 638 zł** |
| +300 rowerów | 74 ± 12 | – | 294 tys. zł | 1 050 tys. zł | 14,45 zł | **−665 230 zł** |

**Teren: pas drogowy, dzierżawa czy zakup?** 4 stacje w Wilanowie, różne sposoby pozyskania gruntu:

| Teren | Koszt terenu / rok | Wydatek na start | NPV 4 stacji |
|---|---|---|---|
| pas drogowy (opłata miejska) | 6 000 zł | 0 zł | −124 799 zł |
| dzierżawa, Wilanów (ok. 1 000 zł/m²) | 6 000 zł | 0 zł | −124 799 zł |
| dzierżawa, Stary Wilanów (ok. 4 500 zł/m²) | 27 000 zł | 0 zł | −213 259 zł |
| zakup działki ok. 1 000 m² na stację, Wilanów (ok. 1 000 zł/m²) | 0 zł | 4 000 000 zł | −1 110 492 zł |

Czynsz za 100 m² to mały ułamek kosztu (stojaki i rowery to 252 tys. zł). Zakup jest inny: skrawka 25 m² nikt nie sprzeda, a działka budowlana w Wilanowie to zwykle ok. 1 000 m² (np. oferta 1 006 m² na otodom). Nawet jeśli po 5 latach sprzedamy ją za tyle samo, tracimy procent od zamrożonego kapitału. **Rekomendujemy pas drogowy** (bez transakcji na gruncie, najszybciej), a o lokalizacji decyduje popyt.

Przy pasie drogowym i dzierżawie za 1 000 zł/m² koszt terenu wychodzi przypadkiem taki sam: 1 000 zł × 6% = 60 zł/m² rocznie, tyle co przyjęta opłata za pas.

**Wniosek.** W Wilanowie zabudowa jest rozproszona, a metro daleko: prognoza ok. 10 wypożyczeń na stację dziennie. Kandydaci w lukach sieci (Bielany, Praga-Południe, Praga-Północ, Żoliborz) mają prognozę ok. 29. Lepszy wynik dają **stacje w lukach gęstej zabudowy**. Wynik jest na granicy progu, więc **rozbudowę zaczynamy pilotażowo od luk w gęstej zabudowie** i po sezonie sprawdzamy rzeczywistą liczbę wypożyczeń.

**Więcej rowerów:** +300 rowerów daje 74 przejazdy więcej dziennie, a dodatkowy przejazd kosztuje wtedy 14,45 zł – drożej niż dziś. Brakuje nie tyle rowerów, ile rowerów we właściwym miejscu – to zadanie dla algorytmu, nie dla zakupów.

![Wrażliwość: Wilanów](tornado_wilanow.png)

## 5. Gdzie klienci sami pokazują, że brakuje stacji

Rowery zostawiane poza stacją (opłata 15 zł) daleko od najbliższej stacji to klienci, dla których stacji nie ma. Najczęstsze miejsca (po wykluczeniu magazynu operatora przy ul. Staniewickiej):

| Dzielnica | Zdarzeń / dobę | Do najbliższej stacji | Współrzędne |
|---|---|---|---|
| Śródmieście | 0,9 | 506 m | 52.2176, 21.0331 |
| Wola | 0,9 | 429 m | 52.2381, 20.9787 |
| Śródmieście | 0,8 | 591 m | 52.2171, 21.0377 |
| Praga-Południe | 0,6 | 487 m | 52.2363, 21.0878 |
| Śródmieście | 0,5 | 445 m | 52.2314, 21.0413 |
| Wola | 0,5 | 378 m | 52.2401, 20.9753 |
| Praga-Północ | 0,5 | 1 003 m | 52.2807, 21.0112 |
| Śródmieście | 0,5 | 604 m | 52.2215, 21.0440 |

Sygnał jest słaby (pojedyncze zdarzenia dziennie), ale darmowy – spływa z publicznego feedu i może co miesiąc zasilać listę kandydatów do symulacji.

## 6. Jak pewne są te liczby

- **Symulacja:** 6 dni × 3 powtórzenia na wariant, te same losowania klientów we wszystkich wariantach; ± w tabelach to przedział 95%. Model przewiduje zapełnienie stacji lepiej niż prosty punkt odniesienia (walidacja na dniach, których nie widział przy kalibracji).
- **Wrażliwość:** wykresy tornado pokazują, które założenie mogłoby zmienić decyzję.

![Wrażliwość: flota](tornado_flota.png)

- **Ograniczenia:** dane tylko z jesieni (latem popyt wyższy – wyniki dla stacji są ostrożne); relokacje widoczne od 4 rowerów; brak tożsamości klientów; koszty budowy stacji i wartość obecnej umowy to szacunki z widełkami (załącznik). Model wypożycza w tych dniach średnio ok. 15% więcej niż w rzeczywistości (najbardziej w weekendy – pod koniec sezonu popyt spada szybciej, niż tłumaczy pogoda), więc **bezwzględne** liczby utraconych klientów są raczej zawyżone. Decyzje opieramy na **różnicach** między wariantami, liczonych na tych samych klientach.

## 7. Produkt: jak to sprzedać

**Symulator decyzji dla miejskich systemów rowerowych** – cyfrowy bliźniak systemu zbudowany wyłącznie z publicznego feedu GBFS (bez współpracy operatora):

- **Operator (Nextbike i inni):** moduł dyspozytora planujący kursy aut co 5 minut. Argument: ok. 1,76 mln zł oszczędności na sezon w Warszawie; rozliczenie jako udział w oszczędności (np. 20%).
- **Miasto (ZDM, zarządy transportu):** ocena wniosków o nowe stacje przed wydaniem pieniędzy (próg ≥ 12 przejazdów/dobę), miesięczny raport „gdzie brakuje stacji i rowerów”, argumenty do negocjacji kontraktu (koszt przejazdu, kary za puste stacje).
- **Skala:** w formacie GBFS publikowane są setki systemów na świecie – ten sam kod zbiera dane i buduje model dla innego miasta w kilka tygodni.

## Załącznik: założenia ekonomiczne

| Założenie | Bazowo | Zakres | Źródło |
|---|---|---|---|
| `contract_per_season` | 14 150 000 zl brutto / sezon | 12 000 000–20 000 000 | Oferta Nextbike Polska na Veturilo 2021: 14,15 mln zl brutto (money.pl, 2021). Wartosc umowy Veturilo 3.0 (2023-2028) nie jest publiczna w znalezionych zrodlach - przyjmujemy rzad wielkosci. |
| `season_days` | 275 dni | 245–275 | Sezon 1.03-30.11 (Veturilo 3.0); low = krotszy sezon. |
| `season_level` | 1,00 x poziom jesienny | 0,90–1,60 | Nasze dane sa z jesieni (23.10-30.11). Latem jezdzi sie wiecej (szacunek); base = ostroznie, jak jesienia. |
| `value_of_time` | 25 zl / h | 15–40 | Wartosc czasu w podrozy: rzad wielkosci z wytycznych CBA (CUPT, Niebieska Ksiega); publikacja PAN podaje 24,29 zl/h. Szacunek. |
| `lost_trip_substitute_min` | 15 min | 8–25 | Klient, ktory odchodzi z niczym, traci czas na inny srodek transportu (czekanie na autobus, spacer). Szacunek. |
| `churn_per_lost_trip` | 0,02 udzial | 0,00–0,05 | Prawdopodobienstwo, ze klient po pustej stacji przestaje korzystac z systemu na reszte sezonu. Szacunek (literatura: 'service failure' w bike sharing). |
| `trips_per_active_user_season` | 40 przejazdy | 20–80 | Ile przejazdow w sezonie robi aktywny klient. Szacunek. |
| `van_lease_month` | 3 300 zl netto / mies. | 2 600–4 200 | Leasing Iveco Daily 3,5 t: oferty 2100-3250 zl netto/mies. (autocentrum.pl, otomoto.pl, 2025/2026) + zabudowa/przyczepa na ok. 20 rowerow (szacunek). |
| `driver_cost_month` | 10 200 zl / mies. / etat | 8 400–12 600 | Kierowca dostawczego: mediana 7 750 zl brutto (wynagrodzenia.pl), Warszawa 7-10 tys. zl brutto (pracuj.pl) + ok. 20% kosztow pracodawcy. |
| `drivers_per_van` | 2,00 etaty | 1,50–2,00 | Operator pracuje ok. 13 h na dobe (operator_shifts) -> 2 zmiany. |
| `fuel_per_km` | 0,85 zl / km | 0,70–1,10 | 12 l/100 km x ok. 6,5-7 zl/l (szacunek). |
| `station_capex` | 35 000 zl netto | 15 000–80 000 | Stacja Veturilo 3.0 to glownie stojaki + oznakowanie + prace ziemne (czesc stacji jest wirtualna). Publicznych cen jednostkowych brak - szacunek z przetargow (Torun 2013: 10 stacji + 70 rowerow za 780 tys. zl). |
| `bike_capex` | 3 500 zl netto / rower | 2 500–5 000 | Rower miejski klasy Nextbike (szacunek). |
| `bikes_per_new_station` | 8,00 rowery | 6,00–12,00 | Jak mediana malych stacji w danych. |
| `station_area_m2` | 25 m2 | 15–40 | Stojaki na 10-12 rowerow + strefa manewru. |
| `road_lane_fee_m2_year` | 60 zl / m2 / rok | 0–150 | Oplata za zajecie pasa drogowego (Uchwala XXXI/666/2004 Rady m.st. Warszawy z pozn. zm.); stawka dla urzadzen jest roczna. Dokladnej kwoty nie potwierdzilismy; low = zwolnienie dla systemu miejskiego. |
| `land_price_m2` | 1 000 zl / m2 | 700–4 500 | Grunt w Wilanowie: oferty 705-1 400 zl/m2 (duze dzialki), do 5 900 zl/m2 w Starym Wilanowie (otodom.pl, domiporta.pl, 2025). |
| `land_yield` | 0,06 rocznie | 0,04–0,08 | Czynsz dzierzawny jako % wartosci gruntu (typowa stopa zwrotu z gruntu, szacunek). |
| `station_opex_year` | 6 000 zl / rok | 3 000–12 000 | Serwis, sprzatanie, odsniezanie, ubezpieczenie stacji (szacunek). |
| `discount_rate` | 0,06 rocznie | 0,04–0,09 | Stopa dyskontowa dla projektu publicznego (szacunek). |
| `horizon_years` | 5,00 lat | 3,00–8,00 | Okres umowy Veturilo 3.0 (2023-2028). |
| `software_capex` | 150 000 zl | 80 000–300 000 | Wdrozenie algorytmu dyspozytora w systemie operatora (ok. 6-12 osobomiesiecy). Szacunek. |
| `software_opex_year` | 30 000 zl / rok | 15 000–60 000 | Utrzymanie i serwery (szacunek). |

Sezon: 71% dni roboczych. Cennik: veturilo.waw.pl/cennik (od 30.10.2023).
