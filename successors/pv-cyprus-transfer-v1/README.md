# Solar module temperature transfer from Switzerland to Cyprus

The [protocol](protocol.json) uses previously frozen Swiss July fits
and a separate University of Cyprus module-temperature archive.
The original public CSV is unchanged. The
[acquisition record](acquisition.json) binds the publisher MD5, file
length, local SHA-256 and channel header. Source attribution is to
George Makrides, University of Cyprus, under CC BY 4.0.
[Original dataset](https://zenodo.org/records/15779578)

For an original update `T'=rho*T + (1-rho)*air + d`, three identical
updates combine to `rho^3*T + (1-rho^3)*air + (1+rho+rho^2)*d`.
This preserves the original equilibrium response under the authored
constant weather assumption. The study checks the identity independently
and keeps a comparison with the original five-minute coefficients.

Replay offline using `python3 -B run.py replay --freeze-sha256 SHA256`
from this directory. Use the external digest in the
[verification receipt](../../docs/results/2026/11-25/pv-cyprus-transfer-verification.json).
