# Symulator decyzji dla Veturilo – raport końcowy

**Projekt:** symulacja systemów dyskretnych – agentowa symulacja roweru miejskiego Veturilo (Warszawa).
**Zespół:** Osoba 1, Osoba 2, Osoba 3 (podział pracy w punkcie 6).
**Dane:** 38 pełnych dób sezonu 2026 (23.10–30.11), 261 318 przejazdów, 343 stacje.

> **W jednym zdaniu:** zbudowaliśmy cyfrowego bliźniaka Veturilo z publicznych danych i pokazujemy, że
> **algorytm rozwożenia rowerów z 2 autami obsługuje klientów lepiej niż dzisiejsze ok. 10 aut, oszczędzając
> ok. 1,8 mln zł na sezon**, a 4 nowe stacje w Wilanowie **tracą 125 tys. zł** – te same pieniądze w lukach gęstej
> zabudowy zarabiają.

Spis treści: [Część I – projekt i model (ok. 30%)](#część-i--projekt-i-model) ·
[Część II – zastosowanie biznesowe (ok. 70%)](#część-ii--zastosowanie-biznesowe) ·
[Pełna analiza biznesowa z tabelami](docs/biznes/RAPORT_BIZNESOWY.md)

---

## Część I – projekt i model

### 1. Wprowadzenie: jaki problem rozwiązujemy

Veturilo to ok. 340 stacji i kilka tysięcy przejazdów dziennie. Rowery same „spływają” tam, gdzie ludzie jadą
(rano do centrum, wieczorem na osiedla), więc część stacji pustoszeje. Klient przy pustej stacji idzie do sąsiedniej
albo **rezygnuje**. Operator (Nextbike) przewozi rowery ciężarówkami, a miasto płaci mu za cały system ok. 14 mln zł
brutto na sezon.

Zarząd miasta i operatora zadaje pytania, na które nie da się odpowiedzieć eksperymentem na żywym systemie:
ile aut potrzeba, jak nimi kierować, gdzie postawić nowe stacje, czy opłaca się dokupić rowery lub grunt.
**Symulacja pozwala sprawdzić każdą decyzję przed wydaniem pieniędzy.**

### 2. Opis projektu: od danych do decyzji

```
feed GBFS co 5 min ─► dane (przejazdy, stany stacji, relokacje, pogoda, mapa OSM)
      │
      ▼
modele z danych: popyt (gdzie i kiedy ktoś chce rower), cel podróży, czas jazdy, reguła operatora
      │
      ▼
symulacja agentowa (SimPy): klienci, stacje, ciężarówki, dyspozytor  ──►  wizualizacja 3D (Unity)
      │
      ▼
metryki (emergencja, walidacja)  +  ekonomia (zł, NPV, próg opłacalności)  ──►  rekomendacje
```

- **Dane** zbieramy sami (GitHub Actions co 5 min, publiczny feed GBFS Nextbike) – bez współpracy z operatorem.
  Z kolejnych zdjęć stanu stacji odtwarzamy przejazdy (rower znika z jednej stacji i pojawia się na innej) oraz
  przewozy operatora (≥ 4 rowery naraz).
- **Mapa:** sieć dróg z OpenStreetMap daje prawdziwe odległości rowerowe i samochodowe między stacjami (graf ulic).

### 3. Model: agenci, graf, zdarzenia dyskretne

| Agent | Co robi | Skąd parametry |
|---|---|---|
| **Klient** | pojawia się przy stacji (popyt zależny od godziny, dnia, temperatury i korków), wybiera cel (model grawitacyjny), jedzie (log-normalny czas). Przy pustej stacji idzie do sąsiedniej (do 0,83 km) albo rezygnuje; przy pełnej szuka miejsca obok. | regresja ujemna dwumianowa na 293 tys. obserwacji; model OD z poprawką Furnessa; kalibracja Optuna |
| **Stacja** | liczy rowery i wolne miejsca, wysyła sygnał „brakuje / nadmiar” z histerezą (żeby nie migać) | pojemności z danych |
| **Ciężarówka** | jeździ po grafie dróg, zabiera i dowozi rowery (do 20), pracuje w 2 zmianach | czasy przejazdu z OSM, korki z danych |
| **Dyspozytor** | co 5 min rozdziela zadania między auta przetargiem (Contract Net: każde auto zgłasza koszt dojazdu, wygrywa najtańsze) | 7 strategii do porównania |

**Strategie rozwożenia:** brak, odtworzenie operatora (dokładnie jego kursy z danych), reguła operatora (naśladuje
jego progi), progowa, nocna, predykcyjna (patrzy 60 min naprzód), pole ciśnienia (dyfuzja sygnałów po grafie stacji).

**Silnik:** symulacja zdarzeń dyskretnych w SimPy – zdarzenia to przyjście klienta, wypożyczenie, zwrot, przyjazd
ciężarówki, decyzja dyspozytora. Ten sam kod liczy metryki z danych i z symulacji, więc porównanie jest uczciwe.

**Kalibracja i walidacja.** Parametry zachowania klientów dobraliśmy na 23.10–15.11 (Optuna, 20 prób × 3 replikacje ×
24 dni), a sprawdziliśmy na dniach, których model nie widział (16–27.11, 20 replikacji):

| Miara (dni walidacyjne) | Model | Prosta prognoza „jak wczoraj” | Średnia historyczna |
|---|---|---|---|
| Błąd zapełnienia stacji (RMSE, rowery) | **3,46** | 4,55 | 4,36 |
| Zgodność, które stacje są często puste (korelacja) | 0,62 | – | – |

Model przewiduje stan stacji lepiej niż proste prognozy. Słabość: pod koniec sezonu popyt spada szybciej, niż
tłumaczy pogoda – model wypożycza w tych dniach średnio ok. 15% za dużo (najbardziej w weekendy). Dlatego
w części biznesowej opieramy się na **różnicach między wariantami** na tych samych klientach, a nie na liczbach
bezwzględnych.

### 4. Jak działa symulacja (krok po kroku)

1. Wczytujemy dzień: stacje i rowery o północy, pogodę i korki godzina po godzinie.
2. Co chwilę pojawia się klient (losowanie z modelu popytu). Jeśli są rowery – jedzie do celu; jeśli nie –
   idzie do sąsiedniej stacji albo odchodzi (to **utracony klient** – główna miara jakości).
3. Stacje zgłaszają braki i nadmiary; dyspozytor co 5 min rozdziela kursy między auta.
4. Po dobie liczymy: wypożyczenia, utraconych klientów, kilometry aut, czas pustych stacji.
5. Każdy wariant uruchamiamy na 6 dniach × 3 powtórzenia **z tymi samymi klientami** (wspólne liczby losowe), więc
   różnica między wariantami wynika z decyzji, a nie z losowania.

### 5. Co odkryliśmy w danych (hipotezy i emergencja)

| Hipoteza | Wynik |
|---|---|
| H1 pogoda | deszcz i zimno wyraźnie obniżają popyt (przy opadzie ok. 1,7 mm/h o ok. 67%; +5°C to ok. +54% chętnych) |
| H2 skupienie pustek | potwierdzona: Gini czasu pustek 0,66 – puste są ciągle te same stacje |
| A darmowe 20 min | potwierdzona: ludzie kończą jazdę tuż przed 20. minutą |
| B e-rowery | osobna grupa: dłuższe przejazdy; 20% przejazdów, 43% przychodu z opłat |
| C operator | nie nadąża: dowozi rowery średnio 50 min po opróżnieniu stacji, większość pustek kończą klienci |
| H3 strategie | lepszy algorytm zmniejsza liczbę utraconych klientów, a każde kolejne auto daje mniej (Część II) |
| H6 lokalizacja | popyt stacji przewidujemy z otoczenia (mieszkańcy, uczelnie, metro) – R² = 0,49 w walidacji krzyżowej |

**Emergencja** (zjawiska, których nikt nie zaprogramował), porównanie z danymi **z tego samego dnia** (17.11):

| Miara | Dane 17.11 | Model 17.11 | Co to znaczy |
|---|---|---|---|
| Skupienie pustek (Gini) | 0,91 | 0,86 | model odtwarza, że puste są ciągle te same stacje |
| Pustka: mediana / 90. centyl | 20 / 88 min | 30 / 97 min | podobny czas trwania |
| Chwile pustoszenia na dobę | 130 | 211 | model opróżnia stacje częściej (za wysoki popyt rano) |
| Fale pustek vs losowe rozmieszczenie | **1,44×** (p = 0,003) | 1,05× (p = 0,30) | w rzeczywistości sąsiednie stacje pustoszeją razem; model tego nie odtwarza |

Wniosek: fale pustek to realne zjawisko emergentne (wspólne przyczyny w okolicy – np. koniec zajęć, wyjście z metra),
którego model z niezależnymi klientami nie generuje. To kierunek rozwoju: klienci reagujący na wspólne zdarzenia
w okolicy. Szczegóły i modele zerowe: [docs/wyniki/emergencja.md](docs/wyniki/emergencja.md). Uwaga metodyczna:
miary z jednej doby porównujemy z danymi z tej samej doby – średnia z 38 dni (np. Moran I 0,59) nie jest
porównywalna z pojedynczym dniem (Moran I w danych 17.11: 0,19).

**Wizualizacja 3D (Unity):** miasto z OSM, stacje, rowery w ruchu, ciężarówki, fale pustek; podzielony ekran
„dane | model” i porównanie czterech strategii. Domyślnie jasny motyw pod rzutnik (`L` – jasny dzień o każdej
godzinie; `-ciemny` – stary wygląd).

### 6. Kto co robił

| Osoba | Zakres | Główne foldery |
|---|---|---|
| **Osoba 1** | zbieranie i przygotowanie danych, hipotezy H2/A/B/C, metryki emergencji, wizualizacja 3D, analiza biznesowa, koordynacja raportu | `collect.py`, `src/data/`, `src/metrics/`, `src/viz/`, `unity/`, `src/business/` |
| **Osoba 2** | modele popytu, celu podróży i czasu jazdy, agent-klient, kalibracja i walidacja, hipotezy H1/H4/H5a/H6 | `src/model/`, `src/agents/` (klient) |
| **Osoba 3** | silnik symulacji (SimPy), agenci stacja/ciężarówka/dyspozytor, strategie, weryfikacja, eksperymenty H3/H5b | `src/simulation/`, `src/agents/` |

### 7. Jak uruchomić

Python 3.12+, `pip install -r requirements.txt`; wizualizacja: `unity/Build/Veturilo.exe` (Unity 6000.0.85f1).

```powershell
./run_all.ps1 -Quick        # cały łańcuch w skrócie: testy → dane → modele → symulacja → metryki → biznes → 3D
python -m src.business      # sama analiza biznesowa (ok. 5 min na 4 rdzeniach) → docs/biznes/
python -m pytest            # testy (101)
```

---

## Część II – zastosowanie biznesowe

### 8. Jak zarabia system rowerowy

- **83% przejazdów jest darmowych** (do 20 min). Średni przejazd przynosi **0,61 zł** z opłat.
- Miasto płaci operatorowi ok. **6,08 zł netto za każdy przejazd** (kontrakt ok. 14,15 mln zł brutto na sezon).
  Opłaty klientów pokrywają ok. 10% kosztu systemu.
- Flota relokacyjna (ok. 10 aut, 2 zmiany kierowców) kosztuje ok. **2,4 mln zł na sezon – ok. 21% kontraktu**.

**Wniosek:** o wyniku nie decyduje cennik, tylko **koszt obsługi** i **ile przejazdów miasto kupuje za złotówkę**.
Dlatego każdą decyzję oceniamy jedną miarą: **ile kosztuje jeden dodatkowy przejazd** – i porównujemy z 6,70 zł,
ile przejazd jest wart dziś (kontrakt + opłata).

### 9. Decyzja 1: ile aut i jaki algorytm

![Utraceni klienci a liczba aut](docs/biznes/flota_utraceni.png)

| Wariant | Strategia i flota | Utraceni klienci / doba | vs dziś | Oszczędność / sezon |
|---|---|---|---|---|
| Dziś | operator, ok. 10 aut | 385 | – | – |
| Oszczędny (ryzykowny) | predykcyjna, 1 auto | 364 | −5% | 2,05 mln zł |
| **Rekomendowany** | **progowa, 2 auta** | **308** | **−20%** | **1,76 mln zł** |
| Jakościowy | progowa, 6 aut | 153 | −60% | 0,58 mln zł |

**Rekomendacja dla operatora:** zastąpić ręczne planowanie kursów algorytmem progowym i zostawić w relokacji
**2 auta**. Klienci tracą o 20% mniej, a koszt spada o **1,76 mln zł na sezon (ok. 8,8 mln zł w 5-letniej umowie)**.
2 auta z algorytmem przewożą tyle rowerów co dzisiejsza flota (ok. 230 dziennie), ale **we właściwe miejsca
i we właściwym czasie** – zamiast dowozić rowery 50 minut po opróżnieniu stacji.

**Dlaczego ufamy tej rekomendacji, a nie wariantowi „oszczędnemu”:**
- odtworzenie operatora w modelu zaniża jego skuteczność (nie widzimy przewozów < 4 rowerów), więc wymagamy, żeby
  rekomendacja była lepsza nawet od operatora **dwa razy skuteczniejszego** niż w danych – 2 auta progowe to spełniają;
- oszczędność zostaje dodatnia przy każdej zmianie założeń (od 1,39 do 2,11 mln zł; najbardziej zależy od płac
  kierowców);
- **nie każdy algorytm działa** – „pole ciśnienia” przy większej flocie nie poprawia obsługi. Wybór algorytmu jest
  ważniejszy niż liczba aut.

### 10. Decyzja 2: czy kupić (wyleasingować) kolejne auto

Jedno auto kosztuje ok. **291 tys. zł na sezon** (leasing ok. 3 300 zł/mies., 2 kierowców, paliwo). Żeby się zwróciło,
musi uratować **≥ 158 przejazdów dziennie**. Przy algorytmie progowym kolejne auta ratują ok. 30–65 przejazdów
dziennie, a każde następne coraz mniej:

| Aut | Utraceni / doba | Koszt uratowanego przejazdu |
|---|---|---|
| 1 | 373 | 21,81 zł |
| 2 | 308 | 16,45 zł |
| 3 | 257 | 20,49 zł |
| 4 | 214 | 25,20 zł |
| 6 | 153 | 34,33 zł |

**Wniosek:** żadne dodatkowe auto nie zwraca się samo (każde kosztuje 16–34 zł za uratowany przejazd przy wartości
6,70 zł). Flota to **koszt utrzymania jakości**, a nie inwestycja – właściwe pytanie brzmi: *jak osiągnąć
wymaganą jakość najmniejszą liczbą aut*. Jeśli miasto chce mniej pustych stacji, musi to zapisać w umowie
(kara za pustą stację) – inaczej operatorowi nie opłaca się dokładać aut.

### 11. Decyzja 3: 4 nowe stacje – Wilanów czy luki w gęstej zabudowie

![Mapa kandydatów](docs/biznes/nowe_stacje_mapa.png)

Model popytu z otoczenia (H6) wskazuje miejsca, symulacja dokłada stacje do sieci i liczy, ile przejazdów
**naprawdę przybywa** (część klientów nowa stacja tylko zabiera sąsiadom). Jedna stacja (stojaki, 8 rowerów, teren,
utrzymanie) kosztuje ok. 22 tys. zł rocznie, więc musi dać **≥ 12 nowych przejazdów dziennie**.

| Wariant (ten sam budżet: 252 tys. zł) | Nowe przejazdy / doba | Na stację | Koszt dodatkowego przejazdu | NPV 5 lat |
|---|---|---|---|---|
| 4 stacje w Wilanowie | 33 ± 7 | 8 | 9,99 zł | **−124 799 zł** |
| 4 stacje w lukach sieci (Bielany, Żoliborz, Praga-Płd., Praga-Płn.) | 52 ± 8 | 13 | 6,24 zł | **+27 638 zł** |

**Wniosek:** w Wilanowie zabudowa jest rozproszona, a metro daleko – **4 stacje kosztują 125 tys. zł więcej, niż są
warte**, i to przy każdej pojedynczej zmianie założeń (nawet przy najtańszej stacji NPV zostaje ujemne). Te same
pieniądze w lukach gęstej zabudowy dają dodatnie NPV – **różnica ok. 150 tys. zł na 4 stacjach**. Wynik dla luk jest
na granicy progu, więc to dobry kandydat na pilotaż, a nie na rozbudowę całej sieci.

**Teren: kupić, dzierżawić czy pas drogowy?**

| Teren pod 4 stacje (100 m²) | Koszt / rok | Na start | NPV 4 stacji w Wilanowie |
|---|---|---|---|
| pas drogowy (opłata miejska) | 6 000 zł | 0 zł | −124 799 zł |
| dzierżawa, Stary Wilanów (ok. 4 500 zł/m²) | 27 000 zł | 0 zł | −213 259 zł |
| zakup działek (ok. 1 000 m² na stację, 1 000 zł/m²) | 0 zł | 4 000 000 zł | −1 110 492 zł |

Skrawka 25 m² nikt nie sprzeda – trzeba by kupić całą działkę budowlaną. Nawet jeśli po 5 latach sprzedamy ją
za tyle samo, tracimy procent od 4 mln zł zamrożonego kapitału. **Stawiamy stacje w pasie drogowym; o opłacalności
decyduje popyt, nie cena ziemi.**

### 12. Decyzja 4: dokupić 300 rowerów?

+300 rowerów (1,05 mln zł) daje 74 przejazdy więcej dziennie, ale dodatkowy przejazd kosztuje wtedy **14,45 zł** –
ponad dwa razy więcej niż dziś (NPV −665 tys. zł). **Brakuje nie rowerów, tylko rowerów we właściwym miejscu** – to
zadanie dla algorytmu (Decyzja 1), który daje więcej za ułamek ceny.

### 13. Produkt: jak to sprzedać

**„Symulator decyzji dla miejskich systemów rowerowych”** – cyfrowy bliźniak budowany wyłącznie z publicznych danych
GBFS (bez dostępu do systemów operatora):

| Klient | Co kupuje | Argument | Model rozliczenia |
|---|---|---|---|
| **Operator** (Nextbike i inni) | moduł dyspozytora planujący kursy aut co 5 minut | ok. 1,8 mln zł oszczędności na sezon w Warszawie przy lepszej obsłudze | udział w oszczędności (np. 20% ≈ 350 tys. zł/sezon) |
| **Miasto** (ZDM, zarządy transportu) | ocena każdego wniosku o stację przed budową; raport „gdzie brakuje stacji” | uniknięcie inwestycji z ujemnym NPV (np. −125 tys. zł w Wilanowie) | abonament analityczny / opłata za analizę |
| **Inne miasta** | ten sam produkt | GBFS publikują setki systemów na świecie – nowe miasto w kilka tygodni | licencja |

Dodatkowo z danych za darmo: lista miejsc, gdzie klienci zostawiają rowery daleko od stacji (sygnał brakującej
stacji), i 10 stacji najczęściej pustych rano – gotowe do comiesięcznego raportu dla miasta.

### 14. Ryzyka i ograniczenia (uczciwie)

- Dane tylko z jesieni – latem popyt jest wyższy, więc wyniki dla nowych stacji są ostrożne.
- Relokacje widzimy od 4 rowerów; auta operatora robią też serwis i wymianę baterii – stąd margines bezpieczeństwa
  w rekomendacji i propozycja **3-miesięcznego pilotażu w jednej dzielnicy** przed zmianą w całym mieście.
- Koszty budowy stacji i wartość obecnej umowy to szacunki z widełkami; wykresy wrażliwości pokazują, że żadna
  pojedyncza zmiana założeń nie odwraca rekomendacji floty ani werdyktu dla Wilanowa.
- Model wypożycza ok. 15% za dużo w końcówce sezonu – porównujemy warianty na tych samych klientach, więc wnioski
  dotyczą różnic, nie poziomów.

### 15. Podsumowanie dla zarządu

1. **Algorytm zamiast aut:** 2 auta z algorytmem progowym – 20% mniej utraconych klientów i **1,76 mln zł mniej na sezon**.
2. **Kolejne auta się nie zwracają** – jakość trzeba kupić w umowie, nie flotą.
3. **Wilanów: nie** (−125 tys. zł). **Luki w gęstej zabudowie: tak, pilotażowo** (+28 tys. zł).
4. **Grunt: pas drogowy**, nie zakup (zakup działek: −1,1 mln zł NPV).
5. **Rowery: nie dokupować** – lepiej je przewozić mądrzej.

Źródła założeń ekonomicznych (cennik Veturilo, kontrakt, leasing aut, płace kierowców, ceny gruntów w Wilanowie,
opłata za pas drogowy, wartość czasu) i pełne tabele: [docs/biznes/RAPORT_BIZNESOWY.md](docs/biznes/RAPORT_BIZNESOWY.md).
