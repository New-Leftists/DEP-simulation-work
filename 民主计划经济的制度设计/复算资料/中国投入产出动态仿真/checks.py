"""Why stability can mean different things: pair the same disturbances against each rule."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from model import *

def check():
    data=np.loadtxt(OUT/'draws.csv',delimiter=',',skiprows=1)
    N=len(data)
    assert N==4096
    result={}
    example={}
    crows=[]
    details=[]
    pulse=np.zeros(20)
    pulse[[8,10]]=-.01
    for r in RULES:
        rows=[]
        for i in range(0,N,512):
            p=dict(zip(PAR,data[i:i+512,1:].T))
            b,_,k=run(p,r,states='capital')
            a,_,ka=run(p,r,pulse=pulse,states='capital')
            price=abs(a[:,:,0]/b[:,:10,0]-1)
            dist=abs(ka/k[:,:10]-1).max(2)
            swing=abs(np.diff(b[:,7:10,8],axis=1)).max(1)
            late=price[:,7:].max(1)
            kmax=dist[:,7:].max(1)
            switch=(b[:,:10,20]>=12)!=(a[:,:,20]>=12)
            annual=b[:,:,8]
            rows.append(np.stack([late,kmax,swing,switch.sum(1),price[:,2:].max(1),
                                  *[annual[:,:t].min(1) for t in [2,4,6,8,10]]],axis=1))
            if i==0 and r in ['plan','band']:
                j=69
                example[r]=np.round(np.column_stack([dist[j],price[j],b[j,:10,20],a[j,:,20]]),10).tolist()
                for t in range(10):
                    crows.append([r,t+2026,*example[r][t],SECT[np.argmax(abs(ka[j,t]/k[j,t]-1))]])
        x=np.concatenate(rows)
        macro=(x[:,0]<=.009)&(x[:,2]<=.02)
        full=macro&(x[:,1]<=.009)
        ok=x[:,9]>=.95
        summary=json.loads((OUT/'summary.json').read_text(encoding='utf8'))
        assert summary['stats'][r]['n']==[int(ok.sum()),int(full.sum()),int((ok&full).sum())]
        result[r]=dict(macro=macro.mean(),both=(macro&ok).mean(),capital=(x[:,1]<=.009).mean(),
                       flip=(x[:,3]>0).mean(),onlyK=(macro&~full).mean(),
                       horizon=(x[:,5:]>=.95).mean(0).tolist(),allVA=(x[:,4]<=.009).mean())
        details.extend([[r,j,*v] for j,v in enumerate(x)])
        print(r,result[r],flush=True)
    result['example']=example
    dump_csv('sample69.csv',['rule','year','capital_deviation','VA_deviation','no_pulse_votes','pulse_votes','most_affected'],crows)
    dump_csv('stability.csv',['rule','draw','late_VA_dev','late_K_dev','tail_change','flipped_years','max_VA_dev','F2_min','F4_min','F6_min','F8_min','F10_min'],details)
    (OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__': check()
