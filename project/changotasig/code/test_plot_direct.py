import unittest
import xml.etree.ElementTree as ET

from plot_direct import make_svg


class PlotTests(unittest.TestCase):
    def row(self, level, seed):
        return {'level': level, 'seed': seed, 'wilson_95_low': 0.1,
                'fraction_valid': 0.5, 'wilson_95_high': 0.9}

    def test_svg_has_points_intervals_and_provisional_label(self):
        svg = make_svg([self.row(level, seed) for level in (1, 2) for seed in (1, 2)])
        root = ET.fromstring(svg)
        ns = {'s': 'http://www.w3.org/2000/svg'}
        self.assertEqual(len(root.findall('.//s:circle', ns)), 4)
        self.assertEqual(len(root.findall('.//s:path', ns)), 4)
        self.assertEqual(len(root.findall('.//s:polyline', ns)), 2)
        self.assertIn('provisionales', svg)
        self.assertIn('Wilson', svg)

    def test_invalid_rows_rejected(self):
        row = self.row(1, 1)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            make_svg([row, row])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            make_svg([row, self.row(2, 1), self.row(1, 2)])
        row['wilson_95_high'] = 0.2
        with self.assertRaisesRegex(ValueError, 'invalid'):
            make_svg([row])


if __name__ == '__main__':
    unittest.main()
