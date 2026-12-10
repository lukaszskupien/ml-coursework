# Projekt: Testy dźwignicy (Feature engineering + EDA)

## Cel projektu (na ocenę)

Projekt 1 z przedmiotu ML: pierwsze etapy pipeline'u ML na zbiorze „Testy dźwignicy” z https://dane.gov.pl/.

**Punkty polecenia, które raport musi pokryć:**
1. Zapoznanie się z biblioteką **seaborn** (wykresy w notebooku/raporcie robić głównie w seaborn).
2. Opis portalu **dane.gov.pl**: jak udostępniane są dane, jakie dane można pobrać, jak ich użyć, czy jest jeden rodzaj API (jest REST API `api.dane.gov.pl` + pobieranie plików, SPARQL/DCAT, formaty CSV/XLSX/JSON itd.; zweryfikować na stronie i podać datę dostępu), czy da się szybko sprawdzić jakość danych (np. podgląd tabelaryczny, metadane, „ocena otwartości”/stopnie 5 gwiazdek, data aktualizacji).
3. Wybór zbioru (wybrano: **Testy dźwignicy**).
4. Pipeline ML:
   1. pobranie danych i zapoznanie się z opisem,
   2. do czego można je użyć w ujęciu ML; uczenie nadzorowane czy nie,
   3. **FE**: kroki z ćwiczeń i wykładu, **każdy krok skomentowany**,
   4. **EDA**: uzasadnienie wyboru technik i omówienie wyników (kroki 3 i 4 się przeplatają),
   5. wybór kolumny **TARGET** z uzasadnieniem,
   6. wybór podzbioru **FEATURES** z uzasadnieniem **merytorycznym** (bez technik ważności cech: bez feature importance, mutual information, SelectKBest itp.).

**Raport końcowy:** opisuje wyniki wszystkich punktów, **forma bezosobowa** („wyznaczono”, „zaobserwowano”), oceniana estetyka, zgodnie z **identyfikacją wizualną AGH** i **zasadami edytorskimi WGGiOŚ** (niżej).

## Jak ze mną pracować

- **Rola: wspomagacz, nie wykonawca.** Nie modyfikuj `eda.ipynb` ani raportu. Odpowiadaj krótkimi fragmentami kodu do przeklejenia + 1–2 zdania uzasadnienia. Pliki zmieniaj tylko na wyraźną prośbę (wyjątek: utrzymanie tego CLAUDE.md).
- Komunikacja, komentarze w kodzie i markdown w notebooku **po polsku**.
- Notebook `eda.ipynb` to plik roboczy: może zawierać więcej niż raport. Sygnalizuj, co nadaje się do raportu, a co zostaje tylko w notebooku.
- Przed nowym wykresem lub większym krokiem FE **najpierw zaproponuj** 2–4 warianty z rekomendacją, potem implementuj.
- Nowy kod testuj na prawdziwych danych i oglądaj wygenerowane PNG. Kernel notebooka: Jupyter `datascience` → `ml-coursework/DataScience/.venv/bin/python` (Python 3.13). Notebook można wykonać z zewnątrz przez `nbclient` z `kernel_name='datascience'`.
- Po edycji notebooka spoza VS Code przypomnij o przeładowaniu pliku.
- Komentarze użytkownika w markdownie: zachować luźny styl, nie rozwijać, tylko poprawiać gramatykę i literówki.
- **Aktualizuj ten plik** (sekcje „Stan notebooka”, „Ustalenia”, „Do zrobienia”), gdy zmieniają się wnioski lub struktura notebooka.

## Dane

- Plik: `data/dane_z_badan_dzwignicy.csv` (948 wierszy, 17 kolumn, separator `,`, kropka dziesiętna, data `%m/%d/%Y`).
- 316 dni pomiarowych, **dokładnie 3 pomiary dziennie**.
- Dwa rodzaje napędu, rozdzielne w czasie (XOR, bez nakładania):
  - **diesel (ON):** 117 wierszy, 2019-11-04 – 2019-12-31,
  - **elektryczny (EL):** 831 wierszy, 2022-01-03 – 2023-02-28.
- Zakresy: ładunek 1–40 T (8 poziomów), wysięgnik 13,2–72 m (14 poziomów, stały w ciągu dnia), odległość od osi 1–71 m, wysokość podnoszenia 3–67 m.

### Ustalenia o strukturze (ważne dla FE i wyboru TARGET)

- **Zużycie paliwa/energii, cena, koszt i pogoda są stałe w obrębie dnia** (identyczne dla 3 pomiarów z różnym ładunkiem). Zużycie jest więc wartością dzienną, a nie cechą pojedynczego podnoszenia. Efektywna liczba niezależnych obserwacji zmiennych dziennych to 316, nie 948. Trzeba to omówić przy wyborze TARGET/FEATURES (ładunek nie może wyjaśniać zużycia w obrębie dnia).
- `Koszt dzienny [PLN]` jest **deterministyczną formułą** (zweryfikowane, błąd ~1e-14):
  - diesel: `Dzienne zużycie ON [l/8h] × Cena hurtowa ON 1000l / 1000`,
  - EL: `Dzienne zużycie energii × Cena energii`.
  Spearman koszt–zużycie EL = 1,00, moc maks.–zużycie dzienne EL = 0,82.
  Jeśli TARGET = koszt, to zużycie i cena są wyciekiem (leakage); jeśli TARGET = zużycie, koszt jest wyciekiem.
- Zużycie przyjmuje tylko kilka dyskretnych wartości (EL dzienne: 79,2 / 80,0 / 80,1; ON dzienne 46,4–49,6; moce maks. po 5 poziomów co 0,1), więc boxploty/linie są mylące; lepiej countplot, stripplot + pointplot, scatter + średnia krocząca. Brak wyraźnej zależności zużycia od wysięgnika i temperatury.
- `Cena energii elektrycznej` jest stała (0,4843 PLN/kWh): zero wariancji, cecha bezużyteczna.
- `Prędkość wiatru [m/s]` = `[km/h] / 3,6` (zaokrąglone): kolumna redundantna, jedną usunąć.
- Jednostki w nagłówkach są błędne i trzeba to skomentować: `[kW/8h]` to w rzeczywistości kWh na 8 h, `Cena energii [kWh]` to PLN/kWh.
- Braki danych:
  - kolumny ON puste dla EL i kolumny EL puste dla diesla: to **braki strukturalne** (wartość „nie dotyczy”), wynikające z typu napędu. w notebooku opisane już jako braki strukturalne; zamiast imputacji kolumna `Napęd` (Diesel/Elektryczny);
  - `Cena hurtowa ON`: 30 braków wśród diesla (10 dni po 3 wiersze), rozłożone w czasie; z tego wynika 30 braków `Koszt dzienny`. Cena ma trend w czasie, więc imputacja średnią/medianą jest niewłaściwa; propozycja: interpolacja liniowa w czasie / kNN po dacie, potem przeliczenie kosztu formułą.

## Stan notebooka (`eda.ipynb`)

Po porządkach z 2026-12-07 (kopia sprzed zmian: `.backup/eda_przed_porzadkami.ipynb`). Sekcje:
1. Setup (importy, styl: `AGH_RED`, `AGH_GREEN`, `AGH_GREY`, `NAPED_PALETTE`, wczytanie CSV).
2. Do czego mogą posłużyć dane? (notatki robocze + rozbudowany opis zastosowań ML).
3. Pierwszy przegląd danych.
4. Braki danych: 4.1 liczba braków, 4.2 diesel vs EL (`is_diesel`, `is_electric`, kolumna `Napęd`), 4.3 braki ceny ON (wykres ceny z dniami bez ceny).
5. Rozkłady i outliery (`daily` = jeden wiersz na dzień, countploty mocy maks., siatka boxplotów, tabela IQR).
6. Zależności: pairploty, macierze Spearmana (`plot_corr`), zużycie vs wysięgnik, zużycie w czasie, koszt wg napędu, zużycie vs temperatura (`daily_diesel`, `daily_el`).
7. Feature engineering: 7.1 cechy fizyczne per test (praca, moment, wychylenie, gęstość powietrza, ciśnienie dynamiczne, `Energia dzienna` – wyciek; cechy geometryczne i `Typ napędu` usunięte z uzasadnieniem w markdownie), 7.2 korelacje nowych cech (na wierszach) + duży pairplot, 7.3 `daily_fe` (agregacja do dnia) + korelacje z zużyciem, 7.4 `df_ON`.

Wyniki `daily_fe` (Spearman z dziennym zużyciem): EL n = 277, wszystkie |ρ| ≤ 0,06; diesel n = 39, max |ρ| = 0,25 (wysokość maks.), poniżej progu istotności (~0,32). Zależności między cechami: ładunek_suma ↔ wysięgnik ρ ≈ −0,8/−0,89 (cięższe ładunki na krótszym wysięgniku); w dieslu miesiąc ↔ wysięgnik 0,86 (wysięgnik wydłużany w czasie – plan testów pokrywa się z czasem). Geometria „wysięgnik z przegubem przy ziemi” niespójna z danymi (60 wierszy R > L, 105 wierszy H > wysokość głowicy).
`daily_fe` tworzone w 6.1 (bazowe kolumny + `plot_daily_corr(cols)`), w 7.3 dopisywane `praca_suma`, `moment_max`. Macierze w 6.3 i 7.2 liczone na danych dziennych przez `to_daily(data, cols)` + `DAILY_AGG` (ładunek/praca – sum, odległość/wysokość/moment – max, reszta zmienna w dniu – mean, stała – first). Diesel: cena ON ↔ wysięgnik ρ = 0,93, ↔ ładunek −0,88, koszt ↔ wysięgnik 0,52 – pozorne, przez czas (wysięgnik wydłużany, cena rosła).

## Do zrobienia

- [ ] Punkt 2 polecenia: opis dane.gov.pl (API, formaty, ocena jakości) + strona zbioru i jego opis.
- [ ] Imputacja ceny ON (czasowa) i przeliczenie kosztu.
- [ ] FE: cecha `naped`, ujednolicone zużycie dzienne (np. koszt lub zużycie energii w kWh-ekwiwalencie, jeśli ma sens), cechy z daty (miesiąc, dzień tygodnia, pora roku), usunięcie redundancji (wiatr m/s), stałych (cena EL), ewentualnie cechy fizyczne (moment ładunku = ładunek × odległość od osi), skalowanie/kodowanie w `ColumnTransformer`/`Pipeline`.
- [x] EDA (podstawowe): rozkłady (histogramy/boxploty seaborn), porównanie diesel vs EL, zależności zużycia od wysięgnika/pogody, macierz korelacji, `pairplot`, wartości odstające, szeregi czasowe.
- [ ] TARGET (kandydat: dzienne zużycie energii EL lub koszt dzienny; uzasadnić i omówić leakage oraz granulację dzienną).
- [ ] FEATURES z uzasadnieniem merytorycznym.
- [ ] Raport (format i zasady niżej).

## Raport: zasady edytorskie WGGiOŚ

**Strona:** marginesy lewy 3,5 cm, prawy/górny/dolny 2,5 cm. Numeracja stron, bez numeru na pierwszej (tytułowej).

**Tekst:**
- wyjustowany, włączone dzielenie wyrazów;
- wcięcie akapitowe 1,25 cm (ustawieniem akapitu, nie tabulacją/spacjami); pierwszy akapit pod tytułem rozdziału **bez wcięcia**;
- Verdana 10 pkt (dopuszczalnie Times New Roman 12 pkt); interlinia 1,15 lub 1,5, może być odstęp po akapicie;
- konsekwentny separator dziesiętny: w raporcie **przecinek** (polski tekst); w tabelach i na osiach wykresów też przecinek (matplotlib: `locale` lub `ticker.FuncFormatter`);
- spacja między liczbą a jednostką, zawsze **twarda** (`~` w LaTeX / `\,`, NBSP w Word): „15~l/h”, „0,4843~PLN/kWh”;
- brak spójników i jednoliterowych przyimków na końcu wiersza (w, z, i, a, o, u: twarda spacja po nich).

**Tabele:** tytuł **nad** tabelą, mniejszą czcionką lub kursywą, numer „Tab. n.n.” (rozdział.kolejny). Nie dzielić tabel między strony; można użyć mniejszej czcionki. Umieszczać **po** akapicie, który je przywołuje; każda musi mieć powołanie w tekście. Dłuższe niż 2 strony do załącznika.

**Figury** (wykresy, rysunki): podpis **pod** figurą, mniejszą czcionką lub kursywą, numer „Fig. n.n.”. Figura musi być samowystarczalna (objaśnienia symboli, skrótów, jednostki na osiach, legenda). Po akapicie z powołaniem; każda z powołaniem w tekście. Nie rozdzielać figury i podpisu. Nie zostawiać pustych obszarów nad/pod figurą lub tabelą.

**Rozdziały:** przejrzysta hierarchia; po tytule rozdziału głównego od razu tytuł podrozdziału; rozdziały pierwszego rzędu od nowej strony; ostatni rozdział: **„Wnioski”** (wyjątkowo „Podsumowanie i wnioski”).

**Cytowania:** (Nazwisko, rrrr); dwóch autorów (Kowalski i Nowak, rrrr); 3+ (Kowalski i in., rrrr); ten sam autor i rok: rrrra, rrrrb; kilka pozycji rozdzielać średnikiem. Akty prawne: (Dz.U. 2015 r. poz. 234); dyrektywy: numer (98/83/WE). Strony WWW: adres główny w tekście (np. dane.gov.pl) + data dostępu.

**Spis literatury:** tylko cytowane pozycje i wszystkie cytowane pozycje; alfabetycznie (przy jednym autorze decyduje rok); numerowany. Formaty:
- czasopismo: `Nazwisko I., Nazwisko I., rrrr: Tytuł. Czasopismo, t. X, z. Y, str. a–b.` (wszyscy autorzy);
- książka: `Nazwisko I., rrrr: Tytuł. Wydawnictwo, Miejsce.`;
- strona WWW: pełny adres + „dostęp: miesiąc rrrr”.

Kandydaci do cytowania: dane.gov.pl (zbiór + API), dokumentacja seaborn (Waskom, 2021, JOSS 6(60), 3021), scikit-learn (Pedregosa i in., 2011, JMLR 12, 2825–2830), pandas, Little i Rubin (2019) dla mechanizmów braków danych.

**Unikać:**
- zaczynania rozdziału od „omawiany obszar”, „przedmiotowy obszar”;
- zaczynania zdań od „dlatego”, „natomiast”, „ponieważ”, „aliści”, „tudzież”, „albowiem”, „zaś”;
- formy osobowej („zrobiłem”, „widzimy”): tylko bezosobowa („wykonano”, „można zauważyć”).

## Raport: identyfikacja wizualna AGH

- Kolory AGH (ze standardów identyfikacji wizualnej; zweryfikować z aktualną księgą znaku na agh.edu.pl): **czerwień AGH** `#A71930` (Pantone 7427), **zieleń AGH** `#00693C` (Pantone 349), **czerń**, **szarość** `#727272` (w księdze w wersji CMYK; jeśli dostępna, użyć oficjalnych wartości RGB).
- Strona tytułowa: logo AGH (z oficjalnych materiałów uczelni, nie odtwarzać), nazwa uczelni i wydziału (Wydział Geologii, Geofizyki i Ochrony Środowiska), tytuł, autor, kierunek, przedmiot, prowadzący, rok akademicki.
- Wykresy: spójna paleta oparta na kolorach AGH (np. czerwień = diesel, zieleń = EL), jeden styl dla wszystkich figur (wspólny `sns.set_theme` + `rcParams`, font zgodny z raportem), eksport w wysokiej rozdzielczości (PDF/SVG lub PNG ≥ 300 dpi), etykiety po polsku z przecinkiem dziesiętnym.
- Format raportu do ustalenia z użytkownikiem (LaTeX/Typst/Word). Niezależnie od formatu ma spełniać zasady powyżej.
