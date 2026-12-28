"""Authored active/front and rear thermal nodes with conserved internal heat."""
import math
from fractions import Fraction as F
from upstream import source

SIGMA=5.670374419e-8
REFERENCE_K=298.15
CHANNELS=('absorbed','dc','convection_front','convection_back','radiation_front_out',
          'radiation_front_in','radiation_back_out','radiation_back_in','transfer',
          'ac_raw','export','clipping','fan','net_export','wiring_loss','inverter_loss',
          'dc_back_proxy','net_export_back_proxy','external_throughput','front_throughput','back_throughput')
TEMPERATURES=('final_front_K','final_back_K','sampled_min_front_K','sampled_max_front_K',
              'sampled_min_back_K','sampled_max_back_K','sampled_min_gap_K','sampled_max_gap_K')


def validate(card,forcing,conductance,fraction,step):
    source._validate(card,forcing,'steady_radiative',None)
    source._number(step,.001,60,'two-node step_s')
    if sum(math.ceil(row['duration_s']/step) for row in forcing['rows'])>250000:raise ValueError('two-node primary250000-step budget exceeded')
    if type(conductance) not in (int,float) or not math.isfinite(conductance) or not 0<=conductance<=1000:
        raise ValueError('bounded nonnegative authored internal conductance required')
    f=F(fraction)
    if not F(1,10)<=f<=F(9,10):raise ValueError('bounded positive capacity fraction required')
    C=card['heat_capacity_J_m2K'];front=C*float(f);back=C-front
    light=max(row['G_W_m2'] if row['G_W_m2']>125 else .008*row['G_W_m2']**2 for row in forcing['rows'])
    bound=card['convection_W_m2K']/2+4*SIGMA*max(card['emissivity_front'],card['emissivity_back'])*card['temperature_domain_K'][1]**3+2*conductance+abs(card['efficiency']*light*card['gamma_per_K'])
    if step*bound/min(front,back)>1:raise ValueError('coupled relaxation step support exceeded')
    return front,back


def constants(card,row,conductance,fraction):
    C=card['heat_capacity_J_m2K'];cf=C*float(F(fraction));cb=C-cf
    sky=(1+math.cos(math.radians(card['tilt_deg'])))/2
    beta=card['efficiency']*(row['G_W_m2'] if row['G_W_m2']>125 else .008*row['G_W_m2']**2)
    return (cf,cb,card['aperture_m2'],card['absorptance']*row['G_W_m2'],beta,
            card['gamma_per_K'],card['convection_W_m2K']/2,row['air_K'],
            SIGMA*card['emissivity_front'],SIGMA*card['emissivity_back'],
            SIGMA*card['emissivity_front']*(sky*row['sky_K']**4+(1-sky)*row['ground_K']**4),
            SIGMA*card['emissivity_back']*((1-sky)*row['sky_K']**4+sky*row['ground_K']**4),
            conductance,card['wiring_efficiency'],card['inverter_efficiency'],card['inverter_W'],card['fan_W'],*card['temperature_domain_K'])


def rates(front,back,c):
    cf,cb,A,absorbed,beta,gamma,h,air,ef,eb,rin_f,rin_b,K,wire,inv,cap,fan,lo,hi=c
    if not lo<=front<=hi or not lo<=back<=hi:raise ValueError('node temperature outside source domain')
    dc=beta*max(0.,1+gamma*(front-REFERENCE_K));proxy=beta*max(0.,1+gamma*(back-REFERENCE_K))
    if dc>absorbed+1e-10 or proxy>absorbed+1e-10:raise ValueError('electrical extraction exceeds absorption')
    hf=h*(front-air);hb=h*(back-air);rf=ef*front**4;rb=eb*back**4;transfer=K*(front-back)
    qf=math.fsum((absorbed,-dc,-hf,-rf,rin_f,-transfer));qb=math.fsum((transfer,-hb,-rb,rin_b))
    dc*=A;proxy*=A;raw=dc*wire*inv;export=min(raw,cap);proxy_export=min(proxy*wire*inv,cap)
    external=A*math.fsum((absorbed,dc/A,abs(hf),abs(hb),rf,rin_f,rb,rin_b))
    front_gross=A*math.fsum((absorbed,dc/A,abs(hf),rf,rin_f,abs(transfer)))
    back_gross=A*math.fsum((abs(hb),rb,rin_b,abs(transfer)))
    powers=(A*absorbed,dc,A*hf,A*hb,A*rf,A*rin_f,A*rb,A*rin_b,A*transfer,
            raw,export,raw-export,fan,export-fan,dc*(1-wire),dc*wire*(1-inv),
            proxy,proxy_export-fan,external,front_gross,back_gross)
    return qf/cf,qb/cb,powers


def rk4(front,back,dt,c):
    f1,b1,p1=rates(front,back,c)
    f2,b2,p2=rates(front+dt*f1/2,back+dt*b1/2,c)
    f3,b3,p3=rates(front+dt*f2/2,back+dt*b2/2,c)
    f4,b4,p4=rates(front+dt*f3,back+dt*b3,c)
    next_f=front+dt*math.fsum((f1,2*f2,2*f3,f4))/6
    next_b=back+dt*math.fsum((b1,2*b2,2*b3,b4))/6
    if not c[-2]<=next_f<=c[-1] or not c[-2]<=next_b<=c[-1]:raise ValueError('node endpoint outside source domain')
    increments=[dt*math.fsum((a,2*b,2*d,e))/6 for a,b,d,e in zip(p1,p2,p3,p4)]
    return next_f,next_b,increments


def accumulate(totals,correction,values):
    for i,value in enumerate(values):
        old=totals[i];new=old+value
        correction[i]+=((old-new)+value if abs(old)>=abs(value) else (value-new)+old)
        totals[i]=new


def ledger(values,front_storage,back_storage):
    record={name+'_J':value for name,value in zip(CHANNELS,values)}
    record.update(storage_front_J=front_storage,storage_back_J=back_storage,
                  storage_J=math.fsum((front_storage,back_storage)))
    record['front_balance_residual_J']=math.fsum((record['absorbed_J'],-record['dc_J'],-record['convection_front_J'],
        -record['radiation_front_out_J'],record['radiation_front_in_J'],-record['transfer_J'],-front_storage))
    record['back_balance_residual_J']=math.fsum((record['transfer_J'],-record['convection_back_J'],
        -record['radiation_back_out_J'],record['radiation_back_in_J'],-back_storage))
    record['global_balance_residual_J']=math.fsum((record['absorbed_J'],-record['dc_J'],-record['convection_front_J'],
        -record['convection_back_J'],-record['radiation_front_out_J'],record['radiation_front_in_J'],
        -record['radiation_back_out_J'],record['radiation_back_in_J'],-record['storage_J']))
    record['electrical_balance_residual_J']=math.fsum((record['dc_J'],-record['wiring_loss_J'],-record['inverter_loss_J'],-record['clipping_J'],-record['export_J']))
    record['back_proxy_dc_bias_J']=record['dc_back_proxy_J']-record['dc_J']
    record['back_proxy_net_export_bias_J']=record['net_export_back_proxy_J']-record['net_export_J']
    return record


def simulate(card,forcing,conductance,fraction,step):
    cf,cb=validate(card,forcing,conductance,fraction,step);A=card['aperture_m2'];initial=front=back=forcing['initial_temperature_K']
    lower_f=upper_f=lower_b=upper_b=initial;lower_gap=upper_gap=0.;segments=[];time=0.
    for index,row in enumerate(forcing['rows']):
        before_f,before_b=front,back;c=constants(card,row,conductance,fraction);count=math.ceil(row['duration_s']/step)
        totals=[0.]*len(CHANNELS);correction=[0.]*len(CHANNELS)
        for j in range(count):
            dt=min(step,row['duration_s']-j*step);front,back,increments=rk4(front,back,dt,c);accumulate(totals,correction,increments)
            lower_f=min(lower_f,front);upper_f=max(upper_f,front);lower_b=min(lower_b,back);upper_b=max(upper_b,back)
            lower_gap=min(lower_gap,front-back);upper_gap=max(upper_gap,front-back)
        values=[math.fsum((a,b)) for a,b in zip(totals,correction)]
        segments.append({'index':index,'start_s':time,'end_s':time+row['duration_s'],
                         'start_front_K':before_f,'start_back_K':before_b,'end_front_K':front,'end_back_K':back,
                         'integration_steps':count,**ledger(values,A*cf*(front-before_f),A*cb*(back-before_b))})
        time+=row['duration_s']
    values=[math.fsum(s[name+'_J'] for s in segments) for name in CHANNELS]
    summary={'duration_s':time,'final_front_K':front,'final_back_K':back,
             'sampled_min_front_K':lower_f,'sampled_max_front_K':upper_f,
             'sampled_min_back_K':lower_b,'sampled_max_back_K':upper_b,
             'sampled_min_gap_K':lower_gap,'sampled_max_gap_K':upper_gap,
             'integration_steps':sum(s['integration_steps'] for s in segments),
             **ledger(values,A*cf*(front-initial),A*cb*(back-initial))}
    return {'front_capacity_J_m2K':cf,'back_capacity_J_m2K':cb,'summary':summary,'segments':segments,
            'back_proxy_is_readout_only':True,'sampled_extrema_are_continuous_bounds':False}


