"""Downloads the official files (about 255 MB) from the Department for Transport."""
import pathlib, urllib.request
raw = pathlib.Path(__file__).resolve().parents[1] / "data/raw"; raw.mkdir(parents=True, exist_ok=True)
base = "https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-{}-last-5-years.csv"
files = {f"{t}.csv": base.format(t) for t in ("collision", "vehicle", "casualty")}
files["traffic.csv"] = "https://storage.googleapis.com/dft-statistics/road-traffic/downloads/data-gov-uk/local_authority_traffic.csv"
for name, url in files.items():
    print("downloading", name); urllib.request.urlretrieve(url, raw / name)
