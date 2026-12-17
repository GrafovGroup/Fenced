/* Consolidate the comparison and breakpoint results. Optional later pairs must
   cover complete routes. A failed comparison cannot be silently dropped.
   Usage: node tools/visual-report.cjs NEW_DIR comparison.json breakpoints.json [pair ...] */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const [dest,...files]=process.argv.slice(2);
if(!dest||fs.existsSync(dest)||files.length<2||files.length%2)
  throw Error('Supply a new directory and pairs of comparison and breakpoint JSON files');
const load=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const screens=load('reference/screens.json');
const routes=Object.keys(load('project/routes.json')).sort();
const pixels=new Map(), widths=new Map(),sessions=[];
let comparison,breakpoints;
for(let i=0;i<files.length;i+=2){
  const cmp=load(files[i]), checks=load(files[i+1]);
  if(!comparison){comparison=cmp;breakpoints=checks}
  assert.deepEqual(cmp.problems,[]);
  assert.deepEqual(cmp.missing,[]);
  assert.deepEqual(cmp.blocked,[]);
  assert.deepEqual(checks.errors,[]);
  assert.deepEqual(checks.blocked,[]);
  assert.deepEqual(cmp.viewports,comparison.viewports);
  assert.equal(cmp.browser,comparison.browser);
  assert.equal(checks.browser,breakpoints.browser);
  assert.deepEqual(checks.primaryWidths,breakpoints.primaryWidths);
  assert.deepEqual(checks.otherWidths,breakpoints.otherWidths);
  const subset=new Set(cmp.results.map(s=>s.route));
  const expected=screens.filter(s=>subset.has(s.route)).map(s=>s.file).sort();
  assert.deepEqual(cmp.results.map(s=>s.file).sort(),expected);
  sessions.push({start:cmp.start,end:cmp.end,compared:cmp.results.length,layouts:checks.routes,
    ...(i?{rechecked:[...subset].sort(),remeasured:Object.keys(checks.results).sort()}:{} )});
  for(const s of cmp.results) pixels.set(s.file,s);
  for(const [route,records] of Object.entries(checks.results))widths.set(route,records);
}
assert.deepEqual([...pixels.keys()].sort(),screens.map(s=>s.file).sort());
assert.deepEqual([...widths.keys()].sort(),routes);
const results=screens.map(s=>pixels.get(s.file));
const sum=key=>results.reduce((n,s)=>n+Number(s[key]),0);
const summary={comparisons:results.length,sameDimensions:sum('sameSize'),identicalPNG:sum('identicalPNG'),
  exactRGB:results.filter(s=>s.sameSize&&!s.changed).length,overlap:sum('pixels'),changed:sum('changed'),over16:sum('over16'),
  layouts:[...widths.values()].flat().length,layoutRoutes:widths.size};
fs.mkdirSync(dest);
const save=(name,object)=>fs.writeFileSync(path.join(dest,name),JSON.stringify(object,null,1)+'\n');
save('comparison.json',{...comparison,end:sessions.map(s=>s.end).sort().at(-1),sessions,summary,results});
save('breakpoints.json',{...breakpoints,results:Object.fromEntries(routes.map(k=>[k,widths.get(k)]))});
console.log(JSON.stringify(summary));
