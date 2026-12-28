# Five-minute thermal memory and forcing alignment

On the same 3,073 observed links, the model ordered by irradiance and
wind can generate **coherent traces below 10 K under both forcing
alignments**. The best demonstrated maxima are 9.845861 K with
left-endpoint forcing and 6.260533 K with right-endpoint forcing,
rounded outward. The exact steady minima are approximately 14.218556 K
and 11.063473 K respectively. The lower bounds on the coherent optima
are 3.362073 K for left forcing and 2.390754 K for right forcing,
rounded downward. [Additive blend trial](pv-memory-blend.json)

## First frozen fit

| Held forcing | Equilibrium rise | Exact steady optimum (K) | Exact conditional optimum (K) | Coherent optimum bounds (K) |
| --- | --- | ---: | ---: | ---: |
| Left | Nonnegative | 3.505853 | 2.438499 | [1.555009, 3.505853] |
| Left | Joint order | 14.218556 | 5.822035 | [3.362073, 14.218556] |
| Right | Nonnegative | 2.625853 | 1.992546 | [1.457142, 2.625853] |
| Right | Joint order | 11.063473 | 3.752504 | [2.390754, 8.309887] |

The table rounds the exact steady and conditional values and rounds the
first coherent brackets outward. The conditional fit uses the previous measured
backside temperature. A coherent fit carries its own estimate forward and
uses a measured value once per contiguous run. In the left joint-order case,
the best conditional fit has 5.822035 K one-step error, and that specific
assignment produces about 16.264910 K maximum error when carried forward.
A zero-memory assignment supplies the 14.218556 K coherent upper bound.
[Exact comparisons](pv-memory-analysis.json)

## Coherent trajectories within the one-step solution set

At the same fitted memory and exact conditional optimum, each
ordered response value lies below the smallest allowed upper bound of
any successor input in the order. This pointwise upper assignment
also meets the lower bounds and the order. The separate checker
verifies every upper value against one valid successor and checks
all row errors. Convex combinations with the original pointwise
lower assignment preserve one-step optimality.

The additive study froze nine blend fractions after the first result
was known and before evaluating the blends. The trial with three
eighths of the upper assignment was best for both alignments. The
following brackets combine the original lower certificates with
the new explicit trajectories. The best point among the nine trials
gives a coherent upper bound over the original class.

| Held forcing | Coherent optimum bounds for joint order (K) |
| --- | ---: |
| Left | [3.362073, 9.845861] |
| Right | [2.390754, 6.260533] |

Both runtimes reproduce all 18 trajectories exactly against the
frozen blend record, including 55,314 independently checked steps.
[Blend freeze](pv-memory-blend-freeze.json) ·
[Portable blend evidence](pv-memory-blend.artifact.json)

The right-endpoint ordered trace uses a common dimensionless memory
coefficient of approximately 0.569589. It assumes that the right row's
weather is held through the preceding labelled interval. This is a
retrospective alignment assumption. The left-endpoint alternative uses
the starting row's weather with the same row pairs and state law.
The affine lower bounds cover all constant memory coefficients in both
alignments. The inequalities for a coherent trace allow arbitrary initial
states within the trace error and use a valid relaxation across shared
rows. The attained upper fits each start at the first recorded
temperature of the run. [Model and proof](../../../../successors/pv-memory-v1/reference.md)

All 3,372 source rows retain their earlier admissions, including 226
refused rows. The 3,371 adjacent pairs give 3,073 eligible five-minute
links in 72 contiguous runs and leave one admitted row isolated.
There are 272 pairs with a refused endpoint and 28 with a time gap,
with two in both groups. The earlier 16.738985 K steady joint-order
result used every admitted row. Its extreme row 3343 has a refused
incoming endpoint and is absent as a right-endpoint forcing row here.
The matched table uses the same 3,073 links for all four comparisons.

The audit reopens 13,488 thermal slots, validates 36,876 affine row
assignments and checks 36,876 coherent recurrence steps in exact arithmetic.
The study and audit replay byte for byte in both runtimes. Eight
controls per runtime, three FND-01 envelopes and twelve altered artifact
refusals pass. The native release also retains its 254 scheduled outcomes
and 18 independent annual integrations. [Audit](../../../../successors/pv-memory-v1/results/audit.json)
· [Portable evidence](pv-memory-portable.json)

The exposure to the same July module-month is intentional. Physical clock
alignment, sensor errors, coefficient transfer and electrical yield remain
open. Storage Guard deferred fresh export and installation.
[Verification](pv-memory-verification.json)
