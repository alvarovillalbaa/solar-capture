# Converter power for lossless PV export smoothing

Keep the clipped generation, observed runs, cap and ramp grid from the
[export slew study](../pv-export-slew-v1/README.md). Give each run an
ideal lossless buffer that exchanges signed power with the export
boundary. Its stock must return to its initial value on each run.
Find the minimum symmetric converter power that exports the full
cap-only energy. Compare the ordered ten-second means with the
registered aggregations. The chronology comes from one monitored site.
[TalTech source](https://data.taltech.ee/records/6hayh-x0h25)

Let a be the available generation after the native cap, c the export
cap, d the maximum adjacent change, and b the converter power. Each
export value e lies between max(0, a−b) and min(c, a+b). Take

    q[i] = min_j(a[j] + d |i−j|)
    p[i] = max_j(a[j] − d |i−j|).

Every admissible e lies between L[i] = max(0, p[i]−b) and
U[i] = min(c, q[i]+b). Both envelopes satisfy the export cap and
ramp rule. If L ≤ U they also lie in the original power tube.
The condition L ≤ U is equivalent to b ≥ max(p−q)/2 because q and p
are in [0,c]. To return the buffer stock, the sum of e must equal
the sum S of a. Feasibility therefore requires sum(L) ≤ S ≤ sum(U).
These three inequalities are sufficient. Interpolating between L and U
with one constant coefficient attains every total between their sums
while preserving the constraints.

The two energy inequalities have the form sum(max(0, x[i]−b)) ≤ t.
Use x = p and t = S for the lower envelope, then x = c−q and
t = n c−S for the upper envelope. Sort each x and solve the linear
equation on its active prefix using exact integers and a rational
threshold. The smallest b satisfying all three inequalities is the
largest of the two energy thresholds and the pointwise threshold.

The interpolated schedule provides a finite usable-capacity upper
bound. Sum a−e in time order to obtain relative stock, including the
initial zero. The span is the required capacity of this schedule, and
the negative of its minimum is the initial stock. Across runs, a
common capacity and initial stock can use the extremes of all these
relative stocks. At the selected converter power, any admissible
buffer must also cover the largest positive contiguous sum of a−U
or L−a. These interval deficits bound the required capacity from
below, while its exact optimum can differ from the interpolated
schedule's capacity.

The audit reads the retained projection by literal timestamp, forms
the envelopes using independent affine prefix and suffix minima,
and checks every witnessed exchange and stock. Exact closure plus one
binding condition certifies that no smaller converter works. At a
positive threshold with a binding energy inequality, the binding
envelope is unclipped somewhere in the direction of infeasibility,
so any reduction fails. A binding positive pointwise constraint
already excludes every smaller threshold.

The ideal converter handles the difference between export and
cap-limited generation. Energy clipped above that cap stays outside
the model. The experiment permits a common initial stored reserve
that is returned after each admitted run. It does not simulate battery
loss, voltage, thermal behavior, sub-bin fluctuations, household
demand or continuity across missing observations. The optimum assumes
the full run is available in advance.
