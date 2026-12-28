# Within-episode thermal coefficient drift in the Cyprus archive

Preserve the [48 Cyprus episodes and the shared six-label irradiance
correction](../pv-cyprus-gamma-band-v1/README.md). Allow different
starting coefficients across episodes. Within each six-reading episode,
limit the absolute change of the coefficient per 15 minutes. Compare
the required drift with a residual halfwidth of 20 and 21 W/m².

For each directed electrical transfer, minimize its necessary ratio
over the permissible start and end coefficients. The allowed difference
is the proposed step bound times the number of elapsed reading steps.
Both readings stay within the inherited coefficient domain. The thermal
factors stay positive. The minimizing destination coefficient is the
largest allowed by the source when the destination delta above 25 °C is
positive, or the smallest when the delta is negative. The ratio on
each affine segment of this edge is fractional linear, so its minimum
occurs at an endpoint. The six-variable irradiance profile
program with these independently minimized transfers gives a necessary
bound. Its exact dual certifies any excluded rate.

For a fixed profile and residual, adjusted irradiance lies in a positive
interval at each sample. With a specified coefficient, the possible
thermal-light product lies between the product of the lower endpoints
and that of the upper endpoints. Substituting these product limits in
the original electrical transfer inequalities leaves a linear program
in the coefficients. Add the consecutive drift constraints and first
test whether all transfers can be satisfied simultaneously. A witness
uses one coefficient per reading and the same coefficient in both
electrical channels. Each episode's coefficients must jointly meet all
inequalities. The auditor also reconstructs the incident light,
thermal-product and effective gain witness for each episode.

The rate enclosure combines a strict exclusion with a feasible rate.
The exact zero case uses a feasible constant coefficient within every
episode. The method keeps a gap when the chosen profiles yield weaker
constructive bounds. Neither the model drift nor the inferred irradiance
correction is a measured calibration.
[Cyprus source](https://zenodo.org/records/15779578)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_drift.py seal
python3.12 -B run_drift.py capture --freeze-sha256 FREEZE
python3.11 -B run_drift.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_drift.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
