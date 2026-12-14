from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from independent import decode, reconstruct
from run import HERE, forecast, origin_inputs, read_rows, record
sys.path.pop(0)

PROTOCOL = json.loads((HERE / 'protocol.json').read_text())
HEADER = '; '.join(PROTOCOL['raw_header'])


def line(at, temperature, g='240', wind='2.0', day='01.08.2018'):
    return ';'.join((day, at, '', '', '', temperature, g, '', '', '', '23.1', wind))


class Admission(unittest.TestCase):
    def test_refusal_and_gap_break_recursion(self):
        lines = [
            line('08:00:00', '29.5'), line('08:05:00', '31.5'),
            line('08:10:00', '32', wind='nan'), line('08:15:00', '30', g='-1.25'),
            line('08:20:00', '27', g='0'), line('08:35:00', '36'), line('08:40:00', '41'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'test.csv'
            path.write_text('\n'.join((HEADER, *lines)) + '\n')
            rows = list(read_rows(path, PROTOCOL))
            self.assertEqual(rows, [row for row, _ in decode(path, '2018-08')])
            ledger, links = record.matrix(rows, 300)
            self.assertEqual([b.source_row for _, b in links], [1, 6])
            self.assertEqual(rows[2].reasons, ('missing:WIND_SPEED',))
            self.assertEqual(rows[3].reasons, ('negative:irradiance',))
            study = {'august_row_ledger': json.loads(json.dumps(ledger)), 'august_edges': [1, 6],
                     'counts': {'august': record.counts(rows, ledger, links)}}
            self.assertEqual(reconstruct(path, '2018-08', 300, study), (links, {0, 5}))

    def test_model_input_excludes_future_weather_and_midsegment_measurements(self):
        rows = [record.Row(i, f'2018-08-01T08:{5*i:02}:00', Q(i), Q(3), Q(22), Q(30+i), ())
                for i in range(3)]
        links = list(zip(rows, rows[1:]))
        origins = origin_inputs(links)
        self.assertEqual([left.backside for left, _ in origins], [30, None])
        self.assertTrue(all(right[2:6] == (None, None, None, None) for _, right in origins))
        bands = [(Q(2), Q(4))] * 2
        for rho in (Q(0), Q(3, 4), Q(1)):
            self.assertEqual(forecast.predict(origins, 'left', rho, bands, 256),
                             forecast.predict(links, 'left', rho, bands, 256))

    def test_refuse_wrong_month(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'test.csv'
            path.write_text(HEADER + '\n' + line('08:00:00', '25', day='01.07.2018') + '\n')
            with self.assertRaisesRegex(ValueError, 'August date'):
                list(read_rows(path, PROTOCOL))
