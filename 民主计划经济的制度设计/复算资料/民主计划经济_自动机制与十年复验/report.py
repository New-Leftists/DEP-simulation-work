from coord import *
import json
def data(n):return read(OUT/(n+'.csv'))
def pct(v,d=2):
    x=100*float(v)
    return ('−' if x<-.00001 else '')+f'{abs(x):.{d}f}%'
def table(keys,rs):
    return '<div class="tableBox"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in keys)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>'for x in row)+'</tr>'for row in rs)+'</tbody></table></div>'
labels={'base':'无冲击','joint':'极端联合冲击','cash':'集中兑付','both':'联合冲击后集中兑付','pulse':'两行业资本各减少 1%','capital':'仅资本损毁','grid':'仅公用事业效率下降','import':'仅进口涨价','thrift':'储蓄倾向增加','dividend':'分红率提高','mixed':'原混合扰动','reverse':'反向混合扰动'}
def write():
    tab={(x['policy'],x['case'],int(x['year'])):x for x in data('annual')}
    comp={(x['policy'],x['case']):x for x in data('comparison')}
    assert len(tab)==240 and len(comp)==24
    def chart(case,k,title,marks,absolute=False):
        X=lambda y:67+(y-2026)*64
        Y=lambda v:18+217*(1-(v-marks[0])/(marks[-1]-marks[0]))
        fig='<figure><b>'+title+'</b><div class="legend"><span><i style="background:#b74f2b"></i>旧版</span><span><i style="background:#006e67"></i>协调机制</span></div><svg viewBox="0 0 680 280" role="img" aria-label="'+title+'">'
        for m in marks:
            fig+=f'<path d="M67 {Y(m)}H643" stroke="#d2dad8"/><text x="59" y="{Y(m)+5}" text-anchor="end">{m}%</text>'
        for y in range(2026,2036):
            fig+=f'<text x="{X(y)}" y="263" text-anchor="middle">{y}</text>'
        for m,color in [('old','#b74f2b'),('new','#006e67')]:
            seq=[(y,(abs if absolute else float)(float(tab[m,case,y][k]))*100)for y in range(2026,2036)]
            assert all(marks[0]-.0001<=v<=marks[-1]+.0001 for y,v in seq)
            fig+='<polyline fill="none" stroke="'+color+'" stroke-width="3.4" points="'+' '.join(f'{X(y)},{Y(v):.3f}'for y,v in seq)+'"/>'
            for y,v in seq:fig+=f'<circle cx="{X(y)}" cy="{Y(v):.3f}" r="4" fill="{color}"><title>{y}　{v:.3f}%</title></circle>'
        return fig+'</svg></figure>'
    cases=list(labels)
    opts=''.join(f'<option value="{c}"'+(' selected' if c=='joint' else '')+'>'+labels[c]+'</option>'for c in cases)
    look={}
    for c in cases:
        look[c]={}
        for y in range(2026,2036):
            rr=tab['new',c,y]
            options=sorted([x for x in data('ballot')if x['year']==str(y) and x['case']==c and x['status']=='ok'],key=lambda x:int(x['rank']))
            hs=sorted([x for x in data('rules')if x['size']==rr['menu'] and x['rule_id']==rr['rule_id']],key=lambda x:(x['ch'],x['work'],x['projects']))
            look[c][y]=dict(peaks=[int(rr[k])for k in ('vh','vw','vi')],result=int(rr['index']),rule=[int(x['selected']) for x in hs],em=rr['urgent']=='1',
                options=[[pct(x['div_rate']),f"{float(x['inv'])/1e4:.2f}",f"{float(x['cons'])*100:.2f}",f"{float(x['jobs'])/1e4:.3f}",pct(x['cover']),pct(x['ratio'])]for x in options],
                comparison=[[pct(tab[m,c,y][k])for k in ['realva_diff','percap_diff','inv_diff','kdev']]for m in ['old','new']])
    rows=[]
    for severity in [.1,.25,.5,1.]:
        pair=sorted([x for x in data('severity') if float(x['strength'])==severity],key=lambda x:x['policy'],reverse=True)
        rows.append([pct(severity,0)]+[pct(v[k])for k in ('peak_c','end_k','end_va')for v in pair])
    ablate={d['rule']:d for d in data('ablation') if d['case']=='joint'}
    repeat=table(['重跑同一极端情景','人均消费峰值损失','期末资本最大偏差','期末产出变化'],[[label]+[pct(ablate[t][k]) for k in ('peak_c','end_k','end_va')]for t,label in [('designed','完整机制'),('no_feedback','取消行业资本纠偏'),('no_soft_safeguard','取消消费损失惩罚'),('median','直接取三票中位数'),('forecast_plus10','计划投资目标高估 10%'),('forecast_minus10','计划投资目标低估 10%')]])
    paired=data('paired');good=[x for x in paired if x['status']=='ok']
    assert len(paired)==512 and len(good)==384 and sum(x['reconsider']=='ok'for x in data('review'))==425
    assert sum(float(x['oldpeak'])>float(x['peak']) for x in good)==178
    assert sum(float(x['oldend'])>float(x['end'])for x in good)==384
    assert sum(float(x['oldendcons'])>float(x['end_cons'])for x in good)==25
    assert sum(int(x['violations'])for x in data('ic'))==0
    assert len(data('deviations'))==690 and len(data('future_votes'))==180
    assert max(float(x['gain'])for x in data('deviations'))<1e-8
    assert all(x['status']=='ok'and float(x['change'])<=1e-8 for x in data('future_votes'))
    assert len(data('delay'))==160 and sum(int(x['success'])for x in data('delay'))==120
    assert max(json.loads((OUT/'audit.json').read_text()).values())<1e-7
    assert round(float(comp['new','joint']['peak_c'])*100,2)==5.45
    assert round(float(comp['new','cash']['i32'])*100,2)==-12.03
    s=(P/'report.template').read_text(encoding='utf8')
    for k,content in dict(THEME=(P/'theme.css').read_text(encoding='utf8'),OPT=opts,DATA=json.dumps(look,ensure_ascii=False,separators=(',',':')),
            CAP=chart('joint','kdev','极端联合冲击 · 最大行业资本偏差（绝对值）',[0,5,10,15,20,25],True),
            CONS=chart('joint','percap_diff','极端联合冲击 · 人均消费相对同年无冲击路径',[-8,-6,-4,-2,0]),
            CASH=chart('cash','inv_diff','集中兑付 · 当年固定投资相对同年无冲击路径',[-60,-45,-30,-15,0,15]),
            SCALE=table(['原强度','消费峰损 · 旧','消费峰损 · 新','资本偏差 · 旧','资本偏差 · 新','产出变化 · 旧','产出变化 · 新'],rows),ABL=repeat).items():
        assert '@@'+k+'@@' in s
        s=s.replace('@@'+k+'@@',content)
    assert '@@' not in s
    (P/'协调机制与十年复验.html').write_text(s,encoding='utf8')
    print('report ready',len(s))
if __name__=='__main__':write()
