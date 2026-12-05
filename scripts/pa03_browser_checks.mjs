import assert from 'node:assert/strict';
import path from 'node:path';

export async function checkPrototype(context, url, proof) {
  const page = await context.newPage();
  await page.setViewportSize({width:1600,height:1080});
  await page.goto(url);
  const screens = await page.locator('#screenSelect option').evaluateAll(items => items.map(item => item.value));
  const cases = [];
  for (const screen of screens) {
    await page.locator('#screenSelect').selectOption(screen);
    for (const width of [1440,768,375]) {
      await page.locator(`[data-vp="${width}"]`).click();
      await page.waitForFunction(w => Math.round(document.getElementById('viewport').getBoundingClientRect().width)===w, width);
      for (const state of ['default','loading','empty','error']) {
        await page.locator(`[data-st="${state}"]`).click();
        const dimensions = await page.locator('#viewport').evaluate(el => ({
          client:el.clientWidth, scroll:el.scrollWidth, textLength:el.innerText.trim().length,
        }));
        const item = {screen,width,state,...dimensions};
        cases.push(item);
        assert(item.textLength>0, `Blank prototype ${JSON.stringify(item)}`);
        assert(item.scroll<=item.client+1, `Prototype overflow ${JSON.stringify(item)}`);
        if (screen==='article' && width===375 && state==='default') {
          await page.locator('#viewport').screenshot({path:path.join(proof,'prototype-article-375-fixed.png'),animations:'disabled',style:'.inspector{visibility:hidden!important}'});
        }
      }
    }
  }
  await page.close();
  return cases;
}

export async function checkDialogs(page, diagramCount) {
  for (let index=0;index<diagramCount;index++) {
    for (const closeMethod of ['Escape','button']) {
      const trigger = page.locator('main [data-diagram]').nth(index);
      const id = await trigger.getAttribute('data-diagram');
      await trigger.click();
      assert(await page.locator('dialog').isVisible());
      assert.equal(await page.locator('dialog svg').count(),1);
      assert(await page.evaluate(() => document.querySelector('dialog').contains(document.activeElement)));
      if (closeMethod==='Escape') await page.keyboard.press('Escape');
      else await page.locator('dialog button').click();
      await page.waitForFunction(() => !document.querySelector('dialog').open);
      // A dialog's close event runs after its open flag changes. Wait for its
      // close handler to move the SVG back before checking the restored DOM.
      await page.locator(`[id="${id}-view"] > svg`).waitFor({state:'attached',timeout:5000}).catch(()=>{});
      assert.equal(await page.locator(`[id="${id}-view"] svg`).count(),1,`Missing restored SVG ${id}`);
      assert.equal(await page.locator('main .diagram svg').count(),diagramCount);
      assert.equal(await page.locator('dialog svg').count(),0);
      assert(await trigger.evaluate(el => el===document.activeElement),`Focus not returned ${id}`);
    }
  }
  return diagramCount*2;
}

export async function checkContentParity(page, renderedMarkdown) {
  const result = await page.evaluate(expected => {
    const reference = new DOMParser().parseFromString(expected,'text/html');
    const norm = value => value.replace(/\s+/g,' ').trim();
    const tables = doc => [...doc.querySelectorAll('table')].map(table => [...table.rows].map(row => [...row.cells].map(cell => norm(cell.textContent))));
    const actual=document.querySelector('main').cloneNode(true);
    actual.querySelectorAll('.diagram').forEach(el=>el.remove());
    reference.querySelectorAll('pre code.language-mermaid').forEach(el=>el.parentElement.remove());
    return {expected:tables(reference),actual:tables(document.querySelector('main')),expectedText:norm(reference.body.textContent),actualText:norm(actual.textContent)};
  },renderedMarkdown);
  assert.deepEqual(result.actual,result.expected,'Markdown/HTML table content mismatch');
  assert.equal(result.actualText,result.expectedText,'Markdown/HTML report prose mismatch');
  return result.actual.length;
}
