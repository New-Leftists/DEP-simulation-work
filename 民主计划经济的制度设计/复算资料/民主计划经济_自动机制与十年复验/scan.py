"""Paired policy trials. Inputs include every point of the first study, including failures."""
from coord import *
from time import perf_counter
import sys
def one(x):
    i=int(x['draw'])
    par=Params(**{k:float(x[k]) for k in vars(Params()) if k in x})
    out=dict(draw=i,old_status=x['status'],status='unstarted',elas=par.elas)
    try:
        plan=refpath(par)
        base=attempt('base',plan,par)
        q=attempt('pulse',plan,par)
        pulse=max(gaps(q,base,range(2033,2036)),max(abs(q[y]['row']['realva']/base[y]['row']['realva']-1) for y in [2033,2034,2035]))
        out.update(pulse=pulse,pass05=int(pulse<=.005),pass09=int(pulse<=.009))
        joint=attempt('joint',plan,par)
        end=gaps(joint,base,[2035])
        def delta(h,y,k):return h[y]['row'][k]/base[y]['row'][k]-1
        out.update(end=end,peak=max(-delta(joint,y,'percap') for y in range(2028,2036)),end_cons=-delta(joint,2035,'percap'),end_va=delta(joint,2035,'realva'),
             gdp_growth=(base[2035]['row']['realva']/plan[2025]['row']['realva'])**.1-1,
             c_growth=(base[2035]['row']['percap']/plan[2025]['row']['percap'])**.1-1,
             oldpeak=x['peak_loss'],oldend=x['joint_peakk'],oldpulse=x['kdev'],oldendcons=x['end_loss'],
             outside=sum(1 for h in (base,joint)for t in h.values() if not .5<=t['row']['cpi']<=2))
        cash=attempt('cash',plan,par)
        out.update(status='ok',cash_dep=cash[2032]['row']['replacement'],cash_inv=delta(cash,2032,'inv'),cash_va=delta(cash,2032,'realva'),
                   cash_end_va=delta(cash,2035,'realva'),min_cover=min(t['row']['cover']for h in (base,q,joint,cash)for t in h.values()),
                   min_repl=min(t['row']['replacement']for h in (base,q,joint,cash)for t in h.values()),
                   max_load=max(t['row']['load']for h in (base,q,joint,cash)for t in h.values()),
                   max_err=max(t['row']['max_err']for h in (base,q,joint,cash)for t in h.values()))
    except Reopen as ex:out['status']='reopen|'+str(ex)
    except (ArithmeticError,ValueError) as ex:out['status']='reference|'+str(ex)
    return out
def main(start,n):
    data=sorted(read(P/'reference/sensitivity.csv'),key=lambda x:int(x['draw']))
    r=[];t=perf_counter()
    for x in data[start::n]:
        r.append(one(x))
        if len(r)%16==0:print(start,len(r),sum(a['status']=='ok' for a in r),round(perf_counter()-t,2),flush=True)
    save('paired' if n==1 else f'part_{start}',r)
    print(Counter(row['status'].split('|')[0]for row in r))
if __name__=='__main__':
    if len(sys.argv)==1:main(0,1)
    elif sys.argv[1]=='merge':
        rows=sorted([val for i in range(int(sys.argv[2])) for val in read(OUT/f'part_{i}.csv')],key=lambda x:int(x['draw']))
        assert [int(x['draw']) for x in rows]==list(range(512))
        save('paired',rows)
    else:main(int(sys.argv[1]),int(sys.argv[2]))
