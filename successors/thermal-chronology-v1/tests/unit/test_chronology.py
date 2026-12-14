"""T1 analytic identities and T2 authored RC/profile fixtures; no physical data."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import chron_model as primary
import chron_audit as independent

EXACT = {k: Q(v) for k, v in {'efficiency': '0.2', 'q': '0.004', 'absorptance': '0.9', 'aperture_m2': '10',
    'bus': '9.312', 'inverter_W': '1600', 'cooling': '12', 'fan': '15', 'diffuse_factor': '0.95',
    'h0_W_m2K': '20', 'hwind_W_m2K_per_m_s': '6'}.items()}
P = {k: float(v) for k, v in EXACT.items()}
VALUES = list(map(Q, [800, 50, 0, 25, 0, 20, 0]))
ROOTS = [1, 1, 1, 1, 1, 1, 1, 1000*2**24, 1000*2**24]


class Chronology(unittest.TestCase):
    def setUp(self):
        self.context = localcontext()
        self.context.__enter__().prec = 45

    def tearDown(self):
        self.context.__exit__(None, None, None)

    def run_hold(self, E=1000, seconds=3600, h=20, states=None, C=4000, fan=0):
        return primary.hold(states or [-60, 25, 120], E, seconds, 25, h, C, P, fan)

    def test_dark_exact_equilibrium(self):
        end, energy = self.run_hold(E=0, states=[25, 25, 25])
        self.assertEqual(end, [25, 25, 25])
        self.assertEqual(energy['net_AC_J'], [0, 0, 0])

    def test_dark_relaxation(self):
        end, _ = self.run_hold(E=0, seconds=200)
        self.assertAlmostEqual(end[0], 25-85/math.e)
        self.assertAlmostEqual(end[2], 25+95/math.e)

    def test_equilibrium_fixed_point(self):
        equilibrium = 1180/19.2
        end, _ = self.run_hold(states=[equilibrium]*3)
        self.assertEqual(end, [equilibrium]*3)

    def test_semigroup_temperature(self):
        first, _ = self.run_hold(seconds=900)
        second, _ = self.run_hold(seconds=2700, states=first)
        whole, _ = self.run_hold()
        for a, b in zip(second, whole):
            self.assertAlmostEqual(a, b, places=12)

    def test_semigroup_clipped_energy(self):
        first, a = self.run_hold(seconds=900)
        _, b = self.run_hold(seconds=2700, states=first)
        _, whole = self.run_hold()
        for i in range(3):
            self.assertAlmostEqual(a['net_AC_J'][i]+b['net_AC_J'][i], whole['net_AC_J'][i], places=7)

    def test_thermal_energy_identity(self):
        end, energy = self.run_hold()
        for i, initial in enumerate([-60, 25, 120]):
            self.assertAlmostEqual(energy['absorbed_J']-energy['dc_J'][i]-energy['external_heat_J'][i], 40000*(end[i]-initial), places=6)

    def test_external_heat_can_import(self):
        _, energy = self.run_hold(E=0, seconds=1, states=[-60]*3)
        self.assertTrue(all(v < 0 for v in energy['external_heat_J']))

    def test_initial_order_and_electrical_order(self):
        end, energy = self.run_hold(E=100, seconds=10)
        self.assertLess(end[0], end[1])
        self.assertGreater(energy['net_AC_J'][0], energy['net_AC_J'][1])

    def test_capacity_changes_memory(self):
        small, _ = self.run_hold(seconds=100, C=400)
        large, _ = self.run_hold(seconds=100, C=40000)
        self.assertGreater(small[0], large[0])

    def test_zero_capacity_refused(self):
        with self.assertRaises(AssertionError):
            self.run_hold(C=0)

    def test_zero_duration_refused(self):
        with self.assertRaises(AssertionError):
            self.run_hold(seconds=0)

    def test_unsupported_initial_refused(self):
        with self.assertRaises(AssertionError):
            self.run_hold(states=[-61, 25, 120])

    def test_unsupported_equilibrium_refused(self):
        with self.assertRaises(AssertionError):
            self.run_hold(E=2000, h=1)

    def test_full_clipping(self):
        _, energy = self.run_hold(E=1500, states=[25]*3)
        self.assertEqual(energy['net_AC_J'], [1600*3600]*3)

    def test_fan_import_not_floored(self):
        _, energy = self.run_hold(E=Q(1, 100), fan=15)
        self.assertTrue(all(v < 0 for v in energy['net_AC_J']))

    def test_fan_exact_difference(self):
        a, e0 = self.run_hold(fan=0)
        b, e1 = self.run_hold(fan=15)
        self.assertEqual(a, b)
        for x, y in zip(e0['net_AC_J'], e1['net_AC_J']):
            self.assertAlmostEqual(x-y, 54000)

    def test_branch_join_continuity(self):
        _, a = self.run_hold(E=125-1e-8)
        _, b = self.run_hold(E=125+1e-8)
        self.assertLess(abs(a['dc_J'][1]-b['dc_J'][1]), 0.001)

    def test_decimal_falling_clipping(self):
        initial = [-60, 25, 120]
        end, energies = self.run_hold(states=initial)
        other, e = independent.step(list(map(D, initial)), D(1000), D(3600), D(25), D(20), D(4000), {k: independent.decimal(v) for k, v in EXACT.items()}, D(0))
        for i in range(3):
            self.assertAlmostEqual(end[i], float(other[i]), places=11)
            self.assertAlmostEqual(energies['net_AC_J'][i], float(e['net_AC_J'][i]), places=7)

    def test_decimal_rising_clipping(self):
        initial = [120]*3
        _, energies = self.run_hold(h=32, states=initial)
        _, other = independent.step(list(map(D, initial)), D(1000), D(3600), D(25), D(32), D(4000), {k: independent.decimal(v) for k, v in EXACT.items()}, D(0))
        self.assertAlmostEqual(energies['net_AC_J'][0], float(other['net_AC_J'][0]), places=7)

    def test_constant_dose(self):
        cells, _ = primary.profile(VALUES, ROOTS, 1, 'constant', EXACT)
        self.assertEqual(cells, [(Q('847.5'), Q(3600))])

    def test_pulse_exact_mean(self):
        cells, _ = primary.profile(VALUES, ROOTS, 1, 'early_high', EXACT)
        self.assertEqual(sum(e*d for e, d in cells), Q('847.5')*3600)

    def test_order_reversal_same_measure(self):
        early, _ = primary.profile(VALUES, ROOTS, 1, 'early_high', EXACT)
        late, _ = primary.profile(VALUES, ROOTS, 1, 'late_high', EXACT)
        self.assertEqual(early, late[::-1])

    def test_dark_profile_no_zero_duration(self):
        for kind in ['constant', 'early_high', 'late_high']:
            cells, _ = primary.profile(list(map(Q, [0, 0, 0, 25, 0])), [], 1, kind, EXACT)
            self.assertEqual(cells, [(Q(0), Q(3600))])

    def test_zero_optics_nonzero_beam_dark(self):
        cells, _ = primary.profile(list(map(Q, [800, 0, 0, 25, 0])), ROOTS, 0, 'early_high', EXACT)
        self.assertEqual(cells, [(Q(0), Q(3600))])

    def test_invalid_endpoint_refused(self):
        with self.assertRaises(AssertionError):
            primary.profile(VALUES, ROOTS, 2, 'constant', EXACT)

    def test_independent_constant_profile(self):
        cells, _ = independent.schedule(VALUES, ROOTS, 1, 'constant', EXACT)
        self.assertEqual(cells, [(Q('847.5'), Q(3600))])

    def test_forged_clipping_support_refused(self):
        with self.assertRaises(AssertionError):
            independent.schedule(VALUES, [0]*9, 1, 'early_high', EXACT)

    def test_calendar_merge_refuses_reset(self):
        group = primary.Group([-60, 25, 120], 4000, 10)
        final, energy = self.run_hold()
        group.push(final, energy)
        group.hours = 1
        with self.assertRaises(AssertionError):
            primary.merge([group.result(), group.result()], 4000, 10)

    def test_initial_memory_exact_contraction(self):
        end, _ = self.run_hold(seconds=200)
        self.assertAlmostEqual(end[2]-end[0], 180*math.exp(-19.2*200/4000))

    def test_order_affects_terminal_storage(self):
        a, _ = self.run_hold(E=0, seconds=1800, states=[25]*3)
        a, _ = self.run_hold(E=1000, seconds=1800, states=a)
        b, _ = self.run_hold(E=1000, seconds=1800, states=[25]*3)
        b, _ = self.run_hold(E=0, seconds=1800, states=b)
        self.assertGreater(a[1], b[1])


if __name__ == '__main__':
    unittest.main()
