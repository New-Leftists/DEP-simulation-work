"""Build the offline article and verify the findings cited in this edition."""
from checks import *
from html import escape
names=dict(base='基准',pulse='小幅资本损失',capital='严重资本损失',grid='公用事业效率下降',**{'import':'进口涨价'},joint='三重冲击',repair='三重冲击＋优先修复',cash='集中兑付',dividend='提高分红',thrift='提高储蓄倾向',fixed='按现有资本分配',split='消费按比例拆分',no_roll='不兑付本金',flatprod='劳动效率零增长')
desc=['劳动效率每年增长 2%，公共毛收入分红率 16.60%，每年兑付期初账户余额的 5%。','2028 年初机械电子、电热气水两部门的资本各损失 1%。','2028 年初相同两个部门资本各损失 24%。','2028—2029 年，电热气水在相同劳动和资本下减产 18%，允许增加用工。','2028—2030 年采矿、机械电子的进口价分别上涨 28%、35%。','同时施加 24% 资本损失、公用事业效率下降和进口涨价。','三重冲击下，把 2028 年净扩张订单优先用于修复，2030 年装好，不追加预算。','仅在 2032 年将兑付率从 5% 提至 30%，随后恢复。','2026 年起，分红占公共毛收入的比例提高 10 个百分点。','2026 年起，住户再储蓄倾向提高 5 个百分点。','2026 年起，净扩张不再按资本毛收入率调整，沿用各部门当期资本份额。','自预热期起，各类消费按相同政府份额拆分，基年居民消费总量保持不变。','自预热期起，储蓄本金全额留存，模拟期内不兑付。','自预热期起，将劳动效率年增速从 2% 调为 0。']
A={(r['case'],int(r['year'])):r for r in read('annual')}
S=group('industries')
def diff(c,y,k):return A[c,y][k]/A['base',y][k]-1
def kdiff(c,y):
    dk=vec(S[c,y],'K')/vec(S['base',y],'K')-1
    i=np.argmax(abs(dk));return S[c,y][i]['sector'],dk[i]
def fmt(x):return ('−' if x<0 else '+' if x else '')+f'{abs(x)*100:.2f}%'
def table(head,rows):
    return '<div class="tableBox"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(a)+'</td>' for a in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def chart(title,keys,xticks,yticks,unit='%',zero=0):
    # Series are equally spaced. Keep axes and all labels inside the viewBox.
    x=lambda i:68+570*i/(len(xticks)-1)
    y=lambda r:18+213*(1-(r-yticks[0])/(yticks[-1]-yticks[0]))
    parts=['<figure><b>'+title+'</b><div class="legend">']
    for label,color,values in keys:
        parts+=['<span><i style="background:'+color+'"></i>'+label+'</span>']
        assert min(values)>=yticks[0] and max(values)<=yticks[-1]
    parts+=['</div><svg viewBox="0 0 674 274" role="img" aria-label="'+title+'">']
    for r in yticks:
        color='#879891' if r==zero else '#dce3e1'
        parts+=[f'<path d="M68 {y(r)}H638" stroke="{color}"/><text x="59" y="{y(r)+5}" text-anchor="end">{r}{unit}</text>']
    for i,k in enumerate(xticks):parts+=[f'<text x="{x(i)}" y="258" text-anchor="middle">{k}</text>']
    for label,color,values in keys:
        pts=' '.join(f'{x(i):.1f},{y(r):.2f}' for i,r in enumerate(values))
        parts+=[f'<polyline stroke="{color}" fill="none" stroke-width="3" points="{pts}"/>']
        for i,r in enumerate(values):parts+=[f'<circle cx="{x(i)}" cy="{y(r)}" fill="{color}" r="3.6"><title>{xticks[i]} · {label}  {r:.3f}{unit}</title></circle>']
    parts+=['</svg></figure>']
    return ''.join(parts)
def build():
    out={}
    rs=read('sensitivity'); good=[r for r in rs if r['status']=='ok']
    assert len(good)==482 and len(rs)==512
    assert sum(r['pulse09'] for r in good)==481 and sum(r['pulse05'] for r in good)==34
    assert sum(r['meets25'] for r in good)==436
    assert sum(r['elas']<1 for r in rs if r['status']!='ok')==29
    assert sum(r['min_price']>=.5 and r['max_price']<=2 for r in good)==411
    assert sum(r['rho_base']>=1 for r in good)==3 and sum(r['rho_fast']>1 for r in good)==482
    assert max(a['max_err'] for a in A.values())<2.21e-12
    assert round(diff('cash',2032,'inv')*100,2)==-57.14 and round(diff('joint',2035,'realva')*100,2)==-2.22
    assert round(diff('joint',2030,'percap')*100,2)==-6.77
    assert round(kdiff('joint',2035)[1]*100,2)==-19.02
    assert round(kdiff('repair',2035)[1]*100,2)==-6.57
    assert len(read('mixed'))==320 and len(read('pulses'))==336
    assert round(next(r['K'] for r in read('mixed') if r['target']=='建筑' and r['direction']==-1 and r['year']==2035)*100,3)==-1.065
    sched=read('schedule')
    assert abs(sum(r['payout'] for r in sched if r['policy']=='lump')-sum(r['payout'] for r in sched if r['policy']=='staggered'))<1e-5
    assert round(next(r['rate'] for r in read('maturity') if r['is_break_even'])*100,2)==25.48
    annual={c:{str(t):[round(A[c,t][k]/u,7)for k,u in zip(['realva','percap','inv','jobs','cpi','bonds','income'],[1e4,.01,1e4,1e4,1,1e4,1e4])]+list(kdiff(c,t)) for t in range(2026,2036)} for c in names}
    out['DATA']=json.dumps([annual,dict(zip(names,desc))],ensure_ascii=False,separators=(',',':'))
    out['OPTIONS']=''.join('<option value="'+c+'"'+(' selected' if c=='joint' else '')+'>'+names[c]+'</option>' for c in names)
    out['SCENARIOS']=table(['2035 年相对同年基准','实际增加值','人均消费','固定投资','劳动量'],[[names[c]]+[fmt(diff(c,2035,k)) for k in ['realva','percap','inv','jobs']] for c in names if c!='base'])
    out['BASE']=table(['基准路径','2025 年','2035 年','十年累计','年均复合'],[[title]+[f'{A["base",yr][k]/u:,.2f}'for yr in [2025,2035]]+[fmt(a-1),fmt(a**.1-1)]for k,u,title in [('realva',1e4,'实际增加值 · 万亿元'),('percap',.01,'人均消费量 · 2023＝100'),('realspend',.01,'人均平减支出 · 2023＝100'),('inv',1e4,'固定投资 · 万亿元'),('jobs',1e4,'劳动量 · 亿个等效岗位')] for a in [A['base',2035][k]/A['base',2025][k]]])
    it=read('iterations');lag=read('delay')
    def stat(rows,key):
        ok=[int(r[key]) for r in rows if r['status']=='ok']
        return [f'{len(ok)} / {len(rows)}',f'{min(ok):,}—{max(ok):,}' if ok else '触发停止保护']
    assert sum(r['status']=='ok' for r in lag if r['step']==.4)==20 and sum(r['status']=='ok' for r in lag if r['step']==.6)==0
    out['PRICES']=table(['更新方法','数据时点','步长','收敛次数','收敛所需轮数'],[['普通迭代','当轮',amt]+stat([r for r in it if r['method']==kind],'steps') for kind,amt in [('fast',1),('slow',.6)]]+[['普通迭代','晚一轮',amt]+stat([r for r in lag if r['step']==amt],'updates') for amt in [.6,.4,.3]]+[['Anderson 加速','当轮',.6]+stat([r for r in it if r['method']=='aa' and r['case'] in ['base','joint']],'steps')])
    teal='#087462';rust='#bd4c24';navy='#32589e'
    years=range(2028,2036)
    out['IMPACT']=chart('三重冲击下，各项指标相对同年基准的变化',[(label,color,[100*diff('joint',y,k)for y in years])for k,label,color in [('realva','实际增加值',teal),('percap','人均消费',navy),('inv','固定投资',rust)]],years,[-20,-15,-10,-5,0])
    out['KDIFF']=chart('各部门资本偏离基准的最大绝对值',[(label,color,[abs(kdiff(c,y)[1])*100 for y in years])for c,label,color in [('joint','常规分配',rust),('repair','优先修复',teal)]],years,[0,5,10,15,20,25])
    out['GAINS']=chart('期初资本扰动传递到各年的放大倍数',[(label,color,[r[k] for r in read('capital_gain') if r['epsilon']==1.e-4])for k,label,color in [('svmax','整体偏差 · 二范数',teal),('linf','最大部门偏差 · 无穷范数',rust)]],years,[0.8,0.9,1,1.1],' 倍',1)
    out['MATURITY']=chart('各年固定投资相当于当年折旧的倍数',[(label,color,[r['replacement']for r in sched if r['policy']==c]) for c,label,color in [('base','基准',navy),('lump','集中兑付',rust),('staggered','等额分四年',teal)]],range(2032,2036),[.5,1,1.5,2,2.5],' 倍',1)
    out['PERCENTILES']=table(['482 组完整结果','第 5 百分位','中位数','第 95 百分位'],[[label]+[f'{v*scale:.2f}{unit}' for v in np.percentile([r[k]for r in good],[5,50,95])]for label,k,scale,unit in [('实际增加值年均增长','gdp_growth',100,'%'),('人均消费年均增长','c_growth',100,'%'),('三重冲击下最大人均消费损失','peak_loss',100,'%'),('三重冲击下期末最大部门资本偏差','joint_peakk',100,'%'),('优先修复后期末最大部门资本偏差','repair_peakk',100,'%'),('期末住户债权 / 年可支配收入','bonds_ratio',1,' 倍')]])
    out['LABOUR']=table(['基准 · 2035 年','出清价格','国内劳动折价','含更新的劳动折价'],[[r['sector']]+[f'{r[k]:.3f}' for k in ['p','labour_price','replacement_labour_price']] for r in read('value') if r['case']=='base' and r['year']==2035])
    html=(P/'article.template').read_text(encoding='utf8')
    for k,v in out.items():
        assert '%%'+k+'%%' in html
        html=html.replace('%%'+k+'%%',v)
    assert '%%' not in html
    (P/'十年一般均衡实验.html').write_text(html,encoding='utf8')
    print('built',len(html))
if __name__=='__main__':build()
