from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from independent import compensate
from matrix import Grid, interpolate

G = (Q(100), Q(300))
T = (Q(25), Q(75))
CELLS = {(100,25):('B1',Q(20)), (100,75):('C1',Q(10)),
         (300,25):('B2',Q(90)), (300,75):('C2',Q(60))}


class MatrixTests(unittest.TestCase):
    def test_bilinear_maps_preserve_published_points(self):
        grid = Grid(G,T,CELLS)
        for (g,t),(_,measured) in CELLS.items():
            self.assertEqual(interpolate(grid,Q(g),Q(t)),([], (measured,measured)))

    def test_two_interpolations_use_distinct_weights(self):
        result = interpolate(Grid(G,T,CELLS),Q(200),Q(50))
        self.assertEqual(result,([], (Q(45),Q(40))))
        self.assertEqual(result,compensate(CELLS,G,T,Q(200),Q(50)))

    def test_sparse_support_preserves_edges_and_excludes_missing_corner(self):
        sparse = {**CELLS,(300,75):('C2',None)}
        grid = Grid(G,T,sparse)
        self.assertEqual(interpolate(grid,Q(200),Q(50)),(['C2'],None))
        self.assertEqual(interpolate(grid,Q(200),Q(25)),([], (Q(55),Q(50))))
        self.assertEqual(interpolate(grid,Q(100),Q(75)),([], (Q(10),Q(10))))

    def test_refuse_extrapolation(self):
        with self.assertRaisesRegex(ValueError,'inside the published'):
            interpolate(Grid(G,T,CELLS),Q(99),Q(25))
