/* Run with node, Playwright and local Chrome. Data files are only read. */
const fs=require('fs'),path=require('path'),{chromium}=require('playwright'),{pathToFileURL}=require('url');
(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME_BIN||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-background-networking']});
try{
for(const loc of process.argv.slice(2)){
 const p=await b.newPage({offline:true,viewport:{width:1360,height:900}});p.setDefaultTimeout(4200);
 const r={sha256:require('crypto').createHash('sha256').update(fs.readFileSync(loc)).digest('hex'),errors:[],warnings:[],network:[],fail:[],stack:[]};
 p.on('pageerror',e=>r.errors.push(e.message.slice(0,100)));
 p.on('console',e=>{if(['warning','error'].includes(e.type()))r.warnings.push(e.text().slice(0,100))});
 p.on('request',req=>{if(/^https?:/.test(req.url()))r.network.push(req.url().slice(0,70))});
 const check=(v,s)=>{if(!v)r.fail.push(s)};
 const fit=async w=>{await p.setViewportSize({width:w,height:900});await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))};
 const sleep=n=>p.waitForTimeout(n);
 const size=async (label,w)=>{await fit(w);const report=await p.evaluate(()=>{
 const overflow=document.documentElement.scrollWidth-innerWidth;
 const boxes=[...document.querySelectorAll('h1,.cover p,.author,.imprint i,.modes,h2,.sub,aside,.en,.zh,figure,.toc-link,#bar .options')].filter(x=>x.offsetWidth>0&&x.getBoundingClientRect().right>innerWidth+1).map(x=>x.id||x.className||x.tagName);
 const mode=document.querySelector('.modes').getBoundingClientRect(),options=document.querySelector('.options').getBoundingClientRect();
 return {w:innerWidth,overflow,boxes:boxes.slice(0,4),toolsOverlap:Math.round(Math.max(0,mode.right-options.left)),tableScroll:[...document.querySelectorAll('.scrolltable')].map(x=>x.scrollWidth-x.clientWidth)};
 });r.stack.push({label,...report});check(!report.overflow&&!report.toolsOverlap&&!report.boxes.length,label+' '+w+' overflow '+report.overflow+' overlap '+report.toolsOverlap)};
 const key=path.basename(loc,'.html');
 try{
 await p.goto(pathToFileURL(path.resolve(loc)).href,{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
 r.content=await p.evaluate(()=>{
 const d=JSON.parse(document.querySelector('#paper-data').textContent),q=s=>[...document.querySelectorAll(s)],us=d.blocks.flatMap(b=>b.units||[]),ids=q('[id]').map(x=>x.id);
 // The input determines whether a scan is required. A broken viewer can also have zero images.
 const imgs=q('figure img'),expectScans=d.pages?.length??0;
 const pageControls=q('#page,.imprint button[data-pg],.folio,.table-original[data-pg]');
 const visible=el=>el.getClientRects().length>0&&getComputedStyle(el).visibility!=='hidden';
 const scanControls=expectScans>0 ? q('#page').some(visible) : !pageControls.some(visible);
 const linked=q('[data-jump],[data-ref],a.toc-link').filter(x=>!document.getElementById(x.dataset.jump||x.dataset.ref||x.hash.slice(1))).map(x=>x.dataset.jump||x.dataset.ref||x.hash);
 const serial=q('.unit').every((x,i)=>x.querySelector('.en').textContent===us[i].en&&x.querySelector('.zh').textContent===us[i].zh);
 return {paragraphs:q('article').length,units:q('.unit').length,serial,expect:us.length,marks:q('.en mark').length,expectMarks:us.reduce((a,v)=>a+(v.marks||[]).length,0),
 notes:q('aside').length,linked,duplicates:ids.length-new Set(ids).size,scans:q('.viewer img').length,expectScans,scanControls,imgs:imgs.map(x=>x.naturalWidth),tableRows:q('table').map(t=>t.rows.length),refs:q('.end li').length,headings:q('.toc-link').length};
 });
 const c=r.content;check(c.units===c.expect&&c.serial,'text order');check(!c.duplicates&&!c.linked.length,'broken anchors');check(c.marks===c.expectMarks,'mark count');check(c.imgs.every(n=>n>0),'empty image');
 // Sample the default reading view before changing preferences. Avoid font metrics and line wraps.
 for(const w of [1360,1024,881,840,640,520,390,375,320]){
  await size('read',w);
  if(w!==1360&&w!==390)continue;
  const design=await p.evaluate(()=>{
   const style=s=>getComputedStyle(document.querySelector(s));
   const en=style('.unit .en'),zh=style('.unit .zh'),bar=style('#bar'),wide=innerWidth===1360;
   const unit=document.querySelector('.unit');
   const share=unit.querySelector('.copy').offsetWidth/unit.offsetWidth;
   return {
    paper:style('body').backgroundColor==='rgb(250, 249, 245)'&&en.color==='rgb(34, 34, 34)',
    mast:style('.mast').backgroundColor==='rgb(29, 29, 31)',
    toolbar:bar.position==='sticky'&&bar.top==='0px'&&style('.tools').minHeight===(wide?'62px':'56px'),
    type:en.fontSize==='19.5px'&&Math.abs(parseFloat(en.lineHeight)-35.1)<.05,
    translation:zh.fontSize==='19.5px'&&Math.abs(parseFloat(zh.lineHeight)-19.5*(wide?1.92:1.87))<.05,
    marks:style('mark.thesis').backgroundColor==='rgb(255, 235, 153)'&&style('mark.term').color!==style('mark.risk').color&&
          style('mark.risk').textDecorationStyle==='dotted'&&style('mark.condition').textDecorationLine==='underline',
    columns:wide?share>.60&&share<.70:share>.99
   };
  });
  for(const [name,ok] of Object.entries(design))check(ok,'design '+w+' '+name);
 }
 await fit(1360);await p.locator('.trans').first().click();check(await p.locator('.unit .zh:visible').count()===1,'open');
 for(const [m,n] of [['both',c.units],['focus',0],['read',1]]){
  await p.click('button[data-mode="'+m+'"]');check(await p.locator('.unit .zh:visible').count()===n,m);
  if(m==='both'){await size('both',390);await fit(1360)}
  if(m==='focus')check(!await p.locator('aside:visible').count(),'focus hides notes')
 }
 await p.click('#hilite');check(await p.evaluate(()=>document.documentElement.classList.contains('plain')),'highlights');await p.click('#hilite');
 await p.click('#layout');await p.click('[data-lh="2.05"]');while(await p.isEnabled('#more'))await p.click('#more');check(await p.innerText('#font')==='39px','large');await p.keyboard.press('Escape');
 for(const w of [1360,840,390,320])await size('large',w);
 await p.click('#layout');await p.click('#reset');await p.keyboard.press('Escape');await fit(1360);
 await p.click('#toc');const sel=p.locator('.toc-link').nth(c.headings>1?1:0);const dest=await sel.getAttribute('href');await sel.click();r.chapter=dest;
 check(!await p.isVisible('#contents')&&(await p.locator(dest).boundingBox()).y>=50,'toc');
 check(c.scans===c.expectScans,'scan image count');
 check(c.scanControls,'scan controls');
 const canScan=c.expectScans>0&&c.scans===c.expectScans&&c.scanControls;
 if(canScan){
  await p.click('#page');r.sheet=await p.locator('#sheet').textContent();
  await p.click('#zoom');check(await p.isVisible('.viewer.zoom img:visible'),'scan zoom');
  await p.keyboard.press('Escape');
 }
 if(c.imgs.length){
  await p.locator('.magnify').first().click();check(await p.isVisible('#bigfig'),'zoom');
  if(!await p.isVisible('#figsize'))throw new Error('Missing original-size control (#figsize). Check the reader template version.');
  await p.click('#figsize');
  check(await p.locator('#bigfig img').evaluate(async img=>{await img.decode();return img.offsetWidth===img.naturalWidth&&img.closest('.image-pan').scrollWidth>=img.naturalWidth}),'original size');
  await p.click('#figsize');check(await p.locator('#bigfig img.fit').count()===1,'fit image');
  await p.keyboard.press('Escape');
 }
 if(c.notes)await p.locator('.anchor').first().click();
 if(await p.locator('a[data-ref]').count()){
  await p.locator('a[data-ref]').first().click();check(await p.isVisible('#ret'),'crosslink');await p.click('#ret')
 }
r.coverage=await p.evaluate(async()=>{
 const q=s=>[...document.querySelectorAll(s)],d=JSON.parse(document.querySelector('#paper-data').textContent),refs=d.blocks.flatMap(b=>b.refs||[]);
 const art=d.blocks.filter(b=>b.src||b.rows),units=d.blocks.flatMap(b=>b.units||[]);
 const exact=(arr,exp)=>arr.length===exp.length&&arr.every((el,i)=>el.textContent===exp[i]);
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const blocks=q('figure');
 const tables=blocks.every((fig,i)=>{
   const t=fig.querySelector('table'),expected=art[i]?.rows;
   return !expected?!t:!!t&&eq([...t.rows].map(r=>[...r.cells].map(c=>c.textContent)),expected);
 });
 const positions=q('.unit .en').every((e,i)=>{
   let start=0;const marks=[];
   for(const n of e.childNodes){
     if(n.nodeName==='MARK')marks.push([n.className,n.textContent,start]);
     start+=n.textContent.length;
   }
   const u=units[i];
   return u&&eq(marks,(u.marks||[]).map(([kind,text,offset])=>[kind,text,offset??u.en.indexOf(text)]).sort((a,b)=>a[2]-b[2]));
 });
 const visual=blocks.length===art.length&&blocks.every((e,i)=>e.querySelector('figcaption').textContent===art[i].en&&!!e.querySelector('img')===!!art[i].src&&
 (e.querySelector('.caption')?.textContent||'')===art[i].zh&&exact([...e.querySelectorAll('.legend-zh p')],art[i].legend||[]));
 const pages=d.pages??[];
 const turns=q('.unit').every((e,i)=>{
   const u=units[i],pageOK=(!pages.length&&u.pg==null)||+e.dataset.pgnum===u.pg;
   return pageOK&&(e.dataset.break||'')===(u.breakAt||'');
 });
 const scans=q('.viewer img');let decoded=0;
 for (const el of scans){el.loading='eager';await el.decode();if(el.naturalWidth&&el.naturalHeight)decoded++}
 let copy=true;
 const parts=q('.en');
 if(parts.length>1){
  const s=getSelection(),r=document.createRange();r.setStart(parts[0],0);r.setEnd(parts[1],parts[1].childNodes.length);s.removeAllRanges();s.addRange(r);
  const e=new ClipboardEvent('copy',{clipboardData:new DataTransfer(),bubbles:true,cancelable:true});document.dispatchEvent(e);
  copy=e.clipboardData.getData('text/plain').trim().replace(/\s+/g,' ')===[parts[0].textContent,...q('#paper h2 [lang=en],#paper h3 [lang=en],#paper h4 [lang=en]').filter(t=>(parts[0].compareDocumentPosition(t)&4)&&(parts[1].compareDocumentPosition(t)&2)).map(t=>t.textContent),parts[1].textContent].join(' ').trim().replace(/\s+/g,' ');s.removeAllRanges()
 }
 const titles=q('.cover h1')[0].textContent===d.title&&q('.cover p')[0].textContent===d.zh;
 const introEl=document.querySelector('#intro');
 const intro=!pages.length&&d.intro==null ? introEl?.hidden===true :
   Array.isArray(d.intro)&&d.intro.length===3&&!introEl?.hidden&&exact(q('#intro dd'),d.intro);
 return {titles,intro,tables,positions,scans:Array.isArray(pages)&&decoded===pages.length,decoded,visual,turns,copy,
 refs:exact(q('.end li'),refs.map(r=>typeof r==='string'?r:r.text)),
 byline:!d.authors||document.querySelector('.author span').textContent===d.authors,
 legends:q('.legend-zh').length,footAnchors:q('a[data-ref^="fig-note-"]').length};
 });
 for(const [label,ok] of Object.entries(r.coverage))if(ok===false)check(false,label);
 if(c.refs&&canScan){
 r.referencePages=await p.evaluate(()=>{
  const labels=JSON.parse(document.querySelector('#paper-data').textContent).blocks.flatMap(b=>b.refs||[]);
  const lis=[...document.querySelectorAll('#references li')];
  return lis.every((li,i)=>+li.closest('.ref-leaf').dataset.pgnum===labels[i].pg&&+li.dataset.refpage===labels[i].pg)
 });
 check(r.referencePages,'reference original page groups');
 const end=p.locator('#references li').last(),leaf=end.locator('xpath=../..');
 await end.evaluate(e=>e.scrollIntoView({block:'start'}));
 const folio=leaf.locator('.folio');await folio.click();check(await p.isVisible('#scan'),'reference original');await p.keyboard.press('Escape');
 if(await p.evaluate(()=>document.querySelector('#paper').lastElementChild.id==='references'&&document.documentElement.scrollHeight>innerHeight)){
  await p.evaluate(()=>scrollTo(0,document.documentElement.scrollHeight));await sleep(150);
  // Locator.click auto-scrolls sticky controls and changes the current leaf before pointerdown.
  const hit=await p.locator('#page').boundingBox();check(hit.y>=0&&hit.y<150,'sticky');
  const y=await p.evaluate(()=>scrollY);
  await p.mouse.click(hit.x+hit.width/2,hit.y+hit.height/2);
  check(Math.abs((await p.evaluate(()=>scrollY))-y)<2,'scan displaced reading position');
  const expected=await end.getAttribute('data-refpage');
  check(await p.locator('.viewer img:visible').evaluate((el,i)=>el===document.querySelectorAll('.viewer img')[+i-1],expected),'last reference page');
  await p.keyboard.press('Escape')
 }
 }
 if(r.coverage.legends){
 const t=p.locator('.legend-zh').first();await t.locator('summary').click();check(await t.locator('p').first().isVisible(),'figure text');await t.locator('summary').click()
 }
 if(r.coverage.footAnchors){
 await p.locator('a[data-ref^="fig-note-"]').first().click();check(await p.isVisible('#ret'),'footnote return');await p.click('#ret')
 }
 if(canScan&&c.scans>1){await p.click('#page');const orig=await p.locator('#sheet').innerText();
 const forward=await p.isEnabled('#next');await p.click(forward?'#next':'#prev');check(await p.locator('#sheet').innerText()!==orig,'page turn');
 await p.click(forward?'#prev':'#next');check(await p.locator('#sheet').innerText()===orig,'original page');await p.keyboard.press('Escape')}
 const jump=p.locator('.unit').nth(Math.floor(c.units*.5));await jump.evaluate(e=>e.scrollIntoView({block:'start'}));await sleep(390);
 const old=await p.evaluate(()=>scrollY);
 await p.reload({waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);await sleep(250);
 r.resumeDelta=await p.evaluate(()=>scrollY)-old;check(Math.abs(r.resumeDelta)<15,'resume drift '+r.resumeDelta);
 check(await p.locator('.unit .zh:visible').count()===1,'restore translation');
 if(c.notes){await fit(390);const s=p.locator('.side').first();if(!await s.evaluate(el=>el.open))await s.locator('summary').click();check(await s.locator('aside').first().isVisible(),'mobile note')}
 }catch(e){r.fail.push('exception '+String(e).slice(0,300))}
 check(!r.errors.length&&!r.network.length&&!r.warnings.length,'console/network');
 if(r.fail.length)process.exitCode=1;console.log(key,JSON.stringify(r.content),JSON.stringify(r.fail),JSON.stringify(r.warnings.slice(0,2)));
 fs.writeFileSync(key+'-ui.json',JSON.stringify(r,null,2));await p.close();
}
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
