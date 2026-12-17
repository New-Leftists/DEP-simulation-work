"""Generate the standalone Chinese report, using only Python standard library."""
from pathlib import Path
import csv, json
root=Path(__file__).resolve().parent
out=root/'results'
q=json.loads((out/'summary.json').read_text(encoding='utf8'))
q['anchor']=json.loads((out/'anchor.json').read_text(encoding='utf8'))
q['checks']=json.loads((out/'checks.json').read_text(encoding='utf8'))
with open(out/'accounts.csv',encoding='utf-8-sig') as stream:
    table=list(csv.reader(stream))[1:]
q['accounts']=[[r[0],*[float(r[i]) for i in (1,2,3,7,9)]] for r in table]
assert q['stats']['plan']['n']==[2795,3866,2629] and q['stats']['band']['n']==[2795,4094,2794], 'Study changed: update the interpretation and template before publishing.'
template=(root/'report.template').read_text(encoding='utf8')
assert template.count('__MODEL_RESULTS__')==1
html=template.replace('__MODEL_RESULTS__',json.dumps(q,separators=(',',':'),ensure_ascii=False,allow_nan=False))
(root/'中国大陆民主计划经济十年仿真.html').write_text(html,encoding='utf8')
print('HTML',len(html),'characters')

