"""Separate two-node Heun equations and blockwise energy accumulation.

No project implementation is imported. The governing assumptions remain shared.
"""
import math
from fractions import Fraction

NAMES=('absorbed','dc','convection_front','convection_back','radiation_front_out',
       'radiation_front_in','radiation_back_out','radiation_back_in','transfer',
       'ac_raw','export','clipping','fan','net_export','wiring_loss','inverter_loss',
       'dc_back_proxy','net_export_back_proxy','external_throughput','front_throughput','back_throughput')


def build(card,row,K,fraction):
    area=card['aperture_m2'];f=float(Fraction(fraction));capacity=card['heat_capacity_J_m2K']
    cf=capacity*f;cb=capacity*(1-f);sky_front=(1+math.cos(card['tilt_deg']*math.pi/180))/2
    view=((sky_front,1-sky_front),(1-sky_front,sky_front))
    emitted=[5.670374419e-8*card[name] for name in ['emissivity_front','emissivity_back']]
    incoming=[e*(v[0]*row['sky_K']**4+v[1]*row['ground_K']**4) for e,v in zip(emitted,view)]
    irradiance=row['G_W_m2'];p0=card['efficiency']*(irradiance if irradiance>125 else .008*irradiance*irradiance)
    absorbed=card['absorptance']*irradiance
    def flux(front,back):
        low,high=card['temperature_domain_K']
        if not low<=front<=high or not low<=back<=high:raise ValueError('independent node outside domain')
        dc=area*p0*max(0.,1+card['gamma_per_K']*(front-298.15))
        proxy=area*p0*max(0.,1+card['gamma_per_K']*(back-298.15))
        convection=[area*card['convection_W_m2K']*.5*(T-row['air_K']) for T in (front,back)]
        outgoing=[area*e*T**4 for e,T in zip(emitted,(front,back))];incoming_W=[area*x for x in incoming]
        exchange=area*K*(front-back);raw=dc*card['wiring_efficiency']*card['inverter_efficiency']
        exported=min(raw,card['inverter_W']);proxy_export=min(proxy*card['wiring_efficiency']*card['inverter_efficiency'],card['inverter_W'])
        front_heat=math.fsum((area*absorbed,-dc,-convection[0],-outgoing[0],incoming_W[0],-exchange))
        back_heat=math.fsum((exchange,-convection[1],-outgoing[1],incoming_W[1]))
        powers=(area*absorbed,dc,convection[0],convection[1],outgoing[0],incoming_W[0],outgoing[1],incoming_W[1],exchange,
                raw,exported,raw-exported,card['fan_W'],exported-card['fan_W'],dc*(1-card['wiring_efficiency']),
                dc*card['wiring_efficiency']*(1-card['inverter_efficiency']),proxy,proxy_export-card['fan_W'],
                math.fsum((area*absorbed,dc,*map(abs,convection),*outgoing,*incoming_W)),
                math.fsum((area*absorbed,dc,abs(convection[0]),outgoing[0],incoming_W[0],abs(exchange))),
                math.fsum((abs(convection[1]),outgoing[1],incoming_W[1],abs(exchange))))
        return front_heat/(area*cf),back_heat/(area*cb),powers
    return flux,cf,cb


def simulate(card,forcing,K,fraction,step):
    if type(step) not in (int,float) or not math.isfinite(step) or step<=0 or sum(math.ceil(row['duration_s']/step) for row in forcing['rows'])>250000:raise ValueError('independent250000-step budget exceeded or invalid step')
    front=back=initial=forcing['initial_temperature_K'];area=card['aperture_m2'];segments=[]
    min_f=max_f=min_b=max_b=initial;min_gap=max_gap=0.;time=0.
    for index,row in enumerate(forcing['rows']):
        flux,cf,cb=build(card,row,K,fraction);count=math.ceil(row['duration_s']/step);duration=row['duration_s']/count
        before=(front,back);blocks=[[] for _ in NAMES];chunks=[[] for _ in NAMES]
        for i in range(count):
            a,b,first=flux(front,back);predict_f=front+duration*a;predict_b=back+duration*b
            c,d,last=flux(predict_f,predict_b);front+=duration*(a+c)/2;back+=duration*(b+d)/2
            if not card['temperature_domain_K'][0]<=front<=card['temperature_domain_K'][1] or not card['temperature_domain_K'][0]<=back<=card['temperature_domain_K'][1]:raise ValueError('independent endpoint outside domain')
            min_f=min(min_f,front);max_f=max(max_f,front);min_b=min(min_b,back);max_b=max(max_b,back)
            min_gap=min(min_gap,front-back);max_gap=max(max_gap,front-back)
            for j,(x,y) in enumerate(zip(first,last)):blocks[j].append(duration*(x+y)/2)
            if len(blocks[0])==128:
                for block,chunk in zip(blocks,chunks):chunk.append(math.fsum(block));block.clear()
        energy={name+'_J':math.fsum((*chunk,math.fsum(block))) for name,block,chunk in zip(NAMES,blocks,chunks)}
        store_f=area*cf*(front-before[0]);store_b=area*cb*(back-before[1])
        segments.append({'index':index,'start_s':time,'end_s':time+row['duration_s'],
                         'end_front_K':front,'end_back_K':back,'storage_front_J':store_f,'storage_back_J':store_b,
                         'storage_J':math.fsum((store_f,store_b)),**energy})
        time+=row['duration_s']
    summary={name+'_J':math.fsum(r[name+'_J'] for r in segments) for name in NAMES}
    summary.update(duration_s=time,final_front_K=front,final_back_K=back,sampled_min_front_K=min_f,sampled_max_front_K=max_f,
                   sampled_min_back_K=min_b,sampled_max_back_K=max_b,sampled_min_gap_K=min_gap,sampled_max_gap_K=max_gap,
                   storage_front_J=area*cf*(front-initial),storage_back_J=area*cb*(back-initial))
    summary['storage_J']=math.fsum((summary['storage_front_J'],summary['storage_back_J']))
    return {'summary':summary,'segments':segments}


