"""Bounded integer enclosure accumulation, shared as transport bookkeeping."""
from collections import Counter
from fractions import Fraction as F


def scaled_pair(value, digits):
    scaled = F(value) * 10 ** digits
    return scaled.numerator // scaled.denominator, -((-scaled.numerator) // scaled.denominator)


class Group:
    def __init__(self, key):
        self.key = key
        self.hours = 0
        self.supported = 0
        self.flags = Counter()
        self.sums = {k: [0, 0] for k in ['lower_C', 'constant_C', 'upper_C', 'width_K', 'lower_gap_K', 'upper_gap_K']}
        self.counts = Counter()
        self.budgets = {k: Counter() for k in ['0', '1', '5']}
        self.extrema = {}

    def push(self, cert):
        self.hours += 1
        self.flags[str(cert['source_Int_flag'])] += 1
        if cert['proof'] is None:
            self.counts['OUTSIDE_DECLARED_JOINT_SUPPORT'] += 1
            return
        self.supported += 1
        proof, air = cert['proof'], F(cert['ambient_mean_C'])
        low, mean, high = [F(proof[k]) for k in ['lower', 'mean_hold', 'upper']]
        values = {'lower_C': air + low, 'constant_C': air + mean, 'upper_C': air + high,
            'width_K': high - low, 'lower_gap_K': mean - low, 'upper_gap_K': high - mean}
        for name, value in values.items():
            pair = scaled_pair(value, 9)
            self.sums[name][0] += pair[0]
            self.sums[name][1] += pair[1]
        self.counts['UNIQUE_MODEL_MEAN' if low == high else 'NONUNIQUE_MODEL_MEAN'] += 1
        deviation = max(mean - low, high - mean)
        for budget in self.budgets:
            self.budgets[budget]['ALL_PROFILES_WITHIN_BUDGET' if deviation <= F(budget) else 'REFUTED_BY_ATTAINED_PROFILE'] += 1
        for name in ['width_K', 'lower_gap_K', 'upper_gap_K']:
            value = values[name]
            if name not in self.extrema or value > self.extrema[name][0]:
                self.extrema[name] = (value, cert['site_id'] + ':' + cert['source_midpoint_UTC'], cert)

    def result(self):
        full = self.hours == self.supported
        return {'group': self.key, 'hours': self.hours, 'supported_hours': self.supported, 'source_Int_counts': dict(self.flags),
            'hour_statuses': dict(self.counts), 'full_group_mean_bounds_available': full,
            'mean_intervals': {k: [str(F(v, 10 ** 9 * self.hours)) for v in pair] if full else None for k, pair in self.sums.items()},
            'budget_counts': {k: dict(v) for k, v in self.budgets.items()},
            'extrema': {k: {'value_exact': str(v[0]), 'case_id': v[1]} for k, v in self.extrema.items()}}
