"""T1 moment/certificate algebra and T2 authored hours;no source matrix execution."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest
STAGE=Path(__file__).resolve().parents[2];sys.path.insert(0,str(STAGE))
import mean_model as model
import mean_audit as audit
P={k:Q(v) for k,v in {'absorptance':'9/10','aperture_m2':'10','dc_loss':'3/100','diffuse_factor':'19/20','efficiency':'1/5','gamma_per_K':'-1/250','q':'1/250','h0_W_m2K':'20','hwind_W_m2K_per_m_s':'6','inverter_W':'1600','inverter_efficiency':'24/25','nominal_W':'2000','cooling':'12','fan':'15','base_cooling':'0','base_fan':'0','bus':'1164/125'}.items()}
class MeanControls(unittest.TestCase):
    def test_zero_mean(self):
        roots,cert=model.hour(list(map(Q,[0,0,0,25,1])),P);self.assertEqual(roots,[]);self.assertTrue(all(pair==[0,0] for pair in cert.values()))
    def test_negative_rounding(self):self.assertEqual(model.quant(Q(-1,3)),[-333334,-333333])
    def test_mixture_mean(self):self.assertEqual(model.mixture(Q(7),Q(2),Q(11),lambda x:x),7)
    def test_mixture_constant(self):self.assertEqual(model.mixture(Q(7),Q(2),Q(11),lambda x:Q(13)),13)
    def test_increasing_root(self):
        r=model.root([Q(-2),Q(0),Q(1)],Q(0),Q(2),True);self.assertTrue(Q(r[0],model.GRID)**2<=2<=Q(r[1],model.GRID)**2)
    def test_decreasing_root(self):
        r=model.root([Q(2),Q(0),Q(-1)],Q(0),Q(2),False);self.assertLessEqual(r[1]-r[0],1)
    def test_exact_root(self):self.assertEqual(model.root([Q(-1),Q(1)],Q(0),Q(2),True),[model.GRID,model.GRID])
    def test_source_domain_refusal(self):
        with self.assertRaises(AssertionError):model.hour(list(map(Q,[-1,0,0,25,1])),P)
    def test_zero_fan_maximum_join(self):self.assertEqual(model.upper_root(Q(2000),Q(25),Q(20),P,Q(0),model.curve(Q(25),Q(20),P))[0],0)
    def test_low_branch_join(self):
        a=model.old.response(Q(125),Q(25),Q(20),P)['gross_AC_W'];b=model.potential(Q(125),Q(25),Q(20),P);self.assertEqual(a,b)
    def test_fan_zero_jump(self):
        self.assertEqual(model.point(Q(0),Q(25),Q(32),P,Q(15)),0);self.assertLess(model.point(Q(1,1000000),Q(25),Q(32),P,Q(15)),0)
    def test_tampered_contact_rejected(self):
        values=list(map(Q,[500,100,10,25,1]));roots,_=model.hour(values,P);roots[0]=roots[1]=0
        with self.assertRaises(AssertionError):audit.hour(values,P,roots,Counter())
    def test_tampered_upper_contact_rejected(self):
        values=list(map(Q,[500,100,10,25,1]));roots,_=model.hour(values,P);roots[5]=roots[6]=125*model.GRID
        with self.assertRaises(AssertionError):audit.hour(values,P,roots,Counter())
    def test_support_domain_refusal(self):
        with self.assertRaises(AssertionError):model.mixture(Q(12),Q(2),Q(11),lambda x:x)
    def test_clipping_counterexample(self):
        constant=model.point(Q(1000),Q(25),Q(20),P);pulsed=model.mixture(Q(1000),Q(0),Q(2000),lambda x:model.point(x,Q(25),Q(20),P));self.assertNotEqual(constant,pulsed)
    def test_equal_mean_distinct_cooling_gain(self):
        roots,c=model.hour(list(map(Q,[500,100,10,25,1])),P);self.assertNotEqual(c['gain_constant1'],c['gain_pulse1'])

def hour_case(beam,diffuse,air,wind):
    def run(self):
        values=list(map(Q,[beam,diffuse,0,air,wind]));roots,cert=model.hour(values,P);checked=audit.hour(values,P,roots,Counter());self.assertEqual(cert,checked)
        for arm in ['baseline','cooling']:
            self.assertLessEqual(cert[arm+'_minimum'][0],cert[arm+'_minimum'][1]);self.assertLessEqual(cert[arm+'_maximum'][0],cert[arm+'_maximum'][1])
    return run
for i,values in enumerate([(0,0,25,0),(0,1,25,0),(1,0,25,1),(20,10,-20,2),(100,0,25,0),(200,30,45,0),(500,100,25,1),(900,100,35,0),(1000,200,20,5),(500,50,-30,0),(100,0,60,0),(600,50,10,10),(0,200,25,1),(900,20,40,3)]):setattr(MeanControls,'test_authored_hour_'+str(i).zfill(2),hour_case(*values))
if __name__=='__main__':unittest.main()
