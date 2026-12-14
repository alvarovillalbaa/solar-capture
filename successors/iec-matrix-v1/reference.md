# Electrical response at corrected laboratory matrix points

The selected source is the complete20file module directory in Anton Driesse's
[PV Performance Labs Tools](https://github.com/adriesse/pvpltools-python/tree/7618782d59335f91305b93f1be21a47a7569df0b/data/nrel_mpert/modules).
Source headers identify NREL, Sandia Labs and CFV Solar measurements from
2012–2014, NREL publication in2014 and repackaging by PVPL in2019. These
tables include corrected currents/voltages, laboratory conditions, metadata
and uncertainty footnotes. They are not the original workbook/instrument bytes.
Dates remain source labels without timezone or interval semantics.

All20modules have18reported points on the source's incomplete nominal grid.
The Cartesian product of the seven irradiances and four temperatures has28
slots per module; absent points stay NOT_REPORTED. This Cartesian diagnostic
is not a claim that a standard required every cell. No missing power is imputed.
Source metadata coefficients and technology labels do not enter the predictor.

The [native DC documentation](../../docs/references/model.md) defines the
legacy two-branch point-value PVWatts shape. Here laboratory G is mapped
directly to its effective-irradiance argument as an explicit comparison view.
It is not admitted as a raw-weather scenario or corrected again for optics.
No module heat balance, measured absorptance or cell/back-sensor mapping follows.

## Calibration and disjoint source-point comparison

For each source label, set P0 to the printed power at G=1000W/m²,T=25°C.
With x=T-25, choose gamma to minimize
sum over the1000W/m²rows of [P-P0*(1+gamma*x)]². Differentiating gives

```
gamma = sum(x*(P-P0))/(P0*sum(x²)).
```

The denominator is positive when P0>0 and at least one calibration temperature
differs from25. The anchored solution is unique. The source three-row set has
temperatures25,50,65°C. A strict feature payload contains only those calibration
powers/temperatures, the module label and the fixed irradiance declaration.
Any additional predictor columns are refused. Qualification powers are used
only after prediction to calculate residuals. Metadata/SAPM coefficients are
not silently substituted for the fitted gamma.

Predict all source points using f(G)=G/1000 above125W/m² and G²/125000 below
or at125W/m², multiplied by P0*(1+gamma*(T-25)) and floored at zero as in the
native point function. The native gamma domain is[-0.01,0]K^-1. An unconstrained
fit outside it is reported as such; no clipping or refitting is performed.
Calibration residuals are retained separately from the300qualification points.
These are disjoint source conditions on the same source labels and laboratory
campaign, not independent physical replicates or an untouched test campaign.

## Separability without fitting gamma

For a positive response P(G,T)=a(G)*b(T), every complete rectangle satisfies

```
P(G,T)*P(1000,25) - P(G,25)*P(1000,T) = 0.
```

Dividing by the positive reference product gives the retained dimensionless
contrast. Nonzero printed contrasts reject exact separability of the printed
table; they do not identify physical nonseparability beyond measurement/reduction
uncertainty. Missing targets or temperature references remain explicit. The
shape diagnostic is independent of which linear temperature slope is fitted.

All powers/coordinates are exact rational interpretations of printed tokens.
Mean bias,MAE,mean-square and maximum relative errors retain all scored points.
RMS bounds are numerical enclosures on an80bit dyadic lattice, not physical
confidence intervals. Source uncertainty footnotes are retained but are not
converted into independent Gaussian errors,confidence bounds or acceptance
gates. No threshold is selected from the matrix outcomes.

## Source and applicability

The [acquisition](acquisition.json) checks23Git bodies and four tree objects.
Three already fetched preview bodies are reused, with no refetch; all20module
matrices were exposed before the analysis freeze. The provider reports a valid
commit signature. No local cryptographic,physical serial/lab or metrology
authentication is claimed. Repository README and GPLv3 license remain unchanged;
data-specific rights inheritance is not independently resolved. FND datasets
retain unresolved rights and redistribution requiring review. No publication
or external redistribution is performed by this study.

Attribution: NREL, Sandia National Laboratories and CFV Solar for the source
measurements; Anton Driesse, PV Performance Labs for the2019repackaging and
repository. Source files,comments and measurement footnotes remain unchanged.
The linked SAND2020-3877 report is identified by the source README; its full
model/results were not retrieved or reproduced here. Own code compares only
the documented native point function and the declared anchored calibration.

This is not an annual energy,thermal,optical,coating feasibility,material ranking,
inverter/cooling or field-transfer study. Original hypothetical designs,legacy
API,weather bridges and negative/corrective lineage remain unchanged. Independent
laboratory review and compatible field/metrology evidence remain required
before physical validation or native scenario integration.
