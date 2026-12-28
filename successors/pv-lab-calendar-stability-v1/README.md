# Calendar stability of the three measured PV map rankings

The [prior ranking study](../pv-lab-ranking-uncertainty-v1/README.md)
tested additive error on fixed August observations. This successor
uses the original printed dates to check how omitting a complete
day of observations affects calibration and evaluation.

For each retained set of July dates, refit one scalar gain per map
using only the rectangular July support. The gain is the lower
weighted median of observed power divided by unscaled predicted
power, with unscaled predicted power as its weight. The August
response stays outside this fit.

On August, evaluate each July fit with all dates and with each
individual date removed. Preserve the three original support
cohorts. Calculate each marked scenario once and keep exact ties.
This tests the effect of deleting one calibration day, deleting
one evaluation day, and deleting one in each month together.
All reportable comparisons use matched rows across maps.

The original MAE gives one vote to each reading. As a secondary
comparison, average the observed MAE per date with one vote per
nonempty date. This changes evaluation weights at fixed full-July
gains. It tests a different empirical summary of the same campaign.
The audit checks the date roster, weighted median conditions and
all exact loss sums using the independent matrix reader.
