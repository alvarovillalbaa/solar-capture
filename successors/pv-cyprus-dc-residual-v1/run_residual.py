"""Freeze, select, and replay origin DC discrepancy correction."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

from residual import by_view, select

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FLOOR = HERE.with_name("pv-cyprus-dc-floor-v1")
RECEIPT = OWNER/"docs/results/2026/11-25/pv-cyprus-dc-floor-verification.json"
FILES = ("README.md","protocol.json","residual.py","run_residual.py","audit_residual.py","tests/test_residual.py")
VIEWS = ("profile","origin","ending_g","ending_g_t")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, default=str, sort_keys=True, separators=(",",":"), allow_nan=False)+"\n").encode()


def floor_module():
    spec = importlib.util.spec_from_file_location("cyprus_dc_floor_ancestor", FLOOR/"run.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(FLOOR))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


class Tape(NamedTuple):
    path: Path
    rows: list
    valid_links: list
    source_power: list
    dc: object
    irradiance: object
    irradiance_plan: dict
    irradiance_archive: dict
    thermal: object
    thermal_plan: dict
    thermal_archive: dict
    fits: dict
    scale: Q
    gamma: Q
    cutoff: int


def bind(plan):
    require(digest(RECEIPT)==plan["floor_receipt_sha256"], "pinned DC floor receipt")
    previous = read(RECEIPT)
    require(previous["status"]=="PASS" and previous["source"]["doi"]==plan["source_doi"], "same accepted Cyprus source")
    for path,pin in previous["files_sha256"].items():
        require(digest(OWNER/path)==pin, f"unchanged DC floor artifact {path}")
    for path,pin in read(FLOOR/"freeze.json")["files_sha256"].items():
        require(digest(FLOOR/path)==pin, f"unchanged DC floor method {path}")
    irradiance, forecast_plan, forecast_record = floor_module().bind(read(FLOOR/"protocol.json"))
    dc, dc_plan, dc_record = irradiance.parent_study(forecast_plan)
    old, thermal_plan = dc.bind(dc_plan)
    thermal,row_type = dc.open_thermal()
    fits = thermal.bind(thermal_plan)
    path,header = thermal.bind_body()
    require(digest(path)==previous["source"]["publisher_csv_sha256"], "exact publisher CSV")
    rows, flags = thermal.source_rows(path, header, thermal_plan, row_type)
    links, dispositions = thermal.day_links(rows, thermal_plan["source_seconds"])
    require(len(rows)==old["literal_rows"] and flags==old["row_flags"] and dispositions==old["link_dispositions"],
            "same parent row screens and date clock")
    require(dc_plan["test_months"]==plan["test_months"] and thermal_plan["source_seconds"]==900, "frozen 15-minute test cohort")
    gamma = dc_plan["primary_temperature_coefficient_per_K"]
    gain = dc_record["evaluated_cases"][gamma]["fitted_scale_W"]
    return Tape(path,rows,links,dc.electrical(path,header,rows),dc,irradiance,forecast_plan,forecast_record,
                thermal,thermal_plan,old,fits,Q(gain),Q(gamma),dc_plan["minimum_origin_Gpoa_W_m2"])


def matched(plan, source, calibration):
    months = [plan["calibration_origin_start"][:7]] if calibration else plan["test_months"]
    links = [(left,right) for left,right in source.valid_links if left.label[:7] in months]
    config = source.thermal_plan
    _, predicted = source.thermal.predictions(config, source.fits, links)
    unit = 4*config["tick_scale_per_K"]
    if not calibration:
        scores = source.thermal.score_all(links,predicted,unit)
        for arm in ("recursive","one_step"):
            require(encode(scores[arm]["jul_aug_daylight"])==
                    encode(source.thermal_archive["scores"][arm]["jul_aug_daylight"]), "exact frozen thermal controls")
    selected = []
    for i,(left,right) in enumerate(links):
        date = left.label[:10]
        if left.G >= source.cutoff and (not calibration or
                plan["calibration_origin_start"] <= date < plan["calibration_origin_end_exclusive"]):
            selected.append((left,right,Q(predicted["one_step"]["right_memory"][i],unit),
                             Q(predicted["recursive"]["right_memory"][i],unit)))
    expected = source.irradiance_archive["selection_links" if calibration else "evaluation_links"]
    require(len(selected)==expected, "exact inherited June and July-August daylight roles")
    return selected


def frames(plan, source, calibration):
    parent, profile_plan, old = source.irradiance, source.irradiance_plan, source.irradiance_archive
    support = source.thermal_plan["screens"]["Gpoa"]
    seconds = source.thermal_plan["source_seconds"]
    history = dict(parent.origins(source.rows,seconds,support))
    order = parent.profile(source.rows, profile_plan["profile_start"],profile_plan["selection_start"],support,
                           profile_plan["minimum_bin_observations"])
    require(encode(order)==encode(old["clock_profile"]), "exact frozen June shape")
    a,b = (Q(old["selected_parameters"][k]) for k in ("level_weight","slope_weight"))

    def power(g,t):
        return source.scale*source.dc.response(g,t,source.gamma)

    records, controls, traced = [], [], []
    for left,right,temp,recursive in matched(plan,source,calibration):
        origin = history[left.source_row]
        features = parent.deviations(origin,order,seconds)
        forecast = parent.prediction(origin,features,a,b,support)
        traced.append([left.source_row,right.source_row,{"origin":left.G,"trend":parent.raw_trend(origin,support),
                        "profile_only":parent.prediction(origin,features,Q(1),Q(0),support),"selected":forecast,"measured_end":right.G}])
        start = power(left.G,left.backside)
        require(start>0, "positive origin modeled DC on daylight roster")
        actual = source.source_power[right.source_row][0]
        controls.append(power(forecast,recursive)-actual)
        records.append((right.label,start,source.source_power[left.source_row][0],
                        {"profile":power(forecast,temp),"origin":power(left.G,temp),
                         "ending_g":power(right.G,temp),"ending_g_t":power(right.G,right.backside)},actual))
    if not calibration:
        require(sha256(encode(traced)).hexdigest()==old["evaluation_tape_sha256"], "exact parent irradiance forecast tape")
        metrics = old["dc_W"]["right_memory"]["selected"]["pooled"]
        require(source.dc.metrics(controls)=={k:Q(metrics[v]) for k,v in
                (("MAE_W","mae"),("bias_W","bias"),("maximum_W","max_error"))}, "exact recursive forecast control")
    return records


def calibration(plan, data, pin):
    attempts,best = select(data,plan["families"],list(map(Q,plan["weights"])),plan["score_ticks_per_W"])
    return {"freeze_sha256":pin,"links":len(data),"trials":attempts,"selected":best}


def evaluate(plan, data, chosen, pin, calibration_pin):
    partitions = {"pooled":data}
    partitions.update({m:[x for x in data if x[0][:7]==m] for m in plan["test_months"]})
    outputs = {}
    for group, part in partitions.items():
        outputs[group] = {}
        for view in VIEWS:
            report,tape = by_view(part,view,chosen,plan["score_ticks_per_W"])
            outputs[group][view] = report|{"error_tape_sha256":sha256(encode(tape)).hexdigest()}
    status = {}
    for month in plan["test_months"]:
        row = outputs[month]["profile"]["arms"]
        status[month] = {tag:row["selected"]["mae_W"]-row[tag]["mae_W"] for tag in ("absolute","persistence")}
    return {"version":plan["version"],"freeze_sha256":pin,"calibration_sha256":calibration_pin,
            "selected":chosen,"scores":outputs,
            "primary":{"monthly_selected_minus_controls_W":status,
                       "criterion_met":all(d<0 for months in status.values() for d in months.values())}}


def manifest(plan):
    return {"version":plan["version"],"before_first_residual_fit":True,
            "files_sha256":{name:digest(HERE/name) for name in FILES}}


def frozen(plan,pin):
    file = HERE/"freeze.json"
    require(pin==digest(file) and read(file)==manifest(plan), "external pin and unchanged residual method")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("freeze","capture","replay"))
    p.add_argument("--freeze-sha256")
    args = p.parse_args()
    plan = read(HERE/"protocol.json")
    source = bind(plan)

    def save(path, value):
        content = encode(value)
        if args.mode=="replay":
            require(path.read_bytes()==content,f"byte-identical replay {path.name}")
        else:
            with path.open("xb") as file:
                file.write(content)

    if args.mode=="freeze":
        save(HERE/"freeze.json",manifest(plan))
        print(digest(HERE/"freeze.json"))
        return
    pin=args.freeze_sha256
    frozen(plan,pin)
    target=HERE/"results"
    if args.mode=="capture":
        target.mkdir()
    save(target/"first-attempt.json",{"freeze_sha256":pin,"exclusive":True})
    card=calibration(plan,frames(plan,source,True),pin)
    save(target/"calibration.json",card)
    result=evaluate(plan,frames(plan,source,False),card["selected"],pin,digest(target/"calibration.json"))
    save(target/"study.json",result)
    print(json.dumps({"status":"PASS","study_sha256":digest(target/"study.json")}))


if __name__=="__main__":
    main()
