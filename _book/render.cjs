const {chromium}=require('C:/Users/qiurui/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')
const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url')
const title='民主计划经济的制度设计'
const stem=path.join(process.cwd(),title,title)
const temp=path.join(process.cwd(),'_book')
async function work(b){
 const p=await b.newPage({viewport:{width:1340,height:985}})
 let errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 await p.route(/^https?:/,route=>route.abort())
 await p.goto(pathToFileURL(stem+'.html').href)
 await p.evaluate(()=>document.fonts.ready)
 const info=await p.evaluate(()=>{
 let tests=[]
 for(const block of document.querySelectorAll('.exp')){
  const answer=block.querySelector('.answer'),t1=answer.textContent,m=block.querySelector('input')
  m.value=m.max;m.dispatchEvent(new Event('input',{bubbles:true}))
  const t2=answer.textContent;(block.querySelector('button.reset')||block.querySelector('button')).click()
  tests.push([t1,t2,t1===answer.textContent])
 }
 return [tests,document.querySelectorAll('math').length,document.querySelectorAll('figure').length,[...document.querySelectorAll('a[href^="#"]')].filter(x=>!document.querySelector(x.hash)).length]
 })
 console.log('reader',JSON.stringify(info),errors)
 if(info[0].length!==7||info[0].some(x=>x[0]===x[1]||!x[2])||info[3]||errors.length)throw Error('reader test')
 await p.screenshot({path:path.join(temp,'reader.png')})
 await p.setViewportSize({width:375,height:820})
 await p.evaluate(()=>document.querySelector('#ch4').scrollIntoView())
 await p.waitForTimeout(150)
 console.log('mobile width',await p.evaluate(()=>document.documentElement.scrollWidth))
 await p.screenshot({path:path.join(temp,'mobile.png')})
 await p.setViewportSize({width:1100,height:1100})
 await p.emulateMedia({media:'print'})
 let meta=await p.evaluate(async()=>{
  await document.fonts.ready
  const tocdata=[],pageinfo=[],problems=[]
  const cover=document.querySelector('.cover')
  const chapters=[...document.querySelectorAll('main section')]
  document.body.className='press'
  document.body.replaceChildren()
  const addPage=(klass='')=>{
   const div=document.createElement('div')
   div.className='sheet '+klass;document.body.append(div)
   return div
  }
  const top=addPage('front');top.appendChild(cover)
  const index=addPage('index');index.id='index'
  function furniture(s,title,num){
    s.insertAdjacentHTML('beforeend','<div class="frame"><span>民主计划经济的制度设计</span><span>'+title+'</span></div><div class="folio"><a href="#index" style="text-decoration:none;color:inherit">返回目录</a><b>'+String(num).padStart(2,'0')+'</b></div>')
  }
  furniture(index,'目录',2)
  index.insertAdjacentHTML('beforeend','<h2>目录</h2><p class="inote">以河湾市的送餐计划为线索，从一张工资单读到跨地区的物资平衡。需要的数学基础为导数、矩阵乘法和初等概率。</p>')
  let number=2
  for(const [chapter,sec] of chapters.entries()){
   sec.querySelectorAll('.exp').forEach(x=>x.remove())
   sec.querySelectorAll('a:not([href^="http"])').forEach(x=>{x.removeAttribute('href');x.className='local'})
   const tmp=addPage()
   tmp.innerHTML='<div class="pagebody"></div>'
   const box=tmp.firstChild
   const data=sec.dataset
   const nodes=[...sec.children]
   nodes.forEach(x=>box.appendChild(x))
   const height=950
   const results=[]
   function fit(size,lh){
    tmp.style.setProperty('--s',size+'px')
    tmp.style.setProperty('--lh',lh)
    const heights=nodes.map(x=>x.getBoundingClientRect().height)
    const L=nodes.length
    const dp=Array(L+1).fill(null)
    dp[0]={score:0,path:[]}
    for(let t=1;t<=L;t++){
     let h=0
     for(let s=t-1;s>=0;s--){
      h+=heights[s]
      if(h>height)break
      if(!dp[s]||nodes[t-1].matches('h2,h3'))continue
      if(s===0&&t<2)continue
      const gate= t>=L||nodes[t].matches('h3')?0:
       nodes[t].matches('.eq')?0.068:nodes[t-1].matches('.eq')?0.060:
       nodes[t].matches('.tableframe,figure')?0.025:0.012
      let cost=dp[s].score+0.17+((height-h)/height)**2+gate
      if(!dp[t]||dp[t].score>cost)dp[t]={score:cost,path:[...dp[s].path,[s,t,h]]}
     }
    }
    let z=dp[L]
    if(z)results.push({...z,size,lh,adj:z.score+Math.abs(size-15.4)*.098+Math.abs(lh-1.83)*.78})
   }
   for(let [x,y] of [[15.4,1.83],[15.2,1.81],[15.0,1.80],[14.8,1.77],[14.6,1.75],[14.35,1.73],[15.6,1.85],[15.8,1.87],[16,1.90]])fit(x,y)
   const z=results.sort((a,b)=>a.adj-b.adj)[0]
   tmp.remove()
   if(data.group)index.insertAdjacentHTML('beforeend','<div class="tocgroup">'+data.group+'</div>')
   index.insertAdjacentHTML('beforeend','<a class="tocline" href="#'+sec.id+'"><span>'+data.num+'</span><b>'+data.title+'</b><em>'+(number+1)+'</em></a>')
   for(let [s,t,h] of z.path){
    const sheet=addPage()
    if(s===0)sheet.id=sec.id
    sheet.style.setProperty('--s',z.size+'px')
    sheet.style.setProperty('--lh',z.lh)
    furniture(sheet,data.num+'　'+data.short,++number)
    const body=document.createElement('div');body.className='pagebody'
    sheet.appendChild(body)
    nodes.slice(s,t).forEach(x=>body.appendChild(x))
    const ht=body.getBoundingClientRect().height
    pageinfo.push([number,chapter,z.size,Math.round(ht),nodes[s].textContent.slice(0,15),nodes[t-1].textContent.slice(-10)])
    if(ht>height+1)problems.push('page height '+number)
    body.querySelectorAll('p,.tableframe,math').forEach(x=>{if(x.clientWidth&&x.scrollWidth>x.clientWidth+4)problems.push([number,x.localName,x.scrollWidth,x.clientWidth,x.textContent.slice(0,30)])})
   }
  }
  index.insertAdjacentHTML('beforeend','<div class="tocafter">点击章名跳转，页脚可返回目录。正文中蓝绿色文字指向外部文献。随书网页版可调节算例参数，复算资料含原始表、程序和逐组结果。</div>')
  let last=index.lastChild.getBoundingClientRect().bottom-index.getBoundingClientRect().top
  return {pageinfo,problems,last}
 })
 console.log(meta.pageinfo.map(row=>row.join(' ')).join('\n'))
 console.log('issues',meta.problems,'last toc',meta.last)
 fs.writeFileSync(path.join(temp,'layout.json'),JSON.stringify(meta))
 await p.pdf({path:stem+'.pdf',format:'A4',printBackground:true,preferCSSPageSize:true,tagged:true,outline:true})
}
;(async()=>{let b=await chromium.launch({channel:'chrome',headless:true});try{await work(b)}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
