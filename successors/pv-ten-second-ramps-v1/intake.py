"""Verify publisher members and retain only signed aggregate generation."""

import csv
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import zlib


HERE = Path(__file__).resolve().parent
HEADER = ["Time", " P1 [kW]", " P2 [kW]", " P3 [kW]", " PF", " U1N [V]", " U2N [V]", " U3N [V]"]
FIELDS = ("source_time", "signed_total_mW")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_body(path, entry):
    raw = path.read_bytes()
    require(len(raw) == entry["bytes"] and zlib.crc32(raw) == entry["publisher_crc32"]
            and sha256(raw).hexdigest() == entry["sha256"], f"publisher member identity: {path.name}")
    return raw


def project_row(row):
    time, *powers = row[:4]
    if all(powers):
        with localcontext() as context:
            context.prec = 50
            values = [Decimal(x) for x in powers]
            require(all(x.is_finite() for x in values), "finite phase means")
            aggregated = int((sum(values) * 1_000_000).to_integral_value(rounding=ROUND_HALF_EVEN))
        independent = round(sum(Fraction(value) for value in powers) * 1_000_000)
        require(aggregated == independent, "phase projection independently rounded from the source strings")
        return time, aggregated
    return time, ""


def extract(source, target):
    manifest = json.loads((HERE / "source-manifest.json").read_bytes())
    counts = {}
    with target.open("xb") as file, gzip.GzipFile(
        fileobj=file, filename="", mode="wb", mtime=0, compresslevel=6
    ) as compressed, io.TextIOWrapper(compressed, encoding="ascii", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(FIELDS)
        for record in manifest["data_members"]:
            name = Path(record["member"]).name
            raw = checked_body(source / name, record)
            with io.StringIO(raw.decode("utf-8"), newline="") as stream:
                reader = csv.reader(stream, strict=True)
                require(next(reader) == HEADER, "known author PV-only schema")
                count = missing = 0
                for row in reader:
                    require(len(row) == len(HEADER), f"full author record in {name}")
                    time, watts = project_row(row)
                    writer.writerow((time, watts))
                    count += 1
                    missing += watts == ""
                counts[name] = {"rows": count, "missing_or_partial_phases": missing}
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
