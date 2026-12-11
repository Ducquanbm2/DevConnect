import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import vm from "node:vm";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const frontendRequire = createRequire(path.join(root, "frontend/package.json"));
const ts = frontendRequire("typescript");

const tsSource = await fs.readFile(path.join(root, "frontend/src/lib/sanitize.ts"), "utf8");
const withoutImport = tsSource.replace(/import\s+hljs\s+from\s+["']highlight\.js["'];?/, "const hljs = {};");
const compiled = ts.transpileModule(withoutImport, {
  compilerOptions: {
    module: ts.ModuleKind.CommonJS,
    target: ts.ScriptTarget.ES2022,
  },
}).outputText;

const moduleObj = { exports: {} };
const sandbox = {
  module: moduleObj,
  exports: moduleObj.exports,
  require: () => ({}),
};
vm.runInNewContext(compiled, sandbox, { filename: "sanitize.cjs" });
const { sanitizeHtml, sanitizeHtmlServerFallback, isSafeUrl } = moduleObj.exports;

assert.equal(typeof sanitizeHtml, "function");
assert.equal(typeof sanitizeHtmlServerFallback, "function");
assert.equal(typeof isSafeUrl, "function");

// 1. Direct isSafeUrl entity-decoding & control-char checks
assert.equal(isSafeUrl("https://example.com/post"), true);
assert.equal(isSafeUrl("http://example.com"), true);
assert.equal(isSafeUrl("#heading-1"), true);
assert.equal(isSafeUrl("/api/v1/media/123e4567-e89b-12d3-a456-426614174000", true), true);
assert.equal(isSafeUrl("/api/v1/media/123e4567-e89b-12d3-a456-426614174000", false), false);
assert.equal(isSafeUrl("javascript:alert(1)", true), false);
assert.equal(isSafeUrl("&#106;avascript:alert(1)", true), false);
assert.equal(isSafeUrl("jav&#x09;ascript:alert(1)", true), false);
assert.equal(isSafeUrl("data:text/html,<script>alert(1)</script>", true), false);

const CORPUS = [
  {
    name: "safe_article_html_and_table",
    input:
      '<h2>Heading</h2><p>Text <strong>bold</strong> <a href="https://example.com" title="ok">link</a></p>' +
      '<table><thead><tr><th align="left">Col</th></tr></thead><tbody><tr><td align="right">1</td></tr></tbody></table>',
    expectText: ["Heading", "Text", "bold", "link", "Col", "1"],
    forbidPatterns: [],
  },
  {
    name: "safe_hljs_and_local_media",
    input:
      '<pre class="language-python"><code class="hljs language-python"><span class="hljs-keyword">def</span> f(): pass</code></pre>' +
      '<img src="/api/v1/media/123e4567-e89b-12d3-a456-426614174000" alt="diagram" title="pic">',
    expectText: ["def", "f(): pass"],
    expectAttrs: ['class="hljs language-python"', 'src="/api/v1/media/123e4567-e89b-12d3-a456-426614174000"'],
    forbidPatterns: [],
  },
  {
    name: "script_tag",
    input: '<p>Safe</p><script>alert("xss")</script>',
    expectText: ["Safe"],
    forbidPatterns: [/<script/i, /alert\(/i],
  },
  {
    name: "img_onerror",
    input: '<img src="https://example.com/a.png" onerror="alert(1)" alt="ok">',
    expectText: [],
    expectAttrs: ['src="https://example.com/a.png"', 'alt="ok"'],
    forbidPatterns: [/onerror/i],
  },
  {
    name: "svg_onload",
    input: '<p>Before</p><svg onload="alert(1)"><script>alert(2)</script></svg><p>After</p>',
    expectText: ["Before", "After"],
    forbidPatterns: [/<svg/i, /onload/i, /alert\(/i],
  },
  {
    name: "iframe_javascript",
    input: '<iframe src="javascript:alert(1)">fallback</iframe>',
    expectText: [],
    forbidPatterns: [/<iframe/i, /javascript:/i],
  },
  {
    name: "style_and_object",
    input: '<style>body{display:none}</style><object data="http://evil"></object><p>Visible</p>',
    expectText: ["Visible"],
    forbidPatterns: [/<style/i, /<object/i, /display:none/i],
  },
  {
    name: "link_javascript_plain",
    input: '<a href="javascript:alert(1)" title="t">Click</a>',
    expectText: ["Click"],
    forbidPatterns: [/href=/i, /javascript:/i],
  },
  {
    name: "link_javascript_decimal_entity",
    input: '<a href="&#106;avascript:alert(1)">EntityClick</a>',
    expectText: ["EntityClick"],
    forbidPatterns: [/href=/i, /javascript:/i],
  },
  {
    name: "link_javascript_tab_entity",
    input: '<a href="jav&#x09;ascript:alert(1)">TabClick</a>',
    expectText: ["TabClick"],
    forbidPatterns: [/href=/i],
  },
  {
    name: "input_non_checkbox_dropped",
    input: '<input type="text" value="x" onfocus="alert(1)">',
    expectText: [],
    forbidPatterns: [/<input/i, /onfocus/i],
  },
  {
    name: "input_checkbox_kept_safely",
    input: '<input type="checkbox" checked disabled onclick="alert(1)">',
    expectText: [],
    expectAttrs: ['type="checkbox"'],
    forbidPatterns: [/onclick/i],
  },
  {
    name: "unclosed_tag_eof",
    input: '<p>Keep</p><img src=x onerror=alert(1)',
    expectText: ["Keep"],
    forbidPatterns: [/onerror/i, /<img/i],
  },
  {
    name: "disallowed_div_with_handler",
    input: '<div onclick="alert(1)">KeepInner</div>',
    expectText: ["KeepInner"],
    forbidPatterns: [/<div/i, /onclick/i],
  },
  {
    name: "data_uri_image_and_anchor",
    input: '<img src="data:text/html,<script>alert(1)</script>" alt="bad"><a href="vbscript:msgbox(1)">vb</a>',
    expectText: ["vb"],
    forbidPatterns: [/data:text\/html/i, /vbscript:/i, /<script/i],
  },
  {
    name: "arbitrary_class_and_style_attr_stripped",
    input: '<span class="hljs-string evil-class" style="position:fixed" onclick="x()">str</span>',
    expectText: ["str"],
    expectAttrs: ['class="hljs-string"'],
    forbidPatterns: [/evil-class/, /style=/i, /onclick/i],
  },
];

function checkOutput(kind, tc, htmlOut) {
  for (const needle of tc.expectText) {
    assert(htmlOut.includes(needle), `[${kind}] ${tc.name}: expected text '${needle}' in ${htmlOut}`);
  }
  for (const attr of tc.expectAttrs || []) {
    assert(htmlOut.includes(attr), `[${kind}] ${tc.name}: expected attr '${attr}' in ${htmlOut}`);
  }
  for (const pat of tc.forbidPatterns) {
    assert(!pat.test(htmlOut), `[${kind}] ${tc.name}: forbidden pattern ${pat} found in ${htmlOut}`);
  }
  assert(!/<(script|iframe|svg|style|object|math|noscript|template)\b/i.test(htmlOut), `[${kind}] ${tc.name}: active container tag leaked in ${htmlOut}`);
  assert(!/\son[a-z]+\s*=/i.test(htmlOut), `[${kind}] ${tc.name}: event handler attribute leaked in ${htmlOut}`);
}

const ssrResults = [];
for (const tc of CORPUS) {
  const out = sanitizeHtml(tc.input);
  checkOutput("SSR", tc, out);
  ssrResults.push({ name: tc.name, out });
}

if (process.argv.includes("--browser")) {
  const localRuntime = path.join(root, "tools/pa03/node_modules");
  const pa03Require = createRequire(path.join(localRuntime, "_loader.cjs"));
  const { chromium } = pa03Require("playwright");
  const browser = await chromium.launch({
    executablePath: process.env.PA03_CHROME || undefined,
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const page = await browser.newPage();
    await page.setContent("<!doctype html><meta charset='utf-8'><body></body>");
    await page.addScriptTag({
      content: `window.__sanitizeHtml = (() => {
        const exports = {};
        const module = { exports };
        ${compiled}
        return module.exports.sanitizeHtml;
      })();`,
    });

    for (let idx = 0; idx < CORPUS.length; idx++) {
      const tc = CORPUS[idx];
      const browserOut = await page.evaluate((html) => window.__sanitizeHtml(html), tc.input);
      checkOutput("Browser", tc, browserOut);

      // Structural parity: compare normalized DOM textContent & tag sequence
      const norm = (h) =>
        h
          .replace(/<!--[\s\S]*?-->/g, "")
          .replace(/\s+/g, " ")
          .replace(/ checked=""/g, " checked")
          .replace(/ disabled=""/g, " disabled")
          .trim();
      const ssrNorm = norm(ssrResults[idx].out);
      const browserNorm = norm(browserOut);
      assert.equal(
        ssrNorm,
        browserNorm,
        `SSR/Browser output diverged on ${tc.name}:\n  SSR:     ${ssrNorm}\n  Browser: ${browserNorm}`
      );
    }
  } finally {
    await browser.close();
  }
  console.log(
    JSON.stringify({
      status: "PASS",
      mode: "ssr+browser",
      cases: CORPUS.length,
    })
  );
} else {
  console.log(
    JSON.stringify({
      status: "PASS",
      mode: "ssr",
      cases: CORPUS.length,
    })
  );
}
