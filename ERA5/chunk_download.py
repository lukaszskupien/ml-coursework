"""Pobieranie ERA5 (GRIB) z CDS rok po roku - bez dublowania zleceń.

Zasady:
- przed wysłaniem zlecenia o dany rok sprawdzamy kolejno:
  1) czy plik GRIB już jest na dysku,
  2) czy w lokalnym pliku stanu (jobs.json) jest zapisane zlecenie dla tego roku,
  3) czy na koncie CDS jest już zlecenie dla tego roku (accepted / running / successful).
  Jeśli coś znajdziemy - podpinamy się pod istniejące zlecenie, nic nie wysyłamy.
- każde zlecenie wysyłamy MAKSYMALNIE RAZ (klient do wysyłki ma wyłączone ponawianie).
  Ponawiane jest tylko pobieranie gotowego pliku - to nie tworzy nowego zlecenia w kolejce.
- zlecenia z błędem (failed / rejected) NIE są wysyłane ponownie automatycznie.
  Żeby wysłać rok jeszcze raz: ustaw RESUBMIT_FAILED = True albo usuń ten rok z jobs.json.
- skrypt NIE kasuje niczego z kolejki CDS (stara wersja kasowała wiszące zlecenia przy starcie!).
- można go spokojnie przerwać (Ctrl+C) i uruchomić ponownie - podepnie się pod to, co już czeka.
"""

from pathlib import Path
import json
import shutil
import time
import zipfile

from cdsapi.api import get_url_key_verify
from ecmwf.datastores import Client

RAW_DIR = Path("data/raw_wodzislaw_grib_2000_2025")
RAW_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = RAW_DIR / "jobs.json"  # rok -> request_id zlecenia w CDS

COLLECTION = "reanalysis-era5-single-levels"
YEARS = list(range(2000, 2026))

# Ile zleceń naraz może czekać w kolejce CDS. Więcej = szybciej łącznie
# (CDS przetwarza je równolegle), ale CDS ma limity na użytkownika.
MAX_ACTIVE = 3
POLL_EVERY_S = 120  # co ile sekund sprawdzać status zleceń
RESUBMIT_FAILED = True

# Dokładny węzeł siatki ERA5 dla Wodzisławia Śląskiego (1 punkt zamiast 4)
AREA = [50.00, 18.50, 50.00, 18.50]
MONTHS = [f"{m:02d}" for m in range(1, 13)]
DAYS = [f"{d:02d}" for d in range(1, 32)]
HOURS = [f"{h:02d}:00" for h in range(24)]

VARIABLES = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "total_precipitation",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "surface_solar_radiation_downwards",
]

ACTIVE = ("accepted", "running")
FAILED = ("failed", "rejected", "dismissed", "deleted")


def build_request(year: int) -> dict:
    return {
        "product_type": ["reanalysis"],
        "variable": VARIABLES,
        "year": [str(year)],
        "month": MONTHS,
        "day": DAYS,
        "time": HOURS,
        "data_format": "grib",
        "download_format": "unarchived",
        "area": AREA,
    }


def target_path(year: int) -> Path:
    return RAW_DIR / f"era5_hourly_{year}.grib"


# ---------- stan lokalny ----------

def load_state() -> dict[int, str]:
    if STATE_FILE.exists():
        return {int(k): v for k, v in json.loads(STATE_FILE.read_text()).items()}
    return {}


def save_state(state: dict[int, str]) -> None:
    STATE_FILE.write_text(json.dumps({str(k): v for k, v in sorted(state.items())}, indent=2))


# ---------- CDS ----------

def make_clients() -> tuple[Client, Client]:
    """Dwa klienty z tym samym kluczem z ~/.cdsapirc:
    - `api`    : odczyt statusów i pobieranie plików (z ponawianiem przy błędach sieci),
    - `submit` : TYLKO wysyłanie zleceń, maximum_tries=1 -> żadnego automatycznego ponawiania
                 (ponowiony POST mógłby założyć drugie zlecenie o ten sam rok).
    """
    url, key, verify = get_url_key_verify(None, None, None)
    api = Client(url=url, key=key, verify=verify, timeout=180, retry_after=30, maximum_tries=10)
    submit = Client(url=url, key=key, verify=verify, timeout=180, maximum_tries=1)
    return api, submit


def year_of_request(request: dict) -> int | None:
    """Zwraca rok, jeśli zlecenie to nasz pakiet (ten sam punkt, wszystkie zmienne, jeden rok)."""
    years = request.get("year")
    if isinstance(years, str):
        years = [years]
    if not years or len(years) != 1:
        return None
    area = [float(a) for a in request.get("area", [])]
    if area != AREA or set(request.get("variable", [])) != set(VARIABLES):
        return None
    return int(years[0])


def find_remote_jobs(api: Client) -> dict[int, tuple[str, str]]:
    """Przegląda zlecenia na koncie CDS -> {rok: (request_id, status)}.
    Przy kilku zleceniach o ten sam rok wybiera najlepsze: successful > running > accepted."""
    rank = {"successful": 3, "running": 2, "accepted": 1}
    found: dict[int, tuple[str, str]] = {}
    jobs = api.get_jobs(limit=100, sortby="-created", status=["accepted", "running", "successful"])
    while jobs is not None:
        for job in jobs.json.get("jobs", []):
            if job.get("processID") != COLLECTION:
                continue
            try:
                year = year_of_request(api.get_remote(job["jobID"]).request)
            except Exception as exc:  # pojedyncze zlecenie bez metadanych - pomijamy
                print(f"[INFO] Nie odczytano zlecenia {job['jobID']}: {exc}")
                continue
            if year is None:
                continue
            status = job.get("status", "")
            if year not in found or rank.get(status, 0) > rank.get(found[year][1], 0):
                found[year] = (job["jobID"], status)
        jobs = jobs.next
    return found


def get_status(api: Client, request_id: str) -> str:
    try:
        return api.get_remote(request_id).status
    except Exception as exc:
        # zlecenia już nie ma w CDS (np. wygasło) albo chwilowy błąd sieci
        print(f"[INFO] Nie udało się odczytać statusu {request_id}: {exc}")
        return "unknown"


def download_job(api: Client, year: int, request_id: str) -> bool:
    """Pobiera wynik gotowego zlecenia. Ponowienie pobierania NIE tworzy nowego zlecenia."""
    target = target_path(year)
    tmp_file = RAW_DIR / f"_tmp_{year}.download"
    try:
        api.get_remote(request_id).download(str(tmp_file))
    except Exception as exc:
        print(f"[{year}] [BŁĄD POBIERANIA] {exc} - spróbuję przy następnym sprawdzeniu")
        tmp_file.unlink(missing_ok=True)
        return False

    if zipfile.is_zipfile(tmp_file):
        extract_dir = RAW_DIR / f"_extract_{year}"
        extract_dir.mkdir(exist_ok=True)
        with zipfile.ZipFile(tmp_file, "r") as zf:
            zf.extractall(extract_dir)
        with open(target, "wb") as out_f:
            for gf in sorted(extract_dir.glob("*.grib")):
                out_f.write(gf.read_bytes())
        shutil.rmtree(extract_dir)
        tmp_file.unlink()
    else:
        tmp_file.replace(target)
    print(f"[{year}] [GOTOWE] {target.name}")
    return True


def submit_year(submit: Client, year: int) -> str | None:
    """Wysyła zlecenie o rok DOKŁADNIE RAZ. Przy błędzie nie ponawia (zlecenie mogło dojść
    do CDS mimo błędu) - kolejne uruchomienie skryptu znajdzie je na koncie."""
    try:
        remote = submit.submit(COLLECTION, build_request(year))
    except Exception as exc:
        print(f"[{year}] [BŁĄD WYSYŁKI] {exc}")
        print(f"[{year}] Nie ponawiam. Sprawdź zlecenia na stronie CDS i uruchom skrypt ponownie.")
        return None
    print(f"[{year}] [WYSŁANO] request_id={remote.request_id}")
    return remote.request_id


# ---------- główna pętla ----------

def main() -> None:
    api, submit = make_clients()
    state = load_state()

    todo = [y for y in YEARS if not target_path(y).exists()]
    for y in YEARS:
        if y not in todo:
            print(f"[{y}] [POMINIĘTO] plik już jest")
    if not todo:
        print("Wszystkie lata pobrane.")
        return

    # 1) zlecenia, które już są na koncie CDS (np. z poprzednich uruchomień)
    print("Sprawdzam zlecenia na koncie CDS...")
    remote_jobs = find_remote_jobs(api)
    for y in todo:
        if y in remote_jobs and state.get(y) != remote_jobs[y][0]:
            rid, status = remote_jobs[y]
            print(f"[{y}] [ZNALEZIONO W CDS] {rid} ({status}) - podpinam się, nie wysyłam nowego")
            state[y] = rid
    save_state(state)

    blocked: set[int] = set()  # lata z nieudanym zleceniem lub błędem wysyłki - nie ruszamy
    while True:
        todo = [y for y in todo if not target_path(y).exists()]
        if not todo:
            break

        # 2) status istniejących zleceń
        active = 0
        for y in todo:
            rid = state.get(y)
            if rid is None or y in blocked:
                continue
            status = get_status(api, rid)
            if status == "successful":
                download_job(api, y, rid)
            elif status in ACTIVE:
                active += 1
            elif status in FAILED or status == "unknown":
                if RESUBMIT_FAILED and status in FAILED:
                    print(f"[{y}] zlecenie {rid} ma status {status} - wyślę ponownie (RESUBMIT_FAILED)")
                    state.pop(y)
                    save_state(state)
                else:
                    print(f"[{y}] zlecenie {rid} ma status {status} - pomijam (nie wysyłam ponownie)")
                    blocked.add(y)

        # 3) nowe zlecenia tylko dla lat bez żadnego zlecenia, do limitu MAX_ACTIVE
        for y in todo:
            if active >= MAX_ACTIVE:
                break
            if y in state or y in blocked or target_path(y).exists():
                continue
            rid = submit_year(submit, y)
            if rid is None:
                blocked.add(y)
                continue
            state[y] = rid
            save_state(state)  # zapis od razu, żeby przerwanie skryptu nie zgubiło zlecenia
            active += 1

        waiting = [y for y in todo if y not in blocked and not target_path(y).exists()]
        if not waiting:
            break
        print(f"--- w kolejce/w toku: {active}, zostało lat: {len(waiting)}; "
              f"następne sprawdzenie za {POLL_EVERY_S} s ---")
        time.sleep(POLL_EVERY_S)

    missing = [y for y in YEARS if not target_path(y).exists()]
    if missing:
        print(f"Niepobrane lata: {missing} (szczegóły wyżej). Popraw i uruchom ponownie.")
    else:
        print("Zakończono pobieranie wszystkich plików GRIB.")


if __name__ == "__main__":
    main()
