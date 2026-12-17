(()=>{
const el=id=>document.getElementById(id)
const mobile=matchMedia('(max-width:880px)')
function adapt(){el('menu').open=!mobile.matches}
adapt()
mobile.addEventListener('change',adapt)
const links=[...document.querySelectorAll('.entry')]
const main=document.querySelector('main')
const cover=el('cover')
const chapters=[...document.querySelectorAll('main>section')]

function trial(ch,word,title,controls,compute,hint){
 const target=[...el('ch'+ch).querySelectorAll('p')].find(p=>p.textContent.includes(word))
 if(!target)throw new Error(word)
 const block=document.createElement('aside')
 block.className='exp'
 block.innerHTML='<h4>'+title+'</h4>'+controls.map(([label,min,max,step,init,unit])=>'<label>'+label+'<output></output><input type="range" min="'+min+'" max="'+max+'" step="'+step+'" value="'+init+'" aria-label="'+label+'"></label>').join('')+'<div aria-live="polite" class="answer"></div><div class="hint">'+hint+'</div><button type="button">恢复书中设定</button>'
 target.after(block)
 const inputs=[...block.querySelectorAll('input')],outputs=block.querySelectorAll('output')
 function run(){
  const v=inputs.map((e,i)=>{outputs[i].textContent=e.value+controls[i][5];return +e.value})
  block.querySelector('.answer').textContent=compute(...v)
 }
 block.querySelector('button').onclick=()=>{inputs.forEach((e,i)=>e.value=controls[i][4]);run()}
 block.addEventListener('input',run);run()
}
trial(3,'10,500','试算一张工资单',[['清晨班次',0,160,4,40,' 小时'],['基准时薪',25,70,1,40,' 元']],(m,b)=>'当月劳动报酬 '+(b*((160-m)*1.35+m*1.55)).toFixed(2)+' 元，计入分红、奖励和税费后到手 '+(b*((160-m)*1.35+m*1.55)+1540).toFixed(2)+' 元。','总工时固定为 160 小时。其余加成、税费和分红保持书中的示例值。')
trial(4,'影子价格','多一度电能多送多少份饭',[['每日新增毛电量',450,900,5,675,' 千瓦时'],['每份厨房及配送用电',0.45,0.75,0.01,0.60,' 千瓦时']],(e,c)=>{let q=Math.min(1000,Math.floor(.8*e/c+1e-8));return '可送达 '+q+' 份，还需另找 '+(1000-q)+' 份。满足全部需求需要 '+(1000*c/.8).toFixed(1)+' 千瓦时毛电量。'},'按整份计。电力系统自用比例为 20%，其他投入假定充足。')
trial(6,'选择随即反转','合同签几年会改变方案排序',[['服务年数',1,10,1,5,' 年'],['社会折现率',0,10,0.5,3,'%']],(t,r)=>{let f=r?(1-(1+r/100)**(-t))/(r/100):t;let a=[20*f,60+4*f,100+2*f];return '甲、乙、丙三案的支出现值依次为 '+a.map(x=>x.toFixed(2)).join('、')+' 万元。按现值最小选择'+['甲','乙','丙'][a.indexOf(Math.min(...a))]+'案。'},'服务同质，设备无残值，未给其他公共用途估值。')
trial(10,'有效时间，只够','比较两道参考题所需的 B300 数量',[['地区数',10,80,1,31,' 个'],['交付窗口',0.5,10,0.5,2,' 小时'],['单卡应用速度相对 H200',0.25,2,0.05,1,' 倍']],(r,h,s)=>{
 const z=r*10000*12*35
 function one(t,n){let duration=3*t*z/(s*n);let k=Math.floor(h*3600*.7/duration);return (duration/60).toFixed(2)+' 分钟／情景，'+(k?Math.ceil(32/k)+' 张卡':'单情景超时')}
 return '供应链题折算为 '+one(224,403000100)+'。生产库存题折算为 '+one(2358,500049700)+'。'},'一万组产品、十二个月、三十二个情景、每情景顺序求解三次，可调度率 70%。仅含全国连续规划。')
trial(11,'两期纠正在无误判时原本','一次违约之后，合作还能恢复吗',[['纠正期限（13 代表永久）',1,13,1,2,' 期'],['折现因子 δ',0.10,0.90,0.02,0.40,''],['误判率 q',0,15,1,5,'%'],['违约检出率 d',50,100,2,90,'%']],(L,del,qp,dp)=>{
 const q=qp/100,d=dp/100,gain=20,loss=40
 if(d<=q)return '检出率须大于误判率，当前核验信号无法区分合作与违约。'
 const perm=(L>=13)
 const A=perm?(del/(1-del)):(del*(1-del**L)/(1-del))
 const eps=1e-10
 const deter=(d-q)*loss*A/(1+q*A),rawMargin=deter-gain
 const margin=Math.abs(rawMargin)<eps?0:rawMargin
 const denom=(d-q)*loss-q*gain
 const pi=perm?(q>0?0:100):(100/(1+q*L))
 const lbl=perm?'永久惩罚':(L+' 期纠正')
 const feas=denom>eps&&(perm||L*denom>gain+eps)
 return lbl+'下，预期威慑收益 '+deter.toFixed(2)+'（当期违约净利 20），激励余量 '+(margin>=0?'+':'')+margin.toFixed(2)+(margin>=0?'（满足约束）':'（不足以约束）')+'；全员诚实合作时长期正常占比约 '+pi.toFixed(2)+'%。'+(feas?'':' 当前噪声下该期限对任意折现因子均无法满足约束。')
},'基准设定：合作收益 R=100、违约收益 T=120、低合作收益 P=60。本实验仅检验单次偏离激励与误判反事实占比，不代表现实合作率预测。')

function hewanEquilibrium(E,eta,mode='linear',rounds=6){
 if(!Number.isFinite(E)||E<=0)throw new RangeError('毛电量必须大于零')
 if(!Number.isFinite(eta)||eta<0)throw new RangeError('调价步长必须是非负有限数')
 if(mode!=='linear'&&mode!=='exp')throw new RangeError('未知调价模式')
 const Ecrit=843.75,cost=6,m=E/0.75,x=Math.min(m,1125)
 const pStar=18000/x-10,D=18000-16*x,y=90-0.05*x,F=180-0.1*x,L=270-F,mu=(pStar-cost)/0.75
 const result={E,eta,mode,x,pStar,D,y,F,L,mu,pHigh:6+32400/m,prices:[6],events:[],localFactor:null,verdict:''}
 if(E>=Ecrit){
  result.prices=Array(rounds+1).fill(6)
  result.verdict='电力容量充足，初始价格已达到均衡。'
  return result
 }
 const a=3*eta/8,factor=1-a,eps=1e-10
 result.localFactor=factor
 if(Math.abs(eta)<eps)result.verdict='步长为零，价格保持不变。'
 else if(Math.abs(a-1)<eps)result.verdict=mode==='linear'?'线性比例规则在内部区间一步到达均衡。':'一阶误差消失，均衡附近具有二次收敛特征。'
 else if(Math.abs(a-2)<eps)result.verdict=mode==='linear'?'临界步长，内部线性规则产生等幅二周期。':'临界步长，均衡附近仍会缓慢交替收敛。'
 else if(a<1)result.verdict='均衡附近单调收敛。'
 else if(a<2)result.verdict='均衡附近交替收敛。'
 else result.verdict='均衡局部不稳定，可能出现持续振荡或越界。'
 let p=cost
 for(let k=0;k<rounds;k++){
  const dividend=m*(p-cost)
  let demand
  if(dividend<=32400){demand=5*(10800+dividend)/(8*p)}
  else{
   demand=5*dividend/(6*p)
   result.events.push({round:k,type:'zero-labour',message:'预期分红过高，劳动供给降至零。'})
  }
  const gap=(demand-m)/m
  const next=mode==='linear'?p*(1+eta*gap):p*Math.exp(eta*gap)
  if(!Number.isFinite(next)){
   result.events.push({round:k+1,type:'overflow',message:'价格计算超出数值范围，停止迭代。'})
   break
  }
  const candidate=Math.abs(next-cost)<eps?cost:next
  result.prices.push(candidate)
  if(candidate<=0){
   result.events.push({round:k+1,type:'nonpositive-price',message:'出现非正价格，原调价规则失效。'})
   break
  }
  if(candidate<cost){
   result.events.push({round:k+1,type:'below-cost',message:'价格跌破6元，满负荷供给假设失效。'})
   break
  }
  p=candidate
 }
 return result
}
window.__hewanEquilibrium=hewanEquilibrium

;(()=>{
 const ch12=el('ch12')
 if(!ch12)return
 const target=[...ch12.querySelectorAll('p')].find(p=>p.textContent.includes('两种规则的一阶局部稳定条件完全相同'))
 if(!target)throw new Error('ch12 eq anchor')
 const block=document.createElement('aside')
 block.className='exp'
 block.id='exp-ge'
 const presets=[['0',0],['1',1],['2',2],['8/3',8/3],['4',4],['16/3',16/3],['5.5',5.5]]
 block.innerHTML=
  '<h4>试算河湾市一般均衡与六轮迭代轨迹</h4>'+
  '<label>每日新增毛电量 E<output class="out-e"></output><input class="in-e" type="range" min="450" max="900" step="3.75" value="675" aria-label="每日新增毛电量 E"></label>'+
  '<label>调价步长 η<output class="out-eta"></output><input class="in-eta" type="range" min="0" max="6" step="0.05" value="2" aria-label="调价步长 η"></label>'+
  '<div class="presets" role="group" aria-label="调价规则"><span>规则：</span><button type="button" data-mode="linear" class="on">线性比例调价</button><button type="button" data-mode="exp">指数调价</button></div>'+
  '<div class="presets" role="group" aria-label="关键步长预设"><span>关键步长：</span>'+presets.map(([lbl],i)=>'<button type="button" data-preset="'+i+'">η='+lbl+'</button>').join('')+'</div>'+
  '<div class="plot" aria-label="六轮价格轨迹图"></div>'+
  '<div aria-live="polite" class="answer"></div>'+
  '<div class="hint">模型边界：毛电量 Ecrit=843.75 kWh（对应 1,125 份）；低于此值时供电约束绑定，满负荷下成本底线为 6 元。若某轮跌破 6 元或出现非正价格，原满负荷调价规则失效并立即停止迭代。</div>'+
  '<button type="button" class="reset">恢复书中设定</button>'
 target.after(block)
 const inE=block.querySelector('.in-e'),inEta=block.querySelector('.in-eta')
 const outE=block.querySelector('.out-e'),outEta=block.querySelector('.out-eta')
 const modeBtns=[...block.querySelectorAll('button[data-mode]')]
 const presetBtns=[...block.querySelectorAll('button[data-preset]')]
 const plotBox=block.querySelector('.plot'),ansBox=block.querySelector('.answer')
 let mode='linear',etaExact=null,etaLabel=''

 function renderPlot(r){
  const W=560,H=195,padL=54,padR=24,padT=20,padB=32
  const ps=r.prices.filter(v=>Number.isFinite(v))
  const maxP=Math.max(r.pStar,6,...ps)
  const minP=Math.min(6,r.pStar,...ps)
  const useLog=maxP>40&&minP>0
  const mapV=v=>useLog?Math.log10(Math.max(v,0.1)):v
  let lo=mapV(useLog?Math.min(4,minP):Math.min(4.5,minP-1))
  let hi=mapV(useLog?maxP*1.25:maxP*1.12+1)
  if(hi-lo<1e-6){lo-=1;hi+=1}
  const X=i=>padL+(W-padL-padR)*(i/6)
  const Y=v=>padT+(H-padT-padB)*(1-(mapV(v)-lo)/(hi-lo))
  const yStar=Y(r.pStar),yCost=Y(6)
  const pts=r.prices.map((v,i)=>X(i).toFixed(1)+','+Y(v).toFixed(1)).join(' ')
  const bad=r.events.some(e=>e.type==='below-cost'||e.type==='nonpositive-price')
  const dots=r.prices.map((v,i)=>{
   const isLastBad=bad&&i===r.prices.length-1
   const col=isLastBad?'#b42318':'#113442'
   return '<circle cx="'+X(i).toFixed(1)+'" cy="'+Y(v).toFixed(1)+'" r="4" fill="'+col+'" stroke="white" stroke-width="1.5"><title>p'+i+' = '+v.toFixed(4)+'</title></circle>'
  }).join('')
  const xTicks=[0,1,2,3,4,5,6].map(i=>'<text x="'+X(i).toFixed(1)+'" y="'+(H-10)+'" text-anchor="middle" font-size="11" fill="#516671">第'+i+'轮</text>').join('')
  const yLbl=useLog?'价格（元，对数刻度）':'价格（元）'
  plotBox.innerHTML=
   '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="河湾市六轮价格轨迹图">'+
   '<line x1="'+padL+'" y1="'+(H-padB)+'" x2="'+(W-padR)+'" y2="'+(H-padB)+'" stroke="#cadad7" stroke-width="1"/>'+
   '<line x1="'+padL+'" y1="'+padT+'" x2="'+padL+'" y2="'+(H-padB)+'" stroke="#cadad7" stroke-width="1"/>'+
   '<line x1="'+padL+'" y1="'+yCost.toFixed(1)+'" x2="'+(W-padR)+'" y2="'+yCost.toFixed(1)+'" stroke="#9a482a" stroke-dasharray="4 3" stroke-width="1.2"/>'+
   '<text x="'+(W-padR-2)+'" y="'+(yCost-4).toFixed(1)+'" text-anchor="end" font-size="10.5" fill="#9a482a">成本底线 6 元</text>'+
   '<line x1="'+padL+'" y1="'+yStar.toFixed(1)+'" x2="'+(W-padR)+'" y2="'+yStar.toFixed(1)+'" stroke="#086b64" stroke-dasharray="5 3" stroke-width="1.4"/>'+
   '<text x="'+(padL+4)+'" y="'+(yStar-5).toFixed(1)+'" font-size="10.5" fill="#086b64">均衡 p*='+r.pStar.toFixed(2)+' 元</text>'+
   '<polyline fill="none" stroke="#113442" stroke-width="2.2" points="'+pts+'"/>'+
   dots+xTicks+
   '<text x="'+padL+'" y="13" font-size="11" fill="#516671">'+yLbl+'</text>'+
   '</svg>'
 }

 function run(){
  const E=+inE.value
  const eta=(etaExact!==null)?etaExact:+inEta.value
  outE.textContent=E.toFixed(2)+' 千瓦时'
  outEta.textContent=etaExact!==null?(etaLabel+' (≈'+eta.toFixed(4)+')'):eta.toFixed(2)
  modeBtns.forEach(b=>b.classList.toggle('on',b.dataset.mode===mode))
  presetBtns.forEach((b,i)=>b.classList.toggle('on',Math.abs(eta-presets[i][1])<1e-9))
  const r=hewanEquilibrium(E,eta,mode,6)
  renderPlot(r)
  const traj=r.prices.map(v=>v.toFixed(4)).join(' → ')
  const capacityStatus=Math.abs(E-843.75)<1e-10
   ?'供电恰达临界值 843.75 kWh，容量全部使用，影子租金为零'
   :(E>843.75?'供电超过临界值 843.75 kWh，存在剩余容量':'供电低于临界值 843.75 kWh，存在正稀缺租金')
  const existMsg='给定计价基准下的唯一均衡（'+capacityStatus+'）：p* = '+r.pStar.toFixed(2)+' 元，x = '+r.x.toFixed(2)+' 份，D = '+r.D.toFixed(2)+' 元，μ = '+r.mu.toFixed(2)+' 元/度，L = '+r.L.toFixed(2)+' 小时。'
  const stabMsg=r.localFactor===null
   ?r.verdict
   :(r.verdict+'（一阶局部因子 1−3η/8 = '+r.localFactor.toFixed(4)+'）')
  const boundMsg=r.events.length
   ?r.events.map(e=>'第 '+e.round+' 轮触发［'+e.type+'］：'+e.message).join('；')
   :(r.E>=843.75?'全程保持在 6 元均衡。':(Math.abs(r.eta)<1e-10?'未越界，但步长为零尚未向均衡移动。':'六轮轨迹全程保持在 6 元成本线以上，未触发模型越界。'))
  ansBox.textContent='① 均衡存在性：'+existMsg+' ② 局部稳定性：'+stabMsg+' ③ 六轮越界检查：'+boundMsg+' 轨迹（p0→p'+(r.prices.length-1)+'）：'+traj+'。'
 }

 inE.addEventListener('input',run)
 inEta.addEventListener('input',()=>{etaExact=null;etaLabel='';run()})
 modeBtns.forEach(b=>b.addEventListener('click',()=>{mode=b.dataset.mode;run()}))
 presetBtns.forEach((b,i)=>b.addEventListener('click',()=>{
  etaExact=presets[i][1];etaLabel=presets[i][0]
  inEta.value=String(Math.min(6,Math.max(0,Math.round(etaExact*20)/20)))
  run()
 }))
 block.querySelector('button.reset').addEventListener('click',()=>{
  inE.value='675';inEta.value='2';mode='linear';etaExact=null;etaLabel='';run()
 })
 run()
})()

const AMD=(()=>{
 const AXIS='LMH'
 const RANKINGS=['LMH','LHM','MLH','MHL','HLM','HML']
 const DEFAULT=['LMH','MHL','HLM']
 const PARTIES=['消费代表','劳动代表','投资代表']
 const RULES={med:'首选中位数',mid:'孔多塞＋循环选M',end:'孔多塞＋循环选端点',lot:'孔多塞＋循环三档等概率'}
 function validate(profile){if(!Array.isArray(profile)||profile.length!==3||!profile.every(r=>RANKINGS.includes(r)))throw new Error('必须提供三张合法的完整严格排序票')}
 function isSinglePeaked(ranking){if(!RANKINGS.includes(ranking))throw new Error('排序无效');return ranking[2]!=='M'}
 function votesFor(profile,a,b){return profile.filter(r=>r.indexOf(a)<r.indexOf(b)).length}
 function pairwise(profile){
  validate(profile)
  return [['L','M'],['M','H'],['H','L']].map(([a,b])=>{const na=votesFor(profile,a,b);return{a,b,votesA:na,votesB:3-na,winner:na>=2?a:b}})
 }
 function condorcet(profile){return [...AXIS].find(a=>[...AXIS].every(b=>a===b||votesFor(profile,a,b)>=2))??null}
 function firstMajority(profile){return [...AXIS].find(a=>profile.filter(r=>r[0]===a).length>=2)??null}
 function certain(a){return [...AXIS].map(x=>x===a?3:0)}
 function outcome(profile,rule){
  validate(profile)
  if(!Object.hasOwn(RULES,rule))throw new Error('未知表决规则')
  if(rule==='med'){
   const tops=profile.map(r=>r[0]).sort((a,b)=>AXIS.indexOf(a)-AXIS.indexOf(b))
   return certain(tops[1])
  }
  const winner=condorcet(profile)
  if(winner!==null)return certain(winner)
  if(rule==='mid')return certain('M')
  if(rule==='end'){
   const ex=profile.filter(r=>r[2]==='M')
   if(ex.length!==1)throw new Error('三方严格排序的循环结构核验失败')
   return certain(ex[0][1])
  }
  return [1,1,1]
 }
 function expectedUtility(units,truth,v){return (units[AXIS.indexOf(truth[0])]+v*units[AXIS.indexOf(truth[1])])/3}
 function evaluateDeviation(before,after,truth){
  const delta=[...truth].map(a=>after[AXIS.indexOf(a)]-before[AXIS.indexOf(a)])
  const gainUnits=Math.max(0,delta[0],-delta[2])
  if(gainUnits===0)return{profitable:false,supremum:0,witness:null}
  const v=delta[0]>=-delta[2]?0.1:0.9
  const uBefore=expectedUtility(before,truth,v),uAfter=expectedUtility(after,truth,v)
  if(uAfter<=uBefore+1e-12)throw new Error('改报收益例证核验失败')
  return{profitable:true,supremum:gainUnits/3,witness:{firstUtility:1,middleUtility:v,lastUtility:0,before:uBefore,after:uAfter,gain:uAfter-uBefore}}
 }
 function inspect(profile,rule){
  validate(profile)
  const before=outcome(profile,rule)
  let count=0,maxGain=0,example=null
  for(let i=0;i<3;i++){
   const truth=profile[i]
   for(const claim of RANKINGS){
    if(claim===truth)continue
    const changed=[...profile];changed[i]=claim
    const after=outcome(changed,rule)
    const check=evaluateDeviation(before,after,truth)
    if(!check.profitable)continue
    count++
    if(check.supremum>maxGain+1e-12){
     maxGain=check.supremum
     example={partyIndex:i,party:PARTIES[i],truth,claim,before:before.map(x=>x/3),after:after.map(x=>x/3),supremum:check.supremum,witness:check.witness}
    }
   }
  }
  return{rule,label:RULES[rule],units:before,probabilities:before.map(x=>x/3),profitableCount:count,hasDeviation:count>0,maxGain,example}
 }
 function analyze(profile=DEFAULT){
  validate(profile)
  const sp=profile.map(isSinglePeaked),winner=condorcet(profile)
  return{profile:[...profile],singlePeaked:sp,nonSinglePeakedCount:sp.filter(x=>!x).length,pairwise:pairwise(profile),condorcetWinner:winner,cycle:winner===null,firstMajority:firstMajority(profile),results:Object.keys(RULES).map(r=>inspect(profile,r))}
 }
 function frontier(t){
  if(!Number.isInteger(t)||t<0||t>1000)throw new Error('滑块刻度必须是 0 至 1000 的整数')
  const weightA=t/1000,weightB=(1000-t)/1000
  return{t,q:(2000+t)/3000,epsilon:t/3000,weightA,weightB}
 }
 function mixture(profile,t){
  validate(profile)
  const f=frontier(t),maj=firstMajority(profile)
  const a=maj===null?[1/3,1/3,1/3]:certain(maj).map(x=>x/3)
  const b=[...AXIS].map(x=>profile.filter(r=>r[0]===x).length/3)
  return{...f,majority:maj,distributionA:a,distributionB:b,probabilities:a.map((x,j)=>f.weightA*x+f.weightB*b[j])}
 }
 function auditAll(){
  const stats={}
  for(const rule of Object.keys(RULES))stats[rule]={profiles:0,opportunities:0,profitableReports:0,singlePeakedOpportunities:0,maxGain:0}
  let cycles=0
  for(const x of RANKINGS)for(const y of RANKINGS)for(const z of RANKINGS){
   const a=analyze([x,y,z])
   if(a.cycle)cycles++
   for(const r of a.results){
    const s=stats[r.rule];s.profiles++;s.profitableReports+=r.profitableCount
    if(r.hasDeviation){s.opportunities++;if(a.nonSinglePeakedCount===0)s.singlePeakedOpportunities++}
    s.maxGain=Math.max(s.maxGain,r.maxGain)
   }
  }
  return{cycles,stats}
 }
 return{AXIS,RANKINGS,DEFAULT,PARTIES,RULES,analyze,inspect,outcome,frontier,mixture,auditAll}
})()
window.__AMD=AMD

;(()=>{
 const ch13=el('ch13')
 if(!ch13)return
 const target=[...ch13.querySelectorAll('p')].find(p=>p.textContent.includes('读者可在下方实验框中亲自改换三方严格排序与多数保障概率'))
 if(!target)throw new Error('ch13 amd anchor')
 const block=document.createElement('aside')
 block.className='exp'
 block.id='exp-amd'
 const rankOpts=AMD.RANKINGS.map(r=>'<option value="'+r+'">'+r[0]+' ≻ '+r[1]+' ≻ '+r[2]+(r[2]==='M'?'（非单峰）':'（单峰）')+'</option>').join('')
 const qPresets=[['66⅔%',0],['75%',250],['80%',400],['90%',700],['95%',850],['100%',1000]]
 block.innerHTML=
  '<h4>实验七　当三个人都可能策略性投票时</h4>'+
  '<div class="ballots">'+AMD.PARTIES.map((nm,i)=>'<label>'+nm+'排序<select class="amd-sel" data-idx="'+i+'" aria-label="'+nm+'排序">'+rankOpts+'</select></label>').join('')+'</div>'+
  '<div class="amd-meta" style="font-size:13.5px;color:#385963;margin:4px 0 6px"></div>'+
  '<div class="tableframe"><table class="amd-tbl"><thead><tr><th>表决规则</th><th>结果分布</th><th>有利改报</th><th>最大上确界</th><th>具体改报例证</th></tr></thead><tbody></tbody></table></div>'+
  '<div class="subbox">'+
  '<label>面板 B · 两票共同首选方案的最低当选概率 q<output class="out-q"></output><input id="amd-frontier" type="range" min="0" max="1000" step="1" value="700" aria-label="两票共同首选方案的最低当选概率"></label>'+
  '<div class="presets" role="group" aria-label="多数保障预设"><span>关键保障点：</span>'+qPresets.map(([lbl,tv])=>'<button type="button" data-t="'+tv+'">q='+lbl+'</button>').join('')+'</div>'+
  '<div aria-live="polite" class="answer"></div>'+
  '</div>'+
  '<div class="hint">口径提示：偏好是否单峰、是否存在相容效用下的有利改报机会、以及当事人是否实际虚报属于三个需要分别判断的问题；本程序仅计算前两项，绝不能凭借非单峰选票推定欺骗。面板 B 的混合机制 A 采用“首选多数”，与面板 A 的孔多塞规则口径不同。</div>'+
  '<button type="button" class="reset">恢复书中设定</button>'
 target.after(block)
 const sels=[...block.querySelectorAll('.amd-sel')]
 const metaBox=block.querySelector('.amd-meta')
 const tbody=block.querySelector('.amd-tbl tbody')
 const inT=block.querySelector('#amd-frontier'),outQ=block.querySelector('.out-q')
 const qBtns=[...block.querySelectorAll('button[data-t]')]
 const ansBox=block.querySelector('.answer')
 sels.forEach((s,i)=>s.value=AMD.DEFAULT[i])

 const fmtDist=u=>u[0]===3?'L（确定）':u[1]===3?'M（确定）':u[2]===3?'H（确定）':'L/M/H 各 1/3'
 const fmtSup=v=>Math.abs(v)<1e-12?'0':Math.abs(v-1)<1e-12?'1':Math.abs(v-1/3)<1e-12?'1/3':Math.abs(v-2/3)<1e-12?'2/3':v.toFixed(4)

 function run(){
  const prof=sels.map(s=>s.value)
  const res=AMD.analyze(prof)
  const spTxt=prof.map((r,i)=>AMD.PARTIES[i]+'（'+(res.singlePeaked[i]?'单峰':'非单峰')+'）').join(' · ')
  const pwTxt=res.pairwise.map(x=>{const w=x.winner,l=(w===x.a?x.b:x.a),vw=Math.max(x.votesA,x.votesB);return w+' 胜 '+l+'('+vw+':'+(3-vw)+')'}).join('，')
  const cwTxt=res.cycle?'无孔多塞胜者（形成多数循环）':('孔多塞胜者为 '+res.condorcetWinner)
  metaBox.textContent='单峰核查（非单峰 '+res.nonSinglePeakedCount+' 票）：'+spTxt+'。两两对比：'+pwTxt+'；'+cwTxt+'。'
  tbody.innerHTML=res.results.map(r=>{
   let ex='无有利单方改报'
   if(r.example){
    const e=r.example,w=e.witness
    ex=e.party+'（'+e.truth+'→'+e.claim+'），取次选效用 '+w.middleUtility+' 时该效用设定下的期望增益 +'+w.gain.toFixed(4)
   }
   return '<tr><td>'+r.label+'</td><td>'+fmtDist(r.units)+'</td><td>'+r.profitableCount+' 次</td><td>'+fmtSup(r.maxGain)+'</td><td>'+ex+'</td></tr>'
  }).join('')
  const t=Number(inT.value)
  const mix=AMD.mixture(prof,t)
  outQ.textContent=t===0?'66⅔%（约 66.7%）':((mix.q*100).toFixed(2)+'%')
  qBtns.forEach(b=>b.classList.toggle('on',Number(b.dataset.t)===t))
  const distStr=mix.probabilities.map((p,j)=>AMD.AXIS[j]+':'+(p*100).toFixed(1)+'%').join(' / ')
  ansBox.textContent='面板 B · 最低多数保障 q = '+(t===0?'2/3（66⅔%）':(mix.q*100).toFixed(2)+'%')+' 时，最优混合权重为机制 A（首选多数／无首选多数等概率）'+((mix.weightA*100).toFixed(1))+'% ＋ 机制 B（等权随机代表）'+((mix.weightB*100).toFixed(1))+'%，最小最坏改报收益上确界 ε*(q) = '+mix.epsilon.toFixed(4)+'。对当前选票（'+prof.join(' / ')+'），混合机制的中选概率为 '+distStr+'。'
 }

 sels.forEach(s=>s.addEventListener('change',run))
 inT.addEventListener('input',run)
 qBtns.forEach(b=>b.addEventListener('click',()=>{inT.value=b.dataset.t;run()}))
 block.querySelector('button.reset').addEventListener('click',()=>{
  sels.forEach((s,i)=>s.value=AMD.DEFAULT[i]);inT.value='700';run()
 })
 run()
})()

// Build non-destructive book pages (Cover + section/subsection spreads)
const pages=[{type:'cover',ch:-1,sec:null,nodes:[cover],label:'封面',chTitle:'封面',sub:''}]
const chStart=[]
const hanzi=s=>(s.match(/[\u4e00-\u9fff]/g)||[]).length
chapters.forEach((sec,ci)=>{
 chStart[ci]=pages.length
 const kids=[...sec.children]
 const groups=[]
 let cur=[]
 for(const node of kids){
  if(node.tagName==='H3'&&cur.length){
   groups.push(cur);cur=[node]
  }else{cur.push(node)}
 }
 if(cur.length)groups.push(cur)
 // Merge short chapter lead-in (<350 hanzi) with first H3 so there are no thin orphan pages
 if(groups.length>1&&groups[0][0].tagName==='H2'&&groups[1][0].tagName==='H3'){
  const leadText=groups[0].slice(1).map(n=>n.textContent).join('')
  if(hanzi(leadText)<350){
   groups[0]=groups[0].concat(groups[1])
   groups.splice(1,1)
  }
 }
 const chLabel=sec.dataset.num+' · '+sec.dataset.short
 groups.forEach((nodes,gi)=>{
  const h3=nodes.find(n=>n.tagName==='H3')
  const sub=gi===0?'':(h3?h3.textContent.trim():'')
  pages.push({type:'sec',ch:ci,sec,nodes,first:gi===0,chTitle:chLabel,sub,label:(gi===0?chLabel:chLabel+' / '+sub)})
 })
})

// Add page numbers to sidebar TOC & mode toggle
links.forEach((a,i)=>{
 const s=document.createElement('span');s.className='pgnum';s.textContent='P.'+(chStart[i]+1);a.appendChild(s)
})
const modeBar=document.createElement('div')
modeBar.className='mode-bar'
modeBar.innerHTML='<button type="button" data-mode="paged" class="on">翻页阅读</button><button type="button" data-mode="scroll">连续滚动</button>'
el('menu').before(modeBar)

// Inject running header & bottom pagination bar into main
const headBar=document.createElement('div')
headBar.className='page-head'
headBar.innerHTML='<div class="crumb"><span class="chname"></span><span class="subcrumb"></span></div><div class="pgbadge"></div>'
main.prepend(headBar)

const pagerBar=document.createElement('div')
pagerBar.className='pager-bar'
pagerBar.innerHTML='<div class="pager-prog"><i></i></div><div class="pager-ctrl"><button type="button" class="pager-btn prev">← 上一页</button><div class="pager-mid"><select aria-label="跳转页面"></select><span class="pgtotal"></span></div><button type="button" class="pager-btn primary next">下一页 →</button></div><div class="pager-hint">快捷键：← / → 翻页 · 左侧目录可直达章节 · 支持切换连续滚动全文检索</div>'
main.append(pagerBar)

const sel=pagerBar.querySelector('select')
pages.forEach((pg,idx)=>{
 const opt=document.createElement('option')
 opt.value=String(idx)
 opt.textContent='第 '+(idx+1)+' 页　'+pg.label
 sel.appendChild(opt)
})
pagerBar.querySelector('.pgtotal').textContent='/ '+pages.length+' 页'

let pageIdx=0
let pagedMode=true

function showPage(idx,scrollTop=true,pushHash=false){
 idx=Math.max(0,Math.min(pages.length-1,idx))
 pageIdx=idx
 const pg=pages[idx]
 cover.classList.toggle('pg-off',pg.type!=='cover')
 chapters.forEach((sec,ci)=>{
  const active=(pg.type==='sec'&&pg.ch===ci)
  sec.classList.toggle('pg-off',!active)
  sec.classList.toggle('subpage',active&&!pg.first)
  if(active){
   const set=new Set(pg.nodes)
   for(const child of sec.children)child.classList.toggle('pg-hide',!set.has(child))
  }
 })
 links.forEach((a,i)=>a.classList.toggle('active',pg.ch===i))
 headBar.querySelector('.chname').textContent=pg.chTitle
 headBar.querySelector('.subcrumb').textContent=pg.sub?('· '+pg.sub):''
 headBar.querySelector('.pgbadge').textContent='第 '+(idx+1)+' / '+pages.length+' 页'
 pagerBar.querySelector('.prev').disabled=(idx===0)
 pagerBar.querySelector('.next').disabled=(idx===pages.length-1)
 pagerBar.querySelector('.pager-prog i').style.width=((idx+1)/pages.length*100).toFixed(2)+'%'
 sel.value=String(idx)
 if(pushHash&&history.replaceState){
  history.replaceState(null,'',idx===0?'#cover':'#p'+(idx+1))
 }
 if(scrollTop)window.scrollTo({top:0,behavior:'instant'})
}

function setMode(mode){
 pagedMode=(mode==='paged')
 document.body.classList.toggle('paged',pagedMode)
 modeBar.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.mode===mode))
 if(pagedMode){
  showPage(pageIdx,true,false)
 }else{
  cover.classList.remove('pg-off')
  chapters.forEach(sec=>{
   sec.classList.remove('pg-off','subpage')
   for(const child of sec.children)child.classList.remove('pg-hide')
  })
  const target=pages[pageIdx].type==='cover'?cover:pages[pageIdx].nodes[0]
  if(target)target.scrollIntoView({block:'start'})
 }
}

modeBar.addEventListener('click',e=>{
 const b=e.target.closest('button[data-mode]')
 if(b)setMode(b.dataset.mode)
})
pagerBar.querySelector('.prev').onclick=()=>showPage(pageIdx-1,true,true)
pagerBar.querySelector('.next').onclick=()=>showPage(pageIdx+1,true,true)
sel.onchange=()=>showPage(+sel.value,true,true)

// Brand & TOC link handling
el('nav').querySelector('.brand').addEventListener('click',e=>{
 if(pagedMode){e.preventDefault();showPage(0,true,true)}
})
links.forEach((a,i)=>a.addEventListener('click',e=>{
 if(mobile.matches)el('menu').open=false
 if(pagedMode){e.preventDefault();showPage(chStart[i],true,true)}
}))

// Keyboard left/right navigation (skip when adjusting sliders or dropdowns)
document.addEventListener('keydown',e=>{
 if(!pagedMode||e.altKey||e.ctrlKey||e.metaKey)return
 const tag=(document.activeElement&&document.activeElement.tagName)||''
 if(tag==='INPUT'||tag==='SELECT'||tag==='TEXTAREA')return
 if(e.key==='ArrowRight'||e.key==='PageDown'){e.preventDefault();showPage(pageIdx+1,true,true)}
 else if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();showPage(pageIdx-1,true,true)}
})

// Touch swipe navigation on mobile
let tx=0,ty=0
main.addEventListener('touchstart',e=>{
 if(!pagedMode||e.touches.length!==1)return
 if(e.target.closest('input,.tableframe,p.eq,figure'))return
 tx=e.touches[0].clientX;ty=e.touches[0].clientY
},{passive:true})
main.addEventListener('touchend',e=>{
 if(!pagedMode||!tx)return
 const dx=e.changedTouches[0].clientX-tx,dy=e.changedTouches[0].clientY-ty
 tx=0
 if(Math.abs(dx)>65&&Math.abs(dx)>Math.abs(dy)*1.8){
  if(dx<0)showPage(pageIdx+1,true,true)
  else showPage(pageIdx-1,true,true)
 }
},{passive:true})

// Scroll spy when in continuous scroll mode
let current=-1
function progress(){
 if(pagedMode)return
 let i=chapters.filter(s=>s.getBoundingClientRect().top<110).length-1
 if(i!==current){links.forEach((a,n)=>a.classList.toggle('active',n===i));current=i}
}
addEventListener('scroll',progress,{passive:true})

// Handle initial hash (#ch4 or #p12 or #cover)
function resolveHash(){
 const h=location.hash
 if(/^#p(\d+)$/.test(h))return Math.max(0,Math.min(pages.length-1,+RegExp.$1-1))
 if(/^#ch(\d+)$/.test(h)){const ci=+RegExp.$1;if(ci>=0&&ci<chStart.length)return chStart[ci]}
 return 0
}
window.addEventListener('hashchange',()=>{if(pagedMode)showPage(resolveHash(),true,false)})

// Initialize in paged mode (unless already in print press mode)
if(!document.body.classList.contains('press')){
 document.body.classList.add('paged')
 showPage(resolveHash(),false,false)
}
})()
