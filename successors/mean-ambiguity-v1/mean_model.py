"""Convex minorants,concave majorants and shared mean-preserving profiles."""
from fractions import Fraction as Q
from math import comb,lcm
import mean_records as record
old=record.module('_mean_parent_model',record.PARENT/'model.py')
GRID=2**24;SCALE=1000000
def quant(a,b=None):
    b=a if b is None else b;return [(a*SCALE).__floor__(),(b*SCALE).__ceil__()]
def add(a,b):return [(a[i] if i<len(a) else Q(0))+(b[i] if i<len(b) else Q(0)) for i in range(max(len(a),len(b)))]
def mul(a,b):
    out=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    return out
def scaled(a,k):return [k*x for x in a]
def derivative(a):return [i*a[i] for i in range(1,len(a))]
def integer_poly(a):
    den=lcm(*(v.denominator for v in a));return [int(v*den) for v in a]
def evaluate(a,k):
    total=0;n=len(a)-1
    for i,v in enumerate(reversed(a)):total=total*k+v*GRID**i
    return total
def root(poly,left,right,increasing):
    a=integer_poly(poly);lo=(left*GRID).__floor__();hi=(right*GRID).__ceil__()
    if increasing:assert evaluate(a,lo)<=0<=evaluate(a,hi)
    else:assert evaluate(a,lo)>=0>=evaluate(a,hi)
    while hi-lo>1:
        mid=(lo+hi)//2;v=evaluate(a,mid)
        if v==0:return [mid,mid]
        if (v<0)==increasing:lo=mid
        else:hi=mid
    if evaluate(a,lo)==0:return [lo,lo]
    if evaluate(a,hi)==0:return [hi,hi]
    return [lo,hi]
def curve(air,h,p):
    c=p['efficiency']/125;q=p['q'];C=1-q*(air-25);alpha=p['absorptance'];bus=p['bus']
    N=[Q(0),Q(0),c*h*C,-c*q*alpha];D=[h,Q(0),-q*c];A=add(mul(derivative(N),D),scaled(mul(N,derivative(D)),-1))
    assert alpha>2*p['efficiency']*C and C>0
    curvature=[h*h*C,-3*h*q*alpha,3*h*q*c*C,-q*q*c*alpha]
    bernstein=[sum(curvature[j]*125**j*Q(comb(i,j),comb(3,j)) for j in range(i+1)) for i in range(4)]
    assert min(bernstein)>0 and h-q*c*125**2>0,'low-branch convexity'
    return N,D,A,C
def point(E,air,h,p,fan=Q(0)):return old.response(E,air,h,p,fan)['net_AC_W']
def potential(E,air,h,p):return old.response(E,air,h,p)['dc_W']/p['aperture_m2']*p['bus']
def slope(E,h,p,N,D,A):
    def f(a):return sum(v*E**i for i,v in enumerate(a))
    return p['bus']*f(A)/f(D)**2
def high_slope(E,air,h,p):
    C=1-p['q']*(air-25);return p['bus']*(p['absorptance']-h*h*(p['absorptance']-p['efficiency']*C)/(h-p['q']*p['efficiency']*E)**2)
def minimum_root(U,air,h,p,shapes):
    N,D,A,C=shapes;target=point(U,air,h,p);poly=add(add(scaled(mul(A,[U,Q(-1)]),p['bus']),scaled(mul(N,D),p['bus'])),scaled(mul(D,D),-target))
    return root(poly,Q(0),Q(125),True)
def upper_root(U,air,h,p,fan,shapes):
    if fan==0:return [0,125*GRID,125*GRID]
    C=shapes[3];k=p['q']*p['efficiency'];poly=[fan*h*h,-2*fan*h*k,fan*k*k-p['bus']*h*k*(p['absorptance']-p['efficiency']*C)]
    def f(E):return sum(v*E**i for i,v in enumerate(poly))
    if f(Q(125))<=0:return [0,125*GRID,125*GRID]
    if f(U)>=0:return [2,0,0]
    bracket=root(poly,Q(125),U,False)
    return [3 if Q(bracket[1],GRID)>U else 1,*bracket]
def mixture(mean,a,b,fn):
    assert a<=mean<=b
    if a==b:assert mean==a;return fn(a)
    weight=(mean-a)/(b-a);return (1-weight)*fn(a)+weight*fn(b)
def extrema(L,H,U,air,h,p,fan,lower,upper,shapes):
    a=Q(lower[0],GRID);assert 0<a<=125
    if L==0:
        lower_dual=-fan;epsilon=min(H/2,Q(1,2**20)) if fan else Q(0);lower_primal=point(epsilon,air,h,p,fan)
    elif L<=a:lower_dual=lower_primal=point(L,air,h,p,fan)
    else:
        value=point(a,air,h,p);gradient=slope(a,h,p,*shapes[:3]);lower_dual=value+gradient*(L-a)-fan;lower_primal=mixture(L,a,U,lambda E:point(E,air,h,p,fan))
    kind,lo,hi=upper;b=U if kind in [2,3] else Q(hi,GRID);fn=lambda E:point(E,air,h,p,fan)
    if H>=b:upper_primal=upper_dual=fn(H)
    else:
        upper_primal=mixture(H,Q(0),b,fn)
        if kind in [0,2]:upper_dual=H/b*(potential(b,air,h,p)-fan)
        else:upper_dual=potential(b,air,h,p)-fan+high_slope(b,air,h,p)*(H-b)
        upper_dual=min(upper_dual,p['inverter_W']-fan)
    assert lower_dual<=lower_primal and upper_primal<=upper_dual
    return quant(lower_dual,lower_primal),quant(upper_primal,upper_dual)
def hour(values,p):
    beam,diffuse,ground,air,wind=values[:5];L=p['diffuse_factor']*(diffuse+ground);H=L+beam;h=p['h0_W_m2K']+p['hwind_W_m2K_per_m_s']*wind
    assert min(beam,diffuse,ground,wind)>=0 and wind<=60 and -60<=air<=65 and beam+diffuse+ground<=2000,'source input domain'
    if H==0:
        zeros={a+'_'+k:[0,0] for a in ['baseline','cooling'] for k in ['minimum','maximum','constant0','constant1','pulse0','pulse1']};zeros.update({k:[0,0] for k in ['gain_constant0','gain_constant1','gain_pulse0','gain_pulse1','gain_outer']});return [],zeros
    alpha=p['absorptance'];tail_factor=1-p['q']*95;U=min(Q(2000),h*(120-air)/(alpha-p['efficiency']*tail_factor));assert 125<U and 0<=L<=H<=U and 0<=p['fan']<p['inverter_W']
    shapes=[curve(air,h0,p) for h0 in [h,h+p['cooling']]]
    for h0 in [h,h+p['cooling']]:old.response(U,air,h0,p);old.monotonic(H,air,h0,p);assert point(Q(125),air,h0,p)<p['inverter_W']
    low=[minimum_root(U,air,h0,p,c) for h0,c in zip([h,h+p['cooling']],shapes,strict=True)];upper=upper_root(U,air,h+p['cooling'],p,p['fan'],shapes[1])
    clip=None
    if potential(U,air,h+p['cooling'],p)>p['inverter_W']:clip=old.clip_root(air,h+p['cooling'],p)
    support=U if clip is None else min(U,Q(clip[0],GRID));assert 0<support<=U
    roots=[*low[0],*low[1],*upper,*(clip if clip is not None else [-1,-1])];cert={};actual={}
    for i,(arm,h0,fan) in enumerate([('baseline',h,Q(0)),('cooling',h+p['cooling'],p['fan'])]):
        mn,mx=extrema(L,H,U,air,h0,p,fan,low[i],[0,125*GRID,125*GRID] if i==0 else upper,shapes[i]);cert[arm+'_minimum']=mn;cert[arm+'_maximum']=mx
        for j,mean in enumerate([L,H]):
            constant=point(mean,air,h0,p,fan)
            pulse=mixture(mean,Q(0),support,lambda E:point(E,air,h0,p,fan)) if mean<=support else mixture(mean,support,U,lambda E:point(E,air,h0,p,fan))
            actual[arm,j]=(constant,pulse);cert[arm+'_constant'+str(j)]=quant(constant);cert[arm+'_pulse'+str(j)]=quant(pulse)
            assert mn[0]<=cert[arm+'_constant'+str(j)][0]<=cert[arm+'_constant'+str(j)][1]<=mx[1]
            assert mn[0]<=cert[arm+'_pulse'+str(j)][0]<=cert[arm+'_pulse'+str(j)][1]<=mx[1]
    for j in [0,1]:
        cert['gain_constant'+str(j)]=quant(actual['cooling',j][0]-actual['baseline',j][0]);cert['gain_pulse'+str(j)]=quant(actual['cooling',j][1]-actual['baseline',j][1])
    cert['gain_outer']=[cert['cooling_minimum'][0]-cert['baseline_maximum'][1],cert['cooling_maximum'][1]-cert['baseline_minimum'][0]]
    return roots,cert
