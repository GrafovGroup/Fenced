/* Local recovery drill. Only requests to a fresh loopback server are allowed.
   Usage: node tools/browser.cjs EXPORT RESULTS.json [sample] */
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'), assert=require('node:assert/strict'), {spawn}=require('node:child_process');
const [dir,file,sample]=process.argv.slice(2);
if(!dir||!file)throw Error('Specify the export directory and report file');
const rows=fs.readFileSync('archive/responses.jsonl','utf8').trim().split('\n').map(v=>JSON.parse(v));
const paths=new Set(rows.filter(r=>r.kind==='page'||r.kind==='query').map(r=>r.url.slice('https://fenced.ca'.length)));
const focus=['/','/fr','/fr/soumission','/quote','/faq','/fr/faq','/fr/conseils','/blog','/fr/villes/toronto','/edmonton/chain-link-fence','/fr/clotures/bois','/fences/chain-link','/fences/chain-link/supply','/by-province/ontario','/rental','/industries/residential','/privacy'];
const routes=[...[...paths].filter(p=>!sample||focus.includes(p)||p.includes('?')),'/404','/fr/404'];
const server=spawn(process.env.PYTHON||'python3',['-u','tools/serve.py',dir,'--port','0'],{stdio:['ignore','pipe','inherit']});
let base,browser;
const report={start:new Date().toISOString(),pages:[],interactions:[],errors:[],nonlocal:[],requests:0,failures:[]};
function fail(path,width,e){report.failures.push({path,width,message:String(e).slice(0,550)});}
async function newTab(ctx){
  const p=await ctx.newPage();
  p.on('pageerror',e=>report.errors.push([p.url(),String(e).slice(0,300)]));
  p.on('console',m=>{if(m.type()==='error'&&!(/404/.test(m.text())&&p.url().endsWith('/404')))report.errors.push([p.url(),m.text().slice(0,300)])});
  p.on('response',r=>{if(r.status()>=400&&r.url()!==base+'/404'&&r.url()!==base+'/fr/404')report.errors.push([p.url(),r.status(),r.url()])});
  p.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')report.errors.push([p.url(),r.failure()?.errorText,r.url()])});
  p.setDefaultTimeout(12000);
  return p;
}
async function inspect(p,path,width){
  const isError=['/404','/fr/404'].includes(path);
  const resp=await p.goto(base+path,{waitUntil:'load'});
  assert.equal(resp.status(),isError?404:200);
  assert.equal(p.url(),base+path);
  const row=await p.evaluate(async()=>{
    const all=s=>Array.from(document.querySelectorAll(s)), bad=[];
    await Promise.all([...document.images].map(async img=>{img.loading='eager';try{await img.decode();if(!img.naturalWidth)throw Error('bad image');}catch{bad.push(img.src)}}));
    await document.fonts.ready;
    const a=all('a[href]'),links=a.filter(x=>x.origin===location.origin);
    const local=links.map(x=>x.pathname+x.search);
    const fragments=links.filter(x=>x.hash&&x.pathname===location.pathname&&!document.getElementById(decodeURIComponent(x.hash.slice(1)))).map(x=>x.hash);
    const escapes=a.filter(x=>/^([a-z]+\.)?fenced\.ca$/.test(x.hostname)).map(x=>x.href);
    const alt=all('link[hreflang]').filter(l=>l.hreflang!=='x-default'&&l.hreflang!==document.documentElement.lang).map(x=>new URL(x.href).pathname);
    const toggles=all('.mobile-lang-switch,.nav-links a,.nav-actions a').filter(a=>/^(FR|EN)$/.test(a.textContent.trim())).map(a=>a.pathname);
    return {title:document.title,lang:document.documentElement.lang,h1:document.querySelector('h1')?.textContent.trim(),
      width:innerWidth,height:document.documentElement.scrollHeight,overflow:document.documentElement.scrollWidth-innerWidth,
      images:document.images.length, schema:all('script[type="application/ld+json"]').map(x=>JSON.parse(x.textContent)).length,
      loadedFonts:[...new Set([...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family))].sort(),
      internalLinks:links.length,bad,local,fragments,escapes,alt,toggles,
      selected:document.querySelector('[name="service"]:checked')?.value||null};
  });
  const {bad,local,fragments,escapes,alt,toggles,...metrics}=row;
  report.pages.push({path,...metrics});
  assert.equal(row.width,width);
  assert.deepEqual(bad,[]);assert.deepEqual(fragments,[]);assert.deepEqual(escapes,[]);
  assert.deepEqual([...new Set(local.filter(x=>!paths.has(x)&&!(isError&&x===path)))],[]);
  assert(row.overflow<=1,'overflow '+row.overflow);
  if(isError){assert.equal(row.lang,path==='/fr/404'?'fr-CA':'en-CA');return;}
  assert(row.title&&row.h1,'missing page title or H1');
  assert.equal(row.lang,/^\/fr(\/|\?|$)/.test(path)?'fr-CA':'en-CA');
  assert(row.loadedFonts.length>0,'No web font loaded');
  assert.equal(row.selected,new URL(p.url()).searchParams.get('service'));
  if(alt.length){assert(toggles.length>0);assert.deepEqual([...new Set(toggles)],alt);}
}
async function interactions(ctx,width,fr){
  const p=await newTab(ctx),home=fr?'/fr':'/',quote=fr?'/fr/soumission':'/quote';
  const ok=s=>report.interactions.push({width,home,test:s});
  try{
    await p.goto(base+home);
    if(width<768){
      await p.locator('.hamburger-btn').click();
      const menu=p.locator('#mobile-drawer');
      assert(await menu.isVisible());
      const links=await menu.locator('a[href]').evaluateAll(a=>a.map(x=>x.getAttribute('href')));
      assert(links.length>=6);assert.deepEqual(links.filter(x=>x.startsWith('/')&&!paths.has(x)),[]);
      assert.equal(links.at(-1),fr?'/':'/fr');
      await p.keyboard.press('Escape');assert.equal(await menu.count(),0);
      await p.locator('.hamburger-btn').click();await menu.locator('button').first().click();assert.equal(await menu.count(),0);
      ok('drawer links, Escape and close button');
    }else{
      const buttons=p.locator('.nav-dd-toggle');
      assert.equal(await buttons.count(),4);
      for(const b of await buttons.all()){
        await b.click();assert.equal(await b.getAttribute('aria-expanded'),'true');
        const id=await b.getAttribute('aria-controls');
        assert(await p.locator('#'+id).isVisible());
        await p.keyboard.press('Escape');assert.equal(await b.getAttribute('aria-expanded'),'false');
      }
      ok('four dropdowns and Escape');
    }
    for(const [i,val] of ['supply','rental'].entries()){
      const b=p.locator('.svcpick__opt').nth(i);await b.click();
      assert.equal(await b.getAttribute('aria-pressed'),'true');
      assert.equal(await p.locator('.hq__cta').getAttribute('href'),quote+'?service='+val);
      await b.click();assert.equal(await p.locator('.hq__cta').getAttribute('href'),quote);
    }
    ok('service selection and reset');
    await p.locator('.svcpick__opt').nth(1).click();
    await p.locator('.hq__cta').click();await p.waitForURL(base+quote+'?service=rental');
    assert.equal(await p.locator('[name="service"]:checked').inputValue(),'rental');
    ok('deep link to quote');
    const submit=p.locator('form button[type="submit"], form button.btn-primary').first();
    await submit.click();assert((await p.locator('form [role="alert"]').count())>=8);
    await p.locator('#f-email').fill('invalid');await p.locator('#f-phone').fill('123');await p.locator('#f-details').fill('short');
    await submit.click();
    for(const name of ['email','phone','details'])assert.equal(await p.locator('#f-'+name).getAttribute('aria-invalid'),'true');
    ok('required fields, phone, email and message validation');
    for(const [k,v] of Object.entries({name:'Example User',email:'demo@example.invalid',phone:'4165550123',city:'Toronto',postalCode:'M5V 2T6',details:'Synthetic offline test only.'}))await p.locator('#f-'+k).fill(v);
    for(const n of ['material','projectSize'])await p.locator('#f-'+n).selectOption({index:1});
    await p.locator('[name=timeline]').first().check();
    await submit.click();await p.locator('#quote-preview').waitFor();
    assert.equal(await p.locator('form').count(),0);ok('local confirmation and reset');
    await p.goto(base+home);
    const n=await p.locator('.pin-spacer').count();assert.equal(n,10);
    await p.evaluate(()=>{const s=document.querySelector('.pin-spacer');scrollTo({top:s.offsetTop+(s.offsetHeight-innerHeight)*.65,behavior:'instant'})});
    await p.waitForFunction(()=>Number(getComputedStyle(document.querySelector('.scene-copy')).opacity)>.85);
    await p.emulateMedia({reducedMotion:'reduce'});
    await p.waitForFunction(()=>document.querySelectorAll('.pin-spacer').length===0);
    assert.equal(await p.locator('.conv-grid').evaluate(e=>getComputedStyle(e).opacity),'1');
    ok('ten scene sections, scroll reveal and reduced motion');
    await p.goto(base+(fr?'/fr/faq':'/faq'));
    const count=await p.locator('details summary').evaluateAll(xs=>xs.filter(x=>{x.click();const o=x.parentElement.open;x.click();return o&&!x.parentElement.open}).length);
    assert(count>0);ok(count+' FAQ disclosures');
    const language=p.locator('a').filter({hasText:fr?/^EN$/:/^FR$/});
    let didSwitch=false;
    for(const a of await language.all())if(await a.isVisible()){await a.click();await p.waitForURL(base+(fr?'/faq':'/fr/faq'));didSwitch=true;break;}
    assert(didSwitch);ok('language switch on FAQ');
  }finally{await p.close();}
}
async function run(){
  base=await new Promise((resolve,reject)=>{
    server.stdout.on('data',d=>{const u=d.toString().match(/http:\/\/127\.0\.0\.1:\d+/);if(u)resolve(u[0])});
    server.once('exit',()=>reject(Error('Server exited')));
    setTimeout(()=>reject(Error('No server URL')),10000).unref();
  });
  browser=await chromium.launch({channel:process.env.CHROME_CHANNEL||'chrome',headless:true,args:['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--disable-background-networking']});
  report.chrome=browser.version();
  for(const [width,height] of [[1440,960],[390,844]]){
    const ctx=await browser.newContext({viewport:{width,height},serviceWorkers:'block',hasTouch:width===390,isMobile:width===390,locale:'en-CA'});
    await ctx.route('**/*',r=>{
      const req=r.request();
      if(new URL(req.url()).origin!==base||req.method()!=='GET'){report.nonlocal.push([req.method(),req.url()]);return r.abort()}
      report.requests++;return r.continue();
    });
    const queue=routes.slice();
    await Promise.all(Array.from({length:4},async()=>{
      const p=await newTab(ctx);
      while(queue.length){
        const path=queue.shift();
        try{await inspect(p,path,width)}catch(e){fail(path,width,e)}
      }await p.close();
    }));
    for(const fr of [false,true])try{await interactions(ctx,width,fr)}catch(e){fail('interactions '+(fr?'fr':'en'),width,e.stack)}
    await ctx.close();
    console.log(width,report.pages.length,'pages so far,',report.failures.length,'failures');
  }
  assert.equal(report.pages.length,2*routes.length);
}
run().catch(e=>fail('run',0,e.stack)).finally(async()=>{
  if(browser)await browser.close();server.kill();
  report.end=new Date().toISOString();
  report.pages.sort((a,b)=>b.width-a.width||a.path.localeCompare(b.path));
  report.ok=!report.nonlocal.length&&!report.errors.length&&!report.failures.length;
  fs.writeFileSync(file,JSON.stringify(report,null,1)+'\n');
  console.log({pages:report.pages.length,interactions:report.interactions.length,requests:report.requests,nonlocal:report.nonlocal.slice(0,3),errors:report.errors.slice(0,4),failures:report.failures.slice(0,4)});
  if(!report.ok)process.exitCode=1;
});
