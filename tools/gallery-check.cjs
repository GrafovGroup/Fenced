/* Read-only verification for the portable gallery and its directly linked images.
   node tools/gallery-check.cjs [reference-directory] */
'use strict';
const {chromium}=require('playwright'), fs=require('node:fs'), path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const dir=path.resolve(process.argv[2]||'reference');
const file=name=>path.join(dir,name);
const load=name=>JSON.parse(fs.readFileSync(file(name),'utf8'));
const digest=name=>crypto.createHash('sha256').update(fs.readFileSync(name)).digest('hex');
const shots=load('screens.json'), pages=load('layouts.json');
async function check(){
  const names=new Set(shots.map(s=>s.file));
  assert.equal(names.size,shots.length);
  for(const s of shots){
    assert.equal(digest(file(s.file)),s.sha256,s.file);
    if(fs.existsSync('private/original-screens'))assert.equal(digest(path.join('private/original-screens',s.original)),s.originalSHA256,s.original);
  }
  for(const p of pages.filter(p=>p.dom))assert.equal(digest(file(p.dom)),p.domSHA256,p.dom);
  const browser=await chromium.launch({channel:'chrome',headless:true});
  const errors=[];
  try {
    const ctx=await browser.newContext({serviceWorkers:'block'});
    const base=pathToFileURL(dir).href+'/';
    await ctx.route('**/*',r=>{
      if(r.request().url().startsWith(base))return r.continue();
      errors.push('Nonlocal '+r.request().url().slice(0,60));return r.abort();
    });
    const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
    await page.goto(base+'index.html');
    const links=await page.locator('article a').evaluateAll(all=>all.map(a=>a.getAttribute('href')));
    assert.equal(links.length,shots.length);assert.deepEqual(new Set(links),names);
    if(process.env.PREVIEW)await page.screenshot({path:process.env.PREVIEW});
    for(const [width,height] of [[1440,960],[390,844]]) {
      await page.setViewportSize({width,height});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.locator('#language').selectOption('fr');
      await page.locator('#device').selectOption('mobile');
      await page.locator('#group').selectOption('Scroll sequence');
      await page.locator('#kind').selectOption('state');
      const visible=page.locator('article:visible');
      assert.equal(await visible.count(),12);
      await visible.first().locator('a').click();
      await page.locator('dialog').waitFor({state:'visible'});
      await page.locator('#full').evaluate(el=>el.decode());
      const first=await page.locator('#full').getAttribute('src');
      await page.locator('#zoom').click();
      await page.keyboard.press('ArrowRight');
      await page.locator('#full').evaluate(el=>el.decode());
      assert.notEqual(await page.locator('#full').getAttribute('src'),first);
      await page.keyboard.press('Escape');
      await page.locator('button[type=reset]').click();
      await page.waitForFunction(n=>document.querySelectorAll('article:not([hidden])').length===n,shots.length);
      await page.locator('#search').fill('maille-de-chaine');
      assert((await visible.count())>=2);
      await page.locator('#search').fill('');
      assert.equal(await visible.count(),shots.length);
    }
  } finally {await browser.close()}
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({imageFiles:shots.length,renderedDocuments:pages.filter(p=>p.dom).length,privatePngs:fs.existsSync('private/original-screens')?shots.length:0,interactiveChecks:[1440,390],errors}));
}
check().catch(e=>{console.error(e);process.exitCode=1});
