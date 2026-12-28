# A single irradiance shift fails the linked 17:00 test

Zero offset has the lowest mean normalized scale change in **all 12
months** among the seven tested grid offsets from −15 to +15 minutes.
June selected zero. Across the **8,909 matched September–May links**,
the pooled mean symmetric change is 1.522% at zero, 6.539% at −5 minutes,
and 6.221% at +5 minutes. The months are additional observations from the
same installation.
[Frozen protocol](../../../../successors/pv-cyprus-channel-delay-v1/README.md) ·
[Cyprus archive](https://doi.org/10.5281/zenodo.15779578)

Testing the full continuous offset range at the 18 August episodes
exposes an important effect of sharing measurements. If each link
can choose its reading adjustments separately, an offset from about
**−10.13 to −7.82 minutes** makes all 90 nearby links individually
compatible with a change within ±5%. Negative values use earlier
irradiance labels.

When adjacent links must use the same adjusted readings for a shared
sample, the common offset set is empty. At the inherited thermal
coefficient, **7 of 18** episodes have no compatible offset even
individually. **Three** remain incompatible when every label is
allowed its own coefficient between −0.006 and −0.002 per K. That
wider check also has an empty common set.
[Linked measurement derivation and results](../../../../successors/pv-cyprus-channel-delay-v1/continuity.md)

The linked tests were pinned after the initial comparison. They
retain the same 18 episodes, reading uncertainty and two electrical
channels. These are retrospective tests of a constant label shift
within ±15 minutes. The physical cause of the discrepancy still
requires independent irradiance and synchronized instrument data.

The independently parsed replay reproduced 177,646 point scores,
108 continuous neighborhood comparisons and all 18 fixed-coefficient
episode intervals. Nineteen scheduled links lacked the complete
support required by the whole-archive grid comparison and remain
recorded.
[Verification](pv-cyprus-channel-delay-verification.json)
