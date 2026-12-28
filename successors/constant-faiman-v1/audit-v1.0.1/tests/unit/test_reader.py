"""T2 exact decimal/fraction metadata regression controls."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import reader


class Metadata(unittest.TestCase):
    def test_equal_decimal_fraction_spellings(self):
        original = {'seed_cards': [['25', '6.84'], ['29.84', '3.44']]}
        self.assertEqual(reader.canonical_protocol(original)['seed_cards'], [['25', '171/25'], ['746/25', '86/25']])
        self.assertEqual(original['seed_cards'][0][1], '6.84')

    def test_only_card_metadata_normalized(self):
        original = {'seed_cards': [['1', '0.5']], 'raw': '0.50', 'limits': ['0.50']}
        normalized = reader.canonical_protocol(original)
        self.assertEqual(normalized['raw'], '0.50')
        normalized['limits'].append('x')
        self.assertEqual(original['limits'], ['0.50'])

    def test_float_refused(self):
        with self.assertRaises(AssertionError):
            reader.canonical_protocol({'seed_cards': [[25, 6.84]]})

    def test_non_numeric_or_wrong_shape_refused(self):
        with self.assertRaises(ValueError):
            reader.canonical_protocol({'seed_cards': [['unknown', '0']]})
        with self.assertRaises(AssertionError):
            reader.canonical_protocol({'seed_cards': [['25']]})


if __name__ == '__main__':
    unittest.main()
