from datetime import datetime, timedelta
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import admission, analyze, measurements, power25
from source import Sample


LAB = (Q(25), -Q(1, 250), [(Q(100), Q(10)), (Q(200), Q(20))])
START = datetime(2015, 8, 3, 12)
END = START + timedelta(minutes=5)
LEFT = Sample(START, Q(100), Q(25), Q(10))
RIGHT = Sample(END, Q(200), Q(30), Q(18))
PROTOCOL = {'temperature_support_degC': [15, 75], 'thermal_cases': ['left_memory', 'right_memory'],
            'calendar_blocks': [[1, 7]], 'version': 'fixture'}


class PowerStudyTests(unittest.TestCase):
    def test_interpolation_has_closed_support(self):
        self.assertEqual([power25(LAB[2], Q(g)) for g in (100, 150, 200)], [10, 15, 20])
        with self.assertRaisesRegex(ValueError, 'no irradiance extrapolation'):
            power25(LAB[2], Q(99))

    def test_crossed_curves_keep_signed_components(self):
        errors, components, thermal = measurements(LAB, LEFT, RIGHT, {'left_memory': Q(26), 'right_memory': Q(29)})
        self.assertEqual(errors['persistence'], -8)
        self.assertEqual(errors['ending/right_memory'], Q(42, 25))
        self.assertEqual(errors['origin/right_memory'], -Q(204, 25))
        self.assertEqual(components['right_memory'], {'irradiance': -Q(246, 25), 'temperature': Q(2, 25),
                                                      'remaining': Q(8, 5)})
        self.assertEqual(thermal['right_memory'], -1)

    def test_matched_ledger_preserves_every_refusal_reason(self):
        right = Sample(END, Q(201), Q(80), -Q(1))
        reasons = admission(PROTOCOL, LAB, LEFT._replace(power=None), right, [Q(12), Q(29)])
        self.assertEqual(reasons, ['missing_power', 'negative_power', 'irradiance_outside_workbook',
                                   'measured_temperature_outside_screen', 'forecast_temperature_outside_screen'])

    def test_analysis_uses_one_cohort_for_all_nine_scores(self):
        parent = {'august_edges': [1], 'counts': {'august': {'literal_rows': 2}}, 'predictions': {
            'left_memory': {'forecasts': [[1, 26, 26, 26, 26]]},
            'right_memory': {'forecasts': [[1, 29, 29, 29, 29]]},
        }}
        result = analyze(PROTOCOL, 'fixture', LAB, parent, [LEFT, RIGHT], 1)
        self.assertEqual(result['link_ledger'], [[1, []]])
        self.assertEqual(result['counts']['score_roles'], 9)
        self.assertEqual(result['pooled']['power_W'], result['blocks'][0]['power_W'])
        self.assertEqual(result['pooled']['power_W']['ending/right_memory']['MAE'], Q(42, 25))
