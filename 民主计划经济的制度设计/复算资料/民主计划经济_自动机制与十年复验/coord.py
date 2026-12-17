"""Cash contract, quantity floors, voting and capital feedback in the recursive economy."""
import economy as e
import model as old
import mechanism as mech
from economy import Params,OUT,P,np,dataclass,NAMES
from dataclasses import replace
import csv, itertools
from collections import Counter
BASIC=[0,2,10]
MIX=np.array([1. if i in (11,12,13,14,15,18,19) else -1. for i in range(20)])
def save(name,records):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in records for k in r)));wr.writeheader();wr.writerows(records)
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
@dataclass(frozen=True)
class Rule:
    floor:float=.85
    ceiling:float=1.01
    gain:float=.48
    lower:float=.90
    urgent:float=.73
    upper:float=1.12
    release:float=.25 # share of exceptional withdrawal available on request
    swing:float=.05
    vote:str='design'
    shock:float=.30
    forecast:float=0.
    priority:bool=True
    protect:bool=True
    strength:float=1.
    reconsider:bool=False
def refpath(par,case='base',mixed=None,strength=1.):
    st=old.state(par);hist={}
    for y in range(2024,2036):
        if y==2028 and mixed is not None:st=dict(st,K=st['K']*(1+mixed))
        kind='joint' if case=='both' else case
        active=replace(par,redeem=.30) if case=='both' and y==2032 else par
        f=old.context(y,st,active,kind) if strength==1 else e.context(y,st,active,kind,strength=strength)
        r,n,a=old.solve(f,st['z'])
        r['case']=case
        a['hhq']=a['spend'][:,None]/r['cons_nom']*(a['hd']+a['hm'])
        hist[y]=dict(row=r,nxt=n,a=a)
        st=n
    return hist
def ratio(y,par,plan,a):
    return a['hhq'][:,BASIC]/(plan[2025]['a']['hhq'][:,BASIC]*(1+par.pop)**(y-2025))
def orderfix(a,r,goal,par,gain):
    # Allocate net expansion, keeping each sector's replacement. Dated 2025 projection of K(t+2).
    dep=par.delta*a['K'];budget=r['inv']-dep.sum()
    left=(1-par.delta)*((1-par.delta)*a['K']+a['pending'])
    tg=goal['a']
    target=(1-par.delta)*((1-par.delta)*tg['K']+tg['pending'])+tg['orders']
    target=target/target.sum()
    initial=a['orders']
    if gain==0 or budget<=0:return initial.copy()
    orders=initial+gain*((left.sum()+r['inv'])*target-left-initial)
    d=np.maximum(0.,orders-dep)
    return dep+budget*d/d.sum() if d.sum()>0 else initial.copy()
def stats(hist,plan,par):
    for y,h in hist.items():
        if y<2026:continue
        r=h['row'];a=h['a']; ref=plan[y]['row']
        r.update(cover=ratio(y,par,plan,a).min(),load=max(a['ls']*par.time/a['endow']),
            replacement=r['inv']/(par.delta*r['capital']),mandate=r['inv']/ref['inv'],repaid=a['mature'].sum())
def gaps(h,b,yrs):
    return max(max(abs(h[y]['a']['K']/b[y]['a']['K']-1)) for y in yrs)
class Reopen(Exception):pass
def attempt(case,plan,par=Params(),rule=Rule(),mixed=None,log=None,tests=None,lie=None):
    st=plan[2025]['nxt'];hist={};unpaid=np.zeros(3)
    for y in range(2026,2036):
        if y==2028 and mixed is not None:st=dict(st,K=st['K']*(1+mixed))
        pending=unpaid.copy();accrued=np.zeros(3);release=np.zeros(3)
        B=st['B'];payout=par.redeem*(B-pending)
        if case in ('cash','both') and y==2032:
            accrued=np.maximum(0,rule.shock-par.redeem)*B
            release=accrued*rule.release
        elif y>2032:release=pending/(2036-y)
        payout=payout+release
        unpaid=pending+accrued-release
        assert min(unpaid)>-1.e-5 and min(B-payout)>-1.e-6
        kind={'both':'joint','cash':'base','repair':'joint'}.get(case,case)
        urgent=(kind in ('capital','joint','grid','import') and 2028<=y<=2030) or (case in ('cash','both') and y>=2032)
        p=plan[y]['row'];floor=rule.floor*plan[2025]['a']['hhq'][:,BASIC]*(1+par.pop)**(y-2025)
        lo=rule.urgent if urgent else rule.lower
        options=[];reject=[];reserve=[];revote=0
        for plus in [-rule.swing,0.,rule.swing]:
            f=e.context(y,st,par,kind,floor=floor,payout=payout,extra=plus,limit=rule.ceiling,strength=rule.strength)
            entry=dict(case=case,year=y,adjust=plus,urgent=int(urgent),selected=0)
            if log is not None:log.append(entry)
            try:
                r,n,a=e.solve(f,st['z'])
            except (ValueError,ArithmeticError):
                entry['status']='numerical';reject.append('numerical');continue
            r['case']=case
            inv=r['inv']/(p['inv']*(1+rule.forecast))
            repl=r['inv']/(par.delta*r['capital'])
            coverage=ratio(y,par,plan,a).min()
            entry.update(ratio=inv,inv=r['inv'],replacement=repl,cover=coverage,load=max(a['ls']*par.time/a['endow']),jobs=r['jobs'],cons=r['percap'],div_rate=r['div_rate'],residual=r['max_err'])
            issue=('basic' if not a['affordable'] or coverage<rule.floor-1e-7 else
                   'replacement' if repl<1-1.e-8 else 'mandate_low' if inv<lo-1e-8 else 'mandate_high' if inv>rule.upper+1e-8 else 'ok')
            entry['status']=issue
            if issue!='ok':
                reject.append(issue)
                if issue=='mandate_low' and urgent and rule.reconsider and inv>=.55:
                    reserve.append(dict(row=r,nxt=n,a=a,func=f,entry=entry))
                continue
            options.append(dict(row=r,nxt=n,a=a,func=f,entry=entry))
        if not options and reserve:
            # Explicit counterfactual only. Separate emergency ratification assumed, not inferred.
            options=reserve;revote=1;lo=.55
            for proposed in options:proposed['entry']['status']='ratified_exception'
        if not options:raise Reopen(f'{case}|{y}|{",".join(reject)}')
        options.sort(key=lambda o:o['row']['inv'])
        idx,peaks,rid,penalty=mech.ballot(options,dict(p,inv=p['inv']*(1+rule.forecast)),urgent and rule.priority and case in ('cash','both') and y>=2032,protect=rule.protect)
        for j,item in enumerate(options):item['entry'].update(rank=j,rule_id=rid,penalty=penalty[j] if penalty else 0)
        if lie and y==lie[0]:
            peaks=mech.change(peaks,lie[1],lie[2])
            idx=mech.get(mech.rules(len(options))[1][rid],peaks)
        if rule.vote=='median':idx=sorted(peaks)[1]
        if rule.vote=='neutral':idx=min(range(len(options)),key=lambda j:abs(options[j]['entry']['adjust']))
        if rule.vote=='cons':idx=peaks[0]
        if rule.vote=='invest':idx=peaks[2]
        if rule.vote=='work':idx=peaks[1]
        opt=options[idx];r,n,a=opt['row'],opt['nxt'],opt['a'];opt['entry']['selected']=1
        if tests is not None:tests.append((case,y,opt['func'],st['z'].copy(),n['z'].copy()))
        r.update(menu=len(options),rule_id=rid,index=idx,vh=peaks[0],vw=peaks[1],vi=peaks[2],urgent=int(urgent),revote=revote,min_auth=lo,max_auth=rule.upper,
            swing=opt['entry']['adjust'],pending_cash=unpaid.sum(),extra_cash=accrued.sum(),paid_extra=release.sum(),
            turnover=0.,selected_median=int(idx==sorted(peaks)[1]),max_binding=int(max(abs(a['ls']-a['cap'])<1.e-6)))
        before=a['orders'].copy()
        a['initial_orders']=before
        a['old_queue']=pending;a['new_queue']=unpaid;a['release']=release;a['accrued']=accrued
        a['orders']=n['pending']=orderfix(a,r,plan[y],par,rule.gain)
        r['turnover']=sum(abs(a['orders']-before))/(2*r['inv'])
        assert abs(a['orders'].sum()/r['inv']-1)<1.e-8 and min(a['orders']-a['K']*par.delta)>-1.e-6
        assert min(n['B']-unpaid)>-1.e-6
        hist[y]=dict(row=r,nxt=n,a=a)
        st=n
    assert abs(unpaid).max()<1e-6
    stats(hist,plan,par)
    return hist
if __name__=='__main__':
    p=Params();ref=refpath(p);stats(ref,ref,p)
    for c in ('base','joint','pulse','cash','both','capital','grid','import','thrift','dividend'):
        log=[]
        try:
            h=attempt(c,ref,log=log)
            print(c,[(round(float(r['swing']),2),r['menu']) for y in h for r in [h[y]['row']]])
            print('max',round(max(t['row']['load'] for t in h.values()),3),'cover',round(min(t['row']['cover'] for t in h.values()),4))
            if c=='base':b=h
            for y in ([2028,2030,2032,2035] if c in ['cash','joint','both'] else [2035]):
                print(y,*(round(float(100*(h[y]['row'][k]/b[y]['row'][k]-1)),3) for k in ('percap','realva','inv')),round(gaps(h,b,[y])*100,3))
        except Reopen as ex: print(ex,[(round(float(i.get('ratio',0)),3),round(float(i.get('cover',0)),3)) for i in log[-3:]])
