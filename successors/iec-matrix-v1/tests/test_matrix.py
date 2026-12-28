"""Authored analytic/domain controls and complete source-parser controls."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import model;import audit;import record


class MatrixControls(unittest.TestCase):
    def setUp(self):
        self.payload={'module':'T2','irradiance_W_m2':'1000','rows':[{'temperature_C':Q(t),'p_mp_W':Q(p)} for t,p in [(25,100),(50,90),(65,84)]]}
        self.fit=model.calibrate(self.payload)

    def test_01_exact_calibration(self):self.assertEqual(self.fit['gamma_per_K'],Q('-0.004'));self.assertEqual(self.fit['nominal_W'],100)

    def test_02_outside_native_gamma_retained(self):
        p=dict(self.payload,rows=[{'temperature_C':Q(t),'p_mp_W':Q(v)} for t,v in [(25,100),(50,150),(65,180)]])
        f=model.calibrate(p);self.assertGreater(f['gamma_per_K'],0);self.assertFalse(f['within_legacy_gamma_domain'])
        with self.assertRaises(ValueError):model.predict(Q(1000),Q(25),f)

    def test_03_duplicate_anchor_refused(self):
        with self.assertRaises(ValueError):model.calibrate(dict(self.payload,rows=self.payload['rows']+[self.payload['rows'][0]]))

    def test_04_no_temperature_excitation(self):
        with self.assertRaises(ValueError):model.calibrate(dict(self.payload,rows=[self.payload['rows'][0]]))

    def test_05_no_qualification_columns(self):
        with self.assertRaises(ValueError):model.calibrate(dict(self.payload,qualification_power=1))
        p=dict(self.payload,rows=[dict(r,target_power=1) for r in self.payload['rows']])
        with self.assertRaises(ValueError):model.calibrate(p)

    def test_06_STC_and_zero(self):self.assertEqual(model.predict(Q(1000),Q(25),self.fit),100);self.assertEqual(model.predict(Q(0),Q(25),self.fit),0)

    def test_07_legacy_low_branch(self):self.assertEqual(model.predict(Q(100),Q(25),self.fit),8);self.assertEqual(model.predict(Q(200),Q(25),self.fit),20)

    def test_08_branch_boundary(self):self.assertEqual(model.predict(Q(125),Q(25),self.fit),Q('12.5'))

    def test_09_temperature_response(self):self.assertEqual(model.predict(Q(1000),Q(50),self.fit),90)

    def test_10_separable_rectangle(self):
        p=lambda g,t:model.predict(Q(g),Q(t),self.fit)
        self.assertEqual(p(100,50)*p(1000,25),p(100,25)*p(1000,50))

    def test_11_point_domain(self):
        for g,t in [(Q(-1),Q(25)),(Q(2001),Q(25)),(Q(1000),Q(121))]:
            with self.assertRaises(ValueError):model.predict(g,t,self.fit)

    def test_12_source_units_refused(self):
        p=record.HERE/'raw/modules__mSi0166.txt';raw=p.read_bytes().replace('temperature,int64,°C'.encode(),'temperature,int64,K'.encode())
        with self.assertRaises(ValueError):model.parse(raw,'mSi0166')

    def test_13_duplicate_source_coordinate(self):
        p=record.HERE/'raw/modules__mSi0166.txt';raw=p.read_bytes().replace(b',65,1100,',b',50,1100,')
        with self.assertRaises(ValueError):model.parse(raw,'mSi0166')

    def test_14_nonfinite_source_refused(self):
        p=record.HERE/'raw/modules__mSi0166.txt';raw=p.read_bytes().replace(b',3.83\n',b',NaN\n')
        with self.assertRaises(ValueError):model.parse(raw,'mSi0166')

    def test_15_naive_source_labels_preserved(self):
        rows=model.parse((record.HERE/'raw/modules__mSi0166.txt').read_bytes(),'mSi0166')
        self.assertGreater(rows[0]['source_tokens']['date'],rows[1]['source_tokens']['date']);self.assertNotIn('Z',rows[0]['source_tokens']['date'])

    def test_16_independent_all_source_parsing(self):
        for spec in record.load(record.HERE/'inputs.json')['modules']:
            p=record.HERE/spec['local_path'];self.assertEqual(record.pack(model.parse(p.read_bytes(),spec['module'])),record.pack(audit.parse(p,spec['module'])))

    def test_17_root_enclosures(self):
        for x in [Q(0),Q(1,9),Q(2),Q(19,11)]:
            lo,hi=model.root_bounds(x);self.assertTrue(lo*lo<=x<=hi*hi);self.assertLessEqual(hi-lo,Q(1,2**80))

    def test_18_independent_root(self):
        for x in [Q(0),Q(1,9),Q(2),Q(19,11)]:self.assertEqual(model.root_bounds(x),audit.sqrt_interval(x))

    def test_19_Git_source_integrity(self):self.assertEqual(len(record.acquired()['rows']),23);self.assertEqual(len(record.trees()),4)

    def test_20_strict_exclusive_records(self):
        with tempfile.TemporaryDirectory(prefix='en01-matrix-control-') as d:
            p=Path(d)/'record.json';record.write(p,{'x':Q(1,3)})
            with self.assertRaises(FileExistsError):record.write(p,{'x':2})
            q=Path(d)/'duplicate.json';q.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):record.load(q)


if __name__=='__main__':unittest.main()
