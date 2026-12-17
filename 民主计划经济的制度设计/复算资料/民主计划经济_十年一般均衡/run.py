"""Regenerate output tables from scratch. Run from this directory, Python 3.11, numpy, scipy."""
from model import *
import csv, json, time, sys, scipy
from scipy.stats import qmc
from multiprocessing import get_context
def write(name,rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)

def differential(f,z):
    J=np.array([(f(z+s)-f(z-s))/(2.e-6) for s in np.eye(len(z))*1.e-6]).T
    eig=np.linalg.eigvals(SCALE[:,None]*J)
    return min(-2*eig.real/abs(eig)**2),max(abs(1+.6*eig)),max(abs(1+eig)),np.linalg.cond(J)

def iterate(f,initial,kind,tol=1.e-6,limit=4000):
    # Old equilibrium initializes the trial. No initial information about this year's root.
    # α is dimensionless gain. Anderson form using the last 8 secant differences.
    fast=kind=='aa'
    step=.6 if kind in ('slow','aa') else 1.0
    z=initial.copy()
    zs=[];rs=[]; trace=[]
    done='limit'
    for it in range(limit+1):
        F=f(z); norm=np.abs(F).max()
        trace.append(norm)
        if norm<tol:
            done='ok';break
        if not np.isfinite(norm) or norm>5 or abs(z).max()>6:
            done='guard';break
        if it==limit:break
        res=step*SCALE*F
        trial=z+res
        if fast:
            zs=(zs+[z])[-9:]
            rs=(rs+[res])[-9:]
            if len(zs)>1:
                dz=np.diff(zs,axis=0).T;dr=np.diff(rs,axis=0).T
                b=np.linalg.lstsq(dr,res,rcond=1e-10)[0]
                accelerated=trial-(dz+dr)@b
                if max(abs(accelerated-z))<.65 and max(abs(f(accelerated)))<norm*1.15:
                    trial=accelerated
        z=trial
    return dict(method=kind,steps=it,status=done,first=trace[0],last=trace[-1],peak=max(trace)),trace,z

def central():
    rows=[];sectors=[];families=[];trial=[];traces=[];rhos=[]
    init=state(Params())
    row,nxt,r=context(2023,init,Params(),'base')(np.zeros(23),True)
    row['solver']=0
    assert row['max_err']<1e-12 and abs(row['realva']-1300965.7)<.001
    rows.append(row)
    def hook(row,r,st,nxt,f):
        yy=row['year'];cs=row['case']
        idx=dict(case=cs,year=yy)
        rows.append(row)
        if yy>=2026:
            z=nxt['z']
            eta,r06,r1,cond=differential(f,z)
            rhos.append(dict(**idx,critical=eta,rho06=r06,rho1=r1,condition=cond))
            for method in (['slow','fast','aa'] if cs in ['base','joint'] else ['aa']):
                stat,tr,final=iterate(f,st['z'],method)
                trial.append(dict(**idx,**stat,max_log_diff=float(max(abs(final-z)))))
                if cs in ('base','joint') and yy in (2028,2031):
                    for i,err in enumerate(tr):
                        traces.append(dict(**idx,method=method,step=i,residual=err))
        for j,name in enumerate(NAMES):
            a={k:r[k][j] for k in 'p pm u q lab K hd hm gd gm exp rex stockd stockm imports orders rents tax prod pending'.split()}
            sectors.append(dict(**idx,sector=name,**a,invest_d=I_D[j]*row['inv'],invest_m=I_M[j]*row['inv']))
        for j in range(3):
            a={k:r[k][j] for k in 'w ld ls leisure spend net gross disposable oldb mature endow'.split()}
            families.append(dict(**idx,group=j+1,**a))
    for case in ['base','pulse','capital','grid','import','joint','repair','cash','dividend','thrift','fixed','split','no_roll','flatprod']:
        params={'split':Params(gov=1-HC/CB),'no_roll':Params(redeem=0.),'flatprod':Params(prod=0.)}.get(case,Params())
        t=path(case,params,hook)
        print(case, round(t[-1]['percap']/t[1]['percap'],4),round(t[-1]['realva']/t[1]['realva'],4),flush=True)
    for k,data in [('annual',rows),('industries',sectors),('households',families),('iterations',trial),('convergence',traces),('jacobian',rhos)]:
        write(k,data)
    # Multistart test with perturbed initial prices, not a uniqueness proof
    attempts=[]
    rng=np.random.default_rng(20261217)
    def multi(row,r,st,nxt,f):
        if row['year'] not in (2028,2035):return
        for trialid in range(24):
            z0=st['z']+rng.uniform(-.07,.07,23)
            try:
                alt,x,_=solve(f,z0)
                err=max(abs(nxt['z']-x['z']))
                stat='same' if err<1e-7 else 'other'
            except (ArithmeticError,ValueError):
                err=None;stat='fail'
            attempts.append(dict(year=row['year'],case=row['case'],start=trialid,status=stat,distance=err))
    for case in ['base','joint']:path(case,hook=multi)
    write('starts',attempts)
    print('multistart',sum(t['status']=='same' for t in attempts),'/',len(attempts),flush=True)
    print('max closure error',max(x['max_err'] for x in rows),flush=True)
# uniform design box, not a probability law
RANGES=dict(prod=(.005,.035),jobs=(-.013,-.002),pop=(-.006,-.001),service=(.005,.025),export=(.005,.035),elas=(.9,2.5),delta=(.035,.07),gain=(0.,2.5),adjust=(.3,.9),redeem=(0.,.12),time=(1.35,1.95),gov=(.36,.74),shift=(-.06,.08))
def scanone(item):
    i,values=item
    par=Params(**values)
    out=dict(draw=i,**values);summary={}
    cap={}; rad={}
    def record(row,r,st,nxt,f):
        cap[row['case'],row['year']]=r['K'].copy()
        if row['year']==2028 and row['case'] in ('base','joint'):
            rad[row['case']]=differential(f,nxt['z'])
    try:
        h=path('base',par,record)
        u=path('pulse',par,record)
        v=path('joint',par,record)
        rec=path('repair',par,record)
        worst_err=max(row['max_err'] for row in h+u+v+rec)
        gap=[max(abs(cap['pulse',y]/cap['base',y]-1)) for y in range(2033,2036)]
        va=[abs(u[k]['realva']/h[k]['realva']-1) for k in [-3,-2,-1]]
        c=[h[i]['percap']/h[1]['percap'] for i in range(2,12)]
        # floor vs the simulated 2025 per-capita household consumption, variable prices excluded
        loss=[1-v[i]['percap']/h[i]['percap'] for i in range(4,12)]
        summary.update(status='ok',gdp_growth=(h[-1]['realva']/h[1]['realva'])**.1-1,c_growth=c[-1]**.1-1,
          consumption_floor=min(c),meets25=int(all(r>=1.025**(k+1) for k,r in enumerate(c))),
          kdev=max(gap),vadev=max(va),pulse09=int(max(gap+va)<=.009),pulse05=int(max(gap+va)<=.005),
          peak_loss=max(loss),end_loss=loss[-1],shock_floor=min(row['percap']/h[1]['percap'] for row in v[2:]),
          shock_growth=(v[-1]['percap']/h[1]['percap'])**.1-1,worst_err=worst_err,
          bonds_ratio=h[-1]['bonds']/h[-1]['income'],fallback=max(row['solver'] for row in h+u+v+rec),
          min_price=min(r['cpi'] for r in h+v),max_price=max(r['cpi'] for r in h+v),
          rho_base=rad['base'][1],rho_joint=rad['joint'][1],rho_fast=rad['base'][2],
          repair_vs_joint=rec[-1]['realva']/v[-1]['realva']-1,
          repair_cons=rec[-1]['percap']/v[-1]['percap']-1,
          repair_peakk=max(abs(cap['repair',2035]/cap['base',2035]-1)),
          joint_peakk=max(abs(cap['joint',2035]/cap['base',2035]-1)))
    except (ValueError,ArithmeticError,FloatingPointError) as exc:
        summary=dict(status='failed '+str(exc))
    return dict(**out,**summary)
def scan(n=512):
    grid=qmc.Sobol(len(RANGES),scramble=True,seed=20261217).random_base2(int(np.log2(n)))
    items=[(i,{k:a+(b-a)*t for (k,(a,b)),t in zip(RANGES.items(),v)}) for i,v in enumerate(grid)]
    if '--parallel' in sys.argv:
        with get_context('spawn').Pool(5) as pool:
            data=list(pool.imap(scanone,items,chunksize=5))
    else:
        data=[]
        for item in items:
            data.append(scanone(item))
            if len(data)%64==0:print('sets',len(data),flush=True)
    data.sort(key=lambda r:r['status']!='ok')
    write('sensitivity',data)
    print('solved',sum(d['status']=='ok' for d in data),len(data))
    (OUT/'settings.json').write_text(json.dumps(dict(params=vars(Params()),ranges=RANGES,seed=20261217,n=n,python=sys.version,numpy=np.__version__,scipy=scipy.__version__),ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    now=time.time()
    if '--sensitivity-only' not in sys.argv:central()
    if '--central-only' not in sys.argv:scan()
    print('elapsed',round(time.time()-now,2))
