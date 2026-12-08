# Prezentacja: 8 minut (maks. 10)

Zasada: **mówimy językiem zarządu, nie inżyniera.** Każdy slajd kończy się zdaniem „co z tego wynika dla
pieniędzy / klientów”. Statystyka tylko jako dowód wniosku. Wszystkie wykresy i nagrania w **jasnym motywie**
(rzutnik). Liczby z [RAPORT_KONCOWY.md](../RAPORT_KONCOWY.md) – przed prezentacją uruchomić `python -m src.business`
i sprawdzić, czy się nie zmieniły.

## Plan (8:00)

| # | Czas | Slajd | Co pokazać | Kto |
|---|---|---|---|---|
| 1 | 0:00–0:40 | **Haczyk** | „Miasto płaci 14 mln zł rocznie za rowery. Co 20. klient odchodzi od pustej stacji. Pokażemy, jak to naprawić i zaoszczędzić 1,8 mln zł.” | Osoba 1 |
| 2 | 0:40–1:30 | **Cyfrowy bliźniak** | schemat: dane co 5 min → modele → agenci → decyzje; 38 dób, 261 tys. przejazdów, zero współpracy z operatorem | Osoba 1 |
| 3 | 1:30–2:30 | **Jak działa symulacja** | **film z Unity (30 s)**: dzień w przyspieszeniu, rowery jadą, stacje pustoszeją, ciężarówki dowożą. Agenci: klient, stacja, ciężarówka, dyspozytor (przetarg) | Osoba 3 |
| 4 | 2:30–3:10 | **Czy model jest wiarygodny** | jedna liczba: błąd prognozy stanu stacji 3,5 roweru vs 4,4–4,6 prostych prognoz, na dniach, których model nie widział. Jedno zdanie o ograniczeniu (+15% popytu w końcówce sezonu → porównujemy różnice) | Osoba 2 |
| 5 | 3:10–3:40 | **Ekonomia przejazdu** | 0,61 zł z opłat vs 6,08 zł płaci miasto → „liczy się koszt obsługi i ile przejazdów kupujemy za złotówkę” | Osoba 1 |
| 6 | 3:40–5:00 | **Decyzja 1: auta i algorytm** | wykres `flota_utraceni.png` + **film Unity: ekran dzielony dane | model albo 4 strategie (Z)**. Tabela 3 wariantów → rekomendacja: 2 auta + algorytm = −20% utraconych, −1,76 mln zł/sezon | Osoba 3 |
| 7 | 5:00–5:40 | **Decyzja 2: kolejne auto?** | „auto kosztuje 291 tys. zł – musi uratować 158 przejazdów dziennie; ratuje 30–65” → nie kupujemy, jakość zapisujemy w umowie | Osoba 3 |
| 8 | 5:40–6:50 | **Decyzja 3: Wilanów** | mapa `nowe_stacje_mapa.png`: Wilanów −125 tys. zł vs luki w gęstej zabudowie +28 tys. zł, ten sam budżet. Tabela terenu: pas drogowy 6 tys. zł/rok vs zakup działek 4 mln zł zamrożone (−1,1 mln zł NPV) | Osoba 2 |
| 9 | 6:50–7:30 | **Produkt** | kto kupi i za ile: operator (udział w oszczędności ≈ 350 tys. zł/sezon), miasto (ocena każdej stacji przed budową), inne miasta (GBFS) | Osoba 1 |
| 10 | 7:30–8:00 | **Podsumowanie** | 5 decyzji w 5 linijkach (punkt 15 raportu) + „pilotaż 3 miesiące w jednej dzielnicy” | Osoba 1 |

Rezerwa do 10 min: pytania albo dodatkowy film (fale pustek, warstwa `B`).

## Tekst do kluczowych slajdów

**1. Haczyk.** „Wyobraźcie sobie, że jesteście zarządem miasta. Płacicie 14 milionów złotych za sezon, a co
dwudziesty klient podchodzi do pustej stacji i odchodzi. Możecie dokupić auta, rowery, postawić nowe stacje.
Każda z tych decyzji kosztuje setki tysięcy. My sprawdziliśmy je wszystkie – zanim ktokolwiek wydał złotówkę.”

**6. Decyzja 1.** „Dziś operator jeździ około dziesięcioma autami i dowozi rowery średnio 50 minut po tym, jak stacja
się opróżni. Nasz algorytm co 5 minut sprawdza sygnały stacji i wysyła najbliższe wolne auto. Wynik: dwa auta
obsługują klientów lepiej niż dziesięć – o 20% mniej straconych klientów i 1,76 mln zł oszczędności na sezon.
Sprawdziliśmy też, że wygrywamy nawet z operatorem dwa razy lepszym, niż widzimy w danych.”

**8. Wilanów.** „Intuicja mówi: Wilanów ma mało stacji, dołóżmy cztery. Symulacja mówi: każda da około 8 nowych
przejazdów dziennie, a żeby się zwróciła, potrzebuje 12. Wynik: minus 125 tysięcy złotych. Ten sam budżet
w lukach na Żoliborzu czy Pradze: na plus. A kupno ziemi pod stacje? Nikt nie sprzeda 25 metrów – trzeba kupić
działkę i zamrozić 4 miliony. Stawiamy w pasie drogowym.”

**9. Produkt.** „Nie potrzebujemy dostępu do systemów operatora – wszystko budujemy z publicznego feedu, który
publikują setki miast na świecie. Operatorowi sprzedajemy dyspozytora za część oszczędności, miastu – ocenę każdej
nowej stacji przed budową.”

## Nagrania z Unity (jasny motyw – wymóg prowadzącego)

1. Uruchom `unity/Build/Veturilo.exe` – **jasny motyw jest domyślny** (jasne panele, jasny dzień o każdej godzinie).
   `L` przełącza „jasny dzień” ↔ „pora dnia z danych”; uruchomienie z `-ciemny` przywraca ciemny wygląd.
2. Nagrywanie: `Win + Alt + R` (Xbox Game Bar) albo OBS, 1920×1080, 30 kl./s.
3. Ujęcia (po 20–30 s):
   - **dzień w przyspieszeniu:** `]` kilka razy (szybciej), `Spacja` start, `T` – automatyczny pokaz kamery;
   - **dane | model:** `X` – ekran dzielony, ten sam dzień w danych i w modelu (`N` – przebieg modelu);
   - **4 strategie naraz:** `Z` – porównanie strategii (te same klienci, różni dyspozytorzy);
   - **fale pustek:** `B` – warstwa fal, `U` – utracony popyt, `O` – decyzje dyspozytora.
4. Zrzuty ekranu do slajdów: `F12` (folder `Screenshots`).
5. Dane do 3D dla rekomendowanego wariantu: `python -m src.viz.export_sim results/sim_2026-11-17/threshold_2`.

## Pytania, które mogą paść (i krótkie odpowiedzi)

- **„Skąd wiecie, ile kosztuje kontrakt / stacja?”** – Kontrakt z oferty przetargowej (14,15 mln zł brutto), stacja
  i grunt z przetargów i ogłoszeń; wszystko z widełkami, a wykres wrażliwości pokazuje, że żadna pojedyncza zmiana
  założeń nie odwraca rekomendacji.
- **„Czy 2 auta na całą Warszawę to realne?”** – 2 auta z algorytmem przewożą tyle rowerów co dziś cała flota
  (ok. 230 dziennie), ale we właściwe miejsca. Pozostałe auta mogą robić serwis i wymianę baterii. Dlatego
  proponujemy pilotaż w jednej dzielnicy.
- **„Model ma za duży popyt?”** – Tak, ok. 15% w końcówce sezonu; dlatego wszystkie decyzje liczymy jako różnice
  między wariantami na tych samych klientach (wspólne liczby losowe).
- **„Co jest emergentne?”** – Fale pustek: w danych sąsiednie stacje pustoszeją razem 1,44× częściej niż losowo;
  model tego nie generuje – to kierunek rozwoju (wspólne zdarzenia w okolicy).
- **„Dlaczego nie sieć neuronowa?”** – Potrzebujemy modelu, który odpowiada na „co jeśli” (inna flota, nowe stacje),
  a takich sytuacji nie ma w danych; symulacja agentowa je generuje.
