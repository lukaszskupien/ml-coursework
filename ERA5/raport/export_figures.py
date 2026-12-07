"""Eksport wykresów i tabel z eda.ipynb do sprawozdania.

Uruchamia komórki kodu notebooka (bez zmian w samym notebooku), zapisuje wybrane
wykresy jako PNG (300 dpi) z przecinkiem dziesiętnym oraz tabelę porównawczą do CSV.

Uruchomienie (z katalogu ERA5):
    ../DataScience_Geo/.venv/bin/python raport/export_figures.py
"""

import json
import os
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.text import Text

ERA5_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ERA5_DIR / "raport" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
os.chdir(ERA5_DIR)

# id komórki notebooka -> nazwa pliku w sprawozdaniu
FIGURES = {
    "era5-cell-map": "fig_map.png",
    "7c2507b6": "fig_t2m_anom.png",
    "e4a65d5f": "fig_t2m_td_seasons.png",
    "876379fb": "fig_extremes.png",
    "rh-anom-plot": "fig_rh_anom.png",
    "cwb-plot": "fig_cwb.png",
    "termogram-plot": "fig_termogram.png",
    "thermal-plot": "fig_thermal_calendar.png",
}
# komórki robocze, które nie są potrzebne (lub psują Run All)
SKIP = {"cf91e090", "0a0d69ec"}

DECIMAL_DOT = re.compile(r"(?<=\d)\.(?=\d)")


def to_comma(text: str) -> str:
    return DECIMAL_DOT.sub(",", text)


def commas_in_figure(fig) -> None:
    """Zamienia kropki dziesiętne na przecinki we wszystkich napisach figury."""
    fig.canvas.draw()  # wygeneruj etykiety osi
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            labels = [t.get_text() for t in axis.get_ticklabels()]
            if any(DECIMAL_DOT.search(l) for l in labels):
                axis.set_ticks(axis.get_ticklocs())
                axis.set_ticklabels([to_comma(l) for l in labels])
    for t in fig.findobj(Text):
        s = t.get_text()
        if DECIMAL_DOT.search(s):
            t.set_text(to_comma(s))


current_cell = {"id": None}


def show_hook(*args, **kwargs):
    fig = plt.gcf()
    name = FIGURES.get(current_cell["id"])
    if name:
        commas_in_figure(fig)
        fig.savefig(OUT_DIR / name, dpi=300, bbox_inches="tight")
        print(f"[zapisano] {name}")
    plt.close("all")


plt.show = show_hook

nb = json.loads((ERA5_DIR / "eda.ipynb").read_text())
ns = {"display": lambda *a, **k: None}
for cell in nb["cells"]:
    if cell["cell_type"] != "code" or cell.get("id") in SKIP:
        continue
    src = "".join(cell["source"])
    src = "\n".join(l for l in src.splitlines() if not l.strip().startswith(("%", "!")))
    src = src.replace("from IPython.display import display", "")
    current_cell["id"] = cell.get("id")
    exec(compile(src, f"cell_{cell.get('id')}", "exec"), ns)

# tabela porównawcza i liczby kontrolne do tekstu
ns["summary_compare"].to_csv(OUT_DIR / "summary_compare.csv")
annual = ns["annual"]
stats = {
    "tp_mean": float(annual["tp_sum"].mean()),
    "tp_min_year": int(annual["tp_sum"].idxmin()), "tp_min": float(annual["tp_sum"].min()),
    "tp_max_year": int(annual["tp_sum"].idxmax()), "tp_max": float(annual["tp_sum"].max()),
    "cwb_warm_mean": float(annual["cwb_warm"].mean()),
    "t2m_mean": float(annual["t2m_mean"].mean()),
    "rh_mean": float(annual["rh_mean"].mean()),
    "n_hours": int(len(ns["df_hourly"])),
}
(OUT_DIR / "stats.json").write_text(json.dumps(stats, indent=2))
print(json.dumps(stats, indent=2))
