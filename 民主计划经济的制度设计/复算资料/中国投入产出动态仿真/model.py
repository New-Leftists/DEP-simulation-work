"""20-sector China experiment. 2023 yuan (100 million). Batch dimension = parameter draws."""
from pathlib import Path
import csv, json, hashlib
import numpy as np
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
OUT=ROOT/'results'
OUT.mkdir(exist_ok=True)
SECT='农林牧渔 采矿 食品烟草 纺织服装 木材家具印刷 炼油化工 非金属矿物 金属材料 机械电子 其他制造 电热气水 建筑 批零 交通仓储 住宿餐饮 信息软件 金融 房地产 商务服务 其他服务'.split()
LIMITS=SECT+['劳动','电力','采矿品进口','机械电子进口','出口市场与外汇']
RULES={'fixed':'固定份额','raw':'等基数利用率³','cube':'规模修正利用率³','auto':'仅缺口反馈','plan':'逐年整案表决','band':'事前授权八成'}
def dump_csv(name,header,rows):
    with open(OUT/name,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
def load():
    d,m,v=[np.loadtxt(DATA/(s+'.txt')) for s in ('domestic','imports','value_added')]
    assert d.shape==m.shape==(21,27) and v.shape==(6,21)
    x=v[-1,:20]
    errors={}
    def check(key,a):
        errors[key]=float(abs(a).max())
    for name,z in [('国产',d),('进口',m)]:
        check(name+'中间行',z[:20,:20].sum(1)-z[:20,20])
        check(name+'最终行',z[:20,21:25].sum(1)-z[:20,25])
        check(name+'产品平衡',z[:20,20]+z[:20,25]-z[:20,26])
        check(name+'列',z[:20,:26].sum(0)-z[20,:26])
    check('增加值列',v[:4].sum(0)-v[4])
    check('底部行',v[:,:20].sum(1)-v[:,20])
    check('总投入',(d[:20,:20]+m[:20,:20]).sum(0)+v[4,:20]-x)
    check('产出',d[:20,-1]-x)
    assert max(errors.values())<=.40001, errors
    return d,m,v,errors
D,M,V,AUDIT=load()
X=V[5,:20]
DEP=V[2,:20]
VA=V[4,:20]
BVA=VA.sum()
A=D[:20,:20]/X
AM=M[:20,:20]/X
L=np.linalg.inv(np.eye(20)-A)
BASEC,BASEI,INV,BASEE=(D[20]+M[20])[21:25]
# Basket columns: base final consumption, extra other-services consumption, GFCF, exports.
def basket(z):
    b=z[:20,[21,21,22,24]].copy()
    b[:-1,1]=0
    return b
FD,FM=basket(D),basket(M)
H=L@FD
MU=AM@H+FM
COST=MU.sum(0)
VALUE=VA/X@H
OTHER=(FD+FM)[:,1].sum()
V3=np.zeros((3,20))
lab=np.zeros(20)
power=np.zeros(20)
for j,(sl,emp,energy) in enumerate([(slice(0,1),16882,1278),(slice(1,12),21520,60745),(slice(12,20),35639,16694)]):
    V3[j,sl]=VA[sl]/X[sl]
    lab[sl]=emp*V[0,sl]/V[0,sl].sum()
    proxy=D[10,sl]+M[10,sl]
    power[sl]=energy*proxy/proxy.sum()
# Rows measure departmental outputs, employment, power, mining and equipment imports, exports.
R=np.vstack([H,lab/X@H,power/X@H+np.array([13524,0,0,0]),MU[[1,8]],np.array([0,0,0,1])])
FX=COST[:3]/(BASEE-COST[3])
# Every domestic final use includes just enough exports to pay its direct + indirect imports.
PAID=R[:,:3]+np.outer(R[:,3],FX)
U0=np.full(20,.86)
U0[1:11]=.751
W=DEP/DEP.sum()
PUBLIC=H[:,0]/(H[:,0]+H[:,2]+H[:,3])
PUBLIC=PUBLIC-(W@PUBLIC)
def audit():
    x=L@D[:20,21:25].sum(1)
    imp=AM@x+M[:20,21:25].sum(1)
    raw=BASEC+BASEI+INV+BASEE-M[20,26]
    sha=hashlib.sha256((DATA/'C03-23.jpg').read_bytes()).hexdigest()
    assert sha=='59065013c5b2023d344560e4f6db1c788fba2796cd5067e1869ed317a28ecc91'
    assert np.max(abs(x-X))<1 and np.max(abs(imp-M[:20,26]))<1
    out=dict(io_va=BVA,io_exp=raw,official=1294272,sha256=sha,
             rho=max(abs(np.linalg.eigvals(A))),multiplier=L.sum(0).tolist(),
             condition=np.linalg.cond(np.eye(20)-A),max_output_error=max(abs(x-X)),
             max_import_error=max(abs(imp-M[:20,26])),rounding=AUDIT,
             gfcf=BASEI,consumption=BASEC,inventories=INV,exports=BASEE,imports=M[20,26],
             basket_imports=COST.tolist(),k_ratio=DEP.sum()/.05/BVA)
    dump_csv('accounts.csv',['部门','总产出','增加值','固定资产折旧','就业代理万人','用电代理亿千瓦时','复原产出','实际进口','复原进口','国产产出乘数','基期利用率假设'],
             zip(SECT,X,VA,DEP,lab,power,x,M[:20,26],imp,L.sum(0),U0))
    for filename,mat in [('A_domestic',A),('A_import',AM),('Leontief',L)]:
        dump_csv(filename+'.csv',['投入行/产出列']+SECT,([s,*r] for s,r in zip(SECT,mat)))
    (OUT/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    return out

# These ranges are experimental, not posterior distributions.
# Industry x region quantities unavailable. Vary only interpretable aggregate levers.
PAR={
 'goal':(.025,.014,.036,'人均消费年增目标'),
 'prod':(.030,.019,.043,'劳动生产率年增'),
 'jobs':(-.007,-.012,-.003,'可用就业年变动'),
 'pop':(-.0035,-.007,-.001,'人口年变动'),
 'share':(.32,.26,.38,'长期固定投资份额'),
 'alpha':(.60,.43,.77,'资本弹性'),
 'tech':(.006,.001,.012,'产能技术年增'),
 'delta':(.05,.035,.075,'年折旧率'),
 'lag':(2,1,3,'投产时滞年'),
 'elec':(.018,.008,.028,'电量上限年增'),
 'eff':(.007,.002,.013,'用电效率年增'),
 'trade':(.021,.011,.031,'外贸容量年增'),
 'public':(.65,.51,.90,'净扩张中的社会份额'),
 'gain':(5.,1.,10.,'缺口响应强度'),
 'bias':(0.,-.10,.10,'设备需求申报偏差'),
 'damage':(.24,.12,.38,'资本损失比例')}
def params(n=1,**kwargs):
    p={k:np.full(n,float(v[0])) for k,v in PAR.items()}
    for k,v in kwargs.items():
        if k not in PAR: raise ValueError(k)
        p[k][:]=v
    return p
GROUP=np.array([lab,H[:,0],np.ones(20),DEP])
GROUP/=GROUP.sum(1,keepdims=True)
THRESHOLD=np.array([0,.00025,.0005,.001,.002])
def share_allocation(rule,need,actual,cap,base,gain,bias,prev):
    # Utilization and need use current information only. Actual utilization is censored at 1.
    if rule=='fixed': return base
    if rule in ('raw','cube'):
        z=(np.minimum(actual/cap,.8)**3+.05)
        if rule=='cube': z=z*base
    elif rule in ('plan','auto','band'):
        # An uncensored proposal-minus-capacity signal, with a persistent reporting bias in the equipment sector.
        pressure=need/cap
        pressure[:,8]*=1+bias
        signal=pressure/U0-1
        signal-=np.sum(signal*base,axis=1,keepdims=True)
        weights=np.exp(np.clip(gain[:,None]*signal,-3,3)+.25*PUBLIC)
        z=base*weights
    else: raise ValueError(rule)
    target=z/z.sum(1,keepdims=True)
    if rule in ('plan','auto','band'):
        target=.55*target+.45*prev
    return target

def run(p,rule='plan',shock='none',years=12,trace=False,ablation='',sector_trace=False,pulse=None,states=False,mandate=.8,substitution=0.,tail_factor=.35,warmup=False,anchor='default'):
    assert 0<=mandate<=1 and 0<=substitution<=.5
    n=len(p['goal'])
    t0=2023
    lag=p['lag'].astype(int)
    assert np.all((lag>=1)&(lag<=3))
    d=p['delta'][:,None]
    k0=DEP/d
    k=k0.copy()
    base=np.broadcast_to(W,(n,20))
    queue1=BASEI*base
    queue2=queue1.copy()
    pref=base
    history=[]
    bysector=[]
    errors=np.zeros(6)
    paths=[]
    age0=21676/140967
    s0=BASEI/(BASEC+BASEI)
    for t in range(1,years+1):
        year=t0+t
        if t<=2:
            pop=[140828,140489][t-1]/140967
            jobs=[73439,72504][t-1]/74041
            age=[22023/140828,22365/140489][t-1]
        else:
            pop=140489/140967*(1+p['pop'])**(t-2)
            jobs=72504/74041*(1+p['jobs'])**(t-2)
            age=22365/140489+(.30-22365/140489)*(1-np.exp(-(t-2)/24))
        pops=np.broadcast_to(pop,(n,))
        # Half of extra relative old-age share passes to a broad public-service proxy.
        age_factor=.5*(age/age0-1)
        if ablation=='no_age': age_factor=0.
        cstar=pops*(1+p['goal'])**t
        cprice=BASEC+age_factor*OTHER
        s=p['share']+(s0-p['share'])*np.exp(-t/12)
        istar=cprice*cstar*s/(1-s)/BASEI
        estar=(1+p['trade'])**t
        if shock in ('capital','joint') and t==5:
            k[:,[8,10]]*=1-p['damage'][:,None]
        if t==5 and pulse is not None:
            k*=1+pulse
        cap=X/U0*(k/k0)**p['alpha'][:,None]*(1+p['tech'][:,None])**t
        # 2023 counted workers serve as the effective labor endowment in the base.
        worklim=74041*jobs*(1+p['prod'])**t
        powlim=92241*((1+p['elec'])*(1+p['eff']))**t
        mine=M[1,26]*1.12*estar
        eq=M[8,26]*1.12*estar
        if shock in ('trade','joint') and 5<=t<=7:
            mine=mine*.72
            eq=eq*.65
        if shock in ('grid','joint') and 5<=t<=6:
            powlim=powlim*.82
        if shock=='tail' and 5<=t<=7:
            # Deliberately severe stress, not a forecast.
            eq=eq*tail_factor
            mine=mine*.45
            powlim=powlim*.45
        # Cost-neutral replacement of imported machinery intermediates by domestic equivalents.
        # The structural test ramps to its assumed level in the two years before the shock. Final import ratios stay fixed.
        if substitution and t>2:
            shift=np.zeros_like(A)
            shift[8]=AM[8]*substitution*min(1.,(t-2)/2)
            aa,am=A+shift,AM-shift
            h=np.linalg.solve(np.eye(20)-aa,FD)
            mu=am@h+FM
            cost=mu.sum(0)
            value=VA/X@h
            rr=np.vstack([h,lab/X@h,power/X@h+[13524,0,0,0],mu[[1,8]],[0,0,0,1]])
            fx=cost[:3]/(BASEE-cost[3])
            paid=rr[:,:3]+np.outer(rr[:,3],fx)
        else:
            aa,am,h,mu,cost,value,rr,fx,paid=A,AM,H,MU,COST,VALUE,R,FX,PAID
        # Alternative calibration: match the resource intensity of the 2025 target portfolio
        # to observed total employment and kWh, without fitting actual GDP growth.
        if t==2:
            use25=cstar[:,None]*(rr[:,0]+age_factor*rr[:,1])+istar[:,None]*rr[:,2]+estar[:,None]*rr[:,3]
            scale_l=worklim/use25[:,20] if anchor in ('jobs25','both25') else np.ones(n)
            scale_e=powlim/use25[:,21] if anchor in ('power25','both25') else np.ones(n)
        if t>=3:
            worklim=worklim/scale_l
            powlim=powlim/scale_e
        limits=np.column_stack([cap,worklim,powlim,mine,eq,estar])
        c_req=rr[:,0]+age_factor*rr[:,1]
        c_fx=fx[0]+age_factor*fx[1]
        c_full=paid[:,0]+age_factor*paid[:,1]
        i_full=paid[:,2]
        wish=cstar[:,None]*c_req+istar[:,None]*rr[:,2]+estar[:,None]*rr[:,3]
        paid_wish=cstar[:,None]*c_full+istar[:,None]*i_full
        full_load=np.maximum(wish,paid_wish)/limits
        # Identify which limit stops the first incomplete rationing tier.
        pressure=full_load.max(1)
        # Closed-form lexicographic radial rationing. No final basket can have negative flows.
        tier1=limits/c_full
        c0=np.minimum(pops,np.min(tier1,axis=1))
        left=np.maximum(0,limits-c0[:,None]*c_full)
        repl=np.minimum(istar,(d*k).sum(1)/BASEI)
        tier2=left/i_full
        i0=np.minimum(repl,np.min(tier2,axis=1))
        left=np.maximum(0,left-i0[:,None]*i_full)
        extra_export=np.maximum(0,estar-cstar*c_fx-istar*fx[2])
        extra=(cstar-c0)[:,None]*c_full+(istar-i0)[:,None]*i_full+extra_export[:,None]*rr[:,3]
        tier3=left/np.maximum(extra,1e-20)
        frac=np.minimum(1.,np.min(tier3,axis=1))
        c=c0+frac*(cstar-c0)
        i=i0+frac*(istar-i0)
        e=c*c_fx+i*fx[2]+frac*extra_export
        flows=np.column_stack([c,c*age_factor,i,e])
        used=flows@rr.T
        x=used[:,:20]
        netexp=e*BASEE-flows@cost
        va=flows@value
        realized=flows@mu.T
        basic=np.minimum(1,c/pops)
        fill=np.minimum.reduce([c/cstar,i/istar,e/estar])
        binding=np.where(c0<pops-1e-9,tier1.argmin(1),
                         np.where(i0<repl-1e-9,tier2.argmin(1),tier3.argmin(1)))
        binding[fill>=1-1e-9]=-1
        invest=BASEI*i
        wear=d*k
        reserve=wear.sum(1)
        expan=np.maximum(0,invest-reserve)
        maint=np.minimum(1.,invest/reserve)[:,None]*wear
        pref=share_allocation(rule,wish[:,:20],x,cap,base,p['gain'],p['bias'],pref)
        mix=p['public'][:,None]
        standard=maint+expan[:,None]*base
        diff=expan[:,None]*mix*(pref-base)
        votes=np.full(n,-1)
        if rule in ('plan','band'):
            # Forecast installed K at t+lag, given the committed queue. Compare two expansion portfolios.
            ahead=(1-d)**lag[:,None]*k+standard
            ahead+=np.where((lag>=2)[:,None],(1-d)**(lag-1)[:,None]*queue1,0.)
            ahead+=np.where((lag==3)[:,None],(1-d)*queue2,0.)
            rel=wish[:,:20]/cap/U0
            rel[:,8]*=1+p['bias']
            loss0=(rel*(k/ahead)**p['alpha'][:,None])**4@GROUP.T
            loss1=(rel*(k/(ahead+diff))**p['alpha'][:,None])**4@GROUP.T
            improvement=1-loss1/np.maximum(loss0,1e-14)
            votes=(improvement[:,:,None]>THRESHOLD).sum((1,2))
            votes[expan<1e-7]=-1
            threshold=16 if ablation=='veto' else 12
            # A mandate for a standing adjustment, plus a voted top-up. The ballot always
            # evaluates the same full alternative, so only the effect of rejection changes.
            fallback=mandate if rule=='band' else 0.
            diff=np.where((votes>=threshold)[:,None],diff,fallback*diff)
        if year<=2025:
            # No counterfactual voting or portfolio differences before the study window.
            diff=np.zeros_like(standard)
            votes[:]=-1
            pref=base
        proposed=standard+diff
        installed=np.where((lag==1)[:,None],proposed,queue1)
        queue1=np.where((lag==2)[:,None],proposed,queue2)
        queue2=proposed.copy()
        nxt=(1-d)*k+installed
        caputil=(x/cap)@W
        labor_use=used[:,20]/worklim
        power_use=used[:,21]/powlim
        rows=[va/BVA,c/pops,i,e,c/cstar,i/istar,e/estar,basic,fill,k.sum(1)/BVA,
              caputil,labor_use,power_use,netexp/BVA,pressure,binding,expan/BASEI,
              abs(pref-base).sum(1)/2,reserve/BASEI,installed.sum(1)/BASEI]
        rows.extend([votes,np.sum(abs(diff),1)/(2*BASEI),np.min(x/wish[:,:20],axis=1)])
        if states=='capital':
            paths.append(k/k0)
        elif states:
            paths.append(np.concatenate([k/k0,proposed/BASEI/W,pref/W],axis=1))
        if trace:
            rows.extend([pops,cstar/pops,istar,estar,age+np.zeros(n),s,
                         used[:,20]/(1+p['prod'])**t*(scale_l if t>=3 else 1),
                         used[:,21]/(1+p['eff'])**t*(scale_e if t>=3 else 1),
                         realized.sum(1),x.sum(1),c*cprice,invest])
            rows.extend((x@V3.T/V3.dot(X)).T)
        history.append(np.stack(rows,axis=1))
        if sector_trace and year>=2026:
            assert n==1
            for j,sector in enumerate(SECT):
                bysector.append([rule,shock,year,sector,x[0,j],wish[0,j],cap[0,j],k[0,j],
                                 proposed[0,j],installed[0,j],pref[0,j],realized[0,j]])
        # Audit volume balances in every simulated year, including all parameter scans.
        errors=np.maximum(errors,[
            (used/limits-1).max(),(-netexp/BVA).max(),abs(proposed.sum(1)-invest).max()/BVA,
            np.max(abs(x-x@aa.T-flows@FD.T)/X),
            np.max(abs(realized-x@am.T-flows@FM.T)/np.maximum(M[:20,-1],1)),
            np.max(abs(va-(c*cprice+invest+netexp))/BVA)])
        k=nxt
    result=np.stack(history,axis=1)
    assert np.isfinite(result).all() and np.max(errors[:5])<1e-8 and errors[5]<.0003, errors
    assert np.min(result[:,:,:9])>=-1e-9
    first=0 if warmup else 2
    return result[:,first:],errors,np.stack(paths,axis=1)[:,first:] if states else bysector

