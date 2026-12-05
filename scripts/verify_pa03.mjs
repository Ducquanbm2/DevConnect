import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { validateDictionary, validateDesign } from './pa03_assertions.mjs';
import { checkPrototype, checkDialogs, checkContentParity } from './pa03_browser_checks.mjs';
import {sourceFingerprint} from './pa03_source.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const localRuntime=path.join(root,'tools/pa03/node_modules');
const runtime = process.env.PA03_NODE_MODULES || await fs.access(localRuntime).then(()=>localRuntime,()=>'/home/tran-nhat-truong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules');
const requireRuntime = createRequire(path.join(runtime, '_pa03_loader.cjs'));
const { chromium } = requireRuntime('playwright');
const { marked } = await import(pathToFileURL(requireRuntime.resolve('marked')).href);
const sharp = requireRuntime('sharp');
const stem = '24120218_24120486_24120245_24120205';
const out = path.join(root, 'submissions/PA03');
const proof = process.env.PA03_PROOF_DIR || '/tmp/devconnect-pa03-proof';
await fs.mkdir(proof, {recursive:true});
const md = await fs.readFile(path.join(out, `${stem}.md`), 'utf8');
const html = await fs.readFile(path.join(out, `${stem}.html`), 'utf8');
const schema = JSON.parse(execFileSync(process.env.PA03_PYTHON || 'python3', [path.join(root, 'scripts/pa03_schema.py')], {encoding:'utf8'}));
const fingerprint=await sourceFingerprint(root,schema.markdown);
for(const value of [md,html]) assert(value.includes(`<!-- PA03_SOURCE_SHA256:${fingerprint} -->`),'Artifact/source provenance mismatch; rebuild the submission');
assert.deepEqual((await fs.readdir(out)).sort(), [`${stem}.html`, `${stem}.md`]);
assert.equal((md.match(/```/g) || []).length % 2, 0);
assert(!/<!-- (DATA_DICTIONARY|UI_FIGURES) -->|<MSSV\d|\bTODO\b|\bTBD\b|chờ duyệt|bản nháp kỹ thuật/i.test(md));
for (const match of md.matchAll(/```json\n([\s\S]*?)\n```/g)) JSON.parse(match[1]);
validateDictionary(md, schema);
const design = validateDesign(md, schema);
const canonical=(await fs.readFile(path.join(root,'docs/PA03-DesignReport.md'),'utf8')).replace('<!-- DATA_DICTIONARY -->',schema.markdown).replace('<!-- UI_FIGURES -->','');
const normalized=value=>value.replace(/^<!-- PA03_SOURCE_SHA256:[a-f0-9]+ -->\n/,'').replace(/<figure class="ui-figure[^\"]*">[\s\S]*?<\/figure>/g,'').replace(/\n{3,}/g,'\n\n').trim();
assert.equal(normalized(md),normalized(canonical),'Submission Markdown differs from canonical report');
const targetTables = (md.match(/^### 4\.2\.\d+\. Bảng /gm) || []).length;
assert.equal(targetTables, 10);
const api = md.split('### 6.2. Danh mục endpoint')[1].split('### 6.3.')[0];
const operations = [...api.matchAll(/^\| ([A-Z]{1,2}\d{2}) \| (GET|POST|PUT|PATCH|DELETE) /gm)].map(m => m[1]);
assert.equal(operations.length, 30); assert.equal(new Set(operations).size, 30);
for (const [prefix, total] of [['US',11],['BR',10],['NFR',12]]) {
  for (let i=1;i<=total;i++) assert(md.includes(`${prefix}-${String(i).padStart(2,'0')}`));
}
assert.equal((md.match(/\| 25% \|/g) || []).length, 4);
assert(!/<script\b[^>]*\bsrc\s*=|<link\b[^>]*href=/i.test(html), 'External runtime dependency');
const browser = await chromium.launch({executablePath:process.env.PA03_CHROME || '/usr/bin/google-chrome', headless:true, args:['--no-sandbox','--disable-dev-shm-usage']});
try {
  const context = await browser.newContext({viewport:{width:1440,height:1050}});
  await context.setOffline(true);
  const errors=[], requests=[];
  context.on('page', tab => {
    tab.on('pageerror', e => errors.push(e.message));
    tab.on('console', m => {if (['warning','error'].includes(m.type())) errors.push(m.text());});
    tab.on('request', r => {if (/^https?:/.test(r.url())) requests.push(r.url());});
  });
  const page = await context.newPage();
  await page.goto(pathToFileURL(path.join(out,`${stem}.html`)).href);
  await page.locator('main img').last().waitFor({state:'visible'});
  const tableCount = await checkContentParity(page, marked.parse(md,{gfm:true,breaks:false}));
  const inspect = await page.evaluate(() => {
    const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);
    const curves=[], markerFailures=[];
    let connections=0;
    for (const svg of document.querySelectorAll('main .diagram svg')) {
      for (const el of svg.querySelectorAll('path,line,polyline')) {
        if (el.closest('defs')) continue;
        const cls=el.getAttribute('class') || '';
        const connection=el.hasAttribute('marker-end') || el.hasAttribute('marker-start') || /relationshipLine|flowchart-link|relation|transition|messageLine/.test(cls);
        if (!connection) continue;
        connections++;
        if (/[CQSTA]/i.test(el.getAttribute('d') || '')) curves.push({diagram:svg.id,cls,d:el.getAttribute('d')});
        for (const key of ['marker-start','marker-end']) {
          const ref=el.getAttribute(key)?.match(/url\(#([^)]*)\)/)?.[1];
          if (ref && !document.getElementById(ref)) markerFailures.push(ref);
        }
      }
    }
    return {
      brokenLinks:[...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href').slice(1)).filter(id=>!document.getElementById(id)),
      brokenImages:[...document.images].filter(i=>!i.complete || !i.naturalWidth).map(i=>i.alt),
      images:document.images.length, diagrams:document.querySelectorAll('main .diagram svg').length,
      duplicateIds:ids.length-new Set(ids).size, connections, curves, markerFailures,
    };
  });
  assert.deepEqual(inspect.brokenLinks,[]); assert.deepEqual(inspect.brokenImages,[]);
  assert.equal(inspect.images,7); assert.equal(inspect.diagrams,design.diagrams.length);
  assert.equal(inspect.duplicateIds,0); assert(inspect.connections>0);
  assert.deepEqual(inspect.curves,[],'Connection paths must be straight/orthogonal');
  assert.deepEqual(inspect.markerFailures,[]);
  const widths=[320,375,768,1024,1440,1920];
  for (const width of widths) {
    await page.setViewportSize({width,height:1050});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`Report overflow ${width}`);
    if ([375,768,1440].includes(width)) {
      await page.evaluate(()=>scrollTo(0,0));
      await page.screenshot({path:path.join(proof,`report-${width}-cover.png`)});
    }
  }
  await page.setViewportSize({width:1440,height:1050});
  const dialogChecks=await checkDialogs(page,design.diagrams.length);
  const prototypeCases=await checkPrototype(context,pathToFileURL(path.join(root,'docs/design/D08-ui-prototype.html')).href,proof);
  assert.equal(prototypeCases.length,132);
  await fs.writeFile(path.join(proof,'prototype-results.json'),JSON.stringify(prototypeCases,null,2));
  const thumbnails=[];
  for (let i=0;i<design.diagrams.length;i++) {
    const p=path.join(proof,`diagram-proof-${i+1}.png`);
    await page.locator('main .diagram').nth(i).screenshot({path:p,animations:'disabled'});
    const input=await sharp(await fs.readFile(p)).resize({width:640,height:440,fit:'contain',background:'#fff'}).png().toBuffer();
    thumbnails.push({input,left:(i%3)*660,top:Math.floor(i/3)*460});
  }
  await sharp({create:{width:1980,height:1840,channels:3,background:'#dce5ee'}}).composite(thumbnails).png().toFile(path.join(proof,'diagram-contact-sheet.png'));
  assert.deepEqual(errors,[]); assert.deepEqual(requests,[]);
  const result={status:'PASS',browser:browser.version(),coreTables:schema.tables.length,coreColumns:schema.tables.reduce((n,t)=>n+t.columns.length,0),coreForeignKeys:schema.tables.reduce((n,t)=>n+t.columns.filter(c=>c.fk).length,0),targetTables,targetForeignKeys:design.relations.length,operations:operations.length,diagrams:inspect.diagrams,uiFigures:inspect.images,matchingTables:tableCount,connections:inspect.connections,connectionCurves:inspect.curves.length,dialogChecks,prototypeRenderCases:prototypeCases.length,prototypeOverflowCases:prototypeCases.filter(c=>c.scroll>c.client+1).length,responsiveWidths:widths,offlineHttpRequests:requests,consoleErrors:errors,dictionaryAttributes:'PASS',erSemantics:'PASS',hiddenLifecycle:'PASS',viewerStateContract:'PASS'};
  await fs.writeFile(path.join(root,'tasks/pa03-validation.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
} finally {await browser.close();}
