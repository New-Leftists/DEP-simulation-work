from run import *
def capital():
    p=Params();plan=refpath(p);base=attempt('base',plan)
    eps=1.e-4
    pairs=[];records=[]
    for name,h in zip(NAMES,np.eye(20)):
        for sign in (-1,1):
            v=attempt('base',plan,mixed=sign*.01*h)
            records.append(dict(source=name,sign=sign,**compare(v,base)))
        pairs.append([attempt('base',plan,mixed=np.expm1(dx*h)) for dx in (eps,-eps)])
    norms=[]
    for year in range(2028,2036):
        H=np.column_stack([np.log(x[year]['a']['K']/z[year]['a']['K'])/(2*eps) for x,z in pairs])
        norms.append(dict(year=year,l2=np.linalg.norm(H,2),linf=np.linalg.norm(H,np.inf)))
    j=np.argmax(abs(H).sum(1))
    for sign in (-1,1):
        shock=.01*sign*np.sign(H[j]);v=attempt('base',plan,mixed=shock)
        records.append(dict(source='worst',sign=sign,**compare(v,base),shock=','.join(map(str,shock))))
    save('capital_tests',records);save('gain',norms)
    print('gain',norms[-1],max(r['late_k']for r in records[:40]),[x['end_k']for x in records[-2:]],flush=True)
def dynamic():
    # One changed report, all later peaks recomputed truthfully. Rank-only proof need not carry over.
    p=Params();plan=refpath(p)
    def discounted(h,y,i,c):
        def u(t,r):
            if i==0:return r['percap']/plan[t]['row']['percap']
            if i==1:return -abs(r['jobs']/plan[t]['row']['jobs']-1)
            return -abs(r['mandate']-(1.1 if c=='cash' and t>=2032 else 1.))
        return sum(.96**(t-y)*u(t,h[t]['row'])for t in range(y,2036))
    records=[]
    for c in ('base','joint','cash'):
        h=attempt(c,plan)
        for y in h:
            r=h[y]['row'];peaks=(r['vh'],r['vw'],r['vi'])
            for i,k in enumerate(peaks):
                for b in range(r['menu']):
                    if b==k:continue
                    action=mech.get(mech.rules(r['menu'])[1][r['rule_id']],mech.change(peaks,i,b))
                    stat=dict(case=c,year=y,party=i,truth=k,deviation=b,original=r['index'],action=action)
                    try:
                        path=h if action==r['index'] else attempt(c,plan,lie=(y,i,b))
                        stat.update(status='ok',change=discounted(path,y,i,c)-discounted(h,y,i,c))
                    except Reopen:stat.update(status='reopen')
                    records.append(stat)
    save('future_votes',records)
    print('future tests',len(records),sum(t['status']=='ok'for t in records),sum(t.get('change',0.)>1.e-8 for t in records),[t for t in records if t.get('change',0.)>1.e-8][:2])
if __name__=='__main__':capital();dynamic()
