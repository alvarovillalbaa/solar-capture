"""Separate conversion loss and spill on chosen capped-input schedules."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OWNER / "successors/pv-slew-capped-dispatch-v1"))
from run_capped import ARCHIVE, OUT, admit, bind, digest, encoded, load, need, read_proposals
from run_dispatch import WH
from audit_losses import backward, cuts, reconstruct
from run_losses import raw_traces
from run_stock import cones, literal_days, rescale_envelopes


def verify(plan, inputs, saved):
    _, source, compact, clipping, stock, ratings, prior, _, _ = inputs
    cap, step, power, _, _, half = ratings
    scale = plan["microwatts_per_milliwatt"]
    grid = load(OWNER / "successors/pv-slew-losses-v1/protocol.json")["grid"]
    revised = iter(zip(saved["rows"], read_proposals(), strict=True))
    observed = literal_days(source, compact, clipping)
    summaries = defaultdict(lambda: defaultdict(Q))
    bins = schedules = 0
    for (day, start, raw, stock_row), old in zip(raw_traces(observed, stock["rows"]), prior["rows"], strict=True):
        g = tuple(min(x, cap) for x in raw)
        target = sum(g)
        need([day, start, len(g), target] == [old[k] for k in ("date", "start_quarter", "bins", "target_mW_bins")],
             "matched capped input runs")
        base, high = rescale_envelopes(g, cap, step, cones)
        point, contrast, _ = cuts(g, raw, base, cap, power, step, old)
        unit, nominal_delta = reconstruct(g, base, high, cap, power, step, half, Q(stock_row["guide_shift_scaled"]))
        for label in plan["efficiencies"]:
            first = old["results"]["capped"][label]
            eta, loss = Q(label), Q(first["witness_loss_Wh"])
            trial, quantum, fraction = nominal_delta, unit, Q(first["coefficient_ticks"][0], grid)
            if loss:
                result, proposal = next(revised)
                need(result["case"] == proposal["case"] == [day, start, label], "exact captured proposal order")
                loss = Q(result["feasible_loss_upper_Wh"])
                margin = result["round_down_margin_microwatts"]
                if margin is not None:
                    _, rounded = cones([max(0, min(scale * cap, (x + power) * scale, e - margin))
                                       for x, e in zip(g, proposal["export_microwatts"], strict=True)], scale * step)
                    trial = [v - scale * b for v, b in zip(rounded, base, strict=True)]
                    quantum, fraction = scale, Q(result["export_mix"])

            discharge = backward(base, trial, g, fraction.numerator, fraction.denominator, quantum,
                                 ratings, eta, reconstruct_path=True)
            need(discharge is not None, "independent modeled charge, discharge and terminal closure")
            reconstructed_export = Q(sum(base)) + fraction * Q(sum(trial), quantum)
            need(Q(target - reconstructed_export, WH) == loss, "exact retained witness energy")
            charge = discharge / eta
            conversion = charge - discharge
            spill = loss - conversion
            mandatory_discharge = max(Q(0), Q(point, WH) - loss, (Q(contrast, WH) - loss) / 2)
            mandatory_conversion = mandatory_discharge * (1 / eta - 1)
            need(0 <= mandatory_conversion <= conversion and spill >= 0, "conversion and spill close the capped ledger")
            ledger = summaries[label]
            ledger["discharge_Wh"] += discharge
            ledger["charge_Wh"] += charge
            ledger["witness_conversion_loss_Wh"] += conversion
            ledger["witness_spill_Wh"] += spill
            ledger["conversion_lower_bound_for_any_optimum_Wh"] += mandatory_conversion
            schedules += 1
            bins += len(g)
    need(next(revised, None) is None and schedules == 100 * len(plan["efficiencies"]), "all exact-full and revised witnesses")
    for eta, ledger in summaries.items():
        upper = Q(saved["summary"][eta]["seasonal_loss_upper_Wh"])
        need(ledger["witness_conversion_loss_Wh"] + ledger["witness_spill_Wh"] == upper, "same total witnessed loss")
        ledger["optimal_conversion_upper_bound_Wh"] = upper
    return {"status": "PASS", "witnesses_checked": schedules, "ten_second_bins_checked": bins, "ledger_by_efficiency": summaries}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for stage in ("freeze", "study", "proposal"):
        parser.add_argument(f"--{stage}-sha256", required=True)
    args = parser.parse_args()
    plan, inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    path = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker and digest(path) == args.study_sha256 and
         digest(ARCHIVE) == args.proposal_sha256, "pinned capped dispatch artifacts")
    summary = verify(plan, inputs, load(path))
    sys.stdout.buffer.write(encoded(summary | {"study_sha256": args.study_sha256, "proposal_sha256": args.proposal_sha256}))
