/* Verify local layout, focusable navigation and text wrapping. The optional
   third argument is a JSON array of paths for a smaller diagnostic pass. */
'use strict';
const {chromium}=require('playwright'), fs=require('node:fs');
const [origin,out,subset]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin)||!out||fs.existsSync(out))
  throw new Error('node tools/visual-breakpoints.cjs http://127.0.0.1:PORT NEW_FILE.json [routes.json]');
const widths=[320,375,390,430,480,481,600,601,640,641,700,701,768,769,800,801,899,900,901,1024,1025,1100,1101,1280,1281,1440];
const extra=[320,375,390,641,769,900,1025,1440];
const paths=subset ? JSON.parse(fs.readFileSync(subset,'utf8')) : Object.keys(JSON.parse(fs.readFileSync('project/routes.json','utf8'))).sort();
if(paths.some(r=>!/^\/[a-z0-9\/-]*$/.test(r)||r.includes('//')))throw Error('Unexpected paths');
const important=path=>{
  const p=path.replace(/^\/fr(?=\/|$)/,'')||'/';
  if(!p.slice(1).includes('/'))return true;
  return /^\/(fences\/chain-link|clotures\/maille-de-chaine)(\/.*)?$/.test(p)
    || /^\/(cities|villes)\/(toronto|montreal|iqaluit)$/.test(p)
    || /^\/(by-province|par-province)\/(ontario|quebec|nunavut)$/.test(p)
    || /^\/(industries|secteurs)\/(residential|residentiel|municipal|pool-owner-qc|proprietaire-piscine-qc)$/.test(p)
    || /^\/(blog|blogue|guides|conseils)\/(fence-cost-canada-2026|cout-cloture-canada-2026|fence-cost-estimator-canada|estimateur-cout-cloture-canada|chain-link-fence-cost|prix-cloture-maille-de-chaine)$/.test(p)
    || /^\/(edmonton|surrey)\/(chain-link-fence|cloture-maille-de-chaine|vinyl-fence|cloture-vinyle|fence-panels|panneaux-de-cloture)$/.test(p);
};
function measure(){
  const css=el=>getComputedStyle(el);
  const q=s=>document.querySelector(s);
  const header=q('.site-header'),wrap=q('.header-inner'),nav=q('#site-nav'),menu=q('.hamburger-btn'),language=q('.mobile-lang-switch');
  const show=el=>!!el?.getClientRects().length && css(el).visibility==='visible';
  const hit=el=>{
    const r=el.getBoundingClientRect();
    const target=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
    return el.contains(target);
  };
  const rec={
    width:innerWidth,height:innerHeight,canvas:document.documentElement.scrollWidth,
    headerHeight:header?.offsetHeight,headerWidth:wrap?.offsetWidth,
    nav:show(nav),menu:show(menu),
    titleSize:q('h1')?parseFloat(css(q('h1')).fontSize):null,
    footerColumns:q('.footer-grid')?css(q('.footer-grid')).gridTemplateColumns.split(' ').length:null
  };
  const flags=[];
  if(rec.canvas!==rec.width)flags.push('viewport overflow');
  if(rec.nav===rec.menu)flags.push('navigation mode');
  if(!rec.titleSize)flags.push('no h1');
  if(rec.menu) {
    if(!show(language)||!hit(language))flags.push('language centre covered');
    if(!hit(menu))flags.push('menu centre covered');
  } else if(rec.nav) {
    for(const el of document.querySelectorAll('.site-header .nav-link,.site-header .nav-dd-toggle,.site-header .lang-switch')) {
      if(show(el)&&!hit(el))flags.push('covered '+el.outerHTML.slice(0,87));
    }
  }
  if(q('.hero-thumbs') && show(q('.hero-scrollcue'))) {
    const gap=q('.hero-scrollcue').getBoundingClientRect().top-q('.hero-thumbs').getBoundingClientRect().bottom;
    rec.cueGap=+gap.toFixed(1);
    if(gap < -1)flags.push('scroll cue overlap');
  }
  const clipped=[];
  const root=q('main')||document.body;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  for(let t=walker.nextNode();t;t=walker.nextNode()){
    const el=t.parentElement;
    if(!t.nodeValue.trim()||!show(el)||el.closest('option,select,style,script,svg,textarea,.sr-only,.nav-dropdown,#mobile-drawer'))continue;
    let min=0,max=innerWidth;
    for(let a=el;a&&a!==document.body;a=a.parentElement){
      if(['auto','scroll'].includes(css(a).overflowX)){min=-Infinity;max=Infinity;break}
      if(!['hidden','clip'].includes(css(a).overflowX))continue;
      const b=a.getBoundingClientRect();
      max=Math.min(max,b.right);min=Math.max(min,b.left);
    }
    const range=document.createRange();range.selectNodeContents(t);
    for(const rect of range.getClientRects()){
      if(rect.width>0 && (rect.left<min-1 || rect.right>max+1)){
        clipped.push({element:el.tagName.toLowerCase(),text:t.nodeValue.trim().slice(0,100),bounds:[Math.round(rect.left),Math.round(rect.right)],clip:[Math.round(min),Math.round(max)]});
      }
    }
  }
  if(clipped.length)rec.clipped=clipped;
  if(flags.length)rec.flags=flags;
  return rec;
}
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true});
  const ctx=await browser.newContext({serviceWorkers:'block',locale:'en-CA',viewport:{width:1440,height:900}});
  const report={browser:browser.version(),primaryWidths:widths,otherWidths:extra,routes:paths.length,blocked:[],errors:[],results:{}};
  const assets=new Map();
  await ctx.route('**/*',async r=>{
    const req=r.request();
    if(new URL(req.url()).origin===origin&&req.method()==='GET') {
      if(req.resourceType()==='document')return r.continue();
      if(!assets.has(req.url())) assets.set(req.url(),(async()=>{
        const res=await r.fetch({maxRedirects:0});
        const body=await res.body();
        const result={status:res.status(),headers:{'content-type':res.headers()['content-type']},body};
        if(!res.ok())report.errors.push([req.url(),res.status()]);
        await res.dispose();return result;
      })());
      try{return await r.fulfill(await assets.get(req.url()));}
      catch(e){report.errors.push(e.message.slice(0,120));return r.abort().catch(()=>{})}
    }
    report.blocked.push(new URL(req.url()).origin);return r.abort();
  });
  await ctx.routeWebSocket('**/*',ws=>{report.blocked.push('WebSocket');ws.close()});
  try{
    const jobs=[...paths.filter(important),...paths.filter(r=>!important(r))];
    await Promise.all([1,2,3].map(async()=>{
      const page=await ctx.newPage();page.on('pageerror',e=>report.errors.push(e.message));
      while(jobs.length){
        const route=jobs.shift(),results=[];
        const res=await page.goto(origin+route,{waitUntil:'load'});
        if(!res.ok())throw Error('Route '+route+' status '+res.status());
        const sizes=(important(route)?widths:extra).map(width=>({width,height:width<=768?844:960}));
        if(['/', '/fr'].includes(route))sizes.push({width:390,height:664},{width:390,height:700},{width:390,height:701});
        for(const s of sizes) {
          await page.setViewportSize(s);
          await page.evaluate(async()=>{document.body.offsetWidth;await document.fonts.ready;});
          if(route==='/'||route==='/fr')await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
          const m=await page.evaluate(measure);results.push(m);
          if(m.flags||m.clipped){
            report.errors.push([route,m.width,m.height,m.flags||[],m.clipped?.length||0]);
            console.log(route,m.width,m.height,JSON.stringify([m.flags,m.clipped?.slice(0,3)]));
          }
        }
        report.results[route]=results;
        if(jobs.length%40===0)console.log(jobs.length,'routes left');
      }
    }));
    report.results=Object.fromEntries(paths.map(p=>[p,report.results[p]]));report.errors.sort();
    fs.writeFileSync(out,JSON.stringify(report,null,1)+'\n');
    if(report.errors.length||report.blocked.length)process.exitCode=1;
    console.log(paths.length,'paths,',Object.values(report.results).flat().length,'measurements,',report.errors.length,'observations');
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
