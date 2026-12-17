"""Replay the original paths against the new tests, keeping failures, then a conditional second vote."""
from coord import *
ref=read(P/'reference/sensitivity.csv')
def go():
    trial={int(x['draw']):x for x in read(OUT/'paired.csv')}
    ans=[]
    for x in ref:
        i=int(x['draw']);p=Params(**{k:float(x[k])for k in vars(Params()) if k in x})
        r=dict(draw=i,first=trial[i]['status'],old_status=x['status'],reconsider=trial[i]['status'])
        ans.append(r)
        try:plan=refpath(p)
        except (ValueError,ArithmeticError):continue
        if r['first'].startswith('reopen|joint') and 'mandate_low' in r['first']:
            try:
                h=attempt('joint',plan,p,Rule(reconsider=True))
                cash=attempt('cash',plan,p)
                r.update(reconsider='ok',sessions=sum(d['row']['revote'] for d in h.values()))
            except Reopen as ex:r['reconsider']='reopen|'+str(ex)
        try:
            for case in ('base','pulse','joint','cash'):
                h=plan if case=='base' else refpath(p,case)
                stats(h,plan,p)
                h=[v['row'] for y,v in h.items() if y>=2026]
                failures=[]
                for v in h:
                    y=v['year']
                    urgent=(case=='joint' and 2028<=y<=2030) or (case=='cash' and y>=2032)
                    if v['load']>1.01+1.e-7:failures.append('labour')
                    if v['cover']<.85-1.e-7:failures.append('basic')
                    if v['replacement']<1.-1.e-7:failures.append('replacement')
                    if v['mandate']<(.73 if urgent else .9)-1.e-7 or v['mandate']>1.12+1.e-7:failures.append('mandate')
                r['old_'+case]=','.join(sorted(set(failures))) or 'ok'
            r['old_all']=int(all(r['old_'+c]=='ok' for c in ('base','pulse','joint','cash')))
        except (ValueError,ArithmeticError):pass
    save('review',sorted(ans,key=lambda d:d['draw']))
    print('conditional second vote',sum(x['reconsider']=='ok'for x in ans),Counter(x.get('old_all')for x in ans))
if __name__=='__main__':go()
