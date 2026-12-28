# Minimum TalTech profile replacements at the exact charger threshold

The [August retune](../pv-hakadi-august-retune-v1/README.md) reduces the
common capacity at the exact minimum charger. Its lower bound from
the 98 fixed profiles still exceeds the previous capacity. This study
computes the compulsory replacement roster and tests whether that
roster suffices.

A negative total stock increment excludes an unchanged cyclic profile.
An interval whose stock drawdown exceeds capacity excludes that profile
for every opening stock. These obstructions apply independently to the
affected runs and give a lower bound on the number of replacements.

On each independently excluded run other than June 22, begin with a
stock-equivalent reference. Form a lower ramp-feasible export envelope
by suppressing the registered bins and mix it with the reference to
preserve the export floor. Every bin receives at most the reference
export, so available stock increments never decrease. The selected
waveforms are checked at the common charger and both opening endpoints.

```sh
python3.12 -B successors/pv-hakadi-minimum-replacements-v1/run_minimum_replacements.py seal
python3.12 -B successors/pv-hakadi-minimum-replacements-v1/run_minimum_replacements.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/pv-hakadi-minimum-replacements-v1/run_minimum_replacements.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
