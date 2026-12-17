"""Independent identities from CSV, full strategy table test and constrained examples."""
from coord import *
from collections import defaultdict
import json
def load(name):
    return read(OUT/(name+'.csv'))
def index(name):
    d=defaultdict(list)
    for r in load(name):d[r['policy'],r['case'],int(r['year'])].append(r)
    return d
def col(rows,k):return np.array([float(x[k]) for x in rows])
def account():
    err=Counter();s=index('sectors');g=index('groups')
    ref={(x['case'],x['year']):x for x in read(P/'reference/annual.csv')}
    def test(k,x,y):
        d=np.max(abs(x-y)/np.maximum(1,np.abs(y)))
        assert d<1e-7,(k,d)
        err[k]=max(float(d),err[k])
    plans=refpath(Params())
    for r in load('annual'):
        m,c,y=r['policy'],r['case'],int(r['year'])
        sec=s[m,c,y];hh=g[m,c,y];assert len(sec)==20 and len(hh)==3
        K,q,p,pm,L,O,Q,tax,rent=[col(sec,k)for k in 'K q p pm lab orders pending tax rents'.split()]
        ls,net,spend,dis,paid,B,w,queue,pre,accrued,done=[col(hh,k)for k in 'ls net spend disposable mature oldb w new_queue old_queue accrued release'.split()]
        test('resource',e.A@q+sum(col(sec,k)for k in ('hd','gd','stockd','exp'))+e.I_D*float(r['inv']),q)
        test('imports',e.AM@q+sum(col(sec,k)for k in ('hm','gm','stockm','rex'))+e.I_M*float(r['inv']),col(sec,'imports'))
        test('unit_cost',p*q,(e.A.T@p+e.AM.T@pm)*q+tax+rent+(w*e.WAGE)[e.GID]*L)
        test('labour',e.G@L,ls)
        test('time',ls+col(hh,'leisure'),col(hh,'endow'))
        test('investment',sum(O),float(r['inv']))
        test('trade',p@col(sec,'exp')+pm@(col(sec,'rex')-col(sec,'imports')),float(r['nx']))
        test('funds',rent.sum()+tax.sum()+net.sum(),sum(float(r[k])for k in ['dividend','gov_nom','stock_change','nx','inv_nom']))
        test('claims',sum(B+net),float(r['bonds']))
        test('buys',dis,net+spend)
        test('earnings',dis,ls*w*e.WAGE+e.WEIGHT*float(r['dividend']))
        test('consumption',sum(spend),p@col(sec,'hd')+pm@col(sec,'hm'))
        qty=np.column_stack([col(hh,'q'+str(k))for k in range(20)])
        test('category',qty.sum(0),col(sec,'hd')+col(sec,'hm'))
        dd,mm=e.d[:,21],e.m[:,21]
        bp=np.divide(dd*p+mm*pm,dd+mm,out=np.zeros(20),where=dd+mm>0)
        test('group_budget',qty@bp,spend)
        if y==2026:
            prior=plans[2025]['nxt']
            k0,pend,b0=prior['K'].copy(),prior['pending'],prior['B']
        else:
            sec0=s[m,c,y-1];hh0=g[m,c,y-1]
            k0=.95*col(sec0,'K')+col(sec0,'pending');pend=col(sec0,'orders')
            b0=col(hh0,'oldb')+col(hh0,'net')
            test('queue_prior',pre,col(hh0,'new_queue'))
        if y==2028:
            if c in ('joint','capital','both','pulse'):k0[[8,10]]*=.99 if c=='pulse' else .76
            if c in ('mixed','reverse'):k0*=1+MIX*(-.01 if c=='mixed'else .01)
        test('next_capital',k0,K);test('installation',pend,Q);test('next_claims',b0,B)
        if m=='old' and (c,str(y))in ref:
            for k in ('realva','percap','jobs','inv'):test('old_path',float(r[k]),float(ref[c,str(y)][k]))
        if m=='old':continue
        test('principal',queue,pre+accrued-done)
        test('redeemable',paid,.05*(B-pre)+done)
        if y==2035:test('end_queue',queue,np.zeros(3))
        assert min(B+net-queue)>=-1e-6 and min(O-.05*K)>=-1e-6
        assert min(np.concatenate([qty[:,j]-col(hh,'floor'+str(j))for j in BASIC]))>=-1e-6
        assert float(r['load'])<=1.01+1e-7 and float(r['min_auth'])-1e-7<=float(r['mandate'])<=1.12+1e-7
    assert len(s)==len(g)==240
    print('audit',len(err),max(err.values()))
    return err
def rules():
    summary=[];table=[]
    for n in (1,2,3):
        count,cands=mech.rules(n)
        for ri,R in enumerate(cands):
            tests=outside=offbad=bad=0
            for p in itertools.product(range(n),repeat=3):
                y=mech.get(R,p);table.append(dict(size=n,rule_id=ri,ch=p[0],work=p[1],projects=p[2],selected=y))
                for i,t in enumerate(p):
                    for b in range(n):
                        if b==t:continue
                        alt=mech.get(R,mech.change(p,i,b))
                        for rank in itertools.permutations(range(n)):
                            if rank[0]!=t:continue
                            sp=all(rank.index(j)<rank.index(j+1)for j in range(t,n-1)) and all(rank.index(j)<rank.index(j-1)for j in range(t,0,-1))
                            improves=rank.index(alt)<rank.index(y)
                            if sp:tests+=1;bad+=improves
                            else:outside+=1;offbad+=improves
            assert not bad
            summary.append(dict(size=n,rule_id=ri,anonymous_interval=count,valid=len(cands),tested=tests,violations=bad,other=outside,other_violations=offbad))
    save('ic',summary);save('rules',table)
    print('IC',sum(x['tested']for x in summary),sum(x['other_violations']for x in summary),sum(x['other']for x in summary))
def incentive():
    # Test the actual intra-year metrics, including cases where a scalar peak may misrepresent a ranking.
    data=defaultdict(list);truth={(r['case'],int(r['year'])):r for r in load('annual') if r['policy']=='new'}
    for row in load('ballot'):
        if row['status']=='ok':data[row['case'],int(row['year'])].append(row)
    out=[]
    raw=refpath(Params())
    for (c,y),items in data.items():
        items.sort(key=lambda v:int(v['rank']));n=len(items);row=truth[c,y]
        Q=tuple(int(row[k])for k in ('vh','vw','vi')); R=mech.rules(n)[1][int(row['rule_id'])]
        j=mech.get(R,Q);assert j==int(row['index']) and items[j]['selected']=='1'
        plan=raw[y]['row']
        U=[col(items,'cons'),-abs(col(items,'jobs')/plan['jobs']-1),-abs(col(items,'ratio')-(1.10 if (c in ('cash','both')and y>=2032) else 1.))]
        assert tuple(int(np.argmax(u))for u in U)==Q
        for i in range(3):
            for b in range(n):
                if b==Q[i]:continue
                alt=mech.get(R,mech.change(Q,i,b))
                out.append(dict(case=c,year=y,party=i,peak=Q[i],claim=b,truth=j,alternative=alt,gain=U[i][alt]-U[i][j]))
    save('deviations',out)
    print('actual metrics',len(out),sum(x['gain']>1.e-8 for x in out))
if __name__=='__main__':
    rules();incentive();result=account()
    (OUT/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
