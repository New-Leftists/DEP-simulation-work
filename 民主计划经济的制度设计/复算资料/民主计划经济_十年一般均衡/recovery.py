"""Perturb installed capital at the start of 2028, keeping all other initial states equal."""
from model import *
from run import write
def test():
    p=Params()
    st=state(p)
    for year in range(2024,2028):
        r,st,a=solve(context(year,st,p,'base'),st['z'])
    def transition(change):
        s=dict(st,K=st['K']*np.exp(change))
        hist={}
        for y in range(2028,2036):
            row,s,a=solve(context(y,s,p,'base'),s['z'])
            hist[y]=dict(K=a['K'],va=row['realva'],c=row['percap'],err=row['max_err'])
        return hist
    ref=transition(np.zeros(20))
    unit=np.eye(20)
    pulses=[];mat=[];modes=[]
    for j,h in enumerate([*unit,np.ones(20)]):
        for ratio in (.99,1.01):
            hist=transition(h*np.log(ratio))
            for y,r in hist.items():
                dk=r['K']/ref[y]['K']-1; worst=np.argmax(abs(dk))
                pulses.append(dict(source=(NAMES+['全部'])[j],shock=round(ratio-1,3),year=y,target=NAMES[worst],K=dk[worst],va=r['va']/ref[y]['va']-1,c=r['c']/ref[y]['c']-1,err=r['err']))
    write('pulses',pulses)
    for e in [1.e-4,5.e-5]:
        histories=[(transition(e*h),transition(-e*h)) for h in unit]
        for y in range(2028,2036):
            J=np.array([np.log(up[y]['K']/down[y]['K'])/(2*e) for up,down in histories]).T
            u,w,vt=np.linalg.svd(J)
            index=np.argmax(np.sum(abs(J),axis=1))
            modes.append(dict(year=y,epsilon=e,svmax=w[0],svmin=w[-1],linf=np.linalg.norm(J,np.inf),target=NAMES[index],common=np.max(abs(J@np.ones(20)))))
            if y==2035 and e==1.e-4:
                pick=np.sign(J[index]); chosen=[]
                for sign in [-1,1]:
                    mixed=transition(np.log1p(.01*sign*pick))
                    for yy,r in mixed.items():
                        changes=r['K']/ref[yy]['K']-1
                        for i,n in enumerate(NAMES):
                            chosen.append(dict(year=yy,direction=sign,target=n,shock=round(.01*sign*pick[i],3),K=changes[i],va=r['va']/ref[yy]['va']-1,c=r['c']/ref[yy]['c']-1,err=r['err']))
                    print('mixed sign',sign,'positive sectors',[n for i,n in enumerate(NAMES) if sign*pick[i]>0],NAMES[index],changes[index],chosen[-1]['va'],chosen[-1]['c'])
                write('mixed',chosen)
            if e==1.e-4:
                for i,n in enumerate(NAMES):
                    for j,m in enumerate(NAMES):mat.append(dict(year=y,source=m,target=n,elasticity=J[i,j]))
    write('capital_jacobian',mat);write('capital_gain',modes)
    for sign in [-.01,.01]:
        group=[d for d in pulses if d['shock']==sign and d['year']>=2033 and d['source']!='全部']
        pdev={s:max(max(abs(r['K']),abs(r['va'])) for r in group if r['source']==s) for s in NAMES}
        print(sign,'pass .9%,.5%',sum(t<=.009 for t in pdev.values()),sum(t<=.005 for t in pdev.values()),'range',min(pdev.values()),max(pdev.values()),max(pdev,key=pdev.get))
    print('singular value and infinity gain',[(r['year'],round(r['svmax'],6),round(r['linf'],6),r['target'],round(r['common'],6)) for r in modes[:8]])
    print('step robustness',max(abs(a['svmax']-b['svmax']) for a,b in zip(modes,modes[8:])))
    print('all-sector',[(d['year'],round(d['K'],5),round(d['va'],5)) for d in pulses if d['source']=='全部' and d['shock']==-.01])
if __name__=='__main__':test()
