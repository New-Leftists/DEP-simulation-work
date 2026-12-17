"""Exact finite automated mechanism design. Columns ordered by real investment.
The legal menu, its order and emergency flag are fixed before peak reports.
"""
from itertools import product,combinations_with_replacement,permutations
from functools import lru_cache
def change(p,i,b):return tuple(b if j==i else a for j,a in enumerate(p))
def get(R,p):return R[tuple(sorted(p))]
def single(R,n,coal=False):
    # In a single-peaked domain, truth outcome must be between the peak and every deviating outcome.
    for p in product(range(n),repeat=3):
        y=get(R,p)
        for i,t in enumerate(p):
            for b in range(n):
                if t==b:continue
                alt=get(R,change(p,i,b))
                if not min(t,alt)<=y<=max(t,alt):return False
    return True
@lru_cache(None)
def rules(n):
    ps=list(combinations_with_replacement(range(n),3))
    space=[range(p[0],p[2]+1) for p in ps]
    count=0;valid=[]
    for ys in product(*space):
        count+=1
        R=dict(zip(ps,ys))
        if single(R,n):valid.append(R)
    return count,valid
@lru_cache(None)
def design(n,crisis,penalties=()):
    N,ok=rules(n)
    # Equal probability of every labelled profile. Crisis costs delay of reconstruction.
    # Highest available investment is the reference in this conditional priority term.
    def score(R):
        return sum(sum((get(R,p)-i)**2 for i in p)+(2.5 if crisis else 0.)*(n-1-get(R,p))**2+(penalties[get(R,p)] if penalties else 0.)
                   for p in product(range(n),repeat=3))/n**3
    win=min(ok,key=lambda R:(score(R),list(R.values())))
    return win,score(win),N,len(ok)
def ballot(options,plan,crisis,override=None,protect=True):
    n=len(options)
    # stated ideals for consumer, worker, infrastructure assemblies
    h=max(range(n),key=lambda j:options[j]['row']['percap'])
    w=min(range(n),key=lambda j:abs(options[j]['row']['jobs']/plan['jobs']-1))
    a=min(range(n),key=lambda j:abs(options[j]['row']['inv']/plan['inv']-(1.10 if crisis else 1.0)))
    peaks=(h,w,a) if override is None else override
    penalties=tuple(round(4*max(0.,(.95-o['row']['percap']/plan['percap'])/.01)**2,6) for o in options) if protect else ()
    R=design(n,crisis,penalties)[0]
    return get(R,peaks),peaks,rules(n)[1].index(R),penalties
def verify():
    summary=[]; entries=[]
    for n,em in product([1,2,3],[0,1]):
        R,obj,N,k=design(n,em)
        tested=bad=off=offbad=0
        for p in product(range(n),repeat=3):
            y=get(R,p)
            entries.append(dict(size=n,emergency=em,consumer=p[0],worker=p[1],investment=p[2],chosen=y))
            for i,t in enumerate(p):
                for b in range(n):
                    if t==b:continue
                    alt=get(R,change(p,i,b))
                    for pref in permutations(range(n)):
                        if pref[0]!=t:continue
                        sp=all(pref.index(j)<pref.index(j+1) for j in range(t,n-1)) and all(pref.index(j)<pref.index(j-1) for j in range(t,0,-1))
                        if sp:
                            tested+=1
                            bad+=pref.index(alt)<pref.index(y)
                        else:
                            off+=1
                            offbad+=pref.index(alt)<pref.index(y)
        assert not bad
        summary.append(dict(size=n,emergency=em,space=N,valid=k,loss=obj,tests=tested,violations=bad,outside=off,outside_violations=offbad))
    return summary,entries
if __name__=='__main__':
    print(verify()[0])
    for mode in (0,1):print(design(3,mode))
