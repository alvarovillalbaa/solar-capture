"""Small exact linear programs with a feasible nonnegative origin."""

from fractions import Fraction as Q


def scalar(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True) if x and y)


def maximize(rows, objective):
    """Return a primal vertex and dual weights for Ax <= b, x >= 0."""
    n, m = len(objective), len(rows)
    basis = list(range(n,n+m))
    table = []
    for i,(a,b) in enumerate(rows):
        if b < 0:
            raise ValueError("requires feasible origin")
        table.append([*map(Q,a), *(Q(i==j) for j in range(m)), Q(b)])
    table.append([-Q(c) for c in objective]+[Q(0)]*(m+1))
    while True:
        enter = next((j for j,x in enumerate(table[-1][:-1]) if x<0), None)
        if enter is None:
            break
        candidates = [(row[-1]/row[enter],basis[i],i)
                      for i,row in enumerate(table[:-1]) if row[enter]>0]
        if not candidates:
            raise ValueError("box-constrained program became unbounded")
        _,_,leave=min(candidates)
        pivot=[x/table[leave][enter] for x in table[leave]]
        for i,row in enumerate(table):
            if i==leave:
                table[i]=pivot
            elif row[enter]:
                factor=row[enter]
                table[i]=[x-factor*y for x,y in zip(row,pivot,strict=True)]
        basis[leave]=enter
    solution=[Q(0)]*n
    for i,j in enumerate(basis):
        if j<n:
            solution[j]=table[i][-1]
    return solution,table[-1][n:n+m]


def cut_solve(box, episode_rows, objective, rounds):
    cuts=list(box)
    for i in range(rounds):
        x,dual=maximize([(a,b) for _,a,b in cuts],objective)
        error,at=max(((scalar(a,x)-b,j) for j,(_,a,b) in enumerate(episode_rows)),default=(Q(0),0))
        if error<=0:
            weights={r[0]:u for r,u in zip(cuts,dual,strict=True) if u}
            return x,weights,i
        cuts.append(episode_rows[at])
    raise ValueError("registered constraint rounds exhausted")
