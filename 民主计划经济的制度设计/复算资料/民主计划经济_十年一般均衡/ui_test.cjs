// Optional HTML smoke test with a local Playwright installation and Chrome.
const {chromium}=require("playwright");
const {pathToFileURL}=require('url'),path=require('path'),assert=require('node:assert/strict');
(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true});
try{
 const p=await b.newPage({viewport:{width:1300,height:920}});
 let errors=[];p.on('pageerror',e=>errors.push(String(e)));
 await p.route(/^https?:/,route=>route.abort());
 await p.goto(pathToFileURL(path.resolve(__dirname,'十年一般均衡实验.html')).href);
 for(const width of [1300,390,340]){
  await p.setViewportSize({width,height:850});
  const test=await p.evaluate(()=>{
    const $=s=>document.querySelector(s),select=$('#scenario'),input=$('#year');
    let count=0,bad=0;
    for(let option of select.options){
      select.value=option.value;select.dispatchEvent(new Event('change'));
      for(let y=2026;y<=2035;y++){
        input.value=y;input.dispatchEvent(new Event('input'));
        if($('#yr').innerText!==String(y)||document.querySelectorAll('#cards b').length!==6||/NaN|undefined|Infinity/.test($('.lab').innerText)) bad++;
        count++;
      }
    }
    select.value='joint';input.value=2030;input.dispatchEvent(new Event('input'));
    return {count,bad,overflow:document.documentElement.scrollWidth-innerWidth,figures:document.querySelectorAll('svg').length,check:$('#cards').textContent.includes('−6.77%')};
  });
  console.log(width,test);
  assert.deepEqual(test,{count:140,bad:0,overflow:0,figures:4,check:true});
 }
 assert.deepEqual(errors,[]);
} finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
