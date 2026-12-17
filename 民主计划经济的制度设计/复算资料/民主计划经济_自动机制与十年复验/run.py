from coord import *
import delay
def compare(h,b):
    years=range(2026,2036)
    dif=lambda y,k:float(h[y]['row'][k]/b[y]['row'][k]-1)
    biggest=lambda y:max(abs(h[y]['a']['K']/b[y]['a']['K']-1))
    return dict(peak_c=max(-dif(y,'percap')for y in years),peak_va=max(-dif(y,'realva') for y in years),
        end_k=biggest(2035),late_k=max(biggest(y)for y in (2033,2034,2035)),end_va=dif(2035,'realva'),end_c=dif(2035,'percap'),
        csum=sum(h[y]['row']['percap']for y in years)/sum(b[y]['row']['percap']for y in years)-1,
        ysum=sum(h[y]['row']['realva']for y in years)/sum(b[y]['row']['realva']for y in years)-1,
        c32=dif(2032,'percap'),i32=dif(2032,'inv'),va32=dif(2032,'realva'),id32=h[2032]['row']['replacement'],
        min_cover=min(h[y]['row']['cover']for y in years),min_replacement=min(h[y]['row']['replacement']for y in years),
        trigger=sum(h[y]['row'].get('max_binding',0)for y in years))
def main():
    rows=[];allsectors=[];families=[];menu=[];report=[];tests=[]
    par=Params();plan=refpath(par)
    stats(plan,plan,par)
    experiment=['base','joint','cash','both','pulse','capital','grid','import','thrift','dividend','mixed','reverse']
    for policy in ['old','new']:
        for case in experiment:
            kind='base' if case in ('mixed','reverse') else case
            mix=MIX*(-.01 if case=='mixed' else .01) if case in ('mixed','reverse')else None
            logs=[];batch=[]
            if policy=='old':
                hist=refpath(par,kind,mix);stats(hist,plan,par)
            else:
                hist=attempt(kind,plan,par,mixed=mix,log=logs,tests=batch if case in ('base','joint','cash','both')else None)
                menu.extend(dict(v,case=case) for v in logs);tests+=batch
            if case=='base':baseline=hist
            report.append(dict(policy=policy,case=case,**compare(hist,baseline)))
            for y,v in hist.items():
                if y<2026:continue
                row=v['row'];a=v['a'];keys=dict(policy=policy,case=case,year=y)
                row=dict(row,**keys)
                dk=a['K']/baseline[y]['a']['K']-1
                j=np.argmax(abs(dk))
                row.update(kdev=dk[j],worst=NAMES[j])
                for k in ('realva','percap','inv','jobs','realspend'):
                    row[k+'_diff']=row[k]/baseline[y]['row'][k]-1
                rows.append(row)
                for j,name in enumerate(NAMES):
                    allsectors.append(dict(**keys,sector=name,**{k:a[k][j] for k in 'q p pm lab K orders pending hd hm gd gm stockd stockm exp rex imports rents tax prod'.split()},
                                          raw=a.get('initial_orders',a['orders'])[j]))
                for j in range(3):
                    families.append(dict(**keys,group=j,**{k:a[k][j] for k in 'w endow ls ld leisure spend net gross oldb mature disposable'.split()},
                    **{k:a.get(k,np.zeros(3))[j]for k in 'old_queue new_queue release accrued'.split()},
                    **{f'q{i}':a['hhq'][j,i]for i in range(20)},**{f'floor{i}':plan[2025]['a']['hhq'][j,i]*(1+par.pop)**(y-2025)*.85 for i in BASIC}))
    for name,data in [('annual',rows),('sectors',allsectors),('groups',families),('ballot',menu),('comparison',report)]:save(name,data)
    print('paths',len(rows),len(tests),flush=True)
    # Pre-announce separate diagnostic cases. Keep the original central assumptions aside.
    trials=[];scale=[]
    for rule_name,r in [('designed',Rule()),('no_feedback',Rule(gain=0.)),('median',Rule(vote='median')),('no_soft_safeguard',Rule(protect=False)),
            ('neutral',Rule(vote='neutral')),('no_floor',Rule(floor=0)),('liquid',Rule(release=1.)),('half_liquid',Rule(release=.50)),
            ('work_shorter',Rule(ceiling=.95)),('forecast_plus10',Rule(forecast=.10)),('forecast_minus10',Rule(forecast=-.1)),
            ('no_emergency',Rule(urgent=.9)),('quarter_loss',Rule(strength=.25)),('half_loss',Rule(strength=.50)),('tenth_loss',Rule(strength=.10))]:
        for case in ['base','joint','cash','both']:
            if rule_name.endswith('loss') and case not in ('base','joint'):continue
            try:
                h=attempt(case,plan,par,r)
                if case=='base':b=h
                trials.append(dict(rule=rule_name,case=case,status='ok',**compare(h,b)))
                if case=='joint' and rule_name in ('quarter_loss','half_loss','tenth_loss','designed'):
                    o=refpath(par,case,strength=r.strength);stats(o,plan,par)
                    for m,hh,bb in [('old',o,plan),('new',h,b)]:
                        scale.append(dict(policy=m,strength=r.strength,**compare(hh,bb)))
            except Reopen as ex:
                trials.append(dict(rule=rule_name,case=case,status=str(ex)))
                if case=='base':break
    save('ablation',trials);save('severity',sorted(scale,key=lambda v:v['strength']))
    print('price trials',flush=True)
    delay.run(tests)
    print('done')
if __name__=='__main__':main()
