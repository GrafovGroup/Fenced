/* Publish the visual evidence from one or more disjoint captures.
   node tools/visual-index.cjs PUBLIC_DIR PNG_DIR SESSION [SESSION ...] */
'use strict';
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto'), sharp = require('sharp');
const [pub, originals, ...sessions]=process.argv.slice(2);
if(!sessions.length || fs.existsSync(pub) || fs.existsSync(originals))throw Error('Supply fresh gallery and private PNG directories followed by capture directories');
const get=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const put=(p,data)=>{fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,data,{flag:'wx'});};
const json=(name,object)=>put(path.join(pub,name),JSON.stringify(object,null,2)+'\n');
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const shots=[], layouts=[], sessionsInfo=[], net=new Map();
const archive=new Map(fs.readFileSync('archive/responses.jsonl','utf8').trim().split('\n').map(line=>{const r=JSON.parse(line);return [r.url,r]}));
function load(dir) {
  const data=name=>get(path.join(dir,name));
  const info=data('capture.json');
  sessionsInfo.push(info);
  for(const r of data('layouts.json')){
    if(r.dom){
      const bytes=fs.readFileSync(path.join(dir,r.dom));
      if(sha(bytes)!==r.domSHA256)throw Error('DOM checksum mismatch '+r.dom);
      r.dom+='.txt'; // Keep the live markup inert when opened from disk.
      put(path.join(pub,r.dom),bytes);
    }
    layouts.push(r);
  }
  for(const event of data('network.json')) {
    const key=[event.url,event.method,event.type,event.policy,event.sha256||''].join('\t');
    const record=net.get(key);
    if(!record){net.set(key,event);continue}
    record.sources=[...new Set([...record.sources,...event.sources])].sort();
    record.statuses=[...new Set([...record.statuses,...event.statuses])].sort();
    record.requests+=event.requests;record.gets+=event.gets;
  }
  for(const s of data('screens.json'))shots.push({...s,dir});
}
const order=(a,b)=>a.route.localeCompare(b.route)||a.device.localeCompare(b.device)||(a.state||'').localeCompare(b.state||'');
async function publish(screen){
  const {dir,file:original,sha256:originalSHA256,bytes:originalBytes,...r}=screen;
  const bytes=fs.readFileSync(path.join(dir,original));
  if(sha(bytes)!==originalSHA256)throw Error('PNG checksum mismatch '+original);
  put(path.join(originals,original),bytes);
  // Keep the dimensions and original PNG hash. WebP is limited to 16,383px per axis.
  const convert=Math.max(r.width,r.height)<=16383;
  const file=convert?original.replace(/\.png$/,'.webp'):original;
  const output=convert?await sharp(bytes).webp({quality:94,effort:3,smartSubsample:true}).toBuffer():bytes;
  const size=await sharp(output).metadata();
  if(size.width!==r.width || size.height!==r.height)throw Error('Format conversion changed dimensions');
  put(path.join(pub,file),output);
  return {...r,file,sha256:sha(output),bytes:output.length,original,originalSHA256,originalBytes};
}
async function main(){
  for(const dir of sessions)load(dir);
  const events=[...net.values()].sort((a,b)=>a.url.localeCompare(b.url));
  for(const e of events) {
    if(e.sha256){
      const a=archive.get(e.url);
      const status=a?(a.sha256===e.sha256?'identical':'different'):'not found';
      e.archive={status,...(a?{file:a.file,sha256:a.sha256}:{})};
      if(status!=='identical')console.error('Asset '+status,e.url);
    }
  }
  const [first]=sessionsInfo;
  const metadata={start:first.start,browser:first.browser,playwright:first.playwright,sharp:sharp.versions.sharp,viewports:first.viewports,sessions:sessionsInfo};
  json('network.json',events);
  json('layouts.json',layouts.sort(order));
  json('capture.json',metadata);
  const index=[];
  async function worker(){
    while(shots.length){
      const s=shots.shift();
      index.push(await publish(s));
      if(index.length%20===0)console.log('Published',index.length);
    }
  }
  await Promise.all([worker(),worker(),worker()]);
  json('screens.json',index.sort(order));
  console.log({screens:index.length,layouts:layouts.length,network:events.length,dom:layouts.filter(r=>r.dom).length});
}
main().catch(e=>{console.error(e);process.exitCode=1});
