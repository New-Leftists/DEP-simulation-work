"""Reproduce every displayed number. No internet or personal data required."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
from model import *
from scipy.stats import qmc, spearmanr
import sys, platform, scipy, time

SEED=202312
N=4096
HEAD='VA指数 人均消费篮子指数 固投指数 出口指数 消费达成 投资达成 出口达成 基期保障 最低达成 期初资本比基期VA 加权利用率 劳动使用率 电力使用率 净出口比基期VA 最大要求比 瓶颈编号 扩张额比基期固投 提案偏离度 折旧比基期固投 投产比基期固投 赞成票 已调整比基期固投 最小部门产出比 人口指数 人均消费目标 固投目标 出口目标 老年占比 固投目标份额 所需就业万人 所需用电亿千瓦时 进口亿元 总产出亿元 消费亿元 固投亿元 农业VA指数 工业建筑VA指数 服务VA指数'.split()
SHOCKS={'none':'无额外冲击','capital':'两部门资本受损','trade':'关键进口收紧','grid':'可用电量下降','joint':'三重冲击','tail':'极端联合断供'}
def draws():
    sobol=qmc.Sobol(d=len(PAR),scramble=True,seed=SEED)
    u=sobol.random_base2(int(np.log2(N)))
    p={k:(np.floor(u[:,j]*3)+1 if k=='lag' else lo+(hi-lo)*u[:,j]) for j,(k,(_,lo,hi,_)) in enumerate(PAR.items())}
    dump_csv('draws.csv',['draw',*PAR],zip(np.arange(N),*p.values()))
    return p

def recovery(q,ref):
    # First of three years from 2031 onward within 2% of unshocked value added.
    close=abs(q[:,5:,0]/ref[:,5:,0]-1)<=.02
    good=close[:,:-2]&close[:,1:-1]&close[:,2:]
    return np.where(good.any(1),good.argmax(1),-1)
def rows_as_records(a):
    return np.round(a,7).tolist()

def center():
    annual=[]
    sectors=[]
    cent={}
    for rule in RULES:
        cent[rule]={}
        for shock in SHOCKS:
            r,err,sector=run(params(),rule,shock,trace=True,sector_trace=True)
            assert r.shape==(1,10,len(HEAD))
            for t,y in enumerate(r[0]):
                annual.append([rule,shock,t+2026,*y])
            sectors.extend(sector)
            cent[rule][shock]=rows_as_records(r[0])
    dump_csv('annual.csv',['rule','shock','年份',*HEAD],annual)
    dump_csv('sectors.csv',['rule','shock','年份','产品部门','产出','计划所需','可用能力','期初资本','当年投资目的地','当年末投产','社会份额提案','进口总额'],sectors)
    return cent

def evaluate(draw,rule,**opts):
    summary=[]
    error=np.zeros(6)
    for start in range(0,N,512):
        p={key:v[start:start+512] for key,v in draw.items()}
        z,e,k=run(p,rule,states='capital',**opts)
        pulse=np.zeros(20)
        pulse[[8,10]]=-.01
        small,e1,k1=run(p,rule,pulse=pulse,states='capital',**opts)
        joint,e2,_=run(p,rule,'joint',**opts)
        error=np.maximum.reduce([error,e,e1,e2])
        assert np.allclose(z[:,:2],joint[:,:2]) and np.allclose(small[:,:2],z[:,:2])
        dev=np.max(abs(k1/k-1),axis=2)
        assert np.allclose(dev[:,2],.01)
        tail=np.maximum(dev[:,7:].max(1),abs(small[:,7:,0]/z[:,7:,0]-1).max(1))
        f=z[:,:,8]
        lowest=f.min(1)
        gl=z[:,:,7].min(1)
        tv=np.max(abs(np.diff(f[:,-3:],axis=1)),axis=1)
        stable=(tail<=.009)&(tv<=.02)
        ok=lowest>=.95
        first=np.argmax(f<.95,axis=1)
        firstlim=z[np.arange(len(z)),first,15].astype(int)
        # Failure count compares years even when the stressed path cannot regain the baseline.
        ratio=joint[:,:,0]/z[:,:,0]
        vals=[lowest,f.mean(1),gl,ok,stable,ok&stable,tail,tv,np.where(ok,-1,first+2026),
              np.where(ok,-1,firstlim),f[:,-1],z[:,-1,0],z[:,-1,1],z[:,-1,9]/z[:,-1,0],
              z[:,:,4].min(1),z[:,:,5].min(1),z[:,:,6].min(1),np.mean(z[:,:,20]>=(16 if opts.get('ablation')=='veto' else 12),axis=1),
              joint[:,:,8].min(1),joint[:,:,7].min(1),1-ratio[:,2:5].min(1),
              recovery(joint,z),np.mean(f>=.95,axis=1),np.sum(ratio[:,2:]-1,axis=1)/8,
              joint[:,5:,8].min(1),dev[:,3:].max(1),z[:,2,8],z[:,4,8]]
        summary.append(np.stack(vals,axis=1))
    return np.concatenate(summary),error

SCAN='min_fill mean_fill floor_min F95 S F95_and_S late_deviation tail_change first_failure first_limit last_fill VA10 C10 KVA10 min_C min_I min_X pass_year_share joint_min_fill joint_floor_min relative_peak_loss recover_lag share_good mean_VA_delta8 min_post_shock_fill max_Kdev_after1 fill2028 fill2030'.split()
def quant(a):
    return np.quantile(a,[.1,.5,.9]).tolist()
def reduce_stats(arr):
    m={}
    for rule,x in arr.items():
        recovery_lag=x[:,21]
        finite=recovery_lag[recovery_lag>=0]
        m[rule]=dict(rate=[np.mean(x[:,0]>=cut) for cut in (.9,.95,.99,.9999999)],
            n=[int(np.sum(x[:,j])) for j in [3,4,5]],
            altS=[np.mean((x[:,6]<=cut)&(x[:,7]<=.02)) for cut in [.0075,.009,.01]],
            smooth=np.mean(x[:,7]<=.02),small=np.mean(x[:,6]<=.009),beforeSmall=np.mean(x[:,25]>.01+1e-10),
            basefloor=np.mean(x[:,2]>=.99),mean=x[:,1].mean(),median=quant(x[:,0]),
            by_use=[np.mean(x[:,j]>=.95) for j in [14,15,16]],stable_fail=np.mean((x[:,4]==1)&(x[:,3]==0)),
            avgpass=np.mean(x[:,1]>=.95),often=np.mean(x[:,22]>=.95),vote=x[:,17].mean(),
            shockpass=np.mean(x[:,18]>=.95),shockfloor=np.mean(x[:,19]>=.99),
            peak=quant(x[:,20]),rec_rate=np.mean(recovery_lag>=0),rec_lag=quant(finite) if len(finite) else [],
            rec0=np.mean(recovery_lag==0),after=np.mean(x[:,24]>=.95),
            failures=[(LIMITS[int(j)],int((x[:,9]==j).sum())) for j in np.unique(x[x[:,9]>=0,9])],
            stable_quant=quant(x[:,6]),failyear=quant(x[x[:,8]>0,8]),KVA=quant(x[:,13]))
    return m
def paired(arr):
    ref=arr['plan']
    out={}
    for rule,x in arr.items():
        delta=ref[:,1]-x[:,1]
        out[rule]=dict(win=int(np.sum(delta>.001)),lose=int(np.sum(delta<-.001)),
                   diff=delta.mean(),prefer=int(np.sum(ref[:,3]>x[:,3])),
                   lost=int(np.sum(ref[:,3]<x[:,3])),diffq=quant(delta))
    return out
def sensitivity(draw,z):
    out={}
    names=['mean_fill','F95','late_dev']
    for k,param in draw.items():
        lo,hi=np.quantile(param,[.25,.75])
        rho=[float(spearmanr(param,z[:,j]).statistic) for j in [1,3,6]]
        out[k]=dict(rho=rho,q=[lo,hi],low=float(z[param<=lo,3].mean()),high=float(z[param>=hi,3].mean()))
    return out
def details():
    # On a fixed path, perturb every sector in both directions. Relative finite-difference map K2028 -> Kt.
    result={}
    table=[]
    for rule in RULES:
        for eps in [1e-4,.01]:
            impulses=np.vstack([np.zeros(20),eps*np.eye(20),-eps*np.eye(20)])
            b,e,k=run(params(len(impulses)),rule,states='capital',pulse=impulses)
            krel=k/k[0]-1
            j=(krel[1:21]-krel[21:])/(2*eps)
            gains=np.linalg.svd(j.transpose(1,0,2),compute_uv=False)[:,0]
            unilateral=np.max(np.linalg.norm(krel[1:],axis=2),axis=0)/eps
            switches=(b[1:,:,20]>=12)!=(b[0,:,20]>=12)
            result[rule+str(eps)]=[gains[-1],gains[7],gains[2:].max(),unilateral[-1],int(switches.any(1).sum())]
            for t in range(2,10):
                table.append([rule,eps,2026+t,gains[t],unilateral[t],switches[:,t].sum()])
    dump_csv('perturbations.csv',['rule','eps','year','central_difference_gain','max_axis_gain','vote_flips'],table)
    return result
def robustness(draw):
    # A new scrambling checks design sensitivity. It does not produce observed counterfactuals.
    u=qmc.Sobol(d=len(PAR),scramble=True,seed=202624).random_base2(12)
    test={k:(np.floor(u[:,j]*3)+1 if k=='lag' else lo+(hi-lo)*u[:,j]) for j,(k,(_,lo,hi,_)) in enumerate(PAR.items())}
    dump_csv('second_draws.csv',['draw',*PAR],zip(np.arange(N),*test.values()))
    data={}
    store=[]
    for label,kw in [('逐年表决',dict(mandate=0)),('授权50%',dict(mandate=.50)),
                     ('授权80%',dict(mandate=.80)),('全额按规则',dict(mandate=1.)),
                     ('授权80%且需16票',dict(mandate=.80,ablation='veto'))]:
        a,err=evaluate(test,'band',**kw)
        data[label]=reduce_stats({'r':a})['r']
        store.extend([[label,i,*r] for i,r in enumerate(a)])
        print(label,data[label]['n'],flush=True)
    dump_csv('second_scan.csv',['rule','draw',*SCAN],store)
    # Full rerun under a ramped input-coefficient shift and the same shock schedule.
    alt={}
    for s in [0,.10,.25]:
        z,_,_=run(params(),'plan','joint',substitution=s,trace=True)
        base,_,_=run(params(),'plan',substitution=s,trace=True)
        alt[str(s)]=[z[0,2:5,8].min(),(1-z[0,2:5,0]/base[0,2:5,0]).max(),
                     base[0,:,8].min(),base[0,-1,0],z[0,2,31]]
    boundary=[]
    for ratio in [.45,.35,.30,.25,.20,.15,.10]:
        z,_,_=run(params(),'plan','tail',tail_factor=ratio)
        boundary.append([ratio,z[0,:,7].min(),z[0,:,8].min(),z[0,2,0]])
    # 2D section of the domain. All other parameters held at central settings.
    goal,prod=np.meshgrid(np.arange(.0125,.04001,.00125),np.arange(.0175,.04501,.00125))
    p=params(goal.size)
    p.update(goal=goal.ravel(),prod=prod.ravel())
    grid,_,_=run(p,'plan')
    heat=dict(x=goal[0].tolist(),y=prod[:,0].tolist(),
              z=grid[:,:,8].min(1).reshape(goal.shape).tolist())
    dump_csv('grid.csv',['人均目标','劳动生产率','最低达成率'],zip(goal.ravel(),prod.ravel(),grid[:,:,8].min(1)))
    # Hold the productivity and demand vector fixed, change one policy or friction at a time.
    scenarios={}
    for title,override,opt in [('原设定',{},{}),('放慢目标',{'goal':.0175},{}),('加快目标',{'goal':.0325},{}),
                              ('推迟投产',{'lag':3},{}),('劳动生产率偏低',{'prod':.022},{}),
                              ('偏报设备需求',{'bias':.10},{}),('更高表决门槛',{},dict(ablation='veto')),
                              ('冻结老龄加项',{},dict(ablation='no_age')),('降低响应',{'gain':2},{}),
                              ('提高响应',{'gain':9},{}),('社会份额51%',{'public':.51},{}),
                              ('社会份额90%',{'public':.9},{})]:
        q={**draw,**{k:np.full(N,v) for k,v in override.items()}}
        z,_,_=run(q,'plan',**opt)
        scenarios[title]=[np.mean(z[:,:,8].min(1)>=.95),np.mean(z[:,:,8]),np.mean(z[:,-1,1]),np.mean(z[:,:,20]>=(16 if opt.get('ablation')=='veto' else 12))]
    return dict(second=data,substitution=alt,tail=boundary,grid=heat,policy=scenarios)

def main():
    t=time.time()
    results={'audit':audit(),'meta':dict(N=N,seed=SEED,params=PAR,rules=RULES,shocks=SHOCKS,head=HEAD,limits=LIMITS,scan=SCAN,
                versions=[platform.python_version(),np.__version__,scipy.__version__])}
    results['central']=center()
    results['warm']=run(params(),trace=True,warmup=True)[0][0,:2,:].tolist()
    draw=draws()
    arrays={}
    for rule in RULES:
        arrays[rule],err=evaluate(draw,rule)
        print(rule,'F,S,both',arrays[rule][:,3:6].mean(0),'sec',round(time.time()-t,2),flush=True)
        results.setdefault('errors',{})[rule]=err.tolist()
    results['stats']=reduce_stats(arrays)
    results['paired']=paired(arrays)
    results['sensitivity']=sensitivity(draw,arrays['plan'])
    results['gains']=details()
    dump_csv('scan.csv',['rule','draw',*SCAN],([rule,i,*row] for rule,x in arrays.items() for i,row in enumerate(x)))
    results['robust']=robustness(draw)
    (OUT/'summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')
    print('ok',round(time.time()-t,2))
if __name__=='__main__': main()

