const {chromium}=require('playwright'),{pathToFileURL}=require('url'),path=require('path'),assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true});
try {
const page=await browser.newPage();const errors=[];
page.on('pageerror',e=>errors.push(String(e)));await page.route(/^https?:/,r=>r.abort());
await page.goto(pathToFileURL(path.join(__dirname,'协调机制与十年复验.html')).href);
for(const width of [1280,390,340]){
await page.setViewportSize({width,height:900});
const res=await page.evaluate(()=>{
let n=0,fails=0;
for (const op of el('cs').options){
 el('cs').value=op.value;
 for(let y=2026;y<=2035;y++){
  el('yr').value=y;el('yr').dispatchEvent(new Event('input'));
  if(now.result!==Number(document.querySelector('.chosen td').innerText.split(' ')[1])-1)fails++;
  if(document.documentElement.scrollWidth>innerWidth)fails++;
  for(let i=0;i<now.rule.length;i++){
   const k=now.options.length;
   vx.forEach((v,j)=>{v.value=(Math.floor(i/k**(2-j))%k).toString()});
   vx[0].dispatchEvent(new Event('change'));n++;
   if(/undefined|NaN/.test(el('call').innerText)||!document.querySelector('.chosen'))fails++;
  }
  el('reset').click();
 }
}
return {fails,n,figures:document.querySelectorAll('svg').length}
});
console.log(width,res);assert.equal(res.fails,0);assert.equal(res.n,3050);assert.equal(res.figures,3)
}assert.deepEqual(errors,[]);
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
