"""Recursive general equilibrium, 20 industries, 3 labour pools. 2023 = 1.
Amounts in 100 million yuan; labour in 10,000 annual job equivalents.
No file writes on import. Each call of path() starts from the same base.
"""
from pathlib import Path
from dataclasses import dataclass
import os
for env in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[env]='1'
import numpy as np
from scipy.optimize import root,least_squares
P=Path(__file__).resolve().parent
OUT=P/'results'
NAMES='农林牧渔 采矿 食品烟草 纺织服装 木材家具印刷 炼油化工 非金属矿物 金属材料 机械电子 其他制造 电热气水 建筑 批零 交通仓储 住宿餐饮 信息软件 金融 房地产 商务服务 其他服务'.split()
d,m,v=[np.loadtxt(P/'data'/(s+'.txt')) for s in ('domestic','imports','value_added')]
d,m=d[:20],m[:20]
X=d[:,:20].sum(1)+d[:,21:25].sum(1)
A=d[:,:20]/X; AM=m[:,:20]/X
LEO=np.linalg.inv(np.eye(20)-A)
VA=X-d[:,:20].sum(0)-m[:,:20].sum(0)
W,TAX,DEP=v[:3,:20]
RK=VA-W-TAX
tau=TAX/X
beta=W/(W+RK); alpha=1-beta
cost=(W+RK)/X
PRICE=np.linalg.inv(np.diag(1-tau)-A.T)
GID=np.repeat([0,1,2],[1,11,8])
G=np.eye(3)[GID].T
JOBS=np.array([16882.,21520.,35639.])
WAGE=(G@W)/JOBS
LAB=W/WAGE[GID]
WEIGHT=JOBS/JOBS.sum()
IB=(d[:,22]+m[:,22]).sum()
NX=d[:,24].sum()-m[:,:20].sum()-m[:,21:24].sum()
CB=(d[:,21]+m[:,21]).sum()
HC=CB*512121/(512121+222474)
S0=274770.1/786890.6
D0=HC/(1-S0)-W.sum()
R0=(TAX+RK).sum()
DIV0=D0/R0
I_D=d[:,22]/IB
I_M=m[:,22]/IB
SCALE=np.r_[np.minimum(alpha/beta,1),JOBS/(G@(LAB/alpha))]
assert np.min(alpha)>0 and np.max(abs(RK-DEP-v[3,:20]))<0.41
@dataclass(frozen=True)
class Params:
    prod:float=.02       # labour augmenting, annual
    jobs:float=-.007
    pop:float=-.0035
    service:float=.015
    export:float=.02
    elas:float=1.6
    delta:float=.05
    gain:float=1.0
    adjust:float=.65*.8
    redeem:float=.05
    time:float=1.6
    gov:float=.70
    stocks:float=1/12
    shift:float=0.0

def state(par):
    return dict(K=DEP/par.delta,Q=X.copy(),stockQ=X.copy(),B=np.zeros(3),pending=IB*DEP/DEP.sum(),z=np.zeros(23))

def context(year,st,par,case,*,floor=None,payout=None,extra=0.,limit=None,strength=1.):
    t=year-2023; post=year>=2026
    pop=([140967,140828,140489][t] if t<=2 else 140489*(1+par.pop)**(t-2))/140967
    jobs=([74041,73439,72504][t] if t<=2 else 72504*(1+par.jobs)**(t-2))/74041
    Aprod=np.full(20,(1+par.prod)**t)
    pm=np.ones(20)
    K=st['K'].copy()
    if year==2028 and case in ['pulse','joint','capital','repair']:
        K[[8,10]]*=.99 if case=='pulse' else 1-.24*strength
    if 2028<=year<=2029 and case in ['joint','grid','repair']:
        Aprod[10]*=(.82 if strength==1 else 1-.18*strength)**(1/beta[10])
    if 2028<=year<=2030 and case in ['joint','import','repair']:
        pm[[1,8]]=[1+.28*strength,1+.35*strength]
    gov=np.full(20,(CB-HC-par.gov*(d[19,21]+m[19,21]))/(CB-d[19,21]-m[19,21]))
    gov[-1]=par.gov
    assert np.all((gov>=0)&(gov<=1))
    cd,cm=d[:,21]*(1-gov),m[:,21]*(1-gov)
    share=(cd+cm)/HC
    gd,gm=d[:,21]*gov*pop*(1+par.service)**t,m[:,21]*gov*pop*(1+par.service)**t
    stockd,stockm=(d[:,23],m[:,23]) if t==0 else (par.stocks*A@(st['Q']-st['stockQ']),par.stocks*AM@(st['Q']-st['stockQ']))
    a=K/(DEP/par.delta)
    divrate=DIV0+((.10 if case=='dividend' else 0)+par.shift if post else 0)+extra
    sav=S0+(.05 if post and case=='thrift' else 0.)
    mult=par.time
    leisure0=(mult-1)*JOBS
    sharef=WAGE*leisure0/(WAGE*(JOBS*mult)+D0*WEIGHT)
    endow=JOBS*jobs*mult
    mature=st['B']*(.30 if case=='cash' and year==2032 else par.redeem) if payout is None else payout
    maxlab=endow*min(1.,limit/mult) if limit is not None else endow
    if floor is not None:
        inds=np.array([0,2,10])
        minmix=floor/(cd+cm)[inds]
        sw=share[inds]
    xf=(1+par.export)**t
    target=NX*xf
    # All levels are relative to 2023. Prices of foreign goods are the numeraire.
    def evaluate(z,full=False,fx=False):
        u=np.exp(z[:20]); w=np.exp(z[20:])
        p=PRICE@(cost*u+AM.T@pm)
        r=Aprod*u/w[GID]
        q=X*a*r**(beta/alpha)
        lab=LAB*a*r**(1/alpha)/Aprod
        ld=G@lab
        rents=alpha*cost*u*q
        tax=tau*p*q
        R=rents.sum()+tax.sum()
        dividend=R*divrate
        wage=WAGE*w
        wealth=wage*endow+dividend*WEIGHT+mature
        leisure=np.minimum(sharef*wealth/wage,endow)
        ls=np.minimum(endow-leisure,maxlab)
        leisure=endow-ls
        disposable=ls*wage+WEIGHT*dividend
        gross=sav*(disposable+mature)
        net=gross-mature
        spend=disposable-net
        # CD across groups of goods; fixed proportions of imported and domestic units inside each.
        bill=p*cd+pm*cm
        required_ok=True
        if floor is None:
            multc=np.divide(spend.sum()*share,bill,out=np.zeros(20),where=bill>0)
        else:
            # CD within the consumption envelope subject to three quantity floors by group.
            # Bind violated items, redistribute the remaining budget among free categories.
            lower=minmix*bill[inds]
            active=spend[:,None]*sw<lower
            required_ok=(lower.sum(1)<spend).all()
            money=spend
            if active.any() and required_ok:
                for _ in range(3):
                    money=(spend-(active*lower).sum(1))/(1-(active*sw).sum(1))
                    newer=money[:,None]*sw<lower-1e-12
                    if not (newer & ~active).any():break
                    active|=newer
            bills=money.sum()*share
            if required_ok:
                bills[inds]+=np.maximum(0.,lower-money[:,None]*sw).sum(0)
            multc=np.divide(bills,bill,out=np.zeros(20),where=bill>0)
        hd,hm=cd*multc,cm*multc
        public=p@gd+pm@gm
        stocks=p@stockd+pm@stockm
        pi=p@I_D+pm@I_M
        investment=(R-dividend+net.sum()-public-stocks-target)/pi
        exp=d[:,24]*xf*p**(-par.elas)
        rex=m[:,24]*xf
        final=hd+gd+stockd+exp+I_D*investment
        needed=LEO@final
        if not full:
            F=np.r_[np.log(np.maximum(needed,1e-10)/q),np.log(ld/np.maximum(ls,1e-10))]
            if fx:
                # Swap one redundant equation for the foreign-currency balance.
                required=pm@(AM@q+hm+gm+stockm+I_M*investment)+target
                F[19]=np.log((p@exp)/max(required,1.e-6))
            return F
        imports=AM@q+hm+gm+stockm+I_M*investment+rex
        priceidx=np.exp(share@np.log(np.divide(bill,cd+cm,out=np.ones(20),where=share>0)))
        caploss=K*par.delta
        base=K/K.sum()
        # Only net expansion gets a sectoral return tilt; the queue fixes a 2-year installation lag.
        rent_ratio=(rents/K)/(RK/(DEP/par.delta))
        proposal=base*np.clip(rent_ratio,.4,2.5)**par.gain
        mix=par.adjust if case!='fixed' or not post else 0.
        weights=(1-mix)*base+mix*proposal/proposal.sum()
        orders=caploss+(investment-caploss.sum())*weights if investment>=caploss.sum() else investment*base
        dedicated=np.zeros(20)
        if case=='repair' and year==2028:
            loss=st['K']-K
            dedicated=loss*min(1.,max(0.,investment-caploss.sum())/loss.sum())
            orders+=dedicated-dedicated.sum()*weights
        # Real output is base-price value added. Re-export cancels on both sides.
        realva=VA/X@q
        check={
          'goods':abs((A@q+final-q)/q).max(),
          'labour':abs((ld-ls)/ls).max(),
          'firms':abs((p*q-(A.T@p+AM.T@pm)*q-tax-rents-wage[GID]*lab)/(p*q)).max(),
          'house':abs(disposable-spend-net).max()/HC,
          'public':abs(R+net.sum()-dividend-public-stocks-pi*investment-target)/VA.sum(),
          'forex':abs(p@exp+pm@rex-pm@imports-target)/(pm@imports),
          'gdp':abs((p@q-p@(A@q)-pm@(AM@q))-(spend.sum()+public+pi*investment+stocks+target))/VA.sum(),
          'real':abs(realva-((hd+hm+gd+gm+stockd+stockm+exp+rex-imports).sum()+investment))/VA.sum()}
        ok=investment>0 and min(orders)>0 and min(ls)>0 and min(needed)>0 and min(imports)>=0 and dividend>=0 and min(p)>0
        result=dict(year=year,case=case,realva=realva,cons=(hd+hm).sum(),percap=(hd+hm).sum()/HC/pop,
          cpi=priceidx,realspend=spend.sum()/priceidx/HC/pop,cons_nom=spend.sum(),gov=(gd+gm).sum(),gov_nom=public,inv=investment,inv_nom=investment*pi,inv_price=pi,
          dedicated=dedicated.sum(),dividend=dividend,div_rate=divrate,net_save=net.sum(),bonds=(st['B']+net).sum(),
          save_rate=net.sum()/disposable.sum(),income=disposable.sum(),jobs=ls.sum(),endow=endow.sum(),leisure=leisure.sum(),
          wagebill=wage@ls,capital=K.sum(),rent=rents.sum(),tax=tax.sum(),exports=p@exp+pm@rex,imports=pm@imports,nx=target,
          stock_change=stocks,elec_price=p[10],machine_price=p[8],max_err=max(check.values()),**{'err_'+key:val for key,val in check.items()})
        nxt=dict(K=K-caploss+st['pending'],Q=q,stockQ=st['Q'],B=st['B']+net,pending=orders,z=z)
        hh=(spend[:,None] if floor is None else money[:,None])*share
        if floor is not None and required_ok:hh[:,inds]=np.maximum(hh[:,inds],lower)
        hhq=hh*np.divide(cd+cm,bill,out=np.zeros(20),where=bill>0)
        return result,nxt,dict(hhq=hhq,affordable=required_ok,cap=maxlab,p=p,pm=pm,u=u,q=q,w=w,lab=lab,K=K,ld=ld,ls=ls,leisure=leisure,spend=spend,
          hd=hd,hm=hm,gd=gd,gm=gm,exp=exp,rex=rex,stockd=stockd,stockm=stockm,imports=imports,
          net=net,gross=gross,disposable=disposable,orders=orders,rents=rents,tax=tax,prod=Aprod,
          kprev=st['K'],pending=st['pending'],oldb=st['B'],mature=mature,endow=endow,needed=needed,ok=ok)
    return evaluate

def solve(evaluate,z):
    anchored=lambda zz:evaluate(zz,fx=True)
    with np.errstate(all='ignore'):
        for mode in [0,1,2,3,4]:
            if mode==0:x=root(evaluate,z,method='hybr',options={'xtol':2.e-11}).x
            elif mode==1:x=root(anchored,z,method='hybr',options={'xtol':2.e-11}).x
            else:
                guess=np.clip(z+[0,-1.,1.][mode-2],-8.,8.)
                x=least_squares(anchored,guess,bounds=(-9.,9.),xtol=2e-12,ftol=2e-12,gtol=2e-12,max_nfev=180).x
            if not np.isfinite(x).all() or max(abs(x))>9:continue
            result,nxt,r=evaluate(x,True)
            if r['ok'] and result['max_err']<1e-7 and max(abs(evaluate(x)))<1e-8:
                result['solver']=mode
                return result,nxt,r
    row,_,_=evaluate(z,True)
    raise ArithmeticError((row['case'],row['year'],'no validated root'))

def path(case='base',par=Params(),hook=None):
    st=state(par)
    history=[]
    for year in range(2024,2036):
        evaluate=context(year,st,par,case)
        row,nxt,r=solve(evaluate,st['z'])
        if hook is not None: hook(row,r,st,nxt,evaluate)
        history.append(row)
        st=nxt
    return history
