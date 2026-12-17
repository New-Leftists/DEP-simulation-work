"""Three constituencies and three fixed alternatives. Run: python test_vote.py"""
from itertools import permutations,product
from pathlib import Path
import os,csv,json,collections
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
D=Path(__file__).resolve().parent
def read(key):
    with (D/(key+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(key,rows):
    with (D/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        d=csv.DictWriter(f,fieldnames=list(rows[0]));d.writeheader();d.writerows(rows)
A=range(3)
R=list(permutations(A))
P=list(product(R,repeat=3))
def code(p):return ' '.join(''.join('LMH'[i] for i in r)for r in p)
def cw(p):
    return next((a for a in range(len(p[0])) if all(sum(r.index(a)<r.index(b)for r in p)>=2 for b in range(len(p[0])) if a!=b)),None)
def majority(p):return next((a for a in A if sum(r[0]==a for r in p)>=2),None)
def bad(p):return sum(r[-1]==1 for r in p)
def subs(p):
    for i,t in enumerate(p):
        for r in R:
            if r!=t:yield i,p[:i]+(r,)+p[i+1:]
def replay():
    ann={(x['case'],x['year'],x['policy']):x for x in read('annual')}
    ballots=collections.defaultdict(list)
    for row in read('ballot'):
        if row['status']=='ok':ballots[row['case'],row['year']].append(row)
    report=[]
    for (case,year),menu in ballots.items():
        row=ann[case,year,'new'];j0=float(ann['base',year,'old']['jobs'])
        menu.sort(key=lambda x:int(x['rank']))
        target=1.1 if case in ('cash','both')and int(year)>=2032 else 1.
        values=[[float(x['cons']) for x in menu],[-abs(float(x['jobs'])/j0-1) for x in menu],[-abs(float(x['ratio'])-target)for x in menu]]
        n=len(menu)
        assert all(min(abs(a-b) for i,a in enumerate(v) for b in v[i+1:])>1e-12 for v in values)
        p=tuple(tuple(sorted(range(n),key=lambda a:-v[a]))for v in values)
        assert [v[0] for v in p]==[int(row[x])for x in ('vh','vw','vi')]
        out=cw(p)
        report.append(dict(case=case,year=year,n=n,preferences=code(p),nonsp=bad(p) if n==3 else 0,chosen=int(row['index']),cw=out,
                       different=int(out!=int(row['index'])),jobs_monotone=int(all(float(x['jobs'])<float(y['jobs'])for x,y in zip(menu,menu[1:]))),
                       consumption_falls=int(all(float(x['cons'])>float(y['cons'])for x,y in zip(menu,menu[1:])))))
    write('replay',report)
    print('actual',collections.Counter((r['n'],r['nonsp'],r['different'])for r in report),sum(r['jobs_monotone']for r in report),sum(r['consumption_falls']for r in report))
    print('patterns',collections.Counter(r['preferences']for r in report))
    assert sum(int(x['other_violations'])for x in read('ic'))==66
def deterministic():
    # Once a first-place majority is binding only eight anonymous profiles remain to be assigned.
    def anon(p):return tuple(sorted(p))
    open_cases=sorted({anon(p) for p in P if majority(p)==None})
    assert len(open_cases)==8
    allocations=np.array(list(product(A,repeat=len(open_cases))),dtype=np.int8)
    def results(p):
        if majority(p)!=None:return np.full(len(allocations),majority(p),dtype=np.int8)
        return allocations[:,open_cases.index(anon(p))]
    cond=np.ones(len(allocations),dtype=bool)
    decisions=np.zeros(len(allocations),dtype=int)
    changes=np.zeros(len(allocations),dtype=int)
    fav=np.zeros(len(allocations),dtype=int)
    near=np.zeros(len(allocations),dtype=int)
    for p in P:
        if majority(p)!=None:continue # if the other two agree, no single voter can move them
        vote=results(p); winner=cw(p)
        if winner!=None:cond &= (vote==winner)
        exposed=np.zeros(len(allocations),dtype=bool)
        for i,q in subs(p):
            rank=np.argsort(p[i])
            gain=rank[results(q)]<rank[vote]
            exposed|=gain;changes+=gain
        decisions+=exposed
        if bad(p)==0:fav+=exposed
        if bad(p)==1:near+=exposed
    # check a two-vote majority with the two agreeing voters already holding their top
    assert all(cw(p)==majority(p) for p in P if majority(p)!=None)
    rows=[]
    tieM=[cw(p) if cw(p)!=None else 1 for p in open_cases]
    tieE=[cw(p) if cw(p)!=None else 2-next(r[0]for r in p if r[-1]==1) for p in open_cases]
    for name,subset in [('majority',np.ones_like(cond)),('condorcet',cond),('cycle_M',np.all(allocations==tieM,axis=1)),('cycle_E',np.all(allocations==tieE,axis=1))]:
        idx=np.where(subset)[0]
        best=min(idx,key=lambda i:(decisions[i],changes[i],fav[i],near[i]))
        rows.append(dict(rule=name,candidates=len(idx),profiles=int(decisions[best]),deviations=int(changes[best]),sp_profiles=int(fav[best]),one_off=int(near[best]),minimum_one_off=int(min(near[idx])),unresolved_map=''.join('LMH'[i]for i in allocations[best])))
    write('search',rows)
    write('open_cases',[dict(profile=code(p),cw='-'if cw(p)==None else 'LMH'[cw(p)])for p in open_cases])
    print('deterministic',rows)
def dist(p,method):
    if method=='median':return np.eye(3)[sorted(r[0]for r in p)[1]]
    if method=='random_rep':return np.mean([np.eye(3)[r[0]]for r in p],axis=0)
    if method=='cw_fixed':return np.eye(3)[1 if cw(p)==None else cw(p)]
    if method=='cw_extreme':return np.eye(3)[2-next(r[0]for r in p if r[-1]==1) if cw(p)==None else cw(p)]
    if method=='cw_lottery':return np.ones(3)/3 if cw(p)==None else np.eye(3)[cw(p)]
    if method=='cw_keep_sp':
        if cw(p)!=None:return np.eye(3)[cw(p)]
        # In a cycle exactly one ranking puts M last. Exclude that ballot's first choice.
        exclude=next(r[0] for r in p if r[-1]==1)
        return (np.eye(3)[1]+np.eye(3)[2-exclude])/2
    if method=='majority_lottery':return np.ones(3)/3 if majority(p)==None else np.eye(3)[majority(p)]
    raise KeyError(method)
def audit(M):
    rows=[]
    for p in P:
        opt=0.;witness=None;improve=0
        for i,q in subs(p):
            d=M[q]-M[p]
            v=max(d[p[i][0]],-d[p[i][2]])
            if v>1e-9:improve+=1
            if v>opt+1e-9:opt=v;witness=code(q)
        rows.append(dict(profile=code(p),nonsp=bad(p),cw='-' if cw(p)==None else 'LMH'[cw(p)],best_gain=opt,example=witness,changes=improve))
    return rows
def summary():
    out=[]
    for name in ('median','cw_fixed','cw_extreme','cw_lottery','cw_keep_sp','majority_lottery','random_rep'):
        M={p:dist(p,name)for p in P}
        t=audit(M)
        write(name,t)
        out.append(dict(rule=name,exposed=sum(r['changes']>0 for r in t),profitable=sum(r['changes'] for r in t),
             exposed_single=sum(r['nonsp']==0 and r['changes']>0 for r in t),
             one_off=sum(r['nonsp']==1 and r['changes']>0 for r in t),two_off=sum(r['nonsp']==2 and r['changes']>0 for r in t),
             majority_fail=sum(majority(p)!=None and M[p][majority(p)]<1-1e-9 for p in P),
             epsilon=max(r['best_gain'] for r in t)))
    write('outcomes',out);print(out)
def solve(q,require_cw=False,keep_sp=False):
    # All labelled profiles are used, including all 15 unilateral reports per profile.
    # Add anonymity, ex-post Pareto efficiency, probability simplex and minimum majority guarantees.
    variables=3*len(P)+1
    loc={p:i for i,p in enumerate(P)}
    def j(p,a):return loc[p]*3+a
    lb=[(0.,1.) for m in range(variables)]
    eq=[];b=[];ines=[]
    for p in P:
        eq.append([(j(p,a),1)for a in A]);b.append(1)
        canonical=tuple(sorted(p))
        for a in A:
            if p!=canonical:eq.append([(j(p,a),1),(j(canonical,a),-1)]);b.append(0)
            if any(all(r.index(k)<r.index(a) for r in p) for k in A):lb[j(p,a)]=(0.,0.)
        w=cw(p) if require_cw else majority(p)
        if w!=None:lb[j(p,w)]=(q,1.)
        for i,p2 in subs(p):
            for k in (1,2):
                top=p[i][:k]
                ines.append([(j(p2,a),1) for a in top]+[(j(p,a),-1)for a in top]+([] if keep_sp and bad(p)==0 else [(variables-1,-1)]))
    def sparse(entries):
        x,y,v=zip(*[(i,k,d)for i,row in enumerate(entries)for k,d in row])
        return coo_matrix((v,(x,y)),shape=(len(entries),variables)).tocsr()
    assert len(ines)==6480
    result=linprog(np.r_[np.zeros(variables-1),1],A_ub=sparse(ines),b_ub=np.zeros(len(ines)),A_eq=sparse(eq),b_eq=np.array(b),bounds=lb,method='highs')
    assert result.success,result.message
    M={p:result.x[i*3:i*3+3] for i,p in enumerate(P)}
    eps=max(r['best_gain'] for r in audit(M))
    assert abs(eps-result.fun)<1e-8
    if keep_sp:
        assert q==1. and abs(eps-.5)<1.e-8
        aa=audit({p:dist(p,'cw_keep_sp')for p in P})
        assert max(r['best_gain']for r in aa)==.5 and not any(r['changes'] for r in aa if not r['nonsp'])
    elif not require_cw:
        weight=3*q-2
        mixed={p:(1-weight)*dist(p,'random_rep')+weight*dist(p,'majority_lottery') for p in P}
        assert abs(eps-max(r['best_gain']for r in audit(mixed)))<1e-8
    else:
        assert q==1. and abs(eps-1/3)<1e-8
    return dict(target=('condorcet'if require_cw else 'majority')+('_protect_sp' if keep_sp else ''),guarantee=q,epsilon=result.fun,checked=eps)
if __name__=='__main__':
    replay();deterministic();summary()
    frontier=[solve(q)for q in (2/3,.75,.8,.9,.95,1.)]+[solve(1.,True),solve(1.,True,True),solve(1.,False,True)]
    write('frontier',frontier);print('LP',frontier)
