# One measurement assignment across each 17:00 episode

This exploratory extension follows the frozen link-by-link result.
It gives each of the six source labels around a discovery one set of
reading adjustments, shared by its adjacent links. At each label the
two electrical channels share the adjusted irradiance and module
temperature.

Let B be the irradiance and temperature product at the label and
let s₁ and s₂ be the adjusted power readings divided by B. The power
reading boxes are [p₁⁻,p₁⁺] and [p₂⁻,p₂⁺]. The product lies in
[B⁻,B⁺] from the irradiance and temperature boxes. Eliminating B gives
each scale box [pᵢ⁻/B⁺,pᵢ⁺/B⁻] and the two inequalities
`p₁⁻ s₂ ≤ p₂⁺ s₁` and `p₂⁻ s₁ ≤ p₁⁺ s₂`. These conditions are
equivalent to an intersection of the three permissible intervals for
B. The ±5% continuity condition adds two more scale-ratio inequalities
on every adjacent pair for each channel.

Write every ratio inequality as an edge `s_v ≤ w s_u`. If a cycle has
a product below one, no positive assignment satisfies it. Otherwise,
let d(u,v) denote the smallest path product. With scale boxes [L,U],
feasibility is equivalent to `L_v ≤ d(u,v) U_u` for all node pairs.
Necessity follows along the path. For sufficiency choose each scale as
`min_u d(u,v) U_u`. Applying an edge to every path proves the edge bound
at the resulting assignments.

For the fixed inherited thermal coefficient, the product bounds
are affine in the lag on each side of zero. Multiply the positive
denominators in the path test and intersect the resulting affine
constraints exactly. In the wider check, each source label may use its
own thermal coefficient in the registered range. The extrema of its
temperature factor occur at the corners of the coefficient and
temperature-offset box. Its product bounds remain affine. This model
includes every assignment with one common coefficient in that range.

The two implementations use a vertex-by-vertex path closure and a
path-length recurrence, respectively. Each method was pinned before
scoring its extension. [Fixed coefficient](results/consistent-samples.json) ·
[Independent audit and wider coefficient range](results/continuity-audit.json)
