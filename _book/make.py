from pathlib import Path
from lxml import html,etree
import re,subprocess,shutil
from urllib.parse import unquote
p=Path(__file__).resolve().parent
home=p.parent
title='民主计划经济的制度设计'
out=home/title
out.mkdir(exist_ok=True)
data=out/'复算资料'
data.mkdir(exist_ok=True)
def get(file):return (p/file).read_text('utf8')
shutil.copy2(p/'checklab.py',data/'劳动报酬核验算例.py')
shutil.copy2(home/'全国计划协调_B300容量估算.html',data/'全国计划协调_B300容量估算.html')
root='中国投入产出动态仿真'
if not (data/root/'results/summary.json').is_file():
    shutil.copytree(home/root,data/root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for extra_dir in ['民主计划经济_自动机制与十年复验','三方案表决_单峰假设复核']:
    src_dir=home/extra_dir
    if src_dir.is_dir():
        shutil.copytree(src_dir,data/extra_dir,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
src='\n\n'.join(get(a+'.md').strip() for a in ['start','labour','year','invest','evidence','lineage','compute','cooperation','equilibrium','retest','end'])
src=re.sub(r'\]\((?!https?://)([^)]+)\)',r'](复算资料/\1)',src)
src=re.sub(r'^(#{2,3} .+?)？$',r'\1',src,flags=re.M)
src=src.replace('第十章　一个大国的计划需要多少算力','第十章　中美规模的经济体需要多少算力').replace('第七章　价格与金融在国际交换中的作用','第七章　消费价格与对外收支')
src=src.replace('第一，能不能','第一，能不能')
sections=re.split(r'(?m)^## ',src)[1:]
assert len(sections)==16
sub='从工作场所自治到全国投资计划'
book='# '+title+'\n\n'+sub+'\n\n'+src+'\n'
(out/(title+'.md')).write_text(book,encoding='utf8')
def flow():
 return '''<figure><svg viewBox="0 0 680 177" role="img" aria-label="公共决策、交付与反馈"><defs><marker id="tip" orient="auto" markerWidth="7" markerHeight="7" refX="6" refY="3"><path d="M0 0L6 3L0 6Z" fill="#507775"/></marker></defs>
 <g fill="#edf4f1"><rect width="144" height="79" x="2" y="22"/><rect width="144" height="79" x="179" y="22"/><rect width="144" height="79" x="356" y="22"/></g><rect width="144" height="79" x="533" y="22" fill="#194655"/>
 <g stroke="#507775" stroke-width="1.6" fill="none" marker-end="url(#tip)"><path d="M148 62H176"/><path d="M325 62H353"/><path d="M502 62H530"/><path d="M605 103V135H74V104"/></g>
 <g font-size="17" font-weight="630" text-anchor="middle" fill="#183e4a"><text x="74" y="53">提出需要</text><text x="251" y="53">核对资源</text><text x="428" y="53">比较和授权</text><text x="605" y="53" fill="white">组织交付</text></g>
 <g font-size="13.5" text-anchor="middle" fill="#3e626a"><text x="74" y="80">居民和劳动者</text><text x="251" y="80">单位与计划服务署</text><text x="428" y="80">议会和委员会</text><text x="605" y="80" fill="#e9fffb">厨房与配送站</text><text x="340" y="160">使用者回访　·　职工改案　·　独立审计和申诉</text></g></svg>
 <figcaption>图 1　河湾市的年度计划。需要改变承诺时，执行者必须返回相应的授权层级。</figcaption></figure>'''
def bars():
 s='<figure><svg viewBox="0 0 685 182" role="img" aria-label="两种表决的交付与稳定通过百分比"><g font-size="14" fill="#385963"><rect x="146" y="5" width="14" height="14" fill="#69838d"/><text x="166" y="18">逐年整案表决</text><rect x="321" y="5" width="14" height="14" fill="#10746c"/><text x="341" y="18">事前授权八成</text></g>'
 for i,(name,x,y) in enumerate([('交付达标',68.24,68.24),('扰动后稳定',94.38,99.95),('两项均通过',64.18,68.21)]):
    v=34+i*50
    s+=f'<text x="8" y="{v+23}" font-size="16" fill="#223e48">{name}</text>'
    for j,(a,col) in enumerate([(x,'#69838d'),(y,'#10746c')]):
        s+=f'<rect x="146" y="{v+j*19}" width="452" height="14" fill="#eef3f2"/><rect x="146" y="{v+j*19}" width="{a*4.52}" height="14" fill="{col}"/><text x="613" y="{v+j*19+12}" fill="#223d46" font-size="14">{a:.2f}%</text>'
 return s+'</svg><figcaption>图 2　同一批 4,096 组假设条件下的通过率。条形从零起算，全长对应 100%。</figcaption></figure>'
def art():
 lines=''
 xs=[35,218,400,580,738]
 for i,ls in enumerate([[36,116,197,277],[77,238],[35,120,197,284],[67,158,249],[48,112,205,275]]):
    for k,y in enumerate(ls):
        xx=xs[i]
        if i:
            for j,yy in enumerate(last):
                if abs(y-yy)>132:continue
                col=('#b36841' if (j+k+i)%5==0 else '#26776e' if (k+j)%2==0 else '#628690')
                lines+=f'<path d="M{xs[i-1]},{yy} C{xs[i-1]+82},{yy} {xx-82},{y} {xx},{y}" fill="none" stroke="{col}" opacity=".68" stroke-width="{1.65 if (k+j)%2 else 2.6}"/>'
    last=ls
 nodes=''
 for i,ls in enumerate([[36,116,197,277],[77,238],[35,120,197,284],[67,158,249],[48,112,205,275]]):
    for j,y in enumerate(ls):
        x=xs[i];r=11 if i in [0,4] else 19 if i in [1,3] else 14
        color=['#194655','#0b7168','#af5737','#194655','#0b7168'][(i+j*2)%5]
        if i%2:
            nodes+=f'<rect x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" rx="4" fill="{color}"/>'
        else:
            nodes+=f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'
        nodes+=f'<circle cx="{x}" cy="{y}" r="{r*.32}" fill="#f7f7ef"/>'
 labels=''.join(f'<text x="{x}" y="350">{t}</text>' for x,t in zip(xs,'居民 岗位 资源 投资 服务'.split()))
 return f'<svg class="art" viewBox="0 0 775 365" role="img" aria-label="居民、岗位、资源、投资与服务之间的联系示意">{lines}{nodes}<g font-size="17" fill="#3f6268" text-anchor="middle" font-family="Microsoft YaHei">{labels}</g></svg>'
toc=''; parts=''; groups={0:'制度与分配',4:'从年度计划到长期投资',8:'证据与比较',11:'合作、均衡与试行'}
short=['一千份午餐','评价制度的标准','产权与消费货币','工作和收入','年度计划','家庭和照护劳动','投资和长期发展','消费价格与对外收支','中国十年仿真','六种制度取舍','中美规模的算力','自愿合作机制','一般均衡与迭代','自动机制与复验','试行与纠错','习题与延伸阅读']
for i,block in enumerate(sections):
    head,content=block.split('\n',1)
    cn,head=head.strip().split('　',1)
    if i in groups:toc+='<div class="mini">'+groups[i]+'</div>'
    toc+=f'<a class="entry" href="#ch{i}"><span>{str(i).zfill(2) if 0<i<15 else cn}</span>{short[i]}</a>'
    run=subprocess.run(['pandoc','-f','markdown+tex_math_dollars-smart','-t','html5','--mathml','--wrap=none'],input=content.encode(),capture_output=True,check=True)
    if run.stderr:print(run.stderr.decode())
    raw=run.stdout.decode()
    raw=re.sub(r'<annotation encoding="application/x-tex">.*?</annotation>','',raw,flags=re.S)
    raw=raw.replace('<p><math display="block"','<p class="eq"><math display="block"')
    raw=re.sub(r'<table\b[^>]*>',lambda m:'<div class="tableframe">'+m.group(0),raw).replace('</table>','</table></div>')
    raw=re.sub(r'<colgroup>.*?</colgroup>','',raw,flags=re.S)
    if i==4: raw=raw.replace('<p>河湾市提出',flow()+'<p>河湾市提出')
    if i==8: raw=raw.replace('<p>两种表决程序通过',bars()+'<p>两种表决程序通过')
    assert '$' not in raw, (head,[x for x in raw.splitlines() if '$' in x][:1])
    parts+=f'<section id="ch{i}" data-num="{cn}" data-title="{head}" data-short="{short[i]}" data-group="{groups.get(i,"")}"><h2><span class="lead">{cn}</span>{head}</h2>'+raw+'</section>'
cover=f'''<header class="cover" id="cover"><small>政治经济学　 / 　制度与计算</small><h1>{title}</h1><div class="deck">{sub}</div>{art()}<p class="printintro">一座城市承诺每天为老人多送一千份午餐。谁来做，谁来付钱，电力不够怎么办？沿着这一笔订单，考察一个大国如何协调劳动、资源与公共选择。</p><div class="meta"><span>本科生读本　·　十四章与复算题</span><span>2026 年 12 月</span></div></header>'''
contents=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>{get('style.css')}</style></head><body>
<div id="book"><nav id="nav"><a href="#cover" class="brand">{title}</a><details open id="menu"><summary>本书目录</summary>{toc}</details></nav>
<main>{cover}{parts}</main></div><script>{get('reader.js')}</script></body></html>'''
doc=html.fromstring(contents)
for link in doc.xpath('//a/@href'):
    if not link.startswith(('http','#')):
        assert (out/unquote(link)).is_file(),link
print(len(sections),'sections',len(re.findall('[一-龥]',src)),'hanzi',len(doc.xpath('//math')),'formulas',len(doc.xpath('//table')),'tables',len(doc.xpath('//figure')),'figures')
(out/(title+'.html')).write_text(contents,'utf8')
