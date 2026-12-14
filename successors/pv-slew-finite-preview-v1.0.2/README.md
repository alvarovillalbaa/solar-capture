# Finite-preview PV export under directional slew

Version 1.0.0 replayed byte for byte and stopped before the
independent calculation. Version 1.0.1 corrected the auditor binding
and exposed a mismatch between live integer histogram keys and saved
JSON keys. Version 1.0.2 normalizes the keys through JSON and verifies
complete study payload parity with the first capture, apart from version
and freeze identifiers. All versions use the same archive, model and
dispatch rule.
[First audit failure](../pv-slew-finite-preview-v1/results/failure.json) ·
[Capture comparison failure](../pv-slew-finite-preview-v1.0.1/results/failure.json)

The dispatch has no storage. The capped AC availability at interval `i` is
`a[i]`, and the adjacent step is `d = 70 W`. At decision `i`, the known
information ends at `min(i+H, n-1)`, where `n` is the known run length.
The benchmark supplies the current interval mean at decision time.

For a downward slew constraint, the current export must fit under each
known future availability plus the maximum allowed descent to that bin.
If any bin is still hidden, admissible continuations include a zero at the
first hidden bin. Write `u[i]` for the minimum of the known future cones,
including the current bin, and `(H+1)d` when a hidden bin exists.

The greatest downward-only export is `u[i]`. For symmetric slew, add the
upward bound by taking the lesser of `u[i]` and the previous export plus
`d`. As the window advances, old reachable bounds drop by at most `d`.
The newly revealed value contributes a bound of at least `Hd`, sufficient
because the old bound was at most `(H+1)d`. Thus `u[i]` can fall by at
most `d`, and the symmetric recurrence meets both constraints. Every
competing feasible export obeys the same instantaneous upper bound and,
for symmetric slew, cannot exceed the recurrence by induction. With
only upward slew there is no future bound.

For the independent audit, each unseen cone is at least `(H+1)d`. This
makes the robust bound equal to the full suffix cone clipped by
`(H+1)d` wherever a hidden bin exists. The audit decodes timestamps
separately and computes the upward bound as a prefix affine minimum.
Only the audit uses the full observed suffix to compute a finite-preview
decision.

At `H = ceil(cap/d)-1`, every unseen cone and the hidden-value bound are
at least the export cap. This horizon is universally sufficient. A run
of constant capped availability with an unknown suffix requires this
many bins to recover the perfect-preview export, even at its first
decision. A run end revealed by the protocol removes the hidden-value
constraint where appropriate.

Run the entry point with `seal`, then with `capture --freeze-sha256 HASH`.
The first capture claims its own outcome directory exclusively. Run
`replay` or `audit` with that freeze digest and the external
`--study-sha256` digest. The verification script under `scripts/` stages
only the pinned source and evidence needed for those two checks.
