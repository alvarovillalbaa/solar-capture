# Retuning TalTech export under the observed Hakadi charge envelope

The verified [charge comparison](../../docs/results/2026/12-03/pv-hakadi-charge-join-findings.md)
leaves one fixed path with a cycle deficit at the charge ceilings for 55
and 56 strings. Retain the other 99 paths and optimize the June 22 path
under the original capped export, symmetric ramp and discharge rating.
Charge plays a separate role. Use milliwatt bounds just below and above
the measured upper envelope. An exclusion at the larger value applies
at the envelope. A witness at the smaller value stays under the envelope.

With unlimited stock, a path can be cyclic when the sum of its maximum
stock increments is nonnegative. For each nonnegative multiplier on
that sum, the weighted export objective is piecewise-linear and concave.
At a candidate export value, the preceding optimal value is the maximum
over its ramp window. This operation shifts the two sides of the preceding
concave curve by one ramp step and opens a plateau between them. The
backward pass recovers an attaining export vector. Intersect the weighted
supports from the two sides of the cyclic balance to find its maximum
service. When the supporting paths bracket zero stock gain, interpolate
between them. Their mixture attains the supported export value.

An independent audit verifies the weighted optimum by supporting
supergradients and signed ramp-edge multipliers. The stock calculation
then restores chronological capacity and a common opening. It uses
every accepted schedule to test the original resources and closes the
verified capacity at both opening endpoints. An export witness within the
optimistic cell power ceilings still requires evidence of charge acceptance
across states of charge and real series-pack operation.
