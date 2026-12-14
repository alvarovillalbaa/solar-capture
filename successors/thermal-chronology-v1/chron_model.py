"""Piecewise-exact binary64 RC dynamics, analytic clipped energy and storage."""
from fractions import Fraction as Q
import math


def profile(values, roots, endpoint, kind, p):
    beam, diffuse, ground, air, wind = values[:5]
    low = p['diffuse_factor']*(diffuse+ground)
    mean = low+endpoint*beam
    h = p['h0_W_m2K']+p['hwind_W_m2K_per_m_s']*wind
    cap = min(Q(2000), h*(120-air)/(p['absorptance']-p['efficiency']*(1-95*p['q'])))
    assert 0 <= low <= mean <= cap and -60 <= air <= 65 and 0 <= wind <= 60
    assert endpoint in (0, 1) and kind in ('constant', 'early_high', 'late_high')
    if kind == 'constant' or mean == 0:
        result = [(mean, Q(3600))]
    else:
        support = Q(roots[7], 2**24) if roots[7] >= 0 else cap
        assert 0 < support <= cap
        a, b = (Q(0), support) if mean <= support else (support, cap)
        duration = Q(3600)*(mean-a)/(b-a)
        result = [(b, duration), (a, 3600-duration)]
        if kind == 'late_high':
            result.reverse()
        result = [(e, d) for e, d in result if d > 0]
    assert sum(d for e, d in result) == 3600
    assert sum(e*d for e, d in result) == 3600*mean
    return result, h


def hold(temperatures, E, duration, air, h, capacity, p, fan):
    assert duration > 0 and capacity > 0 and 0 <= E <= 2000 and h > 0
    beta = p['efficiency']*(E if E > 125 else E*E/125)
    D = h-p['q']*beta
    assert D > 0, 'stable heat balance'
    equilibrium = (p['absorptance']*E-beta*(1+25*p['q'])+h*air)/D
    assert -60 <= equilibrium <= 120, 'equilibrium domain'
    rate = D/capacity
    decay = math.exp(-rate*duration)
    integrated_decay = -math.expm1(-rate*duration)/rate
    dc_equilibrium = beta*(1+25*p['q']-p['q']*equilibrium)
    dc, convection, gross, final, residual = [], [], [], [], []
    for initial in temperatures:
        assert -60 <= initial <= 120, 'initial state domain'
        delta = initial-equilibrium
        end = equilibrium+delta*decay
        assert -60 <= end <= 120
        dc_energy = dc_equilibrium*duration-p['q']*beta*delta*integrated_decay
        external = h*((equilibrium-air)*duration+delta*integrated_decay)
        asymptote = p['bus']*dc_equilibrium
        amplitude = -p['bus']*p['q']*beta*delta
        start_power, end_power = asymptote+amplitude, asymptote+amplitude*decay
        cap = p['inverter_W']
        if max(start_power, end_power) <= cap:
            export = p['bus']*dc_energy
        elif min(start_power, end_power) >= cap:
            export = cap*duration
        else:
            crossing_decay = (cap-asymptote)/amplitude
            crossing = -math.log(crossing_decay)/rate
            assert 0 <= crossing <= duration, 'analytic clipping crossing'
            if start_power > cap:
                export = cap*crossing+asymptote*(duration-crossing)+amplitude*(crossing_decay-decay)/rate
            else:
                export = asymptote*crossing+amplitude*(-math.expm1(-rate*crossing))/rate+cap*(duration-crossing)
        area = p['aperture_m2']
        stored = area*capacity*(end-initial)
        balance = area*p['absorptance']*E*duration-area*dc_energy-area*external-stored
        assert abs(balance) <= 0.001+1e-10*max(1, abs(stored), area*p['absorptance']*E*duration), 'hold balance'
        # The entire supported temperature interval also bounds instantaneous DC.
        assert 0 < 1+p['q']*25-p['q']*120 and p['efficiency']*(1+p['q']*85) <= p['absorptance']
        final.append(end)
        dc.append(area*dc_energy)
        convection.append(area*external)
        gross.append(export-fan*duration)
        residual.append(abs(balance))
    assert final[0] <= final[1] <= final[2], 'ordered initial states'
    return final, {'dc_J': dc, 'external_heat_J': convection, 'net_AC_J': gross,
        'absorbed_J': p['aperture_m2']*p['absorptance']*E*duration,
        'auxiliary_J': fan*duration, 'max_segment_balance_abs_J': max(residual)}


class Sum:
    def __init__(self):
        self.value = self.error = 0.0

    def add(self, value):
        corrected = value-self.error
        result = self.value+corrected
        self.error = (result-self.value)-corrected
        self.value = result


class Group:
    def __init__(self, initial, capacity, area):
        self.initial = initial[:]
        self.final = initial[:]
        self.capacity, self.area = capacity, area
        self.values = {k: [Sum() for _ in range(3)] for k in ['dc_J', 'external_heat_J', 'net_AC_J']}
        self.scalar = {k: Sum() for k in ['absorbed_J', 'auxiliary_J']}
        self.minimum, self.maximum = min(initial), max(initial)
        self.hours = self.segments = 0
        self.max_residual = 0.0

    def push(self, final, energies):
        self.final = final[:]
        self.minimum, self.maximum = min(self.minimum, *final), max(self.maximum, *final)
        for name, sums in self.values.items():
            for item, value in zip(sums, energies[name], strict=True):
                item.add(value)
        for name, item in self.scalar.items():
            item.add(energies[name])
        self.max_residual = max(self.max_residual, energies['max_segment_balance_abs_J'])
        self.segments += 1

    def result(self):
        return {'initial_temperature_C': self.initial, 'final_temperature_C': self.final,
            'temperature_range_C': [self.minimum, self.maximum], 'hours': self.hours, 'segments': self.segments,
            **{k: [s.value for s in v] for k, v in self.values.items()},
            **{k: s.value for k, s in self.scalar.items()},
            'storage_J': [self.area*self.capacity*(b-a) for a, b in zip(self.initial, self.final, strict=True)],
            'max_segment_balance_abs_J': self.max_residual}


def merge(groups, capacity, area):
    result = {k: groups[0][k] for k in ['initial_temperature_C']}
    result['final_temperature_C'] = groups[-1]['final_temperature_C']
    for a, b in zip(groups, groups[1:]):
        assert a['final_temperature_C'] == b['initial_temperature_C'], 'calendar continuity'
    for name in ['dc_J', 'external_heat_J', 'net_AC_J']:
        result[name] = [math.fsum(g[name][i] for g in groups) for i in range(3)]
    for name in ['absorbed_J', 'auxiliary_J']:
        result[name] = math.fsum(g[name] for g in groups)
    result['storage_J'] = [area*capacity*(b-a) for a, b in zip(result['initial_temperature_C'], result['final_temperature_C'], strict=True)]
    result.update(hours=sum(g['hours'] for g in groups), segments=sum(g['segments'] for g in groups),
        temperature_range_C=[min(g['temperature_range_C'][0] for g in groups), max(g['temperature_range_C'][1] for g in groups)],
        max_segment_balance_abs_J=max(g['max_segment_balance_abs_J'] for g in groups))
    return result
