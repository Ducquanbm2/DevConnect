import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const require=createRequire('/home/tran-nhat-truong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/_audit.cjs');
const {chromium}=require('playwright');
const root=path.dirname(new URL(import.meta.url).pathname);
const stem='24120218_24120486_24120245_24120205';
const proof=path.join(root,'audit-proof');
await fs.mkdir(proof,{recursive:true});
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
const result={browser:browser.version(),report:{},prototype:{}};
try{
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 await context.setOffline(true);
 const page=await context.newPage();
 const consoleMessages=[],requests=[];
 page.on('console',m=>{if(['warning','error'].includes(m.type()))consoleMessages.push({type:m.type(),text:m.text()});});
 page.on('pageerror',e=>consoleMessages.push({type:'pageerror',text:e.message}));
 page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
 await page.goto(pathToFileURL(path.join(root,'submissions/PA03',stem+'.html')).href);
 result.report.layout=[];
 for(const width of [320,375,768,1024,1440,1920]){
  await page.setViewportSize({width,height:1000});
  result.report.layout.push(await page.evaluate(()=>({width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,brokenImages:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length,brokenFragmentLinks:[...document.querySelectorAll('a[href^="#"]')].filter(a=>!document.getElementById(decodeURIComponent(a.hash.slice(1)))).map(a=>a.hash)})));
 }
 result.report.dialogs=[];
 for(let i=0;i<12;i++){
  const button=page.locator('main [data-diagram]').nth(i);
  await button.click();
  const active=await page.evaluate(()=>({inside:document.querySelector('dialog').contains(document.activeElement),label:document.querySelector('dialog').getAttribute('aria-label'),svg:document.querySelectorAll('dialog svg').length,duplicateIds:(()=>{const a=[...document.querySelectorAll('[id]')].map(x=>x.id);return a.length-new Set(a).size;})()}));
  await page.keyboard.press('Escape');
  await page.waitForFunction(()=>!document.querySelector('dialog').open);
  result.report.dialogs.push({diagram:i+1,...active,restored:await button.evaluate(e=>e===document.activeElement),svgReturned:await page.locator('main .diagram svg').count()===12});
 }
 await page.setViewportSize({width:1440,height:1000});
 await page.emulateMedia({media:'print'});
 result.report.printOverflow=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,oversized:[...document.querySelectorAll('main svg,main table,main pre')].map(e=>({tag:e.tagName,width:e.getBoundingClientRect().width})).filter(e=>e.width>innerWidth)}));
 await page.pdf({path:path.join(proof,'report-print.pdf'),format:'A4',printBackground:true,preferCSSPageSize:true});
 await page.emulateMedia({media:'screen'});
 await page.goto(pathToFileURL(path.join(root,'docs/design/D08-ui-prototype.html')).href);
 const screens=await page.locator('#screenSelect option').evaluateAll(a=>a.map(o=>o.value));
 result.prototype.cases=[];
 for(const screen of screens){
  await page.locator('#screenSelect').selectOption(screen);
  for(const width of [1440,768,375]){
   await page.locator(`[data-vp="${width}"]`).click();
   await page.waitForTimeout(250);
   for(const state of ['default','loading','empty','error']){
    await page.locator(`[data-st="${state}"]`).click();
    const item=await page.locator('#viewport').evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,content:e.innerText.trim().length,images:[...e.querySelectorAll('img')].filter(i=>!i.complete||!i.naturalWidth).length,unlabelledInputs:[...e.querySelectorAll('input:not([type="hidden"]),textarea,select')].filter(i=>!i.labels?.length&&!i.getAttribute('aria-label')&&!i.getAttribute('aria-labelledby')).map(i=>({tag:i.tagName,type:i.type,placeholder:i.getAttribute('placeholder')}))}));
    result.prototype.cases.push({screen,width,state,...item});
    if(state==='default'&&width===375)await page.locator('#viewport').screenshot({path:path.join(proof,`prototype-${screen}-${width}.png`),animations:'disabled'});
   }
  }
 }
 result.prototype.failedOverflow=result.prototype.cases.filter(c=>c.scroll>c.client+1);
 result.prototype.blank=result.prototype.cases.filter(c=>!c.content);
 result.consoleMessages=consoleMessages;result.httpRequests=requests;
 await fs.writeFile(path.join(root,'browser-results.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify({browser:result.browser,report:result.report,prototypeCases:result.prototype.cases.length,prototypeOverflow:result.prototype.failedOverflow,blank:result.prototype.blank,unlabelledDefault:result.prototype.cases.filter(c=>c.state==='default'&&c.width===1440&&c.unlabelledInputs.length),consoleMessages,httpRequests:requests},null,2));
}finally{await browser.close();}
