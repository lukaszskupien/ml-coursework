# Projekt ERA5: zmiany klimatu w Wodzisławiu Śląskim

## Cel projektu (na ocenę)

Rzetelna, bezstronna **analiza deskryptywna i diagnostyczna (EDA)** zmian klimatu na wybranym obszarze na danych ERA5 (Copernicus CDS). Wyniki mają służyć komunikacji ze społeczeństwem i decydentom (polityka klimatyczna, planowanie). Tylko dowody empiryczne, z krytyczną oceną wiarygodności i ograniczeń danych.

**Pytania, na które praca musi odpowiedzieć:**
1. Jak zmienia się klimat w badanym obszarze i jakie działania można rekomendować na podstawie danych?
2. Czy można użyć ML do przewidywania przyszłych zmian na podstawie wniosków z EDA?
3. Co może być targetem dla modelu?

**Sugerowane techniki z polecenia:** trendy roczne i sezonowe, liczba dni ekstremalnych (upały, intensywne opady), anomalie względem okresu referencyjnego, przesunięcia sezonów, zmiany zmienności/intensywności zjawisk, porównanie zależności w latach ekstremalnych.

**Dwa produkty końcowe:**
- **Notebook roboczy** (`eda.ipynb`): pełne EDA, próby, eksperymenty, dużo wykresów. Może zawierać więcej niż raport.
- **Sprawozdanie końcowe**: tylko najważniejsze wykresy i wyniki („nie im więcej, tym lepiej”). Każdy wykres: tytuł, podpisane osie z jednostkami, legenda, krótki komentarz. Tekst w **stylu bezosobowym** („zaobserwowano”, „wyznaczono”), z **odniesieniami do literatury** (IPCC AR6, raporty IMGW-PIB, Copernicus/C3S European State of the Climate itp.) tam, gdzie wnioski się z nią zgadzają.

**Oceniane:** przejrzystość narracji, poprawność analizy, dobór wykresów, estetyka, selekcja najistotniejszych wyników, dobór technik wizualizacji do dużego (godzinowego, 26-letniego) zbioru.

## Jak ze mną pracować

- **Użytkownik nie zna się na meteorologii.** Pojęcia meteorologiczne (punkt rosy, RH, ETCCDI, anomalia, norma WMO, sezony DJF/MAM/JJA/SON itd.) tłumacz prostym językiem i krótko, mówiąc, *dlaczego* coś ma znaczenie dla wniosków.
- Przed nowym wykresem **najpierw zaproponuj** 2–4 warianty z rekomendacją, a dopiero potem implementuj (tak użytkownik pracował dotąd).
- Komunikacja i komentarze w kodzie po polsku.
- Notebook edytowany spoza VS Code: po zmianie przypomnij o przeładowaniu pliku. Nowy kod testuj na prawdziwych danych (np. wyciągając komórki do skryptu w scratchpadzie) i oglądaj wygenerowany PNG.
- **Aktualizuj ten plik** (sekcje „Struktura notebooka”, „Dotychczasowe wnioski”, „Do zrobienia”) za każdym razem, gdy w notebooku zmienią się wnioski, wartości trendów albo struktura obliczeń. Plik ma zawsze odzwierciedlać bieżący stan analizy.
- Pilnuj celu: każdy wykres i test powinien wspierać odpowiedź na pytania badawcze lub ocenę ograniczeń danych. Sygnalizuj, co nadaje się do sprawozdania, a co zostaje tylko w notebooku.

## Dane

- **Obszar:** jeden węzeł siatki ERA5 **50,00°N 18,50°E** (Wodzisław Śląski, Śląsk). Rozdzielczość ERA5 to ~0,25° (ok. 25–30 km), więc dane wygładzają lokalne piki opadu i miejską wyspę ciepła.
- **Źródło w notebooku:** Open-Meteo Archive API (`models=era5`), przeliczone do schematu i jednostek CDS i zapisane w `data/wodzislaw_era5/era5_cds_schema_50.00N_18.50E_1990_2025.parquet`. Pobrane 1990–2025, w analizie używane **2000–2025** (26 lat, godzinowo, bez braków i duplikatów).
- `chunk_download.py`: pobieranie oryginalnych GRIB-ów z CDS rok po roku z ponawianiem (`data/raw_wodzislaw_grib_2000_2025/`, na razie są tylko 2000–2002). Nagłówek notebooka „DO POPRAWY JAK DANE Z ERA WJADĄ” oznacza, że docelowo źródło ma być podmienione na dane z CDS.
- **Problem ze źródłem danych (do opisania w sprawozdaniu):** zamówienia w kolejce Copernicus CDS realizują się po ok. 5–6 h na jedną paczkę (rok danych), więc pełne 26 lat z CDS było niepraktyczne w czasie projektu. Dlatego użyto Open-Meteo Historical Weather API, które udostępnia **tę samą reanalizę ERA5** (model `era5`, ten sam węzeł siatki), przeliczoną do jednostek i schematu CDS. W sprawozdaniu, w sekcji o danych i ograniczeniach, trzeba to opisać jako świadomą decyzję z uzasadnieniem:
  - to ta sama reanaliza, ale z serwisu pośredniczącego, a nie bezpośrednio z CDS;
  - Open-Meteo zaokrągla wartości (temperatura do 0,1 °C, opad do 0,1 mm), co może minimalnie wpływać na progi dni ekstremalnych i bardzo słabe opady;
  - **weryfikacja:** porównać pobrane już GRIB-y z CDS (2000–2002) z danymi z Open-Meteo dla tych samych godzin (różnice, korelacja). Zgodność będzie argumentem za wiarygodnością źródła.
- Czas w **UTC** (lokalnie UTC+1 zimą, UTC+2 latem). Ma to znaczenie przy analizie cyklu dobowego i Tmax/Tmin.
- **Ograniczenie do raportu:** 26 lat to mniej niż 30-letnia norma WMO (1991–2020), dlatego okres bazowy jest wewnętrzny: 2000–2025.

### Zmienne (surowe CDS → po konwersji)
| kolumna | znaczenie | jednostka po konwersji |
|---|---|---|
| `t2m` → `t2m_c` | temperatura powietrza 2 m | °C |
| `d2m` → `d2m_c` | temperatura punktu rosy 2 m (temperatura, przy której para wodna zaczyna się skraplać; miara ilości wilgoci w powietrzu) | °C |
| `tp` → `tp_mm` | opad godzinowy | mm |
| `u10`, `v10` → `wind_speed`, `wind_dir` | składowe wiatru 10 m → prędkość i kierunek (*skąd* wieje) | m/s, ° |
| `ssrd` → `ssrd_wm2` | promieniowanie słoneczne | W/m² |
| `rh` (wyliczona z T i Td, wzór Magnusa, przycięta do 0–100) | wilgotność względna | % |

## Struktura notebooka (stan obecny)

Notebook jest podzielony na numerowane sekcje (spis na górze):

1. **Dane:** importy, wczytanie parquet (Open-Meteo, schemat CDS), przycięcie do 2000+ (`df_cds_c`), mapa komórki ERA5 (`era5-cell-map`: geopandas + contextily, podkład OSM Mapnik z nagłówkiem User-Agent, bo OSM blokuje anonimowe pobieranie; układ EPSG:2180, skala `matplotlib-scalebar`, strzałka N; komórka ok. 18 × 28 km obejmuje też Rybnik, Radlin, Jastrzębie-Zdrój i skrawek Czech), opis jednostek, kontrola jakości.
2. **Pipeline:** funkcje konwersji i stałe (`SEASONS`, `MONTH_TO_SEASON`, `SEASON_LABELS`, `SEASON_COLORS`, `get_season`, `get_season_year`; do suszy: `get_vpd`, `hargreaves_pet` + `extraterrestrial_radiation` (FAO-56, 50°N), `max_consecutive`), potem `df_hourly` (indeks `time`, kolumny `season`, `vpd`).
3. **Agregacje** (tu liczymy **wszystkie** kolumny, a wykresy i testy tylko z nich korzystają):
   - 3.1 `daily`: `t2m_mean/max/min`, `d2m_mean`, `tp_sum`, `wind_mean/max`, `rh_mean`, `ssrd_mean`, `vpd_mean`, `season`, `season_year` (grudzień należy do zimy *następnego* roku), oraz `is_wet` (≥ 1 mm), `tp_wet`, `pet` (Hargreaves), `cwb` (P − PET), `cwb_warm` (tylko IV–IX).
   - 3.2 progi percentylowe: funkcja `doy_percentile_threshold(series, q)` (okno ±2 dni wokół dnia roku, wszystkie lata) → `is_tx90p` (Tmax > P90), `is_tn10p` (Tmin < P10, zimne noce); `is_r95p` (opad > P95 dni mokrych), `tp_r95p`.
   - 3.3 `annual`: średnie (`t2m_mean`, `d2m_mean`, `wind_mean`, `rh_mean`, `ssrd_mean`), `tp_sum`, liczniki dni ETCCDI: `summer_days_25`, `hot_days_30`, `tropical_nights_20`, `frost_days_0`, `ice_days_0`, `tx90p_days`, `tn10p_days`, `heavy_rain_20mm`, `r95p_days`; opady i susza: `wet_days`, `sdii`, `rx1day`, `cdd`, `r95ptot_pct`, `vpd_mean`, `pet_sum`, `cwb_sum`, `cwb_warm`; anomalie `t2m_anom`, `rh_anom` (`base_t2m`, `base_rh`); `trend_cols` = kolumny bez `*_anom` (anomalie dublowałyby testy).
   - 3.4 `seasonal` (MultiIndex `year` × `season`): `t2m_mean`, `rh_mean`, `tp_sum`, `d2m_mean`; `seasonal_cols`. Sezony z < 89 dniami odrzucane (zima 2000 i 2026), więc zima ma 25 lat, a reszta 26.
   - 3.5 `monthly` (rok × miesiąc, indeks `["year","month"]`): `t2m_mean`, `rh_mean`, `tp_sum`, `d2m_mean`; `monthly_cols`.
   - 3.6 `thermal`: termiczne pory roku (Gumiński), szczegóły w „Do zrobienia” (zadanie przesunięć sezonów).
4. **Testy trendu:** 4.1 roczne: autokorelacja reszt lag-1, Pearson `r1_detrended` + Spearman `rs1_detrended` (rangowa, odporna na skośność liczb dni), tabela `autocorr_df`, próg `1,96/√N ≈ 0,384`; obie wersje zgodne, jedyna istotna: `hot_days_30` ujemna (−0,42 / −0,45), `trend_summary` → `trends_df` (Sen/dekadę z 95% CI, MK p), podsumowanie w markdownie. 4.2 sezonowe: `seasonal_trends_df` (MultiIndex `metric` × `season`, + `r1_detrended`). 4.3 miesięczne: `monthly_trends_df` (MultiIndex `metric` × `month`) + `q_value` (korekta FDR Benjaminiego–Hochberga, `scipy.stats.false_discovery_control`, na wszystkie 48 testów) i `significant_fdr`. Wykres słupkowy 4×1 (T, Td, RH, opad; kolor = pora roku, pełny słupek p<0,05, * = FDR) w 5.4 pod „Testy miesięczne”. Test Hameda–Rao zakomentowany (brak `pymannkendall`). 4.4 termiczne pory roku: `thermal_trends_df`.
5. **Wyniki** (styl: `figsize=(14, 5)`, przerywana linia trendu Sena z p w legendzie, polskie opisy, komentarz w markdownie pod wykresem):
   - 5.1 Temperatura: roczne anomalie (słupki czerwone/niebieskie), T w 4 porach roku z trendami.
   - 5.2 Ekstrema ciepła: dni upalne ≥ 30 °C.
   - 5.2 dodatkowo: ciekawostka użytkownika, że szczyty upałów wypadają co ok. 9 lat (2006, 2015, 2024). Na razie bez weryfikacji; przy 26 latach raczej przypadek.
   - 5.3 Ekstrema ciepła vs zimna: jedna figura 2×1 (wykres lustrzany, ciepłe w górę, zimne w dół, trendy Sena, legenda z prawej). a) stałe progi: `hot_days_30` vs `ice_days_0`; b) percentylowe: `tx90p_days` vs `tn10p_days`. Pod spodem notatka użytkownika: lata kalendarzowe mieszają dwie zimy (ETCCDI standardowo używa lat kalendarzowych; ewentualnie dodać liczenie per sezon zimowy).
   - 5.4 Wilgotność: roczne anomalie RH (niebieskie/brązowe), T i Td z trendami (mechanizm), RH w 4 porach roku, figura 2×1: T2m (a) i Td (b) w 4 porach roku jeden pod drugim (porównanie, gdzie T rośnie szybciej niż Td).
   - 5.5 Opady i susza: siatka 2×3 wskaźników opadowych ETCCDI z trendami (wszystkie nieistotne), bilans wodny półrocza ciepłego P − PET (słupki od średniej, 3 najsuchsze lata podpisane), wniosek w markdownie.
   - 5.6 Termiczne pory roku: termogram w stylu Gumińskiego (prośba użytkownika: kropki = średnie miesięczne, łamana, pola w kolorach 6 pór, bez strzałek/podpisów) dla średniego roku 2000–2012 vs 2013–2025 (`termogram`, `thermo_monthly`, funkcja `guminski_termogram`, wspólna klasyfikacja `classify_thermal`); potem kalendarz (imshow rok × dzień) + długość zimy i lata z trendem Sena; komentarze z wnioskami.
6. **Podsumowanie wniosków:** tabela `summary_compare` + 6.1–6.6 (zmiany, brak zmian, przyczyny, rekomendacje, ograniczenia, kierunki). Archiwum usunięte przez użytkownika.

**Terminologia (łatwo pomylić):** dzień *przymrozkowy* = Tmin < 0 °C (`frost_days_0`, FD0); dzień *mroźny* = Tmax < 0 °C (`ice_days_0`, ID0).

**Testowanie:** kernel notebooka to venv `/home/lukasz/studia/ml/ml-coursework/DataScience_Geo/.venv/bin/python` (systemowy `python3` nie ma matplotlib). Notebook można sprawdzić, sklejając komórki kodu do skryptu w scratchpadzie (z `matplotlib.use("Agg")` i `savefig` zamiast `show`).

## Sprawozdanie (szkic)

- Format: DOCX generowany skryptem (wybór użytkownika, wariant „Word ze skryptu”). Zalecenia redakcyjne uczelni: marginesy L 3,5 / reszta 2,5 cm, Verdana 10, justowanie, dzielenie wyrazów, wcięcie 1,25 cm (pierwszy akapit po tytule bez wcięcia), interlinia 1,15, „Fig. n.n.” pod rysunkiem, „Tab. n.n.” nad tabelą (mniejsza czcionka/kursywa), rozdziały od nowej strony, po rozdziale od razu podrozdział, ostatni rozdział „Wnioski”, cytowania (Nazwisko, rok), literatura alfabetycznie i numerowana, twarde spacje liczba–jednostka i po jednoliterowych spójnikach, nie zaczynać zdań od „dlatego/natomiast/ponieważ/zaś”, konsekwentny przecinek dziesiętny (także na wykresach).
- `raport/export_figures.py`: wykonuje komórki notebooka (bez zmian w nim), zapisuje 7 wykresów (300 dpi, przecinki dziesiętne) do `raport/figures/` + `summary_compare.csv` + `stats.json`. Pomija robocze komórki `cf91e090`, `0a0d69ec`.
- `raport/build_report.py`: buduje `sprawozdanie_szkic.docx` (tekst wpisany w skrypcie; znaczniki `**pogrubienie**`, `[[do uzupełnienia]]` = żółte). Nadpisuje plik, więc po ręcznej edycji w Wordzie nie odpalać ponownie (albo zapisywać pod inną nazwą).
- Rozdziały: 1 Wstęp (Fig. 1.1 mapa komórki ERA5 w 1.2), 2 Dane i metody (Tab. 2.1 wskaźniki), 3 Wyniki (Fig. 3.1–3.7, Tab. 3.1), 4 ML (4.3 wyniki = zaślepka), 5 Wnioski (zmiany, rekomendacje, ograniczenia/kierunki), Literatura.
- **Styl (decyzja użytkownika):** przystępnie, nie „naukowo”: zamiast „kto co opracował i kiedy” dawać **wzór** (krótki: RH, VPD, PET, KBW, nachylenie Sena, interpolacja Gumińskiego) albo **prostą interpretację** (test MK, autokorelacja). Źródła przystępne/instytucjonalne zamiast artykułów naukowych. Metoda `R.formula(tekst, objaśnienie)` + styl „Wzór”.
- **Literatura (10 pozycji, zweryfikowane 2026-12-06 poza zaznaczonymi):** C3S 2018 (strona ERA5 w CDS), docs.scipy.org (niezweryfikowane), ETCCDI 2009 (lista 27 wskaźników), FAO 1998 (FAO-56 online, rozdz. 3, wzór 52 Hargreaves), IMGW-PIB 2020 (artykuł o termicznych porach roku: progi 0/5/15, wzmianka o metodzie Gumińskiego), IMGW-PIB 2025 (Climate of Poland 2024: Polska 1951–2024 +0,32 °C/10 lat, miasta po 1990 r. 0,53–0,77 °C/10 lat, luty 2024 rekordowo ciepły, marzec 2024 najcieplejszy od 1951), IPCC 2021 SPM (strona dała 403, niezweryfikowane), IUNG-PIB 2020 (SMSR: KBW = opad − ewapotranspiracja potencjalna; IUNG liczy PET metodą Penmana, my Hargreavesem), open-meteo.com, openstreetmap.org. Kopia skryptu sprzed uproszczenia: scratchpad `build_report_before_simplify.py`.

## Dotychczasowe wnioski (2000–2025)

**Wersja „do sprawozdania” jest w notebooku, sekcja 6 (Podsumowanie wniosków):** 6.1 co się zmienia, 6.2 co się nie zmienia, 6.3 przyczyny (czego dane nie mówią), 6.4 rekomendacje, 6.5 ograniczenia, 6.6 kierunki dalszych analiz, plus tabela `summary_compare` (2000–2012 vs 2013–2025 + trend). Po zmianach we wnioskach aktualizować **i sekcję 6, i ten plik**.

### Co się zmienia (p < 0,05)
- **Temperatura:** +0,61 °C/dekadę (p = 0,003), 9,2 → 10,2 °C między połówkami. Sezonowo: zima +1,51 (p = 0,022), lato +0,60 (p = 0,007), jesień +0,43 (p = 0,078), wiosna +0,10 (p = 0,83). Najchłodniej 2010 (−1,6), najcieplej 2024 (+1,9); od 2014 r. 9 z 12 lat powyżej średniej.
- **Zimno ubywa szybciej niż przybywa upałów:** `ice_days_0` −11,4/dekadę (p = 0,003; 36 → 18 dni), `tn10p_days` −8,8 (p = 0,004). Termiczna zima −22 dni/dekadę (p = 0,006; 53 → 19 dni); brak zimy w 7 z 25 sezonów, 6 z nich po 2013 (2014, 2015, 2020, 2022–2024). Termogram średniego roku: 2000–2012 zima 67 dni (styczeń −1,6 °C), 2013–2025 zima 0 dni (styczeń +0,2 °C), przedwiośnie 31→59, przedzimie 27→57 (zastrzeżenie: uśrednienie ukrywa pojedyncze zimy, np. 2017: 52 dni). Przymrozki `frost_days_0` tylko na granicy (p = 0,058), dalej ~77 dni/rok.
- **Upały:** `hot_days_30` +3,1/dekadę (p = 0,032; 6 → 12 dni; ujemna autokorelacja reszt, test konserwatywny), `tx90p_days` +7,4 (p = 0,042), `summer_days_25` na granicy (p = 0,057). Koniec lata termicznego +5,2 dni/dekadę (p = 0,012), początek bez zmian (~23 V).
- **Wilgotność względna:** −1,30 p.p./dekadę (p = 0,023). Mechanizm: T rośnie ~2× szybciej niż Td (+0,61 vs +0,31, Td nieistotny). Sezonowo: zima −1,84 (p = 0,010), wiosna −2,06 (p = 0,018), lato −1,55 (n.s.), jesień −0,27 (n.s.). Wiosna = marzec: RH −3,9 p.p./dekadę (p = 0,001, jedyny wynik miesięczny po FDR, q = 0,045); marzec +1,0 °C (p = 0,047) przy płaskim Td, maj Td −0,75 (p = 0,047). Miesięcy prawdopodobnie nie będzie w sprawozdaniu (decyzja użytkownika).

### Co się nie zmienia
- **Opady:** wszystkie wskaźniki (`tp_sum` ~800 mm, `wet_days`, `sdii`, `rx1day`, `r95ptot_pct`, `cdd`, ulewy) bez trendu rocznie, sezonowo i miesięcznie (wszystkie p > 0,19).
- **Susza:** bilans P − PET IV–IX średnio −160 mm, bez trendu (p = 0,63); najsuchsze 2015 (−411), 2018 (−373), 2003 (−319). PET +20 mm/dekadę (p = 0,057), VPD (p = 0,052) na granicy. Susza = zmienność, nie trend; nie pisać „susza się nasila”.
- Początek lata, okres wegetacyjny, początek wiosny, wiatr, `d2m_mean` rocznie: bez trendu.

### Przyczyny i rekomendacje
- Dane nie pozwalają na atrybucję (jeden punkt, 26 lat); przyczyny tylko z literatury (IPCC AR6, IMGW-PIB), z zastrzeżeniem o naturalnej zmienności. Rekomendacje głównie **adaptacyjne**: upały (plany, zieleń, grupy wrażliwe), woda (retencja), zimy (mniej ogrzewania, ale przymrozki dalej groźne dla upraw), monitoring (lokalna stacja, opady); mitygacja tylko na podstawie literatury.

### Sprawdzone poza notebookiem (nie cytować bez przeniesienia)
- Ostatni wiosenny przymrozek ~105. dzień roku (ok. 15 IV), bez trendu (p = 0,63); pierwszy jesienny ~300. (ok. 27 X), bez trendu.
- Lato: `ssrd` +6,2 W/m²/dekadę (p = 0,023); Td lata +0,39 °C (p = 0,042, to jest też w 4.2).

## Do zrobienia (zgodnie z poleceniem)

- [x] Trendy sezonowe temperatury.
- [x] Trendy sezonowe RH i opadu (w `seasonal`); kolejne zmienne dopisywać tam.
- [x] **Przesunięcia sezonów:** termiczne pory roku metodą Gumińskiego (interpolacja liniowa średnich miesięcznych przypisanych do 15. dnia; progi 0/5/15 °C; faza wznosząca/opadająca od minimum zimy do maksimum lata). Pipeline: `THERMAL_*`, `guminski_curve`, `thermal_rising`, `thermal_season`. Agregacja 3.6 → `daily[t2m_guminski, thermal_season, thermal_year]` i `thermal` (DOY: `wiosna_start`, `lato_start`, `lato_end`, `jesien_end`; `veg_length`; `dur_*`). Testy 4.4 `thermal_trends_df`. Wykres 5.6 (kalendarz + długość zimy i lata). `trend_summary` pomija teraz NaN per kolumna. Pozostałe opcjonalne zadania (decyzja użytkownika: techniki z polecenia to propozycje) → w sprawozdaniu jako „kierunki dalszych analiz”.
- [x] Opady i susza: SDII, Rx1day, CDD, R95pTOT, VPD, PET, bilans wodny.
- [~] (opcjonalne) Zmiany zmienności (np. odchylenie standardowe temperatury zim w czasie).
- [~] (opcjonalne) **Lata ekstremalne:** porównanie zależności (np. 2015, 2018–2019, 2024 vs lata chłodne/wilgotne).
- [~] (opcjonalne) Wiatr (kierunek/róża wiatrów) i promieniowanie (`ssrd`), na razie nieanalizowane.
- [ ] **NASTĘPNE:** Sekcja **ML** (decyzja użytkownika: target = miesięczna anomalia T, 312 obs.; wskaźniki roczne 25–26 obs. uznane za nienadające się do ML, opisane testami trendu): propozycja targetu (np. roczna/miesięczna anomalia temperatury, liczba dni upalnych, RH), ocena realności prognozy przy 26 punktach rocznych (ryzyko overfittingu, lepiej dane miesięczne/dobowe, walidacja czasowa), uczciwe ograniczenia.
- [~] (opcjonalne) Weryfikacja zgodności Open-Meteo z GRIB-ami z CDS (2000–2002) jako dowód wiarygodności źródła; ewentualna podmiana źródła, jeśli CDS dostarczy wszystkie lata.
- [x] Podział notebooka na sekcje, archiwum jako komórki raw.
- [x] Wykres ekstremów ciepła i zimna (TX90p vs dni mroźne).
- [x] Spadek RH wiosną: wyjaśniony trendami miesięcznymi (marzec), są w notebooku (4.3 + wykres).
- [~] (opcjonalne) Okres referencyjny: w parquet są dane od 1990, więc rozważyć bazę WMO 1991–2020 dla anomalii i percentyli i/lub wydłużenie analizy do 1991–2025.
- [~] Sprawozdanie końcowe: **szkic gotowy** (`sprawozdanie_szkic.docx`, opis w sekcji „Sprawozdanie”). Pierwotny plan: (po ML): rekomendacje głównie **adaptacyjne** (wynikają z obserwowanych zmian, nie wymagają znajomości przyczyny); przyczyny tylko z literatury (IPCC AR6, IMGW), z zastrzeżeniem, że dane z jednego punktu i 26 lat nie pozwalają na atrybucję. Ograniczenia: 26 lat < 30 lat WMO, ERA5 to reanaliza. Do tego: selekcja wykresów, tekst bezosobowy, rekomendacje działań (adaptacja do upałów, gospodarka wodna itp.), bibliografia.
