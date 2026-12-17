"""Test resource intensities with observed 2025 labor and electricity totals as anchors."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from model import *
import json
a=np.loadtxt(OUT/'draws.csv',delimiter=',',skiprows=1)
p=dict(zip(PAR,a[:,1:].T))
caps={}
for r in ['fixed','cube','plan','band']:
    caps[r]={}
    for mode in ['default','jobs25','power25','both25']:
        b,err,_=run(p,r,anchor=mode)
        ok=(b[:,:,8].min(1)>=.95)
        caps[r][mode]=[int(ok.sum()),float(ok.mean()),float(b[:,:,8].mean())]
print(caps)
(OUT/'anchor.json').write_text(json.dumps(caps,ensure_ascii=False,indent=2),encoding='utf8')

