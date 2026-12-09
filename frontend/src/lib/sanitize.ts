const ALLOWED_TAGS = new Set([
  "p",
  "br",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "strong",
  "em",
  "del",
  "code",
  "pre",
  "blockquote",
  "ul",
  "ol",
  "li",
  "a",
  "img",
  "hr",
  "table",
  "thead",
  "tbody",
  "tr",
  "th",
  "td",
  "span",
]);

const MEDIA_PATH_RE =
  /^\/api\/v1\/media\/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;

export function isSafeUrl(url: string, allowLocalMedia = false): boolean {
  const trimmed = url.trim();
  if (!trimmed) return false;
  const lower = trimmed.toLowerCase();
  if (lower.startsWith("http://") || lower.startsWith("https://")) return true;
  if (allowLocalMedia && MEDIA_PATH_RE.test(trimmed)) return true;
  if (trimmed.startsWith("#")) return true;
  return false;
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/**
 * Sanitize HTML using an allowlist matching backend bleach rules (NFR-05).
 */
export function sanitizeHtml(rawHtml: string): string {
  if (!rawHtml) return "";
  if (typeof window === "undefined" || typeof DOMParser === "undefined") {
    return rawHtml.replace(/<script[\s\S]*?>[\s\S]*?<\/script>/gi, "");
  }

  const parser = new DOMParser();
  const doc = parser.parseFromString(rawHtml, "text/html");

  const walk = (node: Node): void => {
    const children = Array.from(node.childNodes);
    for (const child of children) {
      if (child.nodeType === Node.COMMENT_NODE) {
        child.remove();
        continue;
      }
      if (child.nodeType === Node.ELEMENT_NODE) {
        const el = child as Element;
        const tag = el.tagName.toLowerCase();
        if (tag === "script" || tag === "style" || tag === "iframe" || tag === "object") {
          el.remove();
          continue;
        }
        if (!ALLOWED_TAGS.has(tag)) {
          const textNode = doc.createTextNode(el.textContent || "");
          el.replaceWith(textNode);
          continue;
        }

        for (const attr of Array.from(el.attributes)) {
          const name = attr.name.toLowerCase();
          if (name.startsWith("on")) {
            el.removeAttribute(attr.name);
            continue;
          }
          if (tag === "a") {
            if (name === "href") {
              if (!isSafeUrl(attr.value, false)) el.removeAttribute(attr.name);
            } else if (name !== "title") {
              el.removeAttribute(attr.name);
            }
          } else if (tag === "img") {
            if (name === "src") {
              if (!isSafeUrl(attr.value, true)) el.removeAttribute(attr.name);
            } else if (name !== "alt" && name !== "title") {
              el.removeAttribute(attr.name);
            }
          } else if (tag === "code" || tag === "pre" || tag === "span") {
            if (name === "class") {
              const safeClasses = attr.value
                .split(/\s+/)
                .filter((c) => c === "hljs" || c.startsWith("language-") || c.startsWith("hljs-"));
              if (safeClasses.length > 0) {
                el.setAttribute("class", safeClasses.join(" "));
              } else {
                el.removeAttribute(attr.name);
              }
            } else {
              el.removeAttribute(attr.name);
            }
          } else if ((tag === "th" || tag === "td") && name === "align") {
            if (!["left", "center", "right"].includes(attr.value.toLowerCase())) {
              el.removeAttribute(attr.name);
            }
          } else {
            el.removeAttribute(attr.name);
          }
        }
        walk(el);
      }
    }
  };

  walk(doc.body);
  return doc.body.innerHTML;
}

/**
 * Client Markdown-to-HTML preview renderer (GFM tables, lists, code blocks) passed through sanitizeHtml.
 */
export function renderMarkdownPreview(markdown: string): string {
  if (!markdown) return "";
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const out: string[] = [];
  let inCode = false;
  let codeLang = "";
  let codeLines: string[] = [];
  let listType: "ul" | "ol" | null = null;
  let tableRows: string[][] = [];

  const closeList = () => {
    if (listType) {
      out.push(`</${listType}>`);
      listType = null;
    }
  };

  const renderInline = (line: string): string => {
    let text = line;
    text = text.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_m, alt, url) => {
      const safe = isSafeUrl(url, true) ? url : "";
      return safe ? `<img src="${escapeHtml(safe)}" alt="${escapeHtml(alt)}" />` : escapeHtml(alt);
    });
    text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_m, label, url) => {
      const safe = isSafeUrl(url, false) ? url : "";
      return safe ? `<a href="${escapeHtml(safe)}">${escapeHtml(label)}</a>` : escapeHtml(label);
    });
    text = text.replace(/`([^`]+)`/g, (_m, code) => `<code>${escapeHtml(code)}</code>`);
    text = text.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    text = text.replace(/\*([^*]+)\*/g, "<em>$1</em>");
    text = text.replace(/~~([^~]+)~~/g, "<del>$1</del>");
    return text;
  };

  const flushTable = () => {
    if (tableRows.length === 0) return;
    const [head, maybeSep, ...body] = tableRows;
    const isSep = maybeSep && maybeSep.every((cell) => /^:?-{2,}:?$/.test(cell.trim()));
    const bodyRows = isSep ? body : tableRows.slice(1);
    const thead = `<thead><tr>${head.map((c) => `<th>${renderInline(c.trim())}</th>`).join("")}</tr></thead>`;
    const tbody = bodyRows.length
      ? `<tbody>${bodyRows.map((r) => `<tr>${r.map((c) => `<td>${renderInline(c.trim())}</td>`).join("")}</tr>`).join("")}</tbody>`
      : "";
    out.push(`<table>${thead}${tbody}</table>`);
    tableRows = [];
  };

  for (const line of lines) {
    if (line.startsWith("```")) {
      closeList();
      flushTable();
      if (!inCode) {
        inCode = true;
        codeLang = line.slice(3).trim();
        codeLines = [];
      } else {
        const cls = codeLang ? ` class="language-${escapeHtml(codeLang)}"` : "";
        out.push(`<pre><code${cls}>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
        inCode = false;
        codeLang = "";
      }
      continue;
    }
    if (inCode) {
      codeLines.push(line);
      continue;
    }

    if (line.trim().startsWith("|") && line.trim().endsWith("|")) {
      closeList();
      const cells = line.trim().slice(1, -1).split("|");
      tableRows.push(cells);
      continue;
    } else {
      flushTable();
    }

    const ulMatch = /^[-*]\s+(.+)$/.exec(line);
    if (ulMatch) {
      if (listType !== "ul") {
        closeList();
        listType = "ul";
        out.push("<ul>");
      }
      out.push(`<li>${renderInline(ulMatch[1])}</li>`);
      continue;
    }

    const olMatch = /^\d+\.\s+(.+)$/.exec(line);
    if (olMatch) {
      if (listType !== "ol") {
        closeList();
        listType = "ol";
        out.push("<ol>");
      }
      out.push(`<li>${renderInline(olMatch[1])}</li>`);
      continue;
    }

    closeList();

    if (line.startsWith("### ")) {
      out.push(`<h3>${renderInline(line.slice(4))}</h3>`);
    } else if (line.startsWith("## ")) {
      out.push(`<h2>${renderInline(line.slice(3))}</h2>`);
    } else if (line.startsWith("# ")) {
      out.push(`<h1>${renderInline(line.slice(2))}</h1>`);
    } else if (line.startsWith("> ")) {
      out.push(`<blockquote><p>${renderInline(line.slice(2))}</p></blockquote>`);
    } else if (line.trim() === "---") {
      out.push("<hr />");
    } else if (line.trim() === "") {
      out.push("");
    } else {
      out.push(`<p>${renderInline(line)}</p>`);
    }
  }
  closeList();
  flushTable();
  if (inCode) {
    out.push(`<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
  }
  return sanitizeHtml(out.join("\n"));
}
