import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runtime = process.env.PA03_NODE_MODULES || '/home/tran-nhat-truong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const requireRuntime = createRequire(path.join(runtime, '_pa03_loader.cjs'));
const { chromium } = requireRuntime('playwright');
const sharp = requireRuntime('sharp');
const stem = '24120218_24120486_24120245_24120205';
const out = path.join(root, 'submissions/PA03');
const proof = process.env.PA03_PROOF_DIR || '/tmp/devconnect-pa03-proof';
const md = await fs.readFile(path.join(out, `${stem}.md`), 'utf8');
const html = await fs.readFile(path.join(out, `${stem}.html`), 'utf8');
const metadata = JSON.parse(await fs.readFile(path.join(proof, 'build-metadata.json'), 'utf8'));
const schema = JSON.parse(execFileSync(process.env.PA03_PYTHON || 'python3', [path.join(root, 'scripts/pa03_schema.py')], { encoding: 'utf8' }));
assert.deepEqual((await fs.readdir(out)).sort(), [`${stem}.html`, `${stem}.md`]);
assert.equal(md.match(/```/g).length % 2, 0);
assert(!/<!-- (DATA_DICTIONARY|UI_FIGURES) -->|<MSSV\d|\bTODO\b|\bTBD\b|chờ duyệt|bản nháp kỹ thuật/i.test(md));
for (const match of md.matchAll(/```json\n([\s\S]*?)\n```/g)) JSON.parse(match[1]);
assert.equal(schema.core_table_count, 9); assert.equal(schema.core_column_count, 62); assert.equal(schema.core_fk_count, 13);
for (const table of schema.tables) {
  const section = md.split(new RegExp(`### 4\\.2\\.\\d+\\. Bảng ${table.name}\\n`))[1]?.split('\n### ')[0];
  assert(section, `Missing table ${table.name}`);
  for (const column of table.columns) assert(section.includes(`| \`${column.name}\` | ${column.type} |`), `${table.name}.${column.name}`);
}
assert.equal((md.match(/^### 4\.2\.\d+\. Bảng /gm) || []).length, 10);
const er = [...md.matchAll(/```mermaid\nerDiagram\n([\s\S]*?)\n```/g)].map(m => m[1]).join('\n');
assert.equal((er.match(/^\s+\w+\s+[|o}{-]+\s+\w+\s*:/gm) || []).length, 15);
const apiSection = md.split('### 6.2. Danh mục endpoint')[1].split('### 6.3.')[0];
const operations = [...apiSection.matchAll(/^\| ([A-Z]{1,2}\d{2}) \| (GET|POST|PUT|PATCH|DELETE) /gm)].map(m => m[1]);
assert.equal(operations.length, 30); assert.equal(new Set(operations).size, 30);
for (let i = 1; i <= 11; i++) assert(md.includes(`US-${String(i).padStart(2, '0')}`));
for (let i = 1; i <= 10; i++) assert(md.includes(`BR-${String(i).padStart(2, '0')}`));
for (let i = 1; i <= 12; i++) assert(md.includes(`NFR-${String(i).padStart(2, '0')}`));
assert.equal((md.match(/\| 25% \|/g) || []).length, 4);
assert.equal(metadata.diagrams.length, 12); assert.equal(metadata.uiFigures, 7);
assert(!/<script\b[^>]*\bsrc\s*=|<link\b[^>]*href=/i.test(html), 'External runtime dependency');

const browser = await chromium.launch({ executablePath: process.env.PA03_CHROME || '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1050 } });
  await context.setOffline(true);
  const page = await context.newPage();
  const errors = [], requests = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', r => { if (/^https?:/.test(r.url())) requests.push(r.url()); });
  await page.goto(pathToFileURL(path.join(out, `${stem}.html`)).href);
  await page.locator('main img').last().waitFor({ state: 'visible' });
  const inspect = await page.evaluate(() => ({
    brokenLinks: [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href').slice(1)).filter(id => !document.getElementById(id)),
    brokenImages: [...document.images].filter(img => !img.complete || img.naturalWidth === 0).map(img => img.alt),
    images: document.images.length,
    diagrams: document.querySelectorAll('main .diagram svg').length,
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    ids: [...document.querySelectorAll('[id]')].map(e => e.id),
  }));
  assert.deepEqual(inspect.brokenLinks, []); assert.deepEqual(inspect.brokenImages, []);
  assert.equal(inspect.images, 7); assert.equal(inspect.diagrams, 12); assert(inspect.overflow <= 1);
  assert.equal(inspect.ids.length, new Set(inspect.ids).size, 'Duplicate DOM IDs');
  assert.deepEqual(errors, []); assert.deepEqual(requests, []);
  await page.screenshot({ path: path.join(proof, 'report-desktop-cover.png') });
  for (const [id, label] of [['3-thiet-ke-kien-truc','architecture'],['4-thiet-ke-du-lieu','data'],['4-2-1-bang-users','dictionary'],['5-4-minh-hoa-prototype','ui'],['6-2-danh-muc-endpoint','api']]) {
    await page.locator(`[id="${id}"]`).scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(proof, `report-desktop-${label}.png`) });
  }
  await page.locator('[data-diagram]').first().click();
  assert(await page.locator('dialog').isVisible());
  assert.equal(await page.locator('dialog svg').count(), 1);
  await page.locator('dialog button').click();
  assert(!(await page.locator('dialog').isVisible()));
  for (const width of [768, 375]) {
    await page.setViewportSize({ width, height: 1000 });
    await page.evaluate(() => window.scrollTo(0,0));
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), `Body overflows at ${width}`);
    await page.screenshot({ path: path.join(proof, `report-${width}-cover.png`) });
    await page.locator('[id="4-2-1-bang-users"]').scrollIntoViewIfNeeded();
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
    await page.screenshot({ path: path.join(proof, `report-${width}-dictionary.png`) });
  }
  await page.setViewportSize({ width: 1440, height: 1050 });
  const diagramImages=[];
  for (let i=0;i<12;i++) {
    const p=path.join(proof,`diagram-proof-${i+1}.png`);
    await page.locator('main .diagram').nth(i).screenshot({path:p,animations:'disabled'});
    diagramImages.push(p);
  }
  const thumbs=[];
  for(let i=0;i<diagramImages.length;i++) {
    const thumbnail=await sharp(await fs.readFile(diagramImages[i])).resize({width:640,height:400,fit:'contain',background:'#ffffff'}).png().toBuffer();
    thumbs.push({input:thumbnail,left:(i%3)*660,top:Math.floor(i/3)*420});
  }
  await sharp({create:{width:1980,height:1680,channels:3,background:'#dce5ee'}}).composite(thumbs).png().toFile(path.join(proof,'diagram-contact-sheet.png'));
  const result={status:'PASS',templateSections:5,members:4,contributionTotalPercent:100,coreTables:9,coreColumns:62,coreForeignKeys:13,targetTables:10,targetForeignKeys:15,operations:30,diagrams:12,uiFigures:7,offlineHttpRequests:requests,consoleErrors:errors,responsiveWidths:[1440,768,375],diagramZoom:'PASS',relativeAnchors:'PASS',imageDecode:'PASS'};
  await fs.writeFile(path.join(root,'tasks/pa03-validation.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
} finally { await browser.close(); }
