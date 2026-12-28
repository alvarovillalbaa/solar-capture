"""Verify exact loss certificates and physical closing schedules."""

from collections import Counter
from fractions import Fraction as Q

from audit_dispatch import dual_bound
from audit_losses import backward
from run_stock import cones, literal_days
from run_ablation import WH, affected, balance, encoded, need


def audit(plan, old, context, archive, saved, marker):
    _, source, compact, clipping, _, baseline, parent, _ = context
    counts = Counter()
    totals = {}
    need(all(saved[k] == v for k, v in marker.items()) and
         all(archive["solver_versions"][p] == old["proposal_solver"][p] for p in ("scipy", "numpy")),
         "same capture and proposal environment")
    registered = affected(plan, context, literal_days(source, compact, clipping))
    for fields, proposed, row in zip(registered, archive["cases"], saved["rows"], strict=True):
        key, raw, ratings, target, original, original_proposal = fields
        _, _, label, arm = key
        eta = Q(label)
        cap, step, power, capacity, initial, _ = ratings
        need(key == proposed["case"] == row["case"] and row["proposal_status"] == proposed["status"]
             and cap == baseline[0] and step == baseline[1], "complete matched hardware role")
        if arm != "stock_relaxed":
            need(power >= cap and power >= max(raw), "physically redundant converter rating")
        else:
            need(power == baseline[2], "held converter rating")
        if arm == "converter_relaxed":
            need((capacity, initial) == tuple(baseline[3:5]), "held deliverable stock and reserve")
        else:
            need(initial >= sum(raw) and capacity - initial >= sum(raw), "any cyclic profile fits the replacement stock")
        need(initial >= baseline[4] and capacity - initial >= baseline[3] - baseline[4], "parent witness translates into new bounds")

        certificates = {}
        for name, trial in (("captured", proposed), ("parent", original_proposal)):
            if trial["status"] == "FAILED":
                need(name == "captured", "published parent is a successful proposal")
                counts["failed_candidates_retained"] += 1
                continue
            need(trial["status"] == "PROPOSED", "known complete proposal status")
            raw_weights = trial["dual_integers"]
            certificates[name] = dual_bound(raw, ratings, eta, raw_weights, old["dual_denominator"])
            counts["box_certificates_verified"] += 1
            if arm != "converter_relaxed":
                adjusted = balance(raw_weights, len(raw), eta)
                stock_coefficients = {eta.denominator * (adjusted[i] + adjusted[i+1]) + adjusted[i+2]
                                      for i in range(0, 3 * len(raw), 3)}
                need(len(stock_coefficients) == 1, "cyclic stock residual cancels exactly")
                certificates[f"{name}_cyclic"] = dual_bound(raw, ratings, eta, adjusted, old["dual_denominator"])
                counts["cyclic_certificates_verified"] += 1
        need(encoded(row["upper_export_certificates_mW_bins"]) == encoded(certificates)
             and encoded(row["dual_upper_mW_bins"]) == encoded(certificates.get("captured")),
             "independent exact rational duals")
        lower = max(Q(0), (target - min(certificates.values())) / WH)
        upper = Q(original["feasible_loss_upper_Wh"])
        margin = row["round_down_margin_microwatts"]
        if margin is not None:
            need(proposed["status"] == "PROPOSED" and margin in old["candidate_margins_microwatts"], "registered directed rounding")
            quantum = old["microwatts_per_milliwatt"]
            _, base = cones([min(cap, g) for g in raw], step)
            _, scheduled = cones([max(0, min(cap * quantum, (g + power) * quantum, x - margin))
                                  for g, x in zip(raw, proposed["export_microwatts"], strict=True)], step * quantum)
            mix = Q(row["export_mix"])
            delta = [x - y * quantum for x, y in zip(scheduled, base, strict=True)]
            exported = Q(sum(base)) + mix * Q(sum(delta), quantum)
            need(0 <= mix <= 1 and exported == min(Q(sum(scheduled), quantum), target), "exact ramp and truncation")
            need(backward(base, delta, raw, mix.numerator, mix.denominator, quantum, ratings, eta, reconstruct_path=True)
                 is not None, "exact closing charge, discharge and spill history")
            loss = (target - exported) / WH
            need(0 <= loss < upper, "certified improvement over translated parent witness")
            upper = loss
            counts["new_closing_witnesses"] += 1
            counts["captured_export_bins_checked"] += len(raw)
        else:
            need(row["export_mix"] is None, "only inherited feasible witness")
            counts["translated_parent_witnesses"] += 1
        label_status = "FULL" if upper == 0 else ("EXCLUDED" if lower > 0 else "OPEN")
        need(0 <= lower <= upper and Q(row["universal_loss_lower_Wh"]) == lower
             and Q(row["feasible_loss_upper_Wh"]) == upper and row["classification"] == label_status,
             "exact bound-based decision")
        totals.setdefault((label, arm), []).append((lower, upper, label_status))
        counts["matched_arms_checked"] += 1
    need(counts["matched_arms_checked"] == 33 and set(saved["summary"]) == set(plan["efficiencies"]),
         "complete ablation denominator")
    for eta, suite in saved["summary"].items():
        old_row = parent["summary"][eta]
        old_low, old_high = (Q(old_row[f"seasonal_loss_{k}_Wh"]) for k in ("lower", "upper"))
        need(suite["baseline_full_runs"] == old_row["all_full_recoveries"]
             and list(map(Q, suite["baseline_loss_Wh"])) == [old_low, old_high], "same captured seasonal comparator")
        for arm in plan["arms"]:
            group = totals[eta, arm]
            lo, hi = sum(t[0] for t in group), sum(t[1] for t in group)
            expected = {"loss_Wh": [lo, hi], "improvement_vs_baseline_Wh": [max(Q(0), old_low - hi), old_high - lo],
                        "classifications_among_affected": dict(Counter(t[2] for t in group)),
                        "width_target_met": hi - lo <= Q(plan["seasonal_width_target_Wh"])}
            need(len(group) == plan["expected_exclusions"][eta] and encoded(suite[arm]) == encoded(expected),
                 "independent seasonal accounting across all matched runs")
    return {"status": "PASS", **counts}
