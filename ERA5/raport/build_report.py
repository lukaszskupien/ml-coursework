"""Generuje szkic sprawozdania (DOCX) zgodny z zaleceniami redakcyjnymi.

Najpierw wyeksportuj wykresy:   ../DataScience_Geo/.venv/bin/python raport/export_figures.py
Potem zbuduj dokument:          ../DataScience_Geo/.venv/bin/python raport/build_report.py
(oba polecenia z katalogu ERA5)

UWAGA: skrypt nadpisuje sprawozdanie_szkic.docx. Po rozpoczęciu ręcznej edycji w Wordzie
zapisuj pod inną nazwą albo nie uruchamiaj skryptu ponownie.

Znaczniki w tekście:  **pogrubienie**,  [[do uzupełnienia]] -> żółte wyróżnienie.
"""

import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
OUT = HERE.parent / "sprawozdanie_szkic.docx"

FONT = "Verdana"
TEXT_WIDTH = Cm(15)  # 21 cm - 3,5 cm - 2,5 cm

# ---------------------------------------------------------------- typografia

NBSP = " "
UNITS = r"(?:°C|°N|°E|mm|dni|dnia|dzień|p\.p\.|%|kPa|W/m²|cm|km|h|lat|lata|r\.|godzin|pkt)"


def typo(text: str) -> str:
    """Twarde spacje: liczba–jednostka, 'p = 0,05', jednoliterowe spójniki/przyimki."""
    text = re.sub(rf"(\d) (?={UNITS}(?![\wąćęłńóśźż]))", rf"\1{NBSP}", text)
    text = re.sub(r"\bp = ", f"p{NBSP}={NBSP}", text)
    text = re.sub(r"\b(Fig|Tab)\. (?=\d)", rf"\1.{NBSP}", text)
    text = re.sub(r"\bq = ", f"q{NBSP}={NBSP}", text)
    text = re.sub(r"(?<![\wąćęłńóśźż])([aiouwzAIOUWZ]) ", rf"\1{NBSP}", text)
    text = re.sub(r"(\d) (?=[–-] ?\d)", rf"\1{NBSP}", text)
    return text


def set_font(run_or_style_font, size=None, bold=None, italic=None):
    f = run_or_style_font
    f.name = FONT
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic


def set_east_asia(style):
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)


def add_runs(par, text, size=None, italic=None):
    """Dodaje tekst z obsługą **pogrubienia** i [[wyróżnienia do uzupełnienia]]."""
    for token in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", typo(text)):
        if not token:
            continue
        if token.startswith("**"):
            run = par.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("[["):
            run = par.add_run("[" + token[2:-2] + "]")
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        else:
            run = par.add_run(token)
        if size:
            run.font.size = Pt(size)
        if italic is not None:
            run.italic = italic
    return par


# ---------------------------------------------------------------- dokument


class Report:
    def __init__(self):
        self.doc = Document()
        self.after_heading = False
        self.chapter = 0
        self.fig_no = 0
        self.tab_no = 0
        self._setup()

    def _setup(self):
        doc = self.doc
        sec = doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = Cm(3.5)
        sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
        sec.different_first_page_header_footer = True

        # numer strony w stopce (bez numeru na stronie tytułowej)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        r = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = "1"
        r.append(t)
        fld.append(r)
        fp._p.append(fld)

        # automatyczne dzielenie wyrazów
        settings = doc.settings.element
        hyph = OxmlElement("w:autoHyphenation")
        hyph.set(qn("w:val"), "true")
        settings.append(hyph)
        lang = doc.styles.element.find(qn("w:docDefaults"))
        rpr_default = lang.find(qn("w:rPrDefault")).find(qn("w:rPr"))
        lang_el = OxmlElement("w:lang")
        lang_el.set(qn("w:val"), "pl-PL")
        lang_el.set(qn("w:eastAsia"), "pl-PL")
        rpr_default.append(lang_el)

        st = doc.styles
        normal = st["Normal"]
        set_font(normal.font, 10)
        set_east_asia(normal)
        pf = normal.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Cm(1.25)
        pf.line_spacing = 1.15
        pf.space_after = Pt(6)
        pf.widow_control = True

        noind = st.add_style("Tekst bez wcięcia", 1)
        noind.base_style = normal
        noind.paragraph_format.first_line_indent = Cm(0)

        lista = st.add_style("Lista punktowana", 1)
        lista.base_style = normal
        lista.paragraph_format.left_indent = Cm(0.75)
        lista.paragraph_format.first_line_indent = Cm(-0.5)
        lista.paragraph_format.space_after = Pt(3)

        lit = st.add_style("Literatura", 1)
        lit.base_style = normal
        lit.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        lit.paragraph_format.left_indent = Cm(0.75)
        lit.paragraph_format.first_line_indent = Cm(-0.75)

        cap = st.add_style("Podpis", 1)
        cap.base_style = normal
        set_font(cap.font, 9, italic=True)
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(3)
        cap.paragraph_format.space_after = Pt(10)

        wz = st.add_style("Wzór", 1)
        wz.base_style = normal
        wz.paragraph_format.first_line_indent = Cm(0)
        wz.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        wz.paragraph_format.space_before = Pt(3)
        wz.paragraph_format.space_after = Pt(6)
        wz.paragraph_format.keep_together = True

        figst = st.add_style("Rysunek", 1)
        figst.base_style = normal
        figst.paragraph_format.first_line_indent = Cm(0)
        figst.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        figst.paragraph_format.keep_with_next = True
        figst.paragraph_format.space_before = Pt(6)
        figst.paragraph_format.space_after = Pt(0)

        for name, size, before in (("Heading 1", 14, 0), ("Heading 2", 11, 12)):
            h = st[name]
            set_font(h.font, size, bold=True, italic=False)
            set_east_asia(h)
            h.font.color.rgb = RGBColor(0, 0, 0)
            hp = h.paragraph_format
            hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            hp.first_line_indent = Cm(0)
            hp.space_before = Pt(before)
            hp.space_after = Pt(6)
            hp.keep_with_next = True
        st["Heading 1"].paragraph_format.page_break_before = True

    # -- elementy tekstu

    def h1(self, title):
        self.chapter += 1
        self.fig_no = self.tab_no = 0
        self.doc.add_paragraph(f"{self.chapter}. {title}", style="Heading 1")
        self.after_heading = True

    def h1_unnumbered(self, title):
        self.doc.add_paragraph(title, style="Heading 1")
        self.after_heading = True

    def h2(self, num, title):
        self.doc.add_paragraph(f"{self.chapter}.{num}. {title}", style="Heading 2")
        self.after_heading = True

    def p(self, text):
        style = "Tekst bez wcięcia" if self.after_heading else "Normal"
        self.after_heading = False
        return add_runs(self.doc.add_paragraph(style=style), text)

    def bullets(self, items):
        for it in items:
            add_runs(self.doc.add_paragraph(style="Lista punktowana"), "– " + it)
        self.after_heading = False

    def numbered(self, items):
        for i, it in enumerate(items, 1):
            add_runs(self.doc.add_paragraph(style="Lista punktowana"), f"{i}. " + it)
        self.after_heading = False

    def formula(self, text, where=None):
        """Wzór w osobnym, wyśrodkowanym wierszu (+ opcjonalnie objaśnienie symboli pod spodem)."""
        par = self.doc.add_paragraph(style="Wzór")
        add_runs(par, text, italic=True)
        if where:
            w = self.doc.add_paragraph(style="Tekst bez wcięcia")
            add_runs(w, where, size=9)
        self.after_heading = False

    def next_fig(self):
        self.fig_no += 1
        return f"{self.chapter}.{self.fig_no}"

    def next_tab(self):
        self.tab_no += 1
        return f"{self.chapter}.{self.tab_no}"

    def figure(self, number, filename, caption, width=TEXT_WIDTH):
        par = self.doc.add_paragraph(style="Rysunek")
        par.add_run().add_picture(str(FIG / filename), width=width)
        add_runs(self.doc.add_paragraph(style="Podpis"), f"Fig. {number}. {caption}")
        self.after_heading = False

    def table(self, number, caption, header, rows, col_widths=None, source=None):
        cap = self.doc.add_paragraph(style="Podpis")
        cap.paragraph_format.space_before = Pt(10)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.keep_with_next = True
        add_runs(cap, f"Tab. {number}. {caption}")
        tbl = self.doc.add_table(rows=1, cols=len(header))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            cell = tbl.rows[0].cells[i]
            cell.paragraphs[0].style = "Tekst bez wcięcia"
            add_runs(cell.paragraphs[0], f"**{h}**", size=8)
        for row in rows:
            cells = tbl.add_row().cells
            for i, v in enumerate(row):
                cells[i].paragraphs[0].style = "Tekst bez wcięcia"
                cells[i].paragraphs[0].alignment = (
                    WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER)
                add_runs(cells[i].paragraphs[0], str(v), size=8)
        for row in tbl.rows:  # tabela w całości na jednej stronie
            tr_pr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            tr_pr.append(cant)
            for c in row.cells:
                c.paragraphs[0].paragraph_format.space_after = Pt(1)
                c.paragraphs[0].paragraph_format.keep_with_next = True
        if col_widths:
            for row in tbl.rows:
                for c, w in zip(row.cells, col_widths):
                    c.width = Cm(w)
        if source:
            s = self.doc.add_paragraph(style="Podpis")
            s.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_runs(s, source)
        self.after_heading = False

    def toc(self):
        add_runs(self.doc.add_paragraph(style="Tekst bez wcięcia"), "**Spis treści**")
        par = self.doc.add_paragraph(style="Tekst bez wcięcia")
        run = par.add_run()
        for kind, text in (("begin", None), (None, 'TOC \\o "1-2" \\h \\z \\u'), ("separate", None),
                           (None, None), ("end", None)):
            if kind:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), kind)
                run._r.append(fc)
            elif text:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = text
                run._r.append(it)
            else:
                t = OxmlElement("w:t")
                t.text = "[Kliknij prawym przyciskiem i wybierz „Aktualizuj pole”, aby wygenerować spis treści]"
                run._r.append(t)

    def page_break(self):
        self.doc.add_paragraph(style="Tekst bez wcięcia").add_run().add_break(WD_BREAK.PAGE)

    def save(self):
        self.doc.save(OUT)
        print(f"Zapisano: {OUT}")


def fmt(x, nd=1, sign=False):
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace(".", ",").replace("-", "−")


# ---------------------------------------------------------------- treść

def build():
    R = Report()
    doc = R.doc

    # ----- strona tytułowa
    for text, size, bold, space in [
        ("[[Nazwa uczelni i wydziału]]", 11, False, 0),
        ("[[Nazwa przedmiotu]]", 11, False, 140),
        ("Zmiany klimatu w rejonie Wodzisławia Śląskiego w latach 2000–2025 na podstawie reanalizy ERA5",
         16, True, 12),
        ("Sprawozdanie z eksploracyjnej analizy danych", 12, False, 200),
        ("[[Imię i nazwisko, nr albumu]]", 11, False, 6),
        ("[[Prowadzący]]", 11, False, 6),
        ("[[Miejscowość, data]]", 11, False, 0),
    ]:
        par = doc.add_paragraph(style="Tekst bez wcięcia")
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(space)
        add_runs(par, text, size=size)
        if bold:
            for r in par.runs:
                r.bold = True
    R.page_break()
    R.toc()

    # ----- 1. Wstęp
    R.h1("Wstęp")
    R.h2(1, "Cel i pytania badawcze")
    R.p("Celem pracy jest ocena zmian klimatu w rejonie Wodzisławia Śląskiego w latach 2000–2025 "
        "na podstawie godzinowych danych reanalizy ERA5 oraz wskazanie działań, które można "
        "rekomendować w świetle uzyskanych wyników. Analiza ma charakter eksploracyjny: obejmuje "
        "trendy roczne i sezonowe, dni ekstremalne, anomalie względem okresu odniesienia, zmiany "
        "wilgotności i bilansu wodnego oraz przesunięcia termicznych pór roku.")
    R.p("Sformułowano trzy pytania badawcze:")
    R.numbered([
        "Jak zmienia się klimat w badanym obszarze i jakie działania można rekomendować na podstawie dostępnych danych?",
        "Czy na podstawie wniosków z eksploracyjnej analizy danych można wykorzystać uczenie maszynowe do przewidywania przyszłych zmian?",
        "Co mogłoby być zmienną docelową (targetem) takiego modelu?",
    ])
    R.h2(2, "Obszar badań")
    fmap = R.next_fig()
    R.p(f"Wodzisław Śląski leży w południowej części województwa śląskiego, w pobliżu granicy z Czechami. "
        f"Analizę przeprowadzono dla węzła siatki ERA5 o współrzędnych 50,00°N i 18,50°E, położonego "
        f"najbliżej miasta (Fig. {fmap}). Wartości w węźle reprezentują uśrednione warunki dla komórki siatki "
        f"o wymiarach 0,25° × 0,25°, czyli ok. 18 km w kierunku wschód–zachód i 28 km w kierunku północ–południe, "
        f"a nie pomiar punktowy w mieście. Poza Wodzisławiem Śląskim komórka obejmuje m.in. Rybnik, Radlin "
        f"i Jastrzębie-Zdrój, tereny rolnicze i leśne oraz niewielki fragment terytorium Czech.")
    R.figure(fmap, "fig_map.png",
             "Komórka siatki ERA5 (0,25° × 0,25°) obejmująca Wodzisław Śląski; czerwony krzyż – węzeł siatki "
             "50,00°N 18,50°E, linie przerywane – sąsiednie komórki. Układ współrzędnych PUWG 1992 (EPSG:2180). "
             "Podkład: OpenStreetMap (www.openstreetmap.org). Źródło: opracowanie własne",
             width=Cm(12))

    # ----- 2. Dane i metody
    R.h1("Dane i metody")
    R.h2(1, "Reanaliza ERA5")
    R.p("Wykorzystano reanalizę ERA5 udostępnianą przez europejski program Copernicus (C3S, 2018). Reanaliza "
        "to „odtworzenie” pogody z przeszłości: model komputerowy atmosfery łączy się z dostępnymi pomiarami "
        "(stacje, balony, satelity), dzięki czemu otrzymuje się ciągłe dane dla każdej godziny i każdego punktu "
        "siatki o oczku 0,25°, także tam, gdzie nie ma stacji meteorologicznej. Pobrano sześć zmiennych: "
        "temperaturę powietrza i temperaturę punktu rosy na wysokości 2 m, opad, składowe wiatru na wysokości "
        "10 m oraz promieniowanie słoneczne docierające do powierzchni Ziemi. Analizowany okres obejmuje lata "
        "2000–2025, czyli 227 928 godzin.")
    R.h2(2, "Źródło danych i kontrola jakości")
    R.p("Pierwotnie dane miały zostać pobrane bezpośrednio z serwisu Copernicus Climate Data Store (CDS). "
        "Czas oczekiwania w kolejce CDS wynosił jednak ok. 5–6 h na każdy rok danych, co dla 26 lat oznaczało "
        "kilka dób oczekiwania. Z tego względu wykorzystano serwis Open-Meteo (open-meteo.com), który udostępnia "
        "tę samą reanalizę ERA5 dla tego samego punktu siatki. Dane przeliczono na jednostki stosowane w CDS "
        "(kelwiny, metry, J/m²), co pozwala później podmienić źródło bez zmian w analizie. "
        "[[Do uzupełnienia: wynik porównania z latami pobranymi z CDS]]")
    R.p("Kontrola jakości nie wykazała powtórzonych ani brakujących rekordów, a dane mają ciągły krok jednej "
        "godziny. Czas w danych podawany jest w UTC.")
    R.h2(3, "Zmienne pochodne")
    R.p("Dane godzinowe zagregowano do wartości dobowych (średnia, maksimum i minimum temperatury, suma opadu), "
        "a następnie rocznych i sezonowych. Przyjęto meteorologiczne pory roku: zimę (XII–II), wiosnę (III–V), "
        "lato (VI–VIII) i jesień (IX–XI), przy czym grudzień zaliczano do zimy następnego roku.")
    R.p("**Wilgotność względna (RH)** mówi, jaki procent pary wodnej, którą powietrze mogłoby pomieścić w danej "
        "temperaturze, faktycznie się w nim znajduje. Obliczono ją z temperatury powietrza T i temperatury punktu "
        "rosy Td, czyli temperatury, do której trzeba by ochłodzić powietrze, żeby para wodna zaczęła się skraplać "
        "(im wyższy punkt rosy, tym więcej pary wodnej w powietrzu):")
    R.formula("RH = 100 · e(Td) / e(T),     e(x) = 6,112 · exp(17,67 · x / (x + 243,5))",
              "gdzie e(x) – prężność pary wodnej nasyconej w temperaturze x [hPa], T i Td w °C.")
    R.p("**Deficyt nasycenia (VPD)** to różnica e(T) − e(Td), czyli „ile pary wodnej brakuje” powietrzu do "
        "nasycenia. Im jest większy, tym mocniej powietrze wysusza glebę i rośliny.")
    R.p("**Parowanie potencjalne (PET)** to ilość wody, która mogłaby odparować z powierzchni dobrze zaopatrzonej "
        "w wodę. Rośnie wraz z temperaturą i ilością docierającej energii słonecznej. Obliczono je uproszczonym "
        "wzorem wymagającym jedynie temperatury, zalecanym przez FAO na wypadek braku pełnych danych "
        "meteorologicznych (FAO, 1998):")
    R.formula("PET = 0,0023 · (Tśr + 17,8) · √(Tmax − Tmin) · Ra",
              "gdzie PET – parowanie potencjalne [mm/dobę], Tśr, Tmax, Tmin – średnia, maksymalna i minimalna "
              "temperatura dobowa [°C], Ra – promieniowanie słoneczne na górnej granicy atmosfery wyrażone "
              "w mm wody na dobę (zależy tylko od szerokości geograficznej i dnia roku).")
    R.p("**Klimatyczny bilans wodny (KBW)** to różnica między opadem a parowaniem potencjalnym. W Polsce jest "
        "podstawą monitoringu suszy rolniczej (IUNG-PIB, 2020). W pracy obliczono go dla półrocza ciepłego (IV–IX):")
    R.formula("KBW = P − PET",
              "gdzie P – suma opadów [mm], PET – suma parowania potencjalnego [mm]. Wartość ujemna oznacza, że "
              "więcej wody mogłoby odparować, niż spadło, czyli rośliny korzystają z zapasu wody w glebie.")
    R.h2(4, "Wskaźniki ekstremów")
    R.p("Do opisu ekstremów wykorzystano standardowe wskaźniki stosowane na świecie do porównywania zmian "
        "klimatu, zdefiniowane przez międzynarodowy zespół ekspertów ETCCDI (ETCCDI, 2009). Zestawiono je "
        "w Tab. 2.1. Część z nich ma stałe progi (np. 30 °C), a część progi względne: TX90p liczy dni cieplejsze "
        "niż 90% dni z tej samej pory roku w całym okresie, czyli dni „nietypowo gorące jak na tę porę roku”. "
        "Progi te wyznaczono osobno dla każdego dnia roku z 5-dniowego okna wokół niego, a okresem "
        "odniesienia dla progów i anomalii jest okres 2000–2025.")
    R.table(R.next_tab(), "Wskaźniki klimatyczne wykorzystane w analizie (na podstawie: ETCCDI, 2009)",
            ["Wskaźnik", "Definicja"],
            [
                ["Dni letnie (SU25)", "Tmax ≥ 25 °C"],
                ["Dni upalne", "Tmax ≥ 30 °C"],
                ["Noce tropikalne (TR20)", "Tmin > 20 °C"],
                ["Dni przymrozkowe (FD0)", "Tmin < 0 °C (przynajmniej chwilowy mróz)"],
                ["Dni mroźne (ID0)", "Tmax < 0 °C (mróz przez całą dobę)"],
                ["TX90p", "Tmax powyżej 90. percentyla dla danego dnia roku"],
                ["TN10p (zimne noce)", "Tmin poniżej 10. percentyla dla danego dnia roku"],
                ["Dni mokre (R1mm)", "opad dobowy ≥ 1 mm"],
                ["SDII", "średni opad w dniu mokrym"],
                ["Rx1day", "największy opad dobowy w roku"],
                ["R95pTOT", "udział w sumie rocznej opadów z dni bardzo mokrych (powyżej 95. percentyla)"],
                ["CDD", "najdłuższy ciąg dni bez opadu (< 1 mm)"],
                ["KBW", "P − PET w półroczu ciepłym (IV–IX)"],
            ], col_widths=[5, 10])
    R.h2(5, "Analiza trendów")
    R.p("Trend, czyli kierunek i tempo zmian w kolejnych latach, oceniono dwiema prostymi metodami, "
        "zaimplementowanymi w bibliotece SciPy (docs.scipy.org):")
    R.bullets([
        "**test Manna–Kendalla** sprawdza, czy późniejsze lata mają systematycznie wyższe (lub niższe) wartości niż wcześniejsze. Porównuje każdą parę lat i liczy, ile razy wartość wzrosła, a ile spadła. Wynikiem jest wartość p: p < 0,05 oznacza, że tak wyraźny układ wzrostów lub spadków byłby mało prawdopodobny, gdyby trendu nie było (trend istotny statystycznie);",
        "**nachylenie Sena** mówi, jak szybko zmienia się wartość. Jest to mediana nachyleń między wszystkimi parami lat, dzięki czemu pojedynczy rekordowy rok nie zniekształca wyniku:",
    ])
    R.formula("b = mediana[(yj − yi) / (j − i)]  dla wszystkich par lat i < j",
              "gdzie yi, yj – wartości w latach i oraz j. W pracy podawane jest tempo zmian na dekadę, czyli 10 · b.")
    R.p("Obie metody nie wymagają, by dane miały rozkład normalny, i są odporne na wartości odstające. Test "
        "zakłada jednak, że kolejne lata są od siebie niezależne. Sprawdzono to, licząc korelację między "
        "odchyleniem od trendu w danym roku i w roku następnym (autokorelację). Istotną autokorelację stwierdzono "
        "wyłącznie dla liczby dni upalnych. Jest ona ujemna (lata bardzo upalne przeplatają się z chłodniejszymi), "
        "co czyni test ostrożniejszym, więc nie zawyża istotności trendu.")
    R.h2(6, "Termiczne pory roku")
    R.p("Oprócz kalendarzowych pór roku wyznaczono termiczne pory roku, których granice zależą od średniej "
        "dobowej temperatury powietrza (IMGW-PIB, 2020): zima poniżej 0 °C, przedwiośnie i przedzimie 0–5 °C, "
        "wiosna i jesień 5–15 °C, lato powyżej 15 °C. Przedwiośnie od przedzimia i wiosnę od jesieni odróżnia to, "
        "czy temperatura rośnie, czy spada. Okres z temperaturą powyżej 5 °C odpowiada okresowi wegetacyjnemu.")
    R.p("Daty początku pór wyznaczono metodą Gumińskiego (IMGW-PIB, 2020). Średnią temperaturę miesiąca "
        "przypisuje się jego środkowi (15. dniowi), a między środkami sąsiednich miesięcy przyjmuje się "
        "równomierną zmianę temperatury. Pora roku zaczyna się w dniu, w którym tak poprowadzona linia przecina "
        "próg temperatury:")
    R.formula("d = d1 + (Tp − t1) / (t2 − t1) · (d2 − d1)",
              "gdzie d – dzień przejścia przez próg Tp, t1 i t2 – średnie temperatury sąsiednich miesięcy, "
              "d1 i d2 – numery dni w roku odpowiadające środkom tych miesięcy.")
    R.p("Dzięki temu pojedynczy ciepły tydzień zimą nie „rozpoczyna” wiosny. Długości pór i daty przejść "
        "obliczono dla każdego roku, a dodatkowo wykreślono termogramy średniego roku (wykres średnich "
        "miesięcznych temperatur) dla okresów 2000–2012 i 2013–2025.")

    # ----- 3. Wyniki
    R.h1("Wyniki")
    R.h2(1, "Temperatura powietrza")
    f1, f2 = R.next_fig(), R.next_fig()
    R.p(f"Średnia roczna temperatura powietrza w latach 2000–2025 wyniosła 9,70 °C. Stwierdzono istotny "
        f"trend wzrostowy o **0,61 °C na dekadę** (p = 0,003), co w całym okresie odpowiada wzrostowi o ok. 1,5 °C "
        f"(Fig. {f1}). Najchłodniejszym rokiem był 2010 (anomalia −1,6 °C), a najcieplejszym 2024 (+1,9 °C). "
        f"Od 2014 r. przeważają lata cieplejsze od średniej wieloletniej (9 z 12). Tempo ocieplenia jest "
        f"wyraźnie wyższe niż średnio dla Polski w latach 1951–2024 (0,32 °C na dekadę; IMGW-PIB, 2025). "
        f"Wynika to z krótszego i nowszego okresu analizy, bo ocieplenie przyspieszyło: dla dużych polskich "
        f"miast tempo wzrostu temperatury po 1990 r. wynosiło 0,53–0,77 °C na dekadę (IMGW-PIB, 2025), "
        f"a wynik dla Wodzisławia Śląskiego mieści się w tym zakresie.")
    R.figure(f1, "fig_t2m_anom.png",
             "Roczne anomalie średniej temperatury powietrza na wysokości 2 m względem średniej 2000–2025 (9,70 °C); "
             "kolor czerwony – lata cieplejsze, niebieski – chłodniejsze od średniej, linia przerywana – trend Sena. "
             "Źródło: opracowanie własne na podstawie danych ERA5")
    R.p(f"Ocieplenie nie przebiega równomiernie w ciągu roku (Fig. {f2}a). Najszybciej ociepla się zima "
        f"(+1,51 °C na dekadę, p = 0,022) i lato (+0,60 °C na dekadę, p = 0,007). Trend jesienny jest na granicy "
        f"istotności (+0,43 °C na dekadę, p = 0,078), a średnia temperatura wiosny praktycznie się nie zmienia "
        f"(+0,10 °C na dekadę, p = 0,827). Brak trendu wiosennego wynika ze znoszenia się zmian w poszczególnych "
        f"miesiącach: marzec się ociepla, a maj wykazuje słabą, nieistotną tendencję spadkową.")
    R.figure(f2, "fig_t2m_td_seasons.png",
             "Średnia temperatura powietrza (a) i temperatura punktu rosy (b) w meteorologicznych porach roku "
             "z trendami Sena; w legendzie tempo zmian na dekadę i wartość p testu Manna–Kendalla. "
             "Źródło: opracowanie własne na podstawie danych ERA5")

    R.h2(2, "Ekstrema temperatury")
    f3 = R.next_fig()
    R.p(f"Ubywa dni chłodnych szybciej, niż przybywa dni gorących (Fig. {f3}). Liczba dni mroźnych "
        f"(mróz przez całą dobę) maleje o **11,4 dnia na dekadę** (p = 0,003): średnio z 36 dni w latach 2000–2012 "
        f"do 18 dni w latach 2013–2025. Liczba zimnych nocy (TN10p) maleje o 8,8 dnia na dekadę (p = 0,004). "
        f"Liczba dni przymrozkowych spada wolniej i jedynie na granicy istotności (−10 dni na dekadę, p = 0,058), "
        f"a ich średnia liczba w drugiej połowie okresu nadal wynosi ok. 77 dni w roku.")
    R.p("Liczba dni upalnych rośnie o **3,1 dnia na dekadę** (p = 0,032), średnio z 6 do 12 dni w roku. "
        "Rekordowe były lata 2015 (29 dni) i 2024 (27 dni), a w 2008 r. nie odnotowano ani jednego dnia upalnego. "
        "Liczba dni nietypowo gorących (TX90p) rośnie o 7,4 dnia na dekadę (p = 0,042), a dni letnich – na granicy "
        "istotności (+6,2 dnia na dekadę, p = 0,057). Noce tropikalne praktycznie nie występują (średnio poniżej "
        "jednej w roku), co częściowo wynika z wygładzania lokalnych warunków w siatce ERA5.")
    R.figure(f3, "fig_extremes.png",
             "Ekstrema ciepła (słupki w górę) i zimna (słupki w dół): a) progi stałe – dni upalne (Tmax ≥ 30 °C) "
             "i dni mroźne (Tmax < 0 °C); b) progi percentylowe – dni TX90p i zimne noce TN10p; linie przerywane – "
             "trendy Sena. Źródło: opracowanie własne na podstawie danych ERA5")

    R.h2(3, "Wilgotność powietrza")
    f4 = R.next_fig()
    R.p(f"Średnia wilgotność względna wyniosła 76,1 % i maleje o **1,3 p.p. na dekadę** (p = 0,023). "
        f"Po 2017 r. dodatnie anomalie występowały rzadko i były niewielkie (maksymalnie +0,4 p.p.; Fig. {f4}). "
        f"Spadek wilgotności względnej nie oznacza ubywania pary wodnej w powietrzu. Temperatura punktu rosy, "
        f"będąca miarą zawartości pary wodnej, rośnie wolniej niż temperatura powietrza (+0,31 wobec +0,61 °C na "
        f"dekadę) i bez istotnego trendu (p = 0,113). Cieplejsze powietrze mogłoby pomieścić więcej pary wodnej, "
        f"przez co jest względnie suchsze.")
    R.figure(f4, "fig_rh_anom.png",
             "Roczne anomalie średniej wilgotności względnej względem średniej 2000–2025 z trendem Sena; "
             "kolor brązowy – lata suchsze, niebieski – wilgotniejsze od średniej. "
             "Źródło: opracowanie własne na podstawie danych ERA5")
    R.p(f"Sezonowo wilgotność względna maleje istotnie zimą (−1,8 p.p. na dekadę, p = 0,010) i wiosną "
        f"(−2,1 p.p. na dekadę, p = 0,018). Zimą mechanizm jest taki sam jak w skali roku: temperatura powietrza "
        f"rośnie szybciej niż temperatura punktu rosy (+1,51 wobec +1,20 °C na dekadę; Fig. {f2}). Spadek wiosenny "
        f"pochodzi głównie z marca, w którym wilgotność maleje o 3,9 p.p. na dekadę (p = 0,001). Jest to jedyny "
        f"trend miesięczny, który pozostaje istotny także po uwzględnieniu, że testowano wiele miesięcy naraz "
        f"(przy wielu testach część „istotnych” wyników może wyjść przypadkiem).")

    R.h2(4, "Opady i bilans wodny")
    f5 = R.next_fig()
    R.p("Średnia roczna suma opadów wyniosła 796 mm, przy dużej zmienności między latami: od 566 mm w 2015 r. "
        "do 1037 mm w 2010 r. Żaden ze wskaźników opadowych (suma roczna, liczba dni mokrych, SDII, Rx1day, "
        "R95pTOT, CDD, liczba dni z opadem ≥ 20 mm) nie wykazuje istotnego trendu (wszystkie p > 0,19). Brak "
        "trendów dotyczy również sum sezonowych i miesięcznych.")
    R.p(f"Klimatyczny bilans wodny półrocza ciepłego jest w każdym roku ujemny, średnio −160 mm (Fig. {f5}). "
        f"Bilans nie wykazuje trendu (p = 0,631), lecz silnie zmienia się z roku na rok. Najbardziej deficytowe "
        f"były lata 2015 (−411 mm), 2018 (−373 mm) i 2003 (−319 mm). Parowanie potencjalne rośnie o 20 mm na "
        f"dekadę, a deficyt nasycenia również wykazuje wzrost; oba trendy są na granicy istotności (p = 0,057 "
        f"i p = 0,052). W analizowanym okresie susza jest zatem przejawem zmienności z roku na rok, a nie trendu. "
        f"Rosnące zapotrzebowanie atmosfery na wodę może jednak pogłębiać deficyt w przyszłych latach suchych.")
    R.figure(f5, "fig_cwb.png",
             "Klimatyczny bilans wodny półrocza ciepłego (IV–IX, opad minus parowanie potencjalne) na tle średniej "
             "wieloletniej; kolor brązowy – lata suchsze, niebieski – wilgotniejsze od średniej; opisano trzy "
             "najsuchsze lata. Źródło: opracowanie własne na podstawie danych ERA5")

    R.h2(5, "Termiczne pory roku")
    f6, f7 = R.next_fig(), R.next_fig()
    R.p(f"Porównanie termogramów średniego roku (Fig. {f6}) wskazuje na wyraźną zmianę struktury pór roku. "
        f"W latach 2000–2012 średnia temperatura stycznia wynosiła −1,6 °C, a termiczna zima trwała 67 dni. "
        f"W latach 2013–2025 średnia stycznia wzrosła do +0,2 °C i w średnim roku termiczna zima nie występuje. "
        f"Jej miejsce zajmują wydłużone przedwiośnie (z 31 do 59 dni) i przedzimie (z 27 do 57 dni). Lato "
        f"wydłużyło się nieznacznie, ze 110 do 116 dni. Termogram średniego roku ukrywa pojedyncze mroźne zimy, "
        f"które po 2013 r. nadal występowały (np. 52 dni w 2017 r.).")
    R.figure(f6, "fig_termogram.png",
             "Termogramy średniego roku dla okresów 2000–2012 i 2013–2025 z termicznymi porami roku wyznaczonymi "
             "metodą Gumińskiego; punkty – średnie miesięczne temperatury powietrza, linie przerywane – progi 5 i 15 °C. "
             "Źródło: opracowanie własne na podstawie danych ERA5")
    R.p(f"Analiza poszczególnych lat (Fig. {f7}) potwierdza ten obraz. Termiczna zima skraca się o **22 dni na "
        f"dekadę** (p = 0,006), średnio z 53 do 19 dni. W 7 z 25 sezonów zimowych nie wystąpiła wcale, w tym "
        f"w 6 z ostatnich 12 (2014, 2015, 2020, 2022, 2023 i 2024). Koniec termicznego lata przesuwa się o 5,2 dnia "
        f"na dekadę później (p = 0,012), przy niezmienionym początku (średnio 23 maja; p = 0,842). Wydłużenie lata "
        f"(+4,1 dnia na dekadę), wcześniejszy początek wiosny (−5,8 dnia na dekadę) i wydłużenie okresu "
        f"wegetacyjnego nie są istotne statystycznie. Wyjątkowy był rok 2024, w którym termiczna wiosna zaczęła "
        f"się już na początku lutego. Zgadza się to z danymi dla całej Polski: luty 2024 r. był rekordowo ciepły, "
        f"a marzec 2024 r. był najcieplejszym marcem od co najmniej 1951 r. (IMGW-PIB, 2025).")
    R.figure(f7, "fig_thermal_calendar.png",
             "Termiczne pory roku w kolejnych latach (a) oraz długość termicznej zimy i lata z trendem Sena (b); "
             "metoda Gumińskiego. Źródło: opracowanie własne na podstawie danych ERA5")

    R.h2(6, "Zestawienie zmian")
    t1 = R.next_tab()
    R.p(f"Najważniejsze zmiany zestawiono w Tab. {t1}, porównując średnie z dwóch połówek okresu badań "
        f"z wynikami testu trendu dla całego okresu.")
    cmp = pd.read_csv(FIG / "summary_compare.csv", index_col=0)
    rows = []
    for name, r in cmp.iterrows():
        nd = 0 if "(mm)" in name else 1
        rows.append([name, fmt(r["2000–2012"], nd), fmt(r["2013–2025"], nd), fmt(r["zmiana"], nd, sign=True),
                     fmt(r["slope_per_decade"], 2, sign=True), fmt(r["p_value"], 3)])
    R.table(t1, "Średnie wartości wybranych wskaźników w latach 2000–2012 i 2013–2025 oraz trend Sena "
                "i wartość p testu Manna–Kendalla dla lat 2000–2025",
            ["Wskaźnik", "2000–2012", "2013–2025", "Zmiana", "Trend na dekadę", "p"],
            rows, col_widths=[5.2, 1.9, 1.9, 1.8, 2.3, 1.4],
            source="Źródło: opracowanie własne na podstawie danych ERA5")

    # ----- 4. ML
    R.h1("Możliwości prognozowania z użyciem uczenia maszynowego")
    R.h2(1, "Proponowane zmienne docelowe")
    R.p("Spośród zmiennych o wyraźnym sygnale w eksploracyjnej analizie danych jako zmienną docelową modelu "
        "zaproponowano **miesięczną anomalię temperatury powietrza**. Ma ona największą liczbę obserwacji "
        "(312 miesięcy), wyraźny i istotny trend oraz pozwala uwzględnić sezonowość.")
    R.p("Wskaźniki roczne, choć najsilniej związane z rekomendacjami adaptacyjnymi, nie nadają się do "
        "uczenia maszynowego:")
    R.bullets([
        "**roczna liczba dni upalnych lub dni mroźnych** – zaledwie 26 obserwacji o dużej zmienności z roku na rok;",
        "**długość termicznej zimy** – najsilniejszy sygnał zmiany sezonowości, lecz tylko 25 obserwacji.",
    ])
    R.p("Przy kilkudziesięciu punktach nie da się wydzielić wiarygodnego zbioru uczącego i testowego, "
        "a model nauczyłby się raczej przypadkowych wahań niż rzeczywistej zależności. Zmiany tych "
        "wskaźników opisano więc testami trendu (rozdz. 3), a nie modelem.")
    R.p("Opady i bilans wodny również nie są dobrym celem prognozy: w analizowanym okresie nie wykazują "
        "trendu, a ich zmienność z roku na rok jest znacznie większa niż ewentualne zmiany długookresowe.")
    R.h2(2, "Ograniczenia")
    R.p("Prognozowanie zmian klimatu na kolejne dekady wyłącznie na podstawie 26 lat danych z jednego punktu "
        "jest silnie ograniczone. Model uczony na takich danych odtwarza przede wszystkim trend i cykl roczny, "
        "a ekstrapolacja trendu poza zakres danych zakłada, że dotychczasowe tempo zmian się utrzyma. W danych "
        "brak czynników wymuszających zmiany klimatu (np. stężenia gazów cieplarnianych), dlatego projekcje "
        "długoterminowe należą do domeny modeli klimatycznych. Uczenie maszynowe może natomiast wspierać "
        "krótkoterminowe prognozy i ocenę, czy przyszłe obserwacje odbiegają od dotychczasowych tendencji. "
        "Wiarygodna ocena modelu wymaga walidacji czasowej (uczenie na wcześniejszych, test na późniejszych latach) "
        "i porównania z prostym modelem odniesienia, np. średnią wieloletnią.")
    R.h2(3, "Wyniki modelu")
    R.p("[[Do uzupełnienia po wykonaniu sekcji ML w notebooku: wybrany target, model, podział 2000–2019 / 2020–2025, "
        "metryki w porównaniu z modelem odniesienia, wykres prognozy vs obserwacje]]")

    # ----- 5. Wnioski
    R.h1("Wnioski")
    R.h2(1, "Zmiany klimatu w rejonie Wodzisławia Śląskiego")
    R.numbered([
        "W latach 2000–2025 średnia temperatura powietrza wzrosła istotnie, o 0,61 °C na dekadę. Najszybciej ocieplają się zima i lato, a wiosna nie wykazuje zmian.",
        "Ubywa zimna szybciej, niż przybywa upałów. Liczba dni mroźnych zmniejszyła się o połowę, a termiczna zima skraca się o ok. 22 dni na dekadę i w 6 z ostatnich 12 sezonów nie wystąpiła.",
        "Liczba dni upalnych podwoiła się (średnio z 6 do 12 dni w roku), a termiczne lato kończy się później.",
        "Wilgotność względna maleje, ponieważ zawartość pary wodnej w powietrzu nie nadąża za wzrostem temperatury.",
        "Opady i klimatyczny bilans wodny nie wykazują trendu. Susza jest w badanym okresie przejawem dużej zmienności z roku na rok, przy rosnącym na granicy istotności parowaniu potencjalnym.",
        "Dane pozwalają opisać zmiany, lecz nie ustalić ich przyczyn. Zaobserwowane tendencje są zgodne z ociepleniem obserwowanym w całej Polsce (IMGW-PIB, 2025), a według IPCC (2021) za współczesne ocieplenie odpowiada jednoznacznie działalność człowieka.",
    ])
    R.h2(2, "Rekomendacje")
    R.p("Rekomendacje dotyczą przede wszystkim adaptacji do zmian, ponieważ wynikają bezpośrednio z obserwacji "
        "i nie wymagają znajomości przyczyn:")
    R.bullets([
        "**upały** – plany działania na wypadek fal upałów i systemy ostrzegania, zwiększanie powierzchni zieleni i zacienienia w mieście, opieka nad grupami wrażliwymi;",
        "**gospodarka wodna** – retencja wód opadowych (mała retencja, zbieranie deszczówki, ograniczanie uszczelniania powierzchni) oraz plany na wypadek suszy dla rolnictwa i zieleni miejskiej;",
        "**zimy** – mniejsze zapotrzebowanie na ogrzewanie i utrzymanie dróg zimą, przy utrzymującym się ryzyku przymrozków dla upraw i sadów;",
        "**monitoring** – dalsza obserwacja zmian, najlepiej z wykorzystaniem lokalnej stacji pomiarowej, szczególnie dla opadów.",
    ])
    R.p("Działania ograniczające przyczyny zmian klimatu, w tym redukcja emisji gazów cieplarnianych, "
        "znajdują uzasadnienie w literaturze (IPCC, 2021), a nie bezpośrednio w analizowanych danych.")
    R.h2(3, "Ograniczenia i kierunki dalszych analiz")
    R.p("Okres 26 lat jest krótszy niż 30-letni okres stosowany przez WMO do opisu klimatu, a okres "
        "odniesienia 2000–2025 nie jest okresem standardowym. ERA5 jest reanalizą o rozdzielczości ok. 25–30 km, "
        "która wygładza zjawiska lokalne, a opad jest w niej odwzorowany najsłabiej. Wyniki dotyczą jednego węzła "
        "siatki. Przy dużej liczbie testów część wyników z p bliskim 0,05 może być przypadkowa; najbardziej "
        "wiarygodne są wyniki z p < 0,01. Metoda Gumińskiego opiera się na średnich miesięcznych, co ogranicza "
        "dokładność dat pór roku do kilku dni.")
    R.p("Jako kierunki dalszych analiz wskazuje się: wydłużenie okresu do lat 1991–2025 ze standardowym okresem "
        "odniesienia 1991–2020, porównanie z danymi stacyjnymi IMGW-PIB, porównanie lat skrajnych (np. 2010 "
        "i 2015), analizę zmian zmienności międzyrocznej oraz analizę wiatru i promieniowania słonecznego.")

    # ----- Literatura
    R.h1_unnumbered("Literatura")
    refs = [
        "C3S (Copernicus Climate Change Service), 2018: ERA5 hourly data on single levels from 1940 to present. Copernicus Climate Data Store. https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels, dostęp: grudzień 2026.",
        "docs.scipy.org: SciPy – dokumentacja funkcji scipy.stats.kendalltau i scipy.stats.theilslopes. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.theilslopes.html, dostęp: [[miesiąc rok – sprawdzić]]",
        "ETCCDI, 2009: Climate Change Indices – Definitions of the 27 core indices. https://etccdi.pacificclimate.org/list_27_indices.shtml, dostęp: grudzień 2026.",
        "FAO, 1998: Crop evapotranspiration – Guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56, rozdz. 3 (wzór 52). https://www.fao.org/4/x0490e/x0490e07.htm, dostęp: grudzień 2026.",
        "IMGW-PIB, 2020: Początek kalendarzowej jesieni 2020 roku. https://imgw.pl/wydarzenia/poczatek-kalendarzowej-jesieni-2020-roku, dostęp: grudzień 2026.",
        "IMGW-PIB, 2025: Climate of Poland 2024. Instytut Meteorologii i Gospodarki Wodnej – Państwowy Instytut Badawczy, Warszawa. https://imgw.pl/wp-content/uploads/2025/07/CLIMATE-OF-POLAND-2024.pdf, dostęp: grudzień 2026.",
        "IPCC, 2021: Summary for Policymakers. W: Climate Change 2021: The Physical Science Basis. Cambridge University Press, Cambridge. https://www.ipcc.ch/report/ar6/wg1/chapter/summary-for-policymakers/, dostęp: [[miesiąc rok – sprawdzić]]",
        "IUNG-PIB, 2020: System Monitoringu Suszy Rolniczej – O systemie. https://susza.iung.pulawy.pl/system/, dostęp: grudzień 2026.",
        "open-meteo.com: Historical Weather API. https://open-meteo.com/en/docs/historical-weather-api, dostęp: grudzień 2026.",
        "www.openstreetmap.org: OpenStreetMap – podkład mapowy. https://www.openstreetmap.org, dostęp: grudzień 2026.",
    ]
    for i, ref in enumerate(refs, 1):
        add_runs(doc.add_paragraph(style="Literatura"), f"{i}. {ref}")

    R.save()


if __name__ == "__main__":
    build()
