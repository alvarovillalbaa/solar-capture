"""Optional local provenance check and lossless five-column weather projection."""

import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
pins = json.loads((here / "protocol.json").read_bytes())["sha256"]
lines = []
for site, pin in pins.items():
    folder = "pvgis-weather-intake-v1" + (".0.2" if site == "madrid" else "")
    source = here.parents[1] / "successors" / folder / "raw" / (site + ".json")
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("unrecognized weather resource")
    series = json.loads(raw)["outputs"]["hourly"]
    if len(series) != 26280:
        raise ValueError("incomplete weather")
    for step, r in enumerate(series):
        stamp = dt.datetime(2021, 1, 1, 0, 30) + dt.timedelta(hours=step)
        if stamp.strftime("%Y%m%d:%H%M") != r["time"] or r["Gr(i)"] != 0:
            raise ValueError("unexpected time or ground component")
        data = [str(r[k]) for k in ("Gb(i)", "Gd(i)", "H_sun", "T2m", "WS10m")]
        lines.append(",".join([f"{site}-{stamp.year}", *data]) + "\n")
path = here / "weather.csv.gz"
payload = "".join(lines).encode()
if path.exists():
    if gzip.decompress(path.read_bytes()) != payload:
        raise ValueError("projection changed")
else:
    with path.open("xb") as stream:
        stream.write(gzip.compress(payload, mtime=0))
