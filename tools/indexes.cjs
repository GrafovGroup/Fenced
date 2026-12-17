/* Exercise the file-based catalogues with Internet requests disabled. */
const {chromium}=require('playwright'), assert=require('node:assert/strict'),fs=require('node:fs');
const {pathToFileURL}=require('node:url');
(async()=>{
 const report={checks:[],errors:[]};
 const b=await chromium.launch({channel:'chrome',args:['--host-resolver-rules=MAP * ~NOTFOUND']});
 try{
  for (const width of [390,1440]){
   const p=await b.newPage({viewport:{width,height:900}});
   p.setDefaultTimeout(8000);
   p.on('pageerror',e=>report.errors.push(String(e)));
   p.on('console',m=>{if(m.type()==='error')report.errors.push(m.text().slice(0,250))});
   await p.route(/^https?:/,r=>{report.errors.push(r.request().url());return r.abort()});
   const load=async path=>{await p.goto(pathToFileURL(path).href);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);};
   await load('content/index.html');
   assert((await p.innerText('#status')).includes('492 paths'));
   await p.selectOption('#locale','fr');await p.selectOption('#scope','canonical');
   assert((await p.innerText('#status')).includes('178 paths'));
   await p.fill('#term','cloture');assert(await p.locator('article').count()>0);
   await p.click('#clear');await p.click('#next');assert((await p.innerText('#status')).startsWith('25'));
   report.checks.push([width,'bilingual search and pagination']);
   await load('docs/resources.html');
   assert((await p.innerText('#count')).includes('3342'));
   await p.selectOption('#kind','asset');await p.fill('#q','woff2');
   assert.equal(await p.locator('article').count(),28);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
   report.checks.push([width,'response inventory and font filter']);
   await load('reference/index.html');
   assert.equal(await p.locator('article').count(),426);
   await p.selectOption('#language','fr');await p.selectOption('#device','mobile');
   await p.fill('#search','soumission');await p.locator('article:visible a').first().click();
   await p.locator('dialog[open]').waitFor();await p.locator('#full').evaluate(x=>x.decode());
   await p.click('#zoom');await p.click('#close');report.checks.push([width,'gallery filters, viewer and zoom']);
   await p.close();
  }
  report.ok=report.errors.length===0;console.log(report);
  fs.writeFileSync(process.argv[2],JSON.stringify(report,null,2)+'\n');assert(report.ok);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
