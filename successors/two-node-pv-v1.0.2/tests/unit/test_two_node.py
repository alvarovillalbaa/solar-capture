from copy import deepcopy
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import model
import reference
from upstream import source


def fixture():
    card={'aperture_m2':2.,'absorptance':.9,'efficiency':.2,'gamma_per_K':-.004,
          'wiring_efficiency':.98,'inverter_efficiency':.96,'inverter_W':1000.,'fan_W':0.,'tilt_deg':30.,
          'emissivity_front':.84,'emissivity_back':.9,'heat_capacity_J_m2K':4000.,
          'convection_W_m2K':20.,'temperature_domain_K':[213.15,393.15]}
    forcing={'initial_temperature_K':293.15,'rows':[{'duration_s':10.,'G_W_m2':600.,'air_K':293.15,'sky_K':283.15,'ground_K':293.15}]}
    return card,forcing


class TwoNodeControls(unittest.TestCase):
    def test_total_capacity_is_preserved(self):
        c,f=fixture();a,b=model.validate(c,f,100,'1/4',.5)
        self.assertEqual(a+b,c['heat_capacity_J_m2K'])
        self.assertEqual((a,b),(1000.,3000.))

    def test_uniform_state_sums_to_source_heat_rate(self):
        c,f=fixture();row=f['rows'][0];T=310.;a,b,_=model.rates(T,T,model.constants(c,row,500,'1/4'))
        original=source._net_heat(source._powers(T,c,row,source._weights(c,True)))/c['aperture_m2']
        self.assertAlmostEqual(1000*a+3000*b,original,places=10)

    def test_internal_exchange_cancels_in_total_heat(self):
        c,f=fixture();row=f['rows'][0]
        p=model.rates(310.,290.,model.constants(c,row,20,'1/4'))
        q=model.rates(310.,290.,model.constants(c,row,500,'1/4'))
        self.assertAlmostEqual(1000*p[0]+3000*p[1],1000*q[0]+3000*q[1],places=10)
        self.assertGreater(q[2][8],p[2][8])

    def test_closed_exchange_matches_exact_two_capacity_decay(self):
        c,f=fixture();c.update(heat_capacity_J_m2K=400.,convection_W_m2K=0.,emissivity_front=0.,emissivity_back=0.,efficiency=0.)
        row=dict(f['rows'][0],G_W_m2=0);coef=model.constants(c,row,5,'1/4');front,back=310.,290.
        for _ in range(1000):front,back,_=model.rk4(front,back,.01,coef)
        gap=20*math.exp(-5*(1/100+1/300)*10)
        self.assertAlmostEqual(front,295+.75*gap,places=9)
        self.assertAlmostEqual(back,295-.25*gap,places=9)
        self.assertAlmostEqual(100*front+300*back,400*295,places=7)

    def test_isolated_front_matches_exact_linear_heating(self):
        c,f=fixture();c.update(emissivity_front=0.,emissivity_back=0.,gamma_per_K=0.)
        r=model.simulate(c,f,0,'1/4',.5);q=(c['absorptance']-c['efficiency'])*600;rate=c['convection_W_m2K']/2
        exact=293.15+q/rate*(1-math.exp(-rate*10/1000))
        self.assertAlmostEqual(r['summary']['final_front_K'],exact,places=9)
        self.assertEqual(r['summary']['final_back_K'],293.15)

    def test_equal_environment_dark_equilibrium(self):
        c,f=fixture();f['rows'][0].update(G_W_m2=0,sky_K=293.15)
        r=model.simulate(c,f,100,'1/4',.5)
        self.assertEqual(r['summary']['final_front_K'],293.15)
        self.assertEqual(r['summary']['final_back_K'],293.15)
        self.assertEqual(r['summary']['transfer_J'],0.)

    def test_cool_sky_keeps_signed_heat_import(self):
        c,f=fixture();f['rows'][0]['G_W_m2']=0
        r=model.simulate(c,f,100,'1/4',.5)['summary']
        self.assertLess(r['final_front_K'],293.15)
        self.assertLess(r['convection_front_J'],0.)
        self.assertGreater(r['external_throughput_J'],0.)

    def test_radiation_faces_sum_without_double_counting(self):
        c,f=fixture();T=305.;_,_,powers=model.rates(T,T,model.constants(c,f['rows'][0],100,'1/4'))
        expected=source._powers(T,c,f['rows'][0],source._weights(c,True))
        self.assertAlmostEqual(powers[4]+powers[6],expected['radiation_outgoing'],places=10)
        self.assertAlmostEqual(powers[5]+powers[7],expected['radiation_incoming'],places=10)

    def test_clipping_does_not_change_thermal_extraction(self):
        c,f=fixture();other=deepcopy(c);other['inverter_W']=1.
        a=model.simulate(c,f,100,'1/4',.5)['summary'];b=model.simulate(other,f,100,'1/4',.5)['summary']
        self.assertEqual(a['final_front_K'],b['final_front_K'])
        self.assertEqual(a['dc_J'],b['dc_J'])
        self.assertGreater(b['clipping_J'],a['clipping_J'])

    def test_back_temperature_proxy_is_electrical_diagnostic(self):
        c,f=fixture();r=model.simulate(c,f,20,'1/4',.5)
        self.assertTrue(r['back_proxy_is_readout_only'])
        self.assertGreater(r['summary']['back_proxy_dc_bias_J'],0.)
        self.assertFalse(r['sampled_extrema_are_continuous_bounds'])

    def test_each_node_and_external_balance_close(self):
        c,f=fixture();r=model.simulate(c,f,100,'1/4',.5)
        for row in [r['summary'],*r['segments']]:
            for name in ['front','back','global','electrical']:
                self.assertLess(abs(row[name+'_balance_residual_J']),1e-6)

    def test_external_gross_excludes_recycled_internal_heat(self):
        c,f=fixture();a=model.rates(310.,290.,model.constants(c,f['rows'][0],20,'1/4'))[2]
        b=model.rates(310.,290.,model.constants(c,f['rows'][0],500,'1/4'))[2]
        self.assertEqual(a[18],b[18]);self.assertGreater(b[19],a[19]);self.assertGreater(b[20],a[20])

    def test_independent_fluxes_match_authored_points(self):
        c,f=fixture();fun,_,_=reference.build(c,f['rows'][0],100,'1/4')
        for a,b in [(293.15,293.15),(310.,300.),(280.,290.)]:
            x=model.rates(a,b,model.constants(c,f['rows'][0],100,'1/4'));y=fun(a,b)
            self.assertAlmostEqual(x[0],y[0],places=12);self.assertAlmostEqual(x[1],y[1],places=12)
            for v,w in zip(x[2],y[2]):self.assertLess(abs(v-w),1e-9)

    def test_independent_Heun_trajectory_control(self):
        c,f=fixture();a=model.simulate(c,f,100,'1/4',.05)['summary'];b=reference.simulate(c,f,100,'1/4',.01)['summary']
        self.assertLess(abs(a['final_front_K']-b['final_front_K']),1e-6)
        self.assertLess(abs(a['final_back_K']-b['final_back_K']),1e-6)
        self.assertLess(abs(a['dc_J']-b['dc_J']),.01)

    def test_fan_remains_external_at_night(self):
        c,f=fixture();c['fan_W']=3.;f['rows'][0]['G_W_m2']=0
        r=model.simulate(c,f,100,'1/4',.5)['summary']
        self.assertEqual(r['net_export_J'],-30.)

    def test_refuses_unsupported_step_or_fraction(self):
        c,f=fixture()
        for K,frac,dt in [(500,'1/4',5.),(100,'0',.5),(100,'1',.5),(100,'1/100',.5)]:
            with self.assertRaises(ValueError):model.simulate(c,f,K,frac,dt)

    def test_refuses_nonfinite_or_negative_conductance(self):
        c,f=fixture()
        for K in [-1.,float('nan'),float('inf'),True]:
            with self.assertRaises(ValueError):model.simulate(c,f,K,'1/4',.5)

    def test_refuses_unknown_card_and_temperature(self):
        c,f=fixture();c['mystery']=1
        with self.assertRaises(ValueError):model.simulate(c,f,100,'1/4',.5)
        c,f=fixture();f['initial_temperature_K']=400.
        with self.assertRaises(ValueError):model.simulate(c,f,100,'1/4',.5)

    def test_fine_step_budget_uses_actual_coupled_solver_step(self):
        c,f=fixture();f['rows'][0]['duration_s']=3600.
        a,b=model.validate(c,f,500,'1/4',.015625)
        self.assertEqual(a+b,4000.)
        f['rows'][0]['duration_s']=86400.
        with self.assertRaises(ValueError):model.validate(c,f,500,'1/4',.001)

    def test_independent_step_budget_refuses_before_integration(self):
        c,f=fixture();f['rows'][0]['duration_s']=86400.
        with self.assertRaises(ValueError):reference.simulate(c,f,500,'1/4',.001)


if __name__=='__main__':unittest.main()


