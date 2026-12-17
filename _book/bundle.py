from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from collections import Counter
from csv import DictReader
from math import floor,ceil,isclose
from hashlib import sha256
import re,subprocess,sys
from pypdf import PdfReader
from lxml import html
from urllib.parse import unquote
t='民主计划经济的制度设计'
home=Path(__file__).resolve().parent.parent
base=home/t
data=base/'复算资料'
io=data/'中国投入产出动态仿真'
scan=io/'results/scan.csv'
i=Counter()
with scan.open(encoding='utf-8-sig') as f:
    for r in DictReader(f):
        key=r['rule']
        i[key]+=1
        for field in ('F95','S','F95_and_S'):
            i[key,field]+=int(float(r[field]))
for n in ['fixed','raw','cube','auto','plan','band']:
    print(n,i[n],[round(i[n,f]/i[n]*100,2) for f in ['F95','S','F95_and_S']])
assert i['band','F95']==2795 and i['band','S']==4094 and i['band','F95_and_S']==2794
raw_txt=(base/(t+'.html')).read_text(encoding='utf8')
assert '第十一章' in raw_txt and '第十二章' in raw_txt and '第十三章' in raw_txt and '第十四章' in raw_txt and '为什么合作有时需要宽容' in raw_txt and '调价过快会发生什么' in raw_txt and '当社会偏好不再单峰时' in raw_txt
assert (data/'民主计划经济_自动机制与十年复验/results/comparison.csv').is_file()
assert (data/'三方案表决_单峰假设复核/outcomes.csv').is_file()
raw=html.fromstring(raw_txt)
for a in raw.xpath('//a/@href'):
    if a.startswith('#'): assert raw.xpath('//*[@id=$identifier]',identifier=a[1:])
    elif not a.startswith('http'):assert (base/unquote(a)).exists()
pdf=PdfReader(base/(t+'.pdf'))
assert len(pdf.pages)>=39, len(pdf.pages)
print('PDF pages:',len(pdf.pages))
for page in pdf.pages:
    for a in page.get('/Annots',[]):
        ann=a.get_object()
        if '/A' in ann and '/URI' in ann['/A']:
            assert str(ann['/A']['/URI']).startswith('http')
for r,count in [(31,[2,16]),(51,[3,32])]:
    res=[]
    for nnz,s in [(403000100,224),(500049700,2358)]:
        dur=3*r*1e4*12*35*s/nnz
        res.append(ceil(32/floor(5040/dur)))
    assert res==count
for p in io.rglob('*'):
    if p.is_file():
        assert p.read_bytes()==(home/'中国投入产出动态仿真'/p.relative_to(io)).read_bytes()
subprocess.run([sys.executable,'-X','utf8',str(data/'劳动报酬核验算例.py')],check=True)
z=home/(t+'_完整资料包.zip')
with ZipFile(z,'w',compression=ZIP_DEFLATED,compresslevel=7) as archive:
    for p in sorted(base.rglob('*')):
        if p.is_file() and '__pycache__' not in str(p):
            archive.write(p,p.relative_to(home).as_posix())
with ZipFile(z) as archive:
    assert archive.testzip() is None
    print('Archive checked',len(archive.namelist()),z.stat().st_size, 'bytes',sha256(z.read_bytes()).hexdigest()[:16])
