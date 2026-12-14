"""T2 analytic fixtures only: these observations are invented, never measured."""
from solar_capture.fixtures import design, scenario
from pv_validation import digest


def example():
    s = scenario(days=1)
    s["rows"] = s["rows"][:2]
    s["rows"][1]["duration_s"] = 7200
    for row in s["rows"]:
        row.update(soiling=0, shading=0, albedo=0)
        row["weather"] = {"dni": 1000., "dhi": 0., "ghi": 1000., "air_C": 25.,
                          "wind_m_s": 0., "zenith_deg": 0., "azimuth_deg": 180.}
    d = design()
    d.update(thermal_feedback=False, tilt_deg=0., iam_b0=0., diffuse_factor=1.,
             dc_loss=0., inverter_efficiency=1., inverter_W=5000.)
    observation = {
        "schema": "en01-net-ac-observations-v1", "campaign_id": "T2-evaluation",
        "site_id": s["site_id"], "year": s["year"], "quantity": "net_ac_after_auxiliaries",
        "unit": "W", "interval_semantics": "UTC_start_window_average", "design_sha256": digest(d),
        "provenance": {"evidence_class": "synthetic_fixture", "source": "urn:en01:T2:invented-observations",
                       "version": "1", "rights_basis": "Authored T2 fixture; no measured data",
                       "allowed_uses": ["research_validation"], "measurement_system": "None; authored arithmetic fixture",
                       "calibration_source": "None; 10 W deterministic toy bounds",
                       "uncertainty_semantics": "simultaneous_absolute_bound_W"},
        "rows": [{"start": row["start"], "duration_s": row["duration_s"], "power_W": power,
                  "uncertainty_W": 10., "quality": "synthetic", "reason": ""}
                 for row, power in zip(s["rows"], (1900., 2200.))],
    }
    protocol = {
        "schema": "en01-net-ac-validation-protocol-v1", "protocol_id": "T2-three-hour-v1",
        "analysis_class": "exploratory", "registration_ref": "Authored analytic diagnostic; no external preregistration",
        "calibration_campaign_ids": ["T2-calibration"], "evaluation_campaign_ids": ["T2-evaluation"],
        "calibration_site_years": [[s["site_id"], 2020]], "evaluation_site_years": [[s["site_id"], s["year"]]],
        "scenario_sha256": digest(s), "design_sha256": digest(d), "minimum_coverage_fraction": 1.,
        "maximum_abs_bias_fraction": .1, "maximum_rmse_fraction": .1,
        "threshold_basis": "500 W arithmetic fixture thresholds; not proposed plant accuracy requirements",
    }
    return {"scenario": s, "design": d, "observation": observation, "protocol": protocol}
