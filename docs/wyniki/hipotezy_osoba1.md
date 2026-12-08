# Hipotezy z danych: H2, A, B, C (Osoba 1)

Wygenerowane przez `python -m src.metrics.hypotheses` na pełnych dniach z `processed/` (38 dni).
Wyniki są wstępne do czasu zamrożenia danych (`dane-final`, 1.12).

## H2. Puste stacje są skupione na niewielu stacjach

- Gini czasu pustek: **0.66** (95% przedział bootstrap po dniach z poprawką na obciążenie 0.65–0.69;
  bez jednego dnia 0.66–0.67; w pojedynczych dniach
  0.81 / 0.91 / 0.99 min / mediana / max – w jednym dniu
  więcej stacji nie jest pusta ani razu, więc Gini dnia jest wyższy niż Gini całego okresu).
- Czy co dzień te same stacje: średni Jaccard zbiorów „10% najczęściej pustych” między parami dni
  **0.15** (gdyby wybór był losowy: 0.05).
- **Wniosek:** potwierdzona – skupienie jest duże i stabilne, a często puste są w większości te same stacje.

### 10 stacji najczęściej pustych w porannym szczycie (dni robocze 7–10) – do obserwacji w terenie (Osoba 2)

| # | stacja | dzielnica | pusta średnio (7–10) | pusta w ciągu całej doby |
|---|---|---|---|---|
| 1 | Marymoncka - Dewajtis | Bielany | 51 min | 4% |
| 2 | Metro Centrum | Śródmieście | 38 min | 5% |
| 3 | Emilii Plater - al. Jerozolimskie | Śródmieście | 34 min | 4% |
| 4 | Żwirki i Wigury - Woronicza | Ochota | 27 min | 5% |
| 5 | al. Niepodległości - Batorego | Śródmieście | 27 min | 4% |
| 6 | Emilii Plater - Złota | Śródmieście | 26 min | 3% |
| 7 | Dzielna - Bellottiego | Wola | 25 min | 5% |
| 8 | Dworzec Zachodni | Ochota | 21 min | 4% |
| 9 | Rembrandta – Miedza  | Targówek | 20 min | 2% |
| 10 | al. Jana Pawła II - Złota | Wola | 20 min | 4% |

Plik: `top10_puste_rano.csv` (z współrzędnymi).

## A. Darmowe 20 minut kształtuje długość jazdy

Czasy mają dokładność ±5 min (pomiary co 5 min, czas zawyżony średnio o ok. 5 min), więc liczymy przejazdy
w krokach 5 min. Proste gładkie rozkłady nie pasują do całego rozkładu (drugi garb ok. 50–60 min), dlatego
sprawdzamy lokalnie: czy przy progu (kroki 20→25 i 25→30 min) liczba przejazdów spada ostrzej, niż wynika
z trendu sąsiednich kroków (15→20, 30→35, 35→40, 40→45).

| czas [min] | przejazdy | następny krok / ten krok | oczekiwane z trendu |
|---|---|---|---|
| 5 | 7885 | 9.01 |  |
| 10 | 71015 | 0.93 |  |
| 15 | 66001 | 0.60 |  |
| 20 | 39808 | 0.46 | 0.62 |
| 25 | 18473 | 0.42 | 0.65 |
| 30 | 7843 | 0.66 |  |
| 35 | 5166 | 0.70 |  |
| 40 | 3642 | 0.79 |  |
| 45 | 2878 | 0.81 |  |
| 50 | 2344 | 0.86 |  |
| 55 | 2018 | 0.88 |  |
| 60 | 1785 | 0.63 |  |

- Przejazdów ≤ 20 min: 78%, ≤ 25 min: 86% (n = 236524, 40 dni).
- Przy progu liczba przejazdów maleje z kroku na krok średnio **0.70×** tego, co wynika z trendu
  (95% bootstrap po dniach 0.68–0.71; 1 = brak efektu, < 1 = ostrzejszy spadek).
- **Wniosek:** widoczne – tuż za granicą darmowego czasu przejazdów ubywa wyraźnie szybciej niż obok, czyli ludzie kończą jazdę przed 20. minutą.
  W symulacji czas jazdy nie może być losowany z gładkiego rozkładu.

## B. E-rowery to osobna grupa klientów

- Udział e-rowerów w przejazdach stacja→stacja: 21% (n = 49197).
- Dystans: mediana **1.94 km** e-rowerem vs 1.85 km zwykłym
  (Mann–Whitney, jednostronnie p = 1.2e-25); czas: 15 vs 15 min.
- Bateria: mediana na starcie 58%. Wypożyczeń z baterią < 20%: **9%**,
  a wśród e-rowerów stojących na stacjach rozładowanych jest 15% (test dwumianowy p = 4.3e-312).
- Dystans wg baterii (mediana km): [0, 20): 1.62, [20, 40): 1.90, [40, 60): 1.98, [60, 80): 2.02, [80, 101): 2.03;
  Spearman bateria–km ρ = 0.08 (p = 1.4e-69).
- **Wniosek:** potwierdzona – e-rowerem jeździ się dalej, a rozładowane rowery są omijane.

## C. Czy operator nadąża

- Okresy pustej stacji w dzień (6–22, znany koniec): 4912; zakończone dowozem ciężarówki:
  **8%**; wśród pustek ≥ 30 min: 13% (n = 2254).
- Gdy ciężarówka kończy pustkę, przyjeżdża po medianie **50 min** od opróżnienia.
- Czy jeździ do stacji najczęściej pustych: Spearman (udział pustek vs dowozy na dzień) ρ = 0.80
  (p = 3.4e-77); do 20% najczęściej pustych trafia 45% dowozów.
- **Wniosek:** operator nie nadąża – większość pustek kończą klienci, a nie ciężarówki.
  Uwaga: widzimy tylko przewozy ≥ 4 rowerów.

### Reguła operatora (dla strategii `operator_rule`, Osoba 3) → `processed/operator_rule.json`

- Dowóz, gdy cel ma zapełnienie: mediana 14% (kwartyle 7%–30%); do pustej stacji 23% dowozów.
- Zabranie, gdy start ma zapełnienie: mediana 210% (kwartyle 168%–260%).
- Rowerów na kurs: mediana 4 (kwartyle 4–5, max 13).
- Godziny pracy: dni robocze 0, 9, 10, 11, 12, 13, 14, 19, 20, 21, 22, 23; wolne 1, 8, 9, 10, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23.
- Kursów na dobę: dni robocze 55, wolne 61.
