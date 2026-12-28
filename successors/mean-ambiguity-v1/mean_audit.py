"""Certificate-only root checks and separate exact2x2responses;no optimizer imports."""
from collections import Counter
from datetime import datetime,timedelta,timezone
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import sys
import time
import mean_records as record
from mean_totals import Aggregate
old=record.module('_mean_old_independent_math',record.PARENT/'audit_math.py')
GRID=2**24
def independent_process():
    forbidden={record.HERE/'mean_model.py',record.HERE/'study.py',record.PARENT/'model.py',record.PARENT/'source.py'}
    assert all(not getattr(m,'__file__',None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values())),'primary model/source imported'
def number(token):
    value=old.R(token);return Q(value.n,value.d)
def quant(a,b=None):
    b=a if b is None else b;return [(a*1000000).numerator//(a*1000000).denominator,-((-b*1000000).numerator//(-b*1000000).denominator)]
def hour(values,p,roots,counts):
    beam,diffuse,ground,air,wind=values[:5];L=p['diffuse_factor']*(diffuse+ground);H=L+beam;h=p['h0_W_m2K']+p['hwind_W_m2K_per_m_s']*wind
    assert min(beam,diffuse,ground,wind)>=0 and wind<=60 and -60<=air<=65 and beam+diffuse+ground<=2000
    if H==0:
        assert roots==[];answer={a+'_'+k:[0,0] for a in ['baseline','cooling'] for k in ['minimum','maximum','constant0','constant1','pulse0','pulse1']};answer.update({k:[0,0] for k in ['gain_constant0','gain_constant1','gain_pulse0','gain_pulse1','gain_outer']});return answer
    assert len(roots)==9 and all(type(v) is int for v in roots);alpha=p['absorptance'];eta=p['efficiency'];q=p['q'];C=1-q*(air-25);bus=p['bus'];cap=p['inverter_W']
    U=min(Q(2000),h*(120-air)/(alpha-eta*(1-95*q)));assert 125<U and 0<=L<=H<=U and 0<=p['fan']<cap
    cache={}
    def solve(E,h0,fan=Q(0),potential=False):
        key=(E,h0,fan,potential)
        if key in cache:return cache[key]
        beta=eta*E if E>125 else eta*E*E/125;A,B,C0,D=h0,Q(1),q*beta,Q(1);r1,r2=alpha*E+h0*air,beta*(1+25*q);det=A*D-B*C0;assert det>0
        T=(r1*D-B*r2)/det;P=(A*r2-C0*r1)/det;assert A*T+B*P==r1 and C0*T+D*P==r2 and -60<=T<=120 and 0<=P<=alpha*E and 1-q*(T-25)>0
        counts['independent_exact_2x2_equations']+=2;value=bus*P if potential else min(cap,bus*P)-(fan if E>0 else 0);cache[key]=value;return value
    def low_slope(E,h0):
        c=eta/125;N=c*h0*C*E*E-c*q*alpha*E**3;D=h0-q*c*E*E;Nprime=2*c*h0*C*E-3*c*q*alpha*E*E;Dprime=-2*q*c*E
        return bus*(Nprime*D-N*Dprime)/D**2
    def high_slope(E,h0):
        N=eta*h0*C*E-eta*q*alpha*E*E;D=h0-q*eta*E;return bus*((eta*h0*C-2*eta*q*alpha*E)*D+q*eta*N)/D**2
    def phi(E,h0,fan):return E*high_slope(E,h0)-solve(E,h0,potential=True)+fan
    def mixed(mean,a,b,fn):
        assert a<=mean<=b
        if a==b:assert mean==a;return fn(a)
        return ((b-mean)*fn(a)+(mean-a)*fn(b))/(b-a)
    answer={};actual={}
    for i,(arm,h0,fan) in enumerate([('baseline',h,Q(0)),('cooling',h+p['cooling'],p['fan'])]):
        assert C>0 and alpha>2*eta*C and h0>q*eta*U and solve(Q(125),h0)<cap
        # Exact positive Bernstein curvature on the low branch;high curvature is negative.
        c=eta/125;power=[h0*h0*C,-3*h0*q*alpha,3*h0*q*c*C,-q*q*c*alpha]
        for k in range(4):assert sum(power[j]*125**j*Q(comb(k,j),comb(3,j)) for j in range(k+1))>0
        if H>125:assert high_slope(H,h0)>0
        solve(U,h0);counts['low_convex_high_concave_arm_domains']+=1
        lo,hi=roots[2*i:2*i+2];assert 0<lo<=hi<=125*GRID and hi-lo<=1;a,b=Q(lo,GRID),Q(hi,GRID)
        def psi(E):return low_slope(E,h0)*(U-E)+solve(E,h0)-solve(U,h0)
        assert psi(a)<=0<=psi(b);counts['convex_minorant_contact_certificates']+=1
        if L==0:
            lower_dual=-fan;epsilon=min(H/2,Q(1,2**20)) if fan else Q(0);lower_primal=solve(epsilon,h0,fan)
        elif L<=a:lower_dual=lower_primal=solve(L,h0,fan)
        else:
            lower_dual=solve(a,h0)+low_slope(a,h0)*(L-a)-fan;lower_primal=mixed(L,a,U,lambda E:solve(E,h0,fan))
        if i==0:kind,ql,qh=0,125*GRID,125*GRID
        else:kind,ql,qh=roots[4:7]
        if kind==0:assert ql==qh==125*GRID and (fan==0 or phi(Q(125),h0,fan)<=0);contact=Q(125)
        elif kind==2:assert ql==qh==0 and phi(Q(125),h0,fan)>0 and phi(U,h0,fan)>=0;contact=U
        else:
            assert kind in [1,3] and ql>=125*GRID and ql<=qh and qh-ql<=1 and phi(Q(ql,GRID),h0,fan)>=0>=phi(Q(qh,GRID),h0,fan)
            assert (Q(qh,GRID)>U)==(kind==3);contact=U if kind==3 else Q(qh,GRID)
            if kind==3:assert phi(U,h0,fan)<=0
        if H>=contact:upper_primal=upper_dual=solve(H,h0,fan)
        else:
            upper_primal=mixed(H,Q(0),contact,lambda E:solve(E,h0,fan))
            if kind in [0,2]:upper_dual=H/contact*(solve(contact,h0,potential=True)-fan)
            else:upper_dual=solve(contact,h0,potential=True)-fan+high_slope(contact,h0)*(H-contact)
            upper_dual=min(upper_dual,cap-fan)
        assert lower_dual<=lower_primal and upper_primal<=upper_dual;answer[arm+'_minimum']=quant(lower_dual,lower_primal);answer[arm+'_maximum']=quant(upper_primal,upper_dual);counts['concave_majorant_arm_certificates']+=1
    cl,ch=roots[7:9]
    if cl==-1:assert ch==-1 and solve(U,h+p['cooling'],potential=True)<=cap;support=U
    else:
        assert cl>=125*GRID and cl<=ch and ch-cl<=1 and solve(U,h+p['cooling'],potential=True)>cap;support=Q(cl,GRID)
        h0=h+p['cooling'];target=cap/bus
        def polynomial(E):return eta*q*alpha*E*E-eta*(h0*C+q*target)*E+target*h0
        assert polynomial(Q(cl,GRID))>=0>=polynomial(Q(ch,GRID)) and 2*eta*q*alpha*Q(ch,GRID)-eta*(h0*C+q*target)<0;counts['shared_clipping_support_certificates']+=1
    assert 0<support<=U
    for arm,h0,fan in [('baseline',h,Q(0)),('cooling',h+p['cooling'],p['fan'])]:
        for j,mean in enumerate([L,H]):
            constant=solve(mean,h0,fan);pulse=mixed(mean,Q(0),support,lambda E:solve(E,h0,fan)) if mean<=support else mixed(mean,support,U,lambda E:solve(E,h0,fan))
            actual[arm,j]=(constant,pulse);answer[arm+'_constant'+str(j)]=quant(constant);answer[arm+'_pulse'+str(j)]=quant(pulse)
            assert answer[arm+'_minimum'][0]<=answer[arm+'_pulse'+str(j)][0]<=answer[arm+'_pulse'+str(j)][1]<=answer[arm+'_maximum'][1];counts['exact_mean_preserving_arm_profiles']+=1
    for j in [0,1]:
        answer['gain_constant'+str(j)]=quant(actual['cooling',j][0]-actual['baseline',j][0]);answer['gain_pulse'+str(j)]=quant(actual['cooling',j][1]-actual['baseline',j][1])
    answer['gain_outer']=[answer['cooling_minimum'][0]-answer['baseline_maximum'][1],answer['cooling_maximum'][1]-answer['baseline_minimum'][0]];return answer

def verify(report,proofs,p,pin):
    independent_process();parent,manifests=record.manifests();cardsR=old.cards(old.parse((record.OWNER/'configs/designs.json').read_bytes()));cards={k:Q(v.n,v.d) for k,v in cardsR.items()}
    assert report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==pin and report['source_binding_sha256']==record.sha(record.HERE/'source-binding.json') and report['model_cards_exact']=={k:str(v) for k,v in cards.items()}==parent['model_cards_exact']
    assert report['limits']==p['limits'] and report['new_measurements']==0 and report['actual_subhourly_weather_recovered'] is report['actual_subhourly_PV_enclosed'] is False and report['operating_authority']=='none'
    assert report['units']=={'power':'W','energy':'Wh','effective_irradiance':'W/m2','temperature':'degree Celsius'} and len(proofs)==78840 and len(report['sites'])==3
    counts=Counter();observed=Counter();offset=0;began=time.monotonic()
    for supplied,(site,path,prior) in zip(report['sites'],manifests,strict=True):
        assert supplied['site_id']==site['id'] and supplied['raw_POA_sha256']==record.sha(path) and supplied['horizontal_sha256']==record.sha(prior)
        doc=old.parse(path.read_bytes());ancestor=old.parse(prior.read_bytes());rows=doc['outputs']['hourly'];oldrows=ancestor['outputs']['hourly'];assert len(rows)==len(oldrows)==26280 and doc['meta']['outputs']['hourly']['timestamp']=='hourly averages'
        total=Aggregate();years={};months={};start=datetime(2021,1,1,tzinfo=timezone.utc)
        for raw,oldrow in zip(rows,oldrows,strict=True):
            stamp=(start+timedelta(minutes=30)).strftime('%Y%m%d:%H%M');assert raw['time']==oldrow['time']==stamp and 'P' not in raw
            values=[number(raw[k]) for k in ['Gb(i)','Gd(i)','Gr(i)','T2m','WS10m','H_sun','Int']];assert min(values[:3])>=0 and 0<=values[4]<=60 and -90<=values[5]<=90 and values[6] in [0,1]
            assert all(number(raw[k])==number(oldrow[k]) for k in ['T2m','WS10m','H_sun','Int']);roots=proofs[offset];cert=hour(values,cards,roots,counts);offset+=1
            for group in [total,years.setdefault(start.year,Aggregate()),months.setdefault((start.year,start.month),Aggregate())]:group.push(stamp,values,roots,cert)
            observed['source_hours']+=1;observed['arm_hour_optimum_enclosures']+=2;observed['common_mean_pulse_witnesses']+=2;observed['illuminated_mean_hours' if roots else 'zero_mean_hours']+=1
            if roots:observed['lower_contact_brackets']+=2;observed['upper_contact_kind_'+str(roots[4])]+=1;observed['clipping_peak_supports']+=roots[7]>=0
            counts['source_numeric_fields_rejoined']+=7;counts['weather_time_equalities']+=5;start+=timedelta(hours=1)
            assert time.monotonic()-began<p['phase_wall_seconds'],'independent phase cap'
        assert supplied['total']==total.result() and supplied['years']==[{'year':y,**a.result()} for y,a in sorted(years.items())] and supplied['months']==[{'year':y,'month':m,**a.result()} for (y,m),a in sorted(months.items())]
    assert offset==78840 and report['counts']==dict(observed);raw=record.encoded(proofs);assert record.digest(raw)==report['root_payload_sha256'] and len(raw)==report['root_payload_bytes'];independent_process();return dict(counts)
