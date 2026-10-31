"""Reproduce the complete result table and sensitivity figure from frozen outputs."""

import argparse
import csv
from html import escape
import io

from solar_capture.cli import load
from scripts.study import ROOT


def artifacts():
    study = load(ROOT / "results/main/study.json")
    comparisons = {"pilot": load(ROOT / "results/pilot/study.json")["comparison"],
        "development": study["search"], "holdout": study["confirmation"], "optical-only": study["optical_only"],
        **study["stresses"], **study["parameter_sensitivity"]}
    keys = ["comparison", "scenario_id", "site_id", "year", "design_id", "status", "reasons",
        "annual_kWh_m2", "annual_kWh_kWp", "known_net_Wh", "nominal_W", "peak_ac_W", "max_cell_C",
        "clipping_Wh", "auxiliary_Wh", "mass_kg_m2", "missing_s", "uncovered_s", "imputed_s", "claim"]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=keys, lineterminator="\n"); writer.writeheader()
    for name, comparison in comparisons.items():
        for row in comparison["rows"]:
            value = {k: v for k, v in row.items() if k != "summary"}
            value.update(comparison=name, reasons=";".join(row["reasons"]), claim=comparison["claim"])
            if row["summary"]:
                value.update({k: row["summary"][k] for k in keys if k in row["summary"]})
            writer.writerow(value)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="520" viewBox="0 0 900 520">',
        '<title>EN-01 synthetic sensitivity: held-out mean site deltas</title>',
        '<rect width="900" height="520" fill="white"/>',
        '<g font-family="sans-serif" font-size="13" fill="#172033">',
        '<text x="20" y="28" font-size="18">Simulation-only sensitivity — no empirical yield claim</text>',
        '<text x="20" y="50">Mean paired annual kWh/m² of aperture; 3 invented site clusters</text>']
    effects = study["confirmation"]["effects"]
    scale = 14.
    for i, effect in enumerate(effects):
        y = 83 + i * 30
        value = effect["mean_site_delta_kWh_m2"]
        lo, hi = effect["site_bootstrap_95"]
        zero = 440
        color = "#167159" if effect["design_id"] == study["selected_id"] else "#65778f"
        x = zero + min(0, value * scale)
        svg.extend([f'<text x="20" y="{y + 13}">{escape(effect["design_id"])}</text>',
            f'<rect x="{x:.4f}" y="{y}" width="{abs(value)*scale:.4f}" height="17" fill="{color}"/>',
            f'<line x1="{zero + lo*scale:.4f}" x2="{zero + hi*scale:.4f}" y1="{y+8}" y2="{y+8}" stroke="#101b29"/>',
            f'<text x="780" y="{y+13}">{value:.2f}</text>'])
    svg.extend(['<line x1="440" x2="440" y1="70" y2="450" stroke="#101b29"/>',
        '<text x="20" y="475">Whiskers: conditional site bootstrap; all unselected contrasts are descriptive.</text>',
        '<text x="20" y="498">Source: results/main/study.json. Hypothetical optical feasibility remains unknown.</text>', '</g></svg>'])
    return {"reports/comparison.csv": output.getvalue().encode(), "reports/sensitivity.svg": ("\n".join(svg) + "\n").encode()}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); args = p.parse_args()
    for name, data in artifacts().items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != data:
                raise ValueError("Generated report changed: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
    print("PASS: complete comparison table and figure match frozen outputs" if args.check else "Wrote comparison table and figure")


if __name__ == "__main__":
    main()
