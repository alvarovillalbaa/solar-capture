"""Integer constraints and directed export bounds for all profiles."""

from fractions import Fraction as Q


def box(generation, ratings):
    cap,_,power,capacity,initial,_ = ratings
    return ([(0,min(cap,g+power)) for g in generation]+[(initial,initial)]+
            [(0,capacity)]*(len(generation)-1)+[(initial,initial)])


def rows(generation, ratings, eta):
    _,step,power,_,_,_ = ratings
    n = len(generation)
    a,b = eta.numerator,eta.denominator
    for i,g in enumerate(generation):
        stock = ((n+i,-b),(n+i+1,b))
        yield stock,a*power
        yield (*stock,(i,a)),a*g
        yield ((n+i,-1),(n+i+1,1),(i,1)),g
    for i in range(1,n):
        yield ((i,1),(i-1,-1)),step
        yield ((i,-1),(i-1,1)),step


def upper_export(generation, ratings, eta, weights, denominator):
    n = len(generation)
    remaining = [denominator]*n+[0]*(n+1)
    bound = 0
    for (terms,rhs),weight in zip(rows(generation,ratings,eta),weights,strict=True):
        if type(weight) is not int or weight<0:
            raise ValueError("nonnegative integer dual coefficient required")
        if weight:
            bound += weight*rhs
            for j,value in terms:
                remaining[j] -= weight*value
    for residual,(low,high) in zip(remaining,box(generation,ratings),strict=True):
        bound += residual*(high if residual>0 else low)
    return Q(bound,denominator)


def export_minorant(values, generation, scale, margin, ratings, greatest):
    cap,step,power,_,_,_ = ratings
    upper = [max(0,min(cap*scale,(g+power)*scale,v-margin))
             for g,v in zip(generation,values,strict=True)]
    return greatest(upper,step*scale)[1]


def target_weight(total, base, quantum, target):
    if total <= target*quantum:
        return Q(1)
    if base > target:
        raise ValueError("unbuffered energy exceeds the target")
    return Q((target-base)*quantum,total-base*quantum)
