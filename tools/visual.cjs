/* Capture hydrated pages and visual references from the original site, or recheck
   a local export against saved references. Run from the project root. See reference/README.md. */
'use strict';
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const {chromium} = require('playwright'), sharp = require('sharp');
const [mode, target, dest, routesFile] = process.argv.slice(2);
const live = mode === 'capture';
const original = 'https://fenced.ca';
if (!(live && target === original) && !(mode === 'compare' && /^http:\/\/127\.0\.0\.1:\d+$/.test(target))) {
  throw new Error('Usage: node tools/visual.cjs capture https://fenced.ca NEW_DIR [paths.json] OR compare http://127.0.0.1:PORT NEW_DIR [paths.json]');
}
if (!dest || fs.existsSync(dest)) throw new Error('Specify a fresh output directory');
const getJSON = p => JSON.parse(fs.readFileSync(p,'utf8'));
const routes = routesFile ? getJSON(routesFile) :
  live ? fs.readFileSync('archive/responses.jsonl','utf8').trim().split('\n').map(line=>JSON.parse(line))
    .filter(r=>r.url.startsWith(original+'/') && (['page','query'].includes(r.kind) || [original+'/404',original+'/fr/404'].includes(r.url))).map(r=>r.url.slice(original.length))
       : getJSON('reference/screens.json').map(r=>r.route);
const sitemap=new Set(Array.from(fs.readFileSync('site/sitemap.xml','utf8').matchAll(/<loc>https:\/\/fenced\.ca(.*?)<\/loc>/g),m=>m[1]));
const selected = route => {
  if(!sitemap.has(route) && !['/404','/fr/404'].includes(route) && !route.includes('?service='))return false;
  if(route.includes('?') && !route.includes('?service='))return false;
  const p=route.replace(/^\/fr(?=\/|$)/,'')||'/';
  if(!p.slice(1).includes('/'))return true;
  if(/^\/(fences|clotures|industries|secteurs|guides|conseils|blog|blogue)\/[^/]+$/.test(p))return true;
  if(/^\/(fences\/chain-link|clotures\/maille-de-chaine)\/(supply|rental|installation)$/.test(p))return true;
  if(/^\/(by-province|par-province)\/(quebec|ontario|nunavut)$/.test(p))return true;
  if(/^\/(cities|villes)\/(toronto|montreal|vancouver|iqaluit)$/.test(p))return true;
  return /^\/(edmonton|surrey)\/(chain-link-fence|cloture-maille-de-chaine|vinyl-fence|cloture-vinyle|fence-panels|panneaux-de-cloture)$/.test(p);
};
const queue = [...new Set(routes)].filter(r=>live || selected(r));
if (queue.some(r=> !/^\/[a-z0-9\/-]*(?:\?(?:service=[a-z-]+|q=[a-z-]*))?$/.test(r) || r.includes('//') || r.startsWith('/api/'))) throw new Error('Unsafe path');
if (!queue.length) throw new Error('No pages');
const sizes = {desktop:{width:1440,height:960}, mobile:{width:390,height:844}};
const ref=dest;
const mkdir = p=>fs.mkdirSync(p,{recursive:true});
const put = (file,body)=>{ mkdir(path.dirname(file)); fs.writeFileSync(file,body); };
const json = (file,body)=>put(file,JSON.stringify(body,null,2)+'\n');
const sha = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const delay = ms=>new Promise(resolve=>setTimeout(resolve,ms));
const cache = new Map(), network = new Map(), screens=[], pages=[], problems=[];
const slug = route=>{
  const [pathname,query]=route.split('?');
  const key=pathname.slice(1).replaceAll('/','--') || 'home';
  return query?key+'__'+query.replace(/=$/,'=empty').replace('=','-'):key;
};
const refs=live ? [] : getJSON('reference/screens.json');
const compare = async (rel,now) => {
  const screen=refs.find(s=>s.original===rel);
  if(!screen)throw Error('No reference for '+rel);
  const originalFile=path.join(process.env.ORIGINAL_SCREENS || 'private/original-screens',rel);
  const exact=fs.existsSync(originalFile) || screen.file.endsWith('.png');
  const then=fs.readFileSync(fs.existsSync(originalFile)?originalFile:path.join('reference',screen.file));
  if(sha(then)!==(exact?screen.originalSHA256:screen.sha256))throw Error('Reference checksum mismatch '+rel);
  const identicalPNG=sha(now)===screen.originalSHA256;
  if(identicalPNG && exact) return {file:screen.file, original:rel, comparison:'source PNG', sameSize:true,
    identicalPNG:true,reference:[screen.width,screen.height],local:[screen.width,screen.height],
    pixels:screen.width*screen.height,changed:0,over16:0,peak:0,meanAbsChannelError:0};
  const sample=exact ? now : await sharp(now).webp({quality:94,effort:3,smartSubsample:true}).toBuffer();
  const decode = file=>sharp(file).removeAlpha().raw().toBuffer({resolveWithObject:true});
  const [a,b] = await Promise.all([decode(then),decode(sample)]);
  const sameSize = a.info.width === b.info.width && a.info.height === b.info.height;
  const result = {file:screen.file,original:rel,comparison:exact?'source PNG':'Q94 WebP',sameSize,identicalPNG,reference:[a.info.width,a.info.height],local:[b.info.width,b.info.height]};
  // Compare co-located pixels without resampling or padding. Explicitly report
  // both dimensions if layout changes make the overlap smaller than either page.
  const w=Math.min(a.info.width,b.info.width), h=Math.min(a.info.height,b.info.height);
  let changed=0, over16=0, total=0, peak=0, xMin=w, yMin=h, xMax=0, yMax=0;
  for(let y=0;y<h;y++) {
    let i=3*y*a.info.width, j=3*y*b.info.width;
    for(let x=0;x<w;x++,i+=3,j+=3) {
      const r=Math.abs(a.data[i]-b.data[j]), g=Math.abs(a.data[i+1]-b.data[j+1]), b1=Math.abs(a.data[i+2]-b.data[j+2]);
      const delta=Math.max(r,g,b1); changed+=delta>0; over16+=delta>16;
      if (delta>16) {xMin=Math.min(xMin,x);yMin=Math.min(yMin,y);xMax=Math.max(xMax,x);yMax=Math.max(yMax,y);}
      total+=r+g+b1; peak=Math.max(peak,delta);
    }
  }
  Object.assign(result,{pixels:w*h,changed,over16,peak,meanAbsChannelError:+(total/(3*w*h)).toFixed(6),
    ...(over16?{boundsOver16:[xMin,yMin,xMax,yMax]}:{})});
  if(!sameSize || result.changed>0) put(path.join(dest,'differences',rel),now);
  return result;
};
// Interception disables Chromium's cache. Coalesce immutable assets between tabs
// to avoid re-requesting shared images, fonts or framework code on each route.
async function allow(route,source) {
  const req=route.request(), url=new URL(req.url()), type=req.resourceType();
  const prefetch=url.searchParams.has('_rsc') || req.headers()['next-router-prefetch'] || req.headers()['purpose']==='prefetch';
  const allowed=req.method()==='GET' && !url.pathname.startsWith('/api/') && !prefetch &&
    (url.origin===target || (live && ['https://fonts.gstatic.com','https://fonts.googleapis.com'].includes(url.origin))) &&
    (['document','script','stylesheet','image','font','media','manifest'].includes(type) || (type==='other' && url.pathname.endsWith('icon.svg'))) && !/\b(?:hm|xp)\.js\b/.test(url.pathname);
  const display=prefetch ? url.origin+url.pathname+'?_rsc=…' : allowed || url.origin==='https://app.wtf.ca' ? url.href : url.origin+url.pathname;
  const key=[display,req.method(),type].join('\t');
  if(!network.has(key)) network.set(key,{url:display,method:req.method(),type,policy:allowed?'allowed':prefetch?'blocked prefetch':'blocked',sources:new Set(),requests:0,gets:0,statuses:new Set()});
  const record=network.get(key);
  record.sources.add(source); record.requests++;
  if(!allowed) return route.abort();
  try {
    if(type==='document') {record.gets++; return await route.continue()}
    if(!cache.has(url.href)) {
      record.gets++;
      cache.set(url.href,(async()=>{
        const response=await route.fetch({timeout:30000,maxRedirects:0}), headers=response.headers();
        record.statuses.add(response.status());
        if(!response.ok()) throw new Error('GET '+display+' '+response.status());
        const body=await response.body();
        await response.dispose();
        const safe={};
        for (const name of ['content-type','cache-control','access-control-allow-origin','cross-origin-resource-policy']) if(headers[name]) safe[name]=headers[name];
        record.sha256=sha(body); record.bytes=body.length;
        if(live && url.hostname.startsWith('fonts.')) {
          const f=path.join(dest,'fonts',type==='stylesheet'?'google.css':path.basename(url.pathname));
          put(f,body);json(f+'.json',{url:url.href,when:new Date().toISOString(),headers:safe,sha256:record.sha256,agent:req.headers()['user-agent']});
        }
        return {status:200,headers:safe,body};
      })());
    }
    return await route.fulfill(await cache.get(url.href));
  } catch(err) {
    cache.delete(url.href);
    problems.push({source,asset:display,error:err.message.split('\n')[0]});
    await route.abort().catch(()=>{});
  }
}
function describe() {
  const one=s=>document.querySelector(s);
  const sample=(sel,e=one(sel))=>{
    if(!e) return null;
    const css=getComputedStyle(e),box=e.getBoundingClientRect();
    return {selector:sel,element:e.tagName.toLowerCase(),classes:e.getAttribute('class'),rect:[box.x,box.y,box.width,box.height].map(n=>+n.toFixed(2)),
      ...Object.fromEntries(['display','position','fontFamily','fontSize','fontWeight','lineHeight','letterSpacing','color','backgroundColor','backgroundImage',
        'padding','margin','gap','borderRadius','maxWidth','gridTemplateColumns'].map(k=>[k,css[k]]))};
  };
  const selectors=['body','.site-header','.header-inner','.nav-mark','#site-nav','#site-nav a','.nav-dd-toggle','.nav-dropdown','.hamburger-btn','main','main section','h1','h2','main p','.btn-primary','.hero-sub','.hq','.svcpick__opt','.hero-thumb','.hero-stat-n','.scene-h2','.scene-lead','.scene-copy','.scene-counter','.tm-card','main form','main input[type=email]','main summary','.page-hero','.site-footer','.footer-grid','.site-footer a'];
  return {lang:document.documentElement.lang,title:document.title,viewport:[innerWidth,innerHeight],
    extent:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
    fonts:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight),
    invalidImages:[...document.images].filter(i=>!i.naturalWidth).map(i=>i.getAttribute('src')),
    internalLinks:[...new Set([...document.querySelectorAll('a[href]')].map(x=>x.getAttribute('href')).filter(s=>s.startsWith('/')))],
    checked:[...document.querySelectorAll('input:checked')].map(e=>e.value),
    headerLinks:[...document.querySelectorAll('header.site-header a')].map(a=>a.getAttribute('href')),
    controls:[...document.querySelectorAll('button')].map(b=>b.getAttribute('aria-label') || b.innerText),
    styles:selectors.map(s=>sample(s)).filter(Boolean),
    sections:[...document.querySelectorAll('main section')].map(e=>({
      heading:e.querySelector('h1,h2')?.innerText,layout:sample('section',e)}))};
}
const center = async loc=>loc.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}));
const pause = page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
const homepage = route=>['/','/fr'].includes(route.split('?')[0]);
const jump = (page,y)=>page.evaluate(top=>window.scrollTo({top,behavior:'instant'}),y);
async function states(page,route,mobile,snap) {
  if(homepage(route)) {
    // Capture the real pinned motion path separately from the site's own
    // reduced-motion presentation, which fits all the artwork in a single still.
    await snap('hero','Hero and pinned header');
    if(mobile) {
      await page.locator('.hamburger-btn').first().click();
      const panel=page.locator('#mobile-drawer');
      await panel.waitFor({state:'visible'});
      await snap('menu','Navigation drawer');
      for (const [k,y] of [['middle',.5],['end',1]]) {
        await panel.evaluate((el,y)=>el.scrollTop=(el.scrollHeight-el.clientHeight)*y,y);
        await snap('menu-'+k,'Navigation drawer · '+k);
      }
      await page.keyboard.press('Escape');
      await panel.waitFor({state:'hidden'});
    } else {
      for(const idx of [0,2,3,4]) {
        const toggle=page.locator('[aria-controls=site-nav-dd-'+idx+']');
        await toggle.click();
        await page.mouse.move(1,1);
        if(await toggle.getAttribute('aria-expanded')!=='true')throw Error('Dropdown '+idx+' did not expand');
        await snap('dropdown-'+idx,'Dropdown · '+await toggle.getAttribute('aria-label'));
        await toggle.click(); await page.mouse.move(1,1);
      }
    }
    const choices=page.locator('.svcpick__opt');
    for(let i=0;i<2;i++) {
      const choice=choices.nth(i);
      await choice.click(); await page.mouse.move(1,1);
      if(await choice.getAttribute('aria-pressed')!=='true') throw new Error('Hero selection failed');
      await snap('choice-'+i,'Service selector · '+(await choice.innerText()));
    }
    await choices.last().click();await page.mouse.move(1,1);
    const pins=page.locator('.pin-spacer');
    await pins.nth(9).waitFor({state:'attached'});
    for(let i=0;i<10;i++){
      const pin=pins.nth(i);
      for(const progress of (i===0?[.1,.5,.9]:[.5])){
        const y=await pin.evaluate((el,t)=>el.getBoundingClientRect().y+scrollY+t*(el.offsetHeight-innerHeight),progress);
        await jump(page,y);await pause(page);await delay(125);
        const scene=pin.locator('section').first();
        const label=await scene.getAttribute('data-screen-label') || String(i+1);
        if(!await scene.locator('.fence-svg').count())throw Error('No lazy fence SVG '+i);
        await snap('scene-'+String(i+1).padStart(2,'0')+'-'+progress*100,label+' · '+progress*100+'% of scroll');
      }
    }
    await jump(page,1e6);await pause(page);
    await snap('footer','Footer and contact links');
    await jump(page,0);
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.waitForFunction(()=>!document.querySelector('.pin-spacer'));
    await delay(400);
    const sections=page.locator('section.scene');
    for(let i=0;i<await sections.count();i++) {
      await center(sections.nth(i));
      await pause(page);
    }
    await jump(page,0); await delay(180);
    await snap('static','Full page · reduced motion',true);
  }
  if(['/faq','/fr/faq','/fences/chain-link','/fr/clotures/maille-de-chaine','/rental','/fr/location'].includes(route)) {
    const q=page.locator('main details > summary').first();
    await center(q); if(!await q.evaluate(e=>e.parentElement.open))await q.click(); await page.mouse.move(1,1);
    if(!await q.evaluate(e=>e.parentElement.open))throw Error('Answer did not open');
    await center(q);await snap('faq','First answer expanded');
  }
  if(['/quote','/fr/soumission'].includes(route)) {
    // Synthetic input only. Never submit, press Enter or call a validation endpoint.
    const form=page.locator('main form');
    for (const [key,v] of Object.entries({name:'Exemple Demo',email:'example@example.invalid',phone:'4165550100',company:'Demo',city:'Toronto',postalCode:'M5V 1A1'})) {
      await form.locator('input[name='+key+']').fill(v);
    }
    for(const key of ['service','timeline']) await form.locator('input[name='+key+']').nth(1).check();
    for(const [key,index] of [['material',1],['projectSize',2]]) await form.locator('select[name='+key+']').selectOption({index});
    await form.locator('textarea').fill('Demo');
    await page.mouse.move(1,1);
    await page.evaluate(()=>document.activeElement.blur());await delay(500);
    await jump(page,0);
    await snap('filled','Synthetic input, no submission',true);
    const email=form.locator('input[type=email]');
    await email.fill('example'); await email.blur(); await delay(500); await center(email);
    await snap('invalid','Incomplete email after blur');
  }
}
async function main() {
  mkdir(dest);
  const mac='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME || (fs.existsSync(mac)?mac:undefined)});
  const metadata={browser:browser.version(),playwright:require('playwright/package.json').version,
    start:new Date().toISOString(),mode,viewports:sizes};
  const getPage=async mobile=>{
    const context=await browser.newContext({viewport:mobile?sizes.mobile:sizes.desktop,isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,serviceWorkers:'block',locale:'en-CA',timezoneId:'America/Toronto'});
    const page=await context.newPage();
    let source;
    await context.route('**/*',r=>allow(r,source));
    await context.routeWebSocket('**/*',ws=>ws.close());
    page.setDefaultTimeout(5000);
    page.on('pageerror',e=>problems.push({source,error:e.message.slice(0,150)}));
    page.on('response',r=>{
      if(r.request().resourceType()==='document') network.get([r.url(),'GET','document'].join('\t'))?.statuses.add(r.status());
    });
    return {page,at:route=>{source=route;}};
  };
  const render=async (slot,route,device)=>{
    const {page}=slot;slot.at(route);
    await page.mouse.move(1,1);
    await page.emulateMedia({reducedMotion:'no-preference'});
    const response=await page.goto(target+route,{waitUntil:'load',timeout:45000});
    if(response.status()!==(['/404','/fr/404'].includes(route)?404:200) || page.url()!==target+route) throw new Error('Route response '+response.status()+' at '+page.url());
    await page.evaluate(async()=>{await document.fonts.ready});
    await pause(page);await delay(homepage(route)?660:live?130:60);
    if(homepage(route)) {
      // Trigger each lazy intersection without editing DOM or disabling the site's scripts.
      for (let y=0;y<await page.evaluate(()=>document.documentElement.scrollHeight);y+=1150) {
        await jump(page,y);await pause(page);
      }
      await jump(page,0);await delay(300);
      await page.waitForFunction(()=>document.querySelectorAll('.fence-svg').length>=27);
    }
    if(await page.evaluate(()=>[...document.images].some(i=>i.loading==='lazy' && !i.complete))) {
      for(const img of await page.locator('img[loading=lazy]').all()) {
        if(!await img.evaluate(i=>i.complete)) {await center(img);await pause(page)}
      }
      await jump(page,0);await pause(page);
    }
    await page.evaluate(async()=>Promise.race([
      Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))),
      new Promise(resolve=>setTimeout(resolve,5000))]));
    const meta=await page.evaluate(describe), when=new Date().toISOString();
    if(meta.invalidImages.length) throw new Error('Missing image '+meta.invalidImages.join(','));
    if(!meta.fonts.length && !['/404','/fr/404'].includes(route)) throw new Error('No web fonts loaded');
    if(!['/404','/fr/404'].includes(route) && !meta.styles.some(s=>s.selector==='h1')) throw new Error('Missing H1');
    if(live && device==='desktop') {
      const html=await page.content();
      const rel='rendered/'+slug(route)+'.html';
      put(path.join(dest,rel),html);
      Object.assign(meta,{dom:rel,domSHA256:sha(html)});
    }
    if (!selected(route)) {delete meta.styles;delete meta.sections;delete meta.headerLinks;delete meta.controls;}
    pages.push({route,device,when,...meta});
    if(!selected(route)) return;
    const snap=async (state,caption,full=false)=>{
      await pause(page);
      const file=device+'/'+slug(route)+(state?'__'+state:'')+'.png';
      const record={route,url:original+route,device,lang:meta.lang,title:meta.title,state:state||'page',caption,full,file,viewport:meta.viewport};
      const opts={fullPage:full,animations:'disabled',caret:'hide',timeout:35000};
      const [width,height]=await page.evaluate(()=>[Math.max(document.documentElement.scrollWidth,document.body.scrollWidth),Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)]);
      let bytes;
      if(full && height>=16000) {
        // Chrome may repeat the first 16,384px for longer pages. Take independent
        // document-coordinate clips at a fixed scroll position and join losslessly.
        const strips=[];
        for(let y=0;y<height;y+=6500) strips.push({left:0,top:y,input:await page.screenshot({...opts,clip:{x:0,y,width,height:Math.min(6500,height-y)}})});
        bytes=await sharp({create:{width,height,channels:3,background:'white'}}).composite(strips).png().toBuffer();
      } else bytes=await page.screenshot(opts);
      if(live) {
        put(path.join(ref,file),bytes);
        Object.assign(record,{when:new Date().toISOString(),width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20),sha256:sha(bytes),bytes:bytes.length});
        if(!state && (record.width!==meta.extent[0] || record.height!==meta.extent[1])) problems.push({source:route,device,error:'Screenshot and page dimensions differ',size:[record.width,record.height],extent:meta.extent});
        if(state && !state.startsWith('scene-')) {
          const links=await page.evaluate(()=>[...new Set([...document.querySelectorAll('a[href]')].map(x=>x.getAttribute('href')).filter(s=>s.startsWith('/')))]);
          record.internalLinks=links;
        }
      } else Object.assign(record,await compare(file,bytes));
      screens.push(record);
    };
    await snap(null,'Full page',true);
    await states(page,route,device==='mobile',snap);
  };
  async function worker() {
    const desktop=await getPage(false),mobile=await getPage(true);
    while(queue.length) {
      const route=queue.shift();
      for (const [slot,device] of [[desktop,'desktop'],[mobile,'mobile']]) {
        if(device==='mobile' && !selected(route)) continue;
        try {await render(slot,route,device);}
        catch (e) {problems.push({source:route,device,error:e.message.slice(0,450)});console.error(route,device,e.message.slice(0,450));}
        if(live) await delay(125);
      }
      console.log(queue.length,'left',route,screens.length,'screens',problems.length,'problems');
    }
  }
  try {await Promise.all(Array.from({length:live?2:3},worker));} finally {await browser.close();}
  const ordered=list=>list.sort((a,b)=>a.route.localeCompare(b.route)||a.device.localeCompare(b.device));
  const events=[...network.values()].map(r=>({...r,statuses:[...r.statuses],sources:[...r.sources].sort()})).sort((a,b)=>a.url.localeCompare(b.url));
  metadata.end=new Date().toISOString(); metadata.problems=problems;
  if(live) {
    json(path.join(ref,'capture.json'),metadata);
    json(path.join(ref,'screens.json'),ordered(screens));
    json(path.join(ref,'layouts.json'),ordered(pages));
    json(path.join(ref,'network.json'),events);
  } else {
    const missing=refs.filter(s=>routes.includes(s.route) && !screens.some(t=>t.file===s.file)).map(s=>s.file);
    const blocked=events.filter(e=>e.policy!=='allowed');
    json(path.join(dest,'comparison.json'),{...metadata,missing,blocked,results:ordered(screens)});
    console.log('Different dimensions',screens.filter(s=>!s.sameSize).length,'changed',screens.filter(s=>s.changed>0).length,'missing',missing.length,'blocked',blocked.length);
    // Differences are evidence to inspect, not a rendering failure. Use
    // EXACT=1 for a nonzero exit status on any changed pixel or dimension.
    if(missing.length || blocked.length || (process.env.EXACT==='1' && screens.some(s=>!s.sameSize || s.changed))) process.exitCode=1;
  }
  // Full-page PNGs include body overflow even when the root clips it.
  if(problems.some(p=>p.error!=='Screenshot and page dimensions differ')) process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=1});
