# What five-minute samples miss in measured PV output

In July and August, **2,973 of 9,518 active five-minute windows (31.2%)**
contained ten-second changes faster than twice the day's largest
five-minute ramp. In 2,023 windows a native mean also fell outside
the wider ramp's pointwise envelope. The comparison uses the measured
AC output of one 4.2 kW residential inverter in Estonia.
[TalTech dataset](https://doi.org/10.48726/6hayh-x0h25) ·
[Frozen method](../../../../successors/pv-ten-second-ramps-v1/README.md).

| Period | Active windows | 1× secant exceedances | 2× secant exceedances | 2× envelope exceedances | Mean power gap >420 W | Mean absolute five-minute energy error (Wh) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| June calibration | 5,264 | 1,270 | 1,004 | 631 | 806 | 6.11 |
| July holdout | 5,133 | 2,003 | 1,668 | 1,115 | 1,576 | 13.07 |
| August holdout | 4,385 | 1,685 | 1,305 | 908 | 1,147 | 10.64 |
| July and August | 9,518 | 3,688 | 2,973 | 2,023 | 2,723 | 11.95 |

An active window has at least one ten-second bin at 210 W or more.
Across those held-out windows, the coarse interpolation has a signed
mean energy error of −0.105 Wh. The largest absolute error is **279.98 Wh**
of underestimation in the July 8 window at 15:45 on the archive clock.
The mean mismatch against a schedule through both actual boundary values
exceeds 420 W in 28.6% of active windows. The largest positive and negative
mean mismatches have magnitudes of 4.259 and 4.145 kW, respectively.
[Complete run ledger and all-window comparisons](../../../../successors/pv-ten-second-ramps-v1/results/study.json).

The smallest multiplier covering all June secants is **60.514**. Its binding
case is June 5 at 09:55, when the day's largest coarse ramp is 3.11 W/s and
a within-window change is 188.2 W/s. The factor covers all 17,787 complete
July and August windows at this site. In a post-study check, its uncapped
midpoint envelope has a median width of **95.84 kW** on active holdout
windows and exceeds the inverter rating at its upper endpoint in all of
them. The corresponding median width at 2× is 4.03 kW. Using June's
absolute peak native ramp of 280.6 W/s without the same-day coarse ramp
would leave 41 active holdout windows outside the secant bound.
[Midpoint diagnostic](../../../../successors/pv-ten-second-ramps-v1/results/midpoint-audit.json).

The retained projection includes 794,880 time labels. The comparison leaves
13 candidate windows unscored where an anchor or a bin is missing. It uses
ten-second mean power, with no imputation, and compares a five-minute
interpolation supplied with both actual endpoint means. This is a sampling
diagnostic on one AC system. Instantaneous power, independent sites and
the earlier EN-01 module's DC ramp distribution remain unverified.
[Data descriptor](https://doi.org/10.1038/s41597-025-04747-w) ·
[Verification](pv-ten-second-ramps-verification.json).
