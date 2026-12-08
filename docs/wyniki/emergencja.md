# Emergencja: pomiar zjawisk, których nikt nie zaprogramował

Wygenerowane przez `python -m src.metrics`. Wszystkie metryki liczone z tabel stanów co 5 min (dane: `observed_timeseries`, symulacja: `station_timeseries`), tylko pełne dni.

| metryka | dane | dane, te same dni | symulacja |
|---|---|---|---|
| dni | 38 | 1 | 1 |
| przejazdy / dzień roboczy | 7513 | 7367 | 6619 |
| godzina szczytu | 16 | 16 | 16 |
| Gini pustek | 0.66 | 0.914 | 0.863 |
| 10% stacji = udział pustek | 0.427 | 0.909 | 0.739 |
| nigdy pusta | 0 | 0.822 | 0.761 |
| pustka: mediana [min] | 25 | 20 | 30 |
| pustka: p90 [min] | 100 | 87.5 | 97 |
| Moran I (pustki) | 0.594 | 0.193 | 0.0702 |
| Moran p | 0.001 | 0.003 | 0.067 |
| chwile pustoszenia / dzień | 151 | 130 | 211 |
| w fali (z sąsiadem) | 0.465 | 0.508 | 0.346 |
| fale ≥ 3 stacje / dzień | 7.92 | 11 | 7 |
| największa fala | 181 | 6 | 7 |
| fale vs inny dzień (×) | 1.18 | nan | nan |
| p (inny dzień) | 0.00332 | nan | nan |
| fale vs zamiana miejsc (×) | 1.09 | 1.44 | 1.05 |
| p (zamiana miejsc) | 0.00332 | 0.00332 | 0.299 |

## Jak czytać

- **Kolumna „dane, te same dni”**: dane rzeczywiste z tych samych dni co przebieg symulacji – to z nią porównujemy model. Miary z jednej doby różnią się od średnich z całego sezonu z samej konstrukcji (np. Moran I i Gini z wielu dni są wyższe, bo przypadkowe pustki się uśredniają).
- **Gini pustek / 10% stacji**: skupienie czasu pustek na niewielu stacjach (H2).
- **Moran I**: czy stacje często puste leżą obok siebie (sąsiad ≤ 1 km, wagi standaryzowane wierszami; 0 = brak wzoru, > 0 = skupiska). p z 999 permutacji.
- **Fale pustek**: stacja pustoszeje, a w ciągu 20 min pustoszeje stacja do 800 m od niej; fala = spójny ciąg takich zdarzeń. „W fali” = udział chwil pustoszenia, które mają sąsiada w fali.
- **Modele zerowe** (czy fale to nie przypadek): *inny dzień* – dla każdej stacji jej chwile pustoszenia z losowego innego dnia tego samego typu (zachowuje porę dnia i częstość pustek, zrywa powiązanie z sąsiadami tego dnia); *zamiana miejsc* – stacje o podobnym udziale pustek (decyle) zamieniają się położeniem. „×” = dane / średnia modelu zerowego, p = (1 + liczba prób ≥ dane) / (1 + liczba prób).

## Testy fal: dane

| model zerowy | statystyka | dane | średnia modelu | 95% modelu | × | p |
|---|---|---|---|---|---|---|
| inny_dzien | linked_share | 0.445 | 0.377 | 0.395 | 1.18 | 0.003 |
| inny_dzien | n_cascades_ge3 | 286 | 250 | 280 | 1.14 | 0.023 |
| inny_dzien | mean_size_ge2 | 3.37 | 2.82 | 2.94 | 1.19 | 0.003 |
| zamiana_miejsc | linked_share | 0.445 | 0.409 | 0.428 | 1.09 | 0.003 |
| zamiana_miejsc | n_cascades_ge3 | 286 | 252 | 277 | 1.13 | 0.020 |
| zamiana_miejsc | mean_size_ge2 | 3.37 | 3.25 | 3.46 | 1.03 | 0.199 |

## Testy fal: dane, te same dni

| model zerowy | statystyka | dane | średnia modelu | 95% modelu | × | p |
|---|---|---|---|---|---|---|
| inny_dzien | – | brak (za mało dni tego samego typu) | | | | |
| zamiana_miejsc | linked_share | 0.508 | 0.353 | 0.415 | 1.44 | 0.003 |
| zamiana_miejsc | n_cascades_ge3 | 11 | 5.2 | 8 | 2.11 | 0.003 |
| zamiana_miejsc | mean_size_ge2 | 3 | 2.87 | 3.58 | 1.04 | 0.349 |

## Testy fal: symulacja

| model zerowy | statystyka | dane | średnia modelu | 95% modelu | × | p |
|---|---|---|---|---|---|---|
| inny_dzien | – | brak (za mało dni tego samego typu) | | | | |
| zamiana_miejsc | linked_share | 0.346 | 0.329 | 0.379 | 1.05 | 0.299 |
| zamiana_miejsc | n_cascades_ge3 | 7 | 7.52 | 11 | 0.93 | 0.684 |
| zamiana_miejsc | mean_size_ge2 | 2.7 | 2.64 | 3.1 | 1.02 | 0.346 |

![dane vs symulacja](emergencja.png)
