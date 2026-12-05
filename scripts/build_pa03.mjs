import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';
import {sourceFingerprint, rendererVersion} from './pa03_source.mjs';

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
const localBundle=path.join(runtime,'mermaid/dist/mermaid.min.js');
const mermaidBundle = process.env.PA03_MERMAID_BUNDLE || await fs.access(localBundle).then(()=>localBundle,()=>'/tmp/devconnect-pa3-diagram-tools/node_modules/mermaid/dist/mermaid.min.js');
const renderer=JSON.parse(await fs.readFile(path.resolve(path.dirname(mermaidBundle),'../package.json'),'utf8'));
assert.equal(renderer.version,rendererVersion,'Use the pinned Mermaid renderer');
await fs.mkdir(out, { recursive: true });
await fs.mkdir(proof, { recursive: true });
const schema = JSON.parse(execFileSync(process.env.PA03_PYTHON || 'python3', [path.join(root, 'scripts/pa03_schema.py')], { encoding: 'utf8' }));
let markdown = await fs.readFile(path.join(root, 'docs/PA03-DesignReport.md'), 'utf8');
markdown = markdown.replace('<!-- DATA_DICTIONARY -->', schema.markdown);
const fingerprint=await sourceFingerprint(root,schema.markdown);
markdown=`<!-- PA03_SOURCE_SHA256:${fingerprint} -->\n`+markdown;

const browser = await chromium.launch({
  executablePath: process.env.PA03_CHROME || '/usr/bin/google-chrome',
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});
try {
  const context = await browser.newContext({ viewport: { width: 1600, height: 1080 }, deviceScaleFactor: 1 });
  const uiPage = await context.newPage();
  await uiPage.goto(pathToFileURL(path.join(root, 'docs/design/D08-ui-prototype.html')).href);
  const shots = [
    ['home', '1440', 'Trang chủ và vùng khám phá bài viết'],
    ['auth', '1440', 'Đăng nhập, đăng ký và trạng thái form'],
    ['editor', '1440', 'Editor Markdown với trạng thái lưu nháp/xuất bản'],
    ['series', '1440', 'Quản lý Series và thứ tự bài'],
    ['adminArticles', '1440', 'Kiểm duyệt Published/Hidden và xác nhận thao tác'],
    ['adminTags', '768', 'Quản lý Tag trên tablet'],
    ['editor', '375', 'Editor trên mobile 375 px'],
  ];
  const figures = [];
  for (let i = 0; i < shots.length; i++) {
    const [screen, width, caption] = shots[i];
    await uiPage.locator('#screenSelect').selectOption(screen);
    await uiPage.locator(`[data-vp="${width}"]`).click();
    await uiPage.waitForFunction(w => Math.round(document.getElementById('viewport').getBoundingClientRect().width)===w, Number(width));
    const raw = await uiPage.locator('#viewport').screenshot({ animations: 'disabled', style: '.inspector{visibility:hidden!important}' });
    const png = await sharp(raw).resize({ width: Math.min(Number(width), 1400), withoutEnlargement: true }).png({ palette: true }).toBuffer();
    await fs.writeFile(path.join(proof, `ui-${i + 1}-${screen}-${width}.png`), png);
    const cls = width === '375' ? 'ui-figure ui-mobile' : 'ui-figure';
    figures.push(`<figure class="${cls}"><img src="data:image/png;base64,${png.toString('base64')}" alt="${caption}, mockup thiết kế ${width}px" loading="eager"><figcaption>Hình 5.${i + 2}. ${caption}. Minh họa prototype, không phải kết quả thực thi API.</figcaption></figure>`);
  }
  await uiPage.close();
  markdown = markdown.replace('<!-- UI_FIGURES -->', figures.join('\n\n'));
  if (/<!-- (DATA_DICTIONARY|UI_FIGURES) -->/.test(markdown)) throw new Error('Unresolved report marker');

  const renderPage = await context.newPage();
  await renderPage.setContent('<!doctype html><meta charset="utf-8"><body><main></main></body>');
  await renderPage.addScriptTag({ path: mermaidBundle });
  await renderPage.evaluate(() => {
    window.mermaid.initialize({
      startOnLoad: false, securityLevel: 'strict', theme: 'base', layout: 'layered', look: 'classic', layered: { edgeRouting: 'straight', lineHops: 'gap' },
      fontFamily: 'Arial, DejaVu Sans, sans-serif',
      themeVariables: { primaryColor: '#edf5ff', primaryTextColor: '#153453', primaryBorderColor: '#547eaa', lineColor: '#54718a', secondaryColor: '#f2f8f5', tertiaryColor: '#f8fafc', fontSize: '15px' },
      flowchart: { htmlLabels: false, useMaxWidth: false, curve: 'linear' },
      sequence: { rightAngles: true, useMaxWidth: false, wrap: true, actorMargin: 36, diagramMarginX: 24, diagramMarginY: 24 },
      er: { useMaxWidth: false, fontSize: 14, entityPadding: 18 },
      class: { useMaxWidth: false },
      maxTextSize: 100000,
    });
  });
  const diagrams = [];
  let compiledMarkdown = markdown;
  for (const match of markdown.matchAll(/```mermaid\n([\s\S]*?)\n```/g)) {
    const id = `pa03-diagram-${diagrams.length + 1}`;
    const source = match[1];
    let svg;
    try {
      svg = await renderPage.evaluate(async ({ id, source }) => {
        const result = (await window.mermaid.render(id, source)).svg;
        const doc = new DOMParser().parseFromString(result, 'image/svg+xml');
        const names = new Map([...doc.querySelectorAll('[id]')].map(node => [node.id, `${id}--${node.id}`]));
        for (const node of doc.querySelectorAll('*')) {
          for (const attr of [...node.attributes]) {
            let value = attr.value;
            if (attr.name === 'id') value = names.get(value) || value;
            else if (attr.name === 'aria-labelledby' || attr.name === 'aria-describedby') value = value.split(' ').map(token => names.get(token) || token).join(' ');
            else value = value.replace(/#([A-Za-z_][\w:.-]*)/g, (whole, token) => names.has(token) ? `#${names.get(token)}` : whole);
            node.setAttribute(attr.name, value);
          }
          if (node.tagName === 'style') node.textContent = node.textContent.replace(/#([A-Za-z_][\w:.-]*)/g, (whole, token) => names.has(token) ? `#${names.get(token)}` : whole);
        }
        return new XMLSerializer().serializeToString(doc.documentElement);
      }, { id, source });
    } catch (error) {
      await fs.writeFile(path.join(proof, `${id}-failed.mmd`), source);
      throw new Error(`Mermaid ${id}: ${error.message}`);
    }
    await fs.writeFile(path.join(proof, `${id}.svg`), svg);
    diagrams.push({ id, source, svg });
    const naturalWidth = Number(svg.match(/viewBox="([^"]+)"/)[1].trim().split(/\s+/)[2]);
    assert(Number.isFinite(naturalWidth) && naturalWidth>0);
    const diagramHtml = `<figure class="diagram" style="--diagram-width:${naturalWidth}px"><button type="button" class="diagram-open" data-diagram="${id}" aria-label="Phóng to sơ đồ ${diagrams.length}">Phóng to sơ đồ</button><div class="diagram-inner" id="${id}-view">${svg}</div></figure>`;
    compiledMarkdown = compiledMarkdown.replace(match[0], diagramHtml);
  }
  await renderPage.close();
  let body = marked.parse(compiledMarkdown, { gfm: true, breaks: false });
  const headings = [];
  const ids = new Map();
  const slug = (text) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  body = body.replace(/<h([1-6])>([\s\S]*?)<\/h\1>/g, (_, level, title) => {
    const text = title.replace(/<[^>]+>/g, '');
    const base = slug(text); const seen = ids.get(base) || 0; ids.set(base, seen + 1);
    const id = seen ? `${base}-${seen}` : base;
    headings.push({ level: Number(level), title: text, id });
    return `<h${level} id="${id}">${title}</h${level}>`;
  });
  body = body.replace(/<table>[\s\S]*?<\/table>/g, (table) => `<div class="table-scroll" tabindex="0" role="region" aria-label="Bảng dữ liệu có thể cuộn ngang">${table}</div>`);
  const toc = headings.filter(h => h.level === 2 && h.title !== 'Mục lục').map(h => `<a href="#${h.id}">${h.title}</a>`).join('');
  const css = `
    :root{color-scheme:light;--ink:#203044;--blue:#175f99;--line:#d5dfe9;--soft:#eef4fa}
    *{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}body{margin:0;background:#edf2f7;color:var(--ink);font:15px/1.72 Arial,"DejaVu Sans",sans-serif}
    a{color:#155e9b;text-underline-offset:3px}button{font:inherit;cursor:pointer}.shell{display:grid;grid-template-columns:240px minmax(0,1fr);max-width:1400px;margin:0 auto;padding:32px 28px;gap:28px}
    .sidebar{position:sticky;top:24px;align-self:start;font-size:13px}.sidebar strong{display:block;color:#103e68;font-size:18px;margin-bottom:8px}.sidebar p{color:#617185;margin:0 0 20px}.sidebar a{display:block;padding:9px 0;border-bottom:1px solid var(--line);text-decoration:none}.sidebar button{background:#fff;border:1px solid #b6c8d8;border-radius:6px;padding:8px 14px;margin-top:18px}
    main{overflow-wrap:anywhere;background:#fff;padding:52px 58px;box-shadow:0 3px 22px #162d4710;min-width:0;border:1px solid #dbe4ed}h1{overflow-wrap:anywhere;font-size:30px;line-height:1.25;letter-spacing:-.6px;color:#113f65;margin:0 0 26px;padding-bottom:22px;border-bottom:3px solid #2879b4}h2{font-size:24px;line-height:1.3;color:#123f65;margin:54px 0 20px;padding-bottom:10px;border-bottom:1px solid var(--line)}h3{font-size:18px;color:#244f72;margin:32px 0 14px}p{margin:12px 0 18px}strong{color:#183c5c}li{margin:7px 0}code{font:12px/1.65 Consolas,"DejaVu Sans Mono",monospace;background:#f0f4f8;padding:2px 4px;border-radius:3px;overflow-wrap:anywhere}pre{background:#102c43;color:#edf4fa;padding:20px;overflow:auto;line-height:1.55;font-size:12px;border-radius:5px}pre code{background:none;color:inherit;padding:0;white-space:pre;overflow-wrap:normal}
    .table-scroll{overflow:auto;margin:20px 0 26px;border:1px solid var(--line);border-radius:4px}table{border-collapse:collapse;width:100%;font-size:12px;line-height:1.6}th,td{padding:10px 11px;text-align:left;vertical-align:top;border:1px solid #dee5ec;overflow-wrap:anywhere;min-width:75px}th{background:#e8f1f9;color:#153f62;font-weight:700}tr:nth-child(even) td{background:#f8fafc}td code{font-size:11px}
    figure{margin:24px 0 30px}figcaption{color:#506175;font-size:12px;line-height:1.55;margin-top:10px;text-align:center}.diagram{position:relative;border:1px solid #d9e3ec;border-radius:6px;padding:30px 14px 14px;background:#fcfdff;overflow:auto}.diagram-inner{min-width:min(650px,var(--diagram-width))}.diagram svg{width:100%;height:auto;display:block;max-width:var(--diagram-width)!important;margin:0 auto}.diagram-open{position:sticky;left:0;top:0;float:right;font-size:11px;padding:3px 7px;color:#1e587d;background:white;border:1px solid #c5d6e4;border-radius:4px;z-index:1}.ui-figure img{display:block;width:100%;height:auto;border:1px solid #d2dde8;border-radius:5px}.ui-mobile{max-width:390px;margin-left:auto;margin-right:auto}
    dialog{width:min(96vw,1600px);max-height:94vh;border:1px solid #8ea9bf;border-radius:8px;padding:20px;box-shadow:0 20px 90px #152b4670}dialog::backdrop{background:#10283f99}.dialog-tools{display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;background:white;padding-bottom:12px}.dialog-tools button{padding:6px 15px;border:1px solid #8ea9bf;border-radius:4px;background:white}.dialog-content{overflow:auto;max-height:80vh}.dialog-content svg{min-width:1000px;width:100%;height:auto}
    @media(max-width:1100px){.shell{display:block;max-width:1050px;padding:16px}.sidebar{position:static;margin:10px 10px 20px}.sidebar nav{display:flex;gap:12px;flex-wrap:wrap}.sidebar a{border:0;padding:4px 0}.sidebar p{display:none}main{padding:35px 32px}}
    @media(max-width:600px){body{font-size:14px}.shell{padding:8px}.sidebar{font-size:12px}.sidebar strong{font-size:16px}.sidebar nav{gap:4px 14px}main{padding:26px 16px}h1{font-size:25px}h2{font-size:21px}h3{font-size:17px}table{min-width:680px}.diagram{padding:30px 8px 12px}pre{font-size:11px;padding:14px}}
    @media print{@page{size:A4;margin:17mm 14mm}body{background:white;font-size:10pt;line-height:1.5}.shell{display:block;padding:0;max-width:none}.sidebar,.diagram-open,dialog{display:none!important}main{padding:0;border:0;box-shadow:none;max-width:none}h1{font-size:23pt}h2{font-size:17pt;break-before:page}h3{font-size:12pt;break-after:avoid}h1,h2,h3,figcaption{page-break-after:avoid}table{font-size:8pt;line-height:1.4;min-width:0}thead{display:table-header-group}tr,img,svg{break-inside:avoid}.table-scroll,.diagram{overflow:visible}.table-scroll{border:0}.diagram-inner{min-width:0}.diagram svg{max-height:230mm}.ui-figure img{max-height:220mm;object-fit:contain}.ui-figure{break-inside:avoid}.ui-mobile{max-width:76mm}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:7.5pt;color:#13283d;background:#f1f4f7}.diagram{padding:5px}.sidebar+main>h2:first-of-type{break-before:auto}a{color:inherit}}
  `;
  const js = `
    document.querySelector('[data-print]').addEventListener('click',()=>window.print());
    const modal=document.querySelector('dialog'), content=modal.querySelector('.dialog-content');let origin=null;
    document.querySelectorAll('[data-diagram]').forEach(button=>button.addEventListener('click',()=>{const svg=document.querySelector('#'+button.dataset.diagram+'-view svg');origin=svg.parentElement;content.replaceChildren(svg);modal.showModal();}));
    modal.addEventListener('close',()=>{if(origin&&content.firstElementChild)origin.append(content.firstElementChild);origin=null;});
    modal.querySelector('button').addEventListener('click',()=>modal.close());
  `;
  const html = `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="DevConnect Design Report PA03 — 24120218, 24120486, 24120245, 24120205"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>DevConnect — PA03 Design Report</title><style>${css}</style></head><body><div class="shell"><aside class="sidebar"><strong>DEVCONNECT</strong><p>PA03 · Design Report<br>05/12/2026 · Phiên bản 1.1</p><nav aria-label="Mục lục báo cáo">${toc}</nav><button type="button" data-print>In / Lưu PDF</button></aside><main>${body}</main></div><dialog aria-label="Sơ đồ phóng to"><div class="dialog-tools"><strong>Chi tiết sơ đồ</strong><button type="button">Đóng</button></div><div class="dialog-content"></div></dialog><script>${js}</script></body></html>`;
  await fs.writeFile(path.join(out, `${stem}.md`), markdown);
  await fs.writeFile(path.join(out, `${stem}.html`), html);
  await fs.writeFile(path.join(proof, 'build-metadata.json'), JSON.stringify({ stem, rendererVersion, sourceFingerprint: fingerprint, core: { tables: 9, columns: 62, fks: 13 }, media: { tables: 1, columns: 12, fks: 2 }, diagrams: diagrams.map(({ id, source }) => ({ id, source })), uiFigures: shots.length, headings }, null, 2));
  console.log(JSON.stringify({ markdown: path.join(out, `${stem}.md`), html: path.join(out, `${stem}.html`), diagrams: diagrams.length, uiFigures: shots.length, htmlBytes: Buffer.byteLength(html), markdownBytes: Buffer.byteLength(markdown) }, null, 2));
} finally {
  await browser.close();
}
