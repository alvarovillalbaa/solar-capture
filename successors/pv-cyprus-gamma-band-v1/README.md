# Coefficient variation needed for the Cyprus clock-profile fit

Keep the [48 prior episodes and the six-label irradiance profile](../pv-cyprus-clock-profile-v1/README.md).
The profile is shared across episodes and each correction is bounded
by ±60 W/m². Keep the published time labels and the original power,
temperature and effective-scale bounds. [Cyprus source](https://zenodo.org/records/15779578)

Take one June inequality from 17:00 to 16:30 and one August
inequality in the opposite direction. Write each as a lower
bound on the destination adjusted irradiance plus the residual,
using the source adjusted irradiance minus the residual and
the inherited positive transfer factor. Multiply the June
inequality by the August transfer factor and add the two.
This cancels the shared 16:30 correction. The resulting necessary
margin is affine in the remaining 17:00 correction, so its two
cap endpoints suffice.

A coefficient band of width `w` starting at `c` stays within the
registered coefficient range. For each selected transfer, the
warm endpoint at `c` gives its source's minimum thermal factor
and the cool endpoint at `c+w` gives its destination's maximum.
Clearing the positive denominators makes the necessary margin
quadratic in `c`. An exact minimum over its continuous domain
comes from the endpoints and any interior stationary minimum.
A strictly positive margin at both correction endpoints rules
out the proposed residual at every start of a band of width
`w`. Nested support means smaller widths also fail.

At zero width the same argument tests the entire common-coefficient
domain against the feasible endpoint from the previous study.
For positive widths, the full rational linear program provides a
constructive upper endpoint on all 48 episodes. Each reading
chooses its own coefficient within that band. Both DC channels
of a reading share its thermal factor and adjusted irradiance.

The audit reconstructs the transfer ratios from the archived
channels, interpolates each quadratic independently, and checks
all physical-variable and exact LP witnesses. These are retrospective
compatibility limits under the declared model.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_band.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_band.py --freeze-sha256 <pin> --study-sha256 <pin>
```
