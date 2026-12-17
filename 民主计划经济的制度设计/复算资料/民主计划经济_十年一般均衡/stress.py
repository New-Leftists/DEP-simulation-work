"""Extra stress tests. One-round delay, single-year maturing claims and equal-sized tranches."""
from model import *
from run import write
from scipy.optimize import brentq
def delayed():
    rows=[]
    def hook(r,a,st,nxt,f):
        if r['year']<2026:return
        z=nxt['z']
        M=SCALE[:,None]*np.array([(f(z+h)-f(z-h))/2e-6 for h in np.eye(23)*1e-6]).T
        # x[n+1] = x[n] + eta M x[n-1]. Retain both characteristic roots.
        for eta in (.6,.4,.3):
            ev=np.linalg.eigvals(M)
            rt=np.sqrt(1+4*eta*ev+0j)
            rho=max(abs(np.r_[.5*(1+rt),.5*(1-rt)]))
            x=st['z'].copy()
            previous=f(x)
            status='limit'
            for n in range(6001):
                error=f(x);e=max(abs(error))
                if not np.isfinite(e) or e>5 or max(abs(x))>6:status='guard';break
                if e<1e-6 and max(abs(previous))<1e-6:status='ok';break
                if n==6000:break
                x+=eta*SCALE*previous
                previous=error
            rows.append(dict(case=r['case'],year=r['year'],step=eta,rho=rho,updates=n,status=status,last=e))
    for c in ('base','joint'):path(c,hook=hook)
    write('delay',rows)
    for eta in (.6,.4,.3):
        sel=[r for r in rows if r['step']==eta]
        print('lag',eta,sum(r['status']=='ok' for r in sel),[(k,min(r[k] for r in sel),max(r[k] for r in sel))for k in ['rho','updates']])
def payout():
    p=Params()
    st=state(p)
    base=path()
    for y in range(2024,2032):
        r,st,a=solve(context(y,st,p,'base'),st['z'])
    dep=.05*st['K'].sum()
    def solveone(rate):
        return solve(context(2032,st,Params(redeem=rate),'base'),st['z'])
    def gap(rate):return solveone(rate)[0]['inv']/dep-1
    lim=brentq(gap,.20,.30)
    print('break-even replacement',lim)
    rates=list(np.arange(0,0.551,.01))+[.60,.70,.80,.90,1.,lim]
    rows=[]
    for rate in sorted(rates):
        try:
            r,s,a=solveone(rate)
            rows.append(dict(rate=rate,status='ok',is_break_even=int(rate==lim),replacement=r['inv']/dep,
                         **{k:r[k]/base[8][k]-1 for k in ['inv','realva','percap','jobs','cpi']},
                         net_saving=r['net_save'],max_err=r['max_err']))
        except (ValueError,ArithmeticError):
            rows.append(dict(rate=rate,status='unverified',is_break_even=0))
    print('no verified root',[r['rate'] for r in rows if r['status']!='ok'])
    write('maturity',rows)
    # Change no other conditions. Fix total nominal redemption 2032–35 to that on the 30% path.
    # Each follow-up path treats the sum as a fixed target and redeems proportionally by group.
    target=sum((r['bonds']-r['net_save'])*(.30 if r['year']==2032 else .05) for r in path('cash')[8:])
    policy=[]
    for rule in ('base','lump','staggered'):
        stp=st
        batch=[]
        for year in range(2032,2036):
            rate=target/4/stp['B'].sum() if rule=='staggered' else (.30 if rule=='lump' and year==2032 else .05)
            assert 0<=rate<=1
            rec,stp,detail=solve(context(year,stp,Params(redeem=rate),'base'),stp['z'])
            batch.append(dict(policy=rule,year=year,rate=rate,payout=detail['mature'].sum(),
                         replacement=rec['inv']/(.05*rec['capital']),**{k:rec[k] for k in ['percap','realva','inv','bonds','income','cpi','jobs','max_err']}))
        if rule!='base':assert abs(sum(b['payout'] for b in batch)-target)<1.e-6
        print(rule,'total payout',sum(b['payout'] for b in batch),'min I/D',min(b['replacement'] for b in batch),'end',*[batch[-1][k]/base[-1][k]-1 for k in ('percap','realva','bonds')])
        policy+=batch
    write('schedule',policy)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with np.errstate(all='ignore'):
        payout();delayed()
