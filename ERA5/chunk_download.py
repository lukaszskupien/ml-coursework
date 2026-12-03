from pathlib import Path
import shutil
import time
import zipfile
import cdsapi
from requests.exceptions import HTTPError, RequestException

RAW_DIR = Path("data/raw_wodzislaw_grib_2000_2025")
RAW_DIR.mkdir(parents=True, exist_ok=True)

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


def clear_pending_jobs(client: cdsapi.Client) -> None:
    """Anuluje wiszące zadania (accepted/running) z poprzednich przerwanych sesji."""
    try:
        ds_client = client.client
        for status in ("accepted", "running"):
            jobs = ds_client.get_jobs(status=status)
            for job_id in getattr(jobs, "request_ids", []):
                print(f"[CZYSZCZENIE] Anuluję stare zadanie: {job_id} ({status})")
                ds_client.delete_job(job_id)
        time.sleep(3)
    except Exception as exc:
        print(f"[INFO] Pominięto czyszczenie kolejki ({exc}).")


def download_year(client: cdsapi.Client, year: int, idx: int, total: int, max_retries: int = 5) -> None:
    target = RAW_DIR / f"era5_hourly_{year}.grib"
    if target.exists():
        print(f"[{idx}/{total}] [POMINIĘTO] {target.name}")
        return

    tmp_file = RAW_DIR / f"_tmp_{year}.download"
    request = {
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

    for attempt in range(1, max_retries + 1):
        try:
            print(f"[{idx}/{total}] [POBIERAM]  {target.name} (próba {attempt}/{max_retries})...")
            client.retrieve("reanalysis-era5-single-levels", request, str(tmp_file))

            if zipfile.is_zipfile(tmp_file):
                extract_dir = RAW_DIR / f"_extract_{year}"
                extract_dir.mkdir(exist_ok=True)
                with zipfile.ZipFile(tmp_file, "r") as zf:
                    zf.extractall(extract_dir)
                grib_files = sorted(extract_dir.glob("*.grib"))
                with open(target, "wb") as out_f:
                    for gf in grib_files:
                        out_f.write(gf.read_bytes())
                shutil.rmtree(extract_dir)
                tmp_file.unlink()
            else:
                tmp_file.replace(target)

            print(f"[{idx}/{total}] [GOTOWE]    {target.name}")
            time.sleep(5)
            return

        except (HTTPError, RequestException) as exc:
            if tmp_file.exists():
                tmp_file.unlink()
            if attempt == max_retries:
                raise RuntimeError(f"Nie udało się pobrać {target.name}: {exc}") from exc
            wait_s = 60 * attempt
            print(f"[{idx}/{total}] [PONOWIENIE] za {wait_s}s ({exc})")
            time.sleep(wait_s)


if __name__ == "__main__":
    client = cdsapi.Client(timeout=180, sleep_max=15)
    clear_pending_jobs(client)

    years = list(range(2000, 2026))
    for i, yr in enumerate(years, start=1):
        download_year(client, yr, idx=i, total=len(years))

    print("Zakończono pobieranie wszystkich plików GRIB.")