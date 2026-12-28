"""Export the sealed photovoltaic summaries as an ordered, local exchange."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import gzip
from itertools import groupby
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-export-summary-bounds-v1")
sys.path.insert(0, str(PARENT))
import run_summary as parent
from run_summary import claim, digest, encoded, load, need

SCHEMA = "en01/pv-compact-dispatch-exchange/1.0.0"
RECEIPT = OWNER / "docs/results/2026/11-27/pv-export-summary-bounds-verification.json"
RECEIPT_SHA256 = "928fa8aa2e498688d75dfec2e18a6edfb80be5e1e0989e45dd16fb4c836aab40"
PAYLOAD = HERE / "quarters.json"
WIDTH = 256000
SLOTS = 95


def describe(values):
    ordered = sorted(values)
    lowest, highest = ordered[0], ordered[-1]
    groups = []
    if lowest != highest:
        for band, items in groupby(ordered[1:-1], key=lambda p: p // WIDTH):
            group = list(items)
            groups.append([band, len(group), sum(group)])
    return [sum(ordered), lowest, highest, groups]


def from_windows(old, ramp, earlier):
    raw, counts = ramp.read_projection(old)
    need(counts == earlier["source_projection_counts"], "the same observed source projection")
    for date, _, _, windows in ramp.groups(old, raw):
        indexed = {w.second: w.bins for w in windows}
        descriptions = []
        for second in range(0, SLOTS * 900, 900):
            chunks = [indexed.get(second + dt) for dt in (0, 300, 600)]
            row = None
            if all(chunk is not None for chunk in chunks):
                need(chunks[0][-1] == chunks[1][0] and chunks[1][-1] == chunks[2][0], "consecutive quarter windows")
                row = describe([v for chunk in chunks for v in chunk[:-1]])
            descriptions.append(row)
        yield [date, descriptions]


def from_literal(source, months):
    with gzip.open(source, "rt", encoding="ascii", newline="") as stream:
        records = csv.DictReader(stream)
        need(records.fieldnames == ["source_time", "signed_total_mW"], "source fields")
        for date, group in groupby(records, key=lambda r: r["source_time"][:10]):
            if date[:7] not in months:
                continue
            observed = {}
            for row in group:
                value = row["signed_total_mW"]
                h, m, s = map(int, row["source_time"][11:].split(":"))
                key = h * 360 + m * 6 + s // 10
                need(s % 10 == 0 and key not in observed, "independent source cadence")
                observed[key] = max(0, int(value)) if value else None
            descriptions = []
            for q in range(SLOTS):
                values = [observed.get(k) for k in range(q * 90, q * 90 + 91)]
                if None in values:
                    descriptions.append(None)
                    continue
                actual = values[:-1]
                low, high = min(actual), max(actual)
                bins = Counter()
                totals = Counter()
                if low < high:
                    residual = actual.copy()
                    residual.remove(low)
                    residual.remove(high)
                    for value in residual:
                        bins[value // WIDTH] += 1
                        totals[value // WIDTH] += value
                descriptions.append([sum(actual), low, high, [[i, bins[i], totals[i]] for i in sorted(bins)]])
            yield [date, descriptions]


def prepare():
    need(digest(RECEIPT) == RECEIPT_SHA256, "pinned accepted EN-01 source")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / k) == v for k, v in receipt["files_sha256"].items()),
         "intact EN-01 receipt artifacts")
    plan, _, ramp, earlier, freeze = parent.bind()
    marker = parent.admit(freeze, receipt["freeze_sha256"])
    result_path = PARENT / "results/study.json"
    result_pin = digest(result_path)
    result = parent.recorded(marker, result_pin)
    source = OWNER / receipt["source"]["projection"]
    metadata = {
        "schema": SCHEMA, "producer_study": plan["study"], "producer_receipt_sha256": RECEIPT_SHA256,
        "producer_study_sha256": result_pin, "projection_sha256": digest(source),
        "dataset_doi": receipt["source"]["dataset_doi"], "distribution": "local_research_rights_review_pending",
        "native_seconds": 10, "quarter_seconds": 900, "slots_per_date": SLOTS,
        "modeled_support_mW": 1000 * plan["modeled_maximum_W"], "band_width_mW": WIDTH,
    }
    need(metadata["projection_sha256"] == receipt["source"]["projection_sha256"], "unchanged projected bytes")
    ramp_plan = load(parent.parent.PARENT / "protocol.json")
    return metadata, (ramp_plan, ramp, earlier), result, source


def document(metadata, rows, ancestor):
    roster = Counter(date[:7] for date, quarters in rows for row in quarters if row is not None)
    parts = [row for _, quarters in rows for row in quarters if row is not None]
    occupied = sum(len(row[3]) for row in parts)
    need(dict(roster) == ancestor["accepted_by_month"]
         and sum(roster.values()) == ancestor["accepted_quarter_hours"]
         and Q(sum(row[0] for row in parts), 360000) == Q(ancestor["native_uncapped_Wh"])
         and occupied == ancestor["summaries"]["bands_256"]["occupied_band_records"],
         "matching frozen EN-01 support, energy and occupied bands")
    return {"source": metadata, "dates": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay", "audit"))
    args = parser.parse_args()
    metadata, context, ancestor, source = prepare()
    observed = (from_literal(source, context[0]["source_months"]) if args.action == "audit"
                else from_windows(*context))
    actual = document(metadata, list(observed), ancestor)
    if args.action == "capture":
        claim(PAYLOAD, actual)
    else:
        need(PAYLOAD.read_bytes() == encoded(actual), "identical exchange bytes")
    print(digest(PAYLOAD))


if __name__ == "__main__":
    main()
