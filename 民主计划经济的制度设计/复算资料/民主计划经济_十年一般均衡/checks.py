"""Cross-check frozen CSVs without importing the equilibrium model. No optimizer is used."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from pathlib import Path
from collections import defaultdict,Counter
import csv,json,hashlib
P=Path(__file__).resolve().parent
O=P/'results'
def read(name):
    with (O/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return [{k:v if k in ('case','sector','method','status','policy','source','target') or not v else float(v) for k,v in row.items()} for row in csv.DictReader(f)]
def save(name,data):
    with (O/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
def group(n):
    idx=defaultdict(list)
    for r in read(n): idx[r['case'],int(r['year'])].append(r)
    return idx
def vec(d,k):
    return np.array([row[k] for row in d])
def run():
    tab=read('annual'); hh=group('households'); ss=group('industries')
    assert len(tab)==169 and len(hh)==len(ss)==168 and len(read('sensitivity'))==512
    d,m,v=[np.loadtxt(P/'data'/(s+'.txt')) for s in ('domestic','imports','value_added')]
    d,m=d[:20],m[:20]
    x=d[:,:20].sum(1)+d[:,21:25].sum(1)
    A=d[:,:20]/x; B=m[:,:20]/x
    vv=1-A.sum(0)-B.sum(0)
    assert abs(vv@x-1300965.7)<1e-6
    W0=v[0,:20]; D=v[2,:20]
    beta=W0/(vv*x-v[1,:20])
    j=np.array([16882,21520,35639]); H=np.repeat([0,1,2],[1,11,8])
    w0=np.bincount(H,weights=W0)/j
    l0=W0/w0[H]
    errs=defaultdict(float)
    val=[];stats=[]
    def test(name,lhs,rhs):
        err=float(np.max(np.abs(lhs-rhs)/np.maximum(1.,np.abs(rhs))))
        assert np.isfinite(err) and err<1.e-7,(name,err)
        errs[name]=max(errs[name],err)
    def value(cs,y,names,p,pm,q,lab,w,rk,tax,K):
        inv=np.eye(20)-A.T
        units=lab/q
        val_l=np.linalg.solve(inv,units)
        # Hypothetical domestic replacement inputs. Same capital goods mix across users.
        capital=np.outer(d[:,22]/(d[:,22]+m[:,22]).sum(),.05*K/q)
        full=np.linalg.solve(inv-capital.T,units)
        assert min(full)>0
        labourp=val_l*(p@q)/(val_l@q)
        fullp=full*(p@q)/(full@q)
        parts=np.linalg.solve(inv,np.array([w[H]*units,rk/q,tax/q,B.T@pm]).T)
        test('price_decomposition',parts.sum(1),p)
        stats.append(dict(case=cs,year=y,labour_gap=abs(p-labourp)@q/(p@q),
                          incl_replacement_gap=abs(p-fullp)@q/(p@q)))
        for i,n in enumerate(names):
            val.append(dict(case=cs,year=y,sector=n,p=p[i],labour=val_l[i],labour_price=labourp[i],
                replacement_labour_price=fullp[i],wages=parts[i,0],gross_rents=parts[i,1],tax=parts[i,2],imports=parts[i,3]))
    names=[r['sector'] for r in ss['base',2024]]
    value('base',2023,names,np.ones(20),np.ones(20),x,l0,w0,vv*x-W0-v[1,:20],v[1,:20],D/.05)
    for r in tab[1:]:
        c,y=r['case'],int(r['year']); h,s=hh[c,y],ss[c,y]
        assert [u['sector'] for u in s]==names and [u['group'] for u in h]==[1,2,3]
        p,pm,q,lab,K,prod,orders,pending,rk,tax=[vec(s,k) for k in 'p pm q lab K prod orders pending rents tax'.split()]
        w,ls,F,T,disp,old,mature,net,gross,spend=[vec(h,k) for k in 'w ls leisure endow disposable oldb mature net gross spend'.split()]
        w=w*w0
        test('production',x*(K*.05/D)**(1-beta)*(prod*lab/l0)**beta,q)
        test('labour_marginal_value',beta*((1-v[1,:20]/x)*p-A.T@p-B.T@pm)*q/lab,w[H])
        test('labour',np.bincount(H,weights=lab),ls)
        test('household_time',ls+F,T)
        test('income',ls*w+r['dividend']*j/j.sum(),disp)
        test('household_budget',disp+mature,spend+gross)
        test('saving',gross-mature,net)
        test('end_balance',(net+old).sum(),r['bonds'])
        test('saving_propensity',gross/(disp+mature),274770.1/786890.6+(.05 if c=='thrift' and y>=2026 else 0))
        test('redemption',mature,old*(0 if c=='no_roll' else .30 if y==2032 and c=='cash' else .05))
        test('fund',rk.sum()+tax.sum()+net.sum(),r['dividend']+r['gov_nom']+r['stock_change']+r['inv_nom']+r['nx'])
        test('orders',orders.sum(),r['inv'])
        test('absorption',q,A@q+sum(vec(s,k) for k in ('hd','gd','stockd','exp','invest_d')))
        test('imports',vec(s,'imports'),B@q+sum(vec(s,k) for k in ('hm','gm','stockm','rex','invest_m')))
        test('trade',p@vec(s,'exp')+pm@(vec(s,'rex')-vec(s,'imports')),r['nx'])
        test('real_output',vv@q,r['realva'])
        test('income_expenditure',w@ls+tax.sum()+rk.sum(),spend.sum()+r['gov_nom']+r['inv_nom']+r['stock_change']+r['nx'])
        if y==2024:
            test('initial_claims',old,np.zeros(3));test('initial_capital',K,D/.05)
            test('initial_projects',pending,(d[:,22]+m[:,22]).sum()*D/D.sum())
        else:
            last=ss[c,y-1];past=hh[c,y-1]
            k0=.95*vec(last,'K')+vec(last,'pending')
            if y==2028 and c in ['pulse','joint','repair','capital']:k0[[8,10]]*=.99 if c=='pulse' else .76
            test('capital_transition',K,k0)
            test('lagged_orders',pending,vec(last,'orders'))
            test('claims_rollover',old,vec(past,'oldb')+vec(past,'net'))
        assert min(q)>0 and min(ls)>0 and min(orders)>0 and min(K)>0 and min(net+old)>=0
        value(c,y,names,p,pm,q,lab,w,rk,tax,K)
    save('value',val);save('value_gap',stats)
    # Analytic benchmark with meals, repair, leisure, public scarce electricity rent.
    t=[];p=6.
    for n in range(200):
        div=900*(p-6);wealth=270*40+div
        meals=5*wealth/(8*p);repair=wealth/(8*40);leisure=2*wealth/(8*40)
        t.append(dict(step=n,price=p,dividend=div,meals=meals,repair=repair,leisure=leisure,work=270-leisure))
        if abs(meals-900)<1.e-8:break
        p*= (meals/900)**.8
    test('two_goods',np.array([p,meals,repair,leisure,div,270-leisure]),np.array([10,900,45,90,3600,180]))
    save('two_goods',t)
    assert len(read('starts'))==96 and all(r['status']=='same' for r in read('starts'))
    assert len(read('jacobian'))==140
    its=read('iterations')
    assert Counter((r['method'],r['status']) for r in its)=={('slow','ok'):20,('fast','guard'):20,('aa','ok'):140}
    digest={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sorted((P/'data').iterdir()) if s.is_file()}
    result=dict(case_years=len(ss),sector_records=sum(map(len,ss.values())),household_records=sum(map(len,hh.values())),errors=dict(errs),sha256=digest)
    (O/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('independent checks passed',len(errs),max(errs.values()),'two goods',t[-1])
    print([d for d in stats if d['year'] in [2023,2028,2035] and d['case'] in ['base','joint']])
if __name__=='__main__':run()
