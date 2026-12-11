import hljs from "highlight.js";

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
  "input",
]);

const MEDIA_PATH_RE =
  /^\/api\/v1\/media\/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;

const DROP_CONTAINER_TAGS = new Set([
  "script",
  "style",
  "iframe",
  "object",
  "svg",
  "math",
  "noscript",
  "template",
]);

const VOID_TAGS = new Set(["br", "hr", "img", "input"]);

function decodeHtmlEntities(input: string): string {
  return input
    .replace(/&#x([0-9a-fA-F]+);?/g, (_, hex: string) => {
      const code = Number.parseInt(hex, 16);
      return Number.isFinite(code) && code >= 0 && code <= 0x10ffff
        ? String.fromCodePoint(code)
        : "";
    })
    .replace(/&#(\d+);?/g, (_, dec: string) => {
      const code = Number.parseInt(dec, 10);
      return Number.isFinite(code) && code >= 0 && code <= 0x10ffff
        ? String.fromCodePoint(code)
        : "";
    })
    .replace(/&(amp|colon|tab|newline|lt|gt|quot|apos);/gi, (full, name: string) => {
      switch (name.toLowerCase()) {
        case "amp":
          return "&";
        case "colon":
          return ":";
        case "tab":
          return "\t";
        case "newline":
          return "\n";
        case "lt":
          return "<";
        case "gt":
          return ">";
        case "quot":
          return '"';
        case "apos":
          return "'";
        default:
          return full;
      }
    });
}

function escapeAttrValue(val: string): string {
  return val
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function parseAttributes(rawAttrs: string): Array<{ name: string; value: string; hasValue: boolean }> {
  const attrs: Array<{ name: string; value: string; hasValue: boolean }> = [];
  const attrRe =
    /([a-zA-Z_:][a-zA-Z0-9_.:-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
  let match: RegExpExecArray | null;
  while ((match = attrRe.exec(rawAttrs)) !== null) {
    const name = match[1];
    const hasValue = match[2] !== undefined || match[3] !== undefined || match[4] !== undefined;
    const rawValue = match[2] ?? match[3] ?? match[4] ?? "";
    attrs.push({ name, value: decodeHtmlEntities(rawValue), hasValue });
  }
  return attrs;
}

export function isSafeUrl(url: string, allowLocalMedia = false): boolean {
  const decoded = decodeHtmlEntities(url);
  if (/[\u0000-\u001F\u007F]/.test(decoded)) return false;
  const trimmed = decoded.trim();
  if (!trimmed) return false;
  const lower = trimmed.toLowerCase();
  if (lower.startsWith("http://") || lower.startsWith("https://")) return true;
  if (allowLocalMedia && MEDIA_PATH_RE.test(trimmed)) return true;
  if (trimmed.startsWith("#")) return true;
  return false;
}

/**
 * Pure-JS allowlist sanitizer used when DOMParser is unavailable (SSR / Node).
 * Mirrors the DOMParser allowlist rules so SSR output never bypasses NFR-05.
 */
export function sanitizeHtmlServerFallback(rawHtml: string): string {
  if (!rawHtml) return "";

  let out = "";
  let i = 0;
  const len = rawHtml.length;

  const findTagEnd = (start: number): number => {
    let quote: string | null = null;
    for (let pos = start; pos < len; pos++) {
      const ch = rawHtml[pos];
      if (quote) {
        if (ch === quote) quote = null;
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === ">") {
        return pos;
      }
    }
    return -1;
  };

  while (i < len) {
    const lt = rawHtml.indexOf("<", i);
    if (lt === -1) {
      out += rawHtml.slice(i);
      break;
    }
    if (lt > i) {
      out += rawHtml.slice(i, lt);
    }

    if (rawHtml.startsWith("<!--", lt)) {
      const endComment = rawHtml.indexOf("-->", lt + 4);
      if (endComment === -1) break;
      i = endComment + 3;
      continue;
    }

    const nextCh = rawHtml[lt + 1] ?? "";
    if (!/[a-zA-Z\/!]/.test(nextCh)) {
      out += "&lt;";
      i = lt + 1;
      continue;
    }

    const gt = findTagEnd(lt + 1);
    if (gt === -1) {
      // Unclosed tag at EOF (matches HTML5 EOF discard behavior)
      break;
    }

    const inside = rawHtml.slice(lt + 1, gt).trim();
    i = gt + 1;

    if (!inside || inside.startsWith("!")) {
      continue;
    }

    const isClosing = inside.startsWith("/");
    const body = isClosing ? inside.slice(1).trim() : inside;
    const nameMatch = /^([a-zA-Z0-9-]+)/.exec(body);
    if (!nameMatch) {
      continue;
    }
    const tag = nameMatch[1].toLowerCase();

    if (DROP_CONTAINER_TAGS.has(tag)) {
      if (!isClosing && !inside.endsWith("/")) {
        const closeRe = new RegExp(`<\\s*/\\s*${tag}\\b[^>]*>`, "i");
        const closeMatch = closeRe.exec(rawHtml.slice(i));
        if (closeMatch) {
          i += closeMatch.index + closeMatch[0].length;
        } else {
          i = len;
        }
      }
      continue;
    }

    if (!ALLOWED_TAGS.has(tag)) {
      continue;
    }

    if (isClosing) {
      if (!VOID_TAGS.has(tag)) {
        out += `</${tag}>`;
      }
      continue;
    }

    const rest = body.slice(nameMatch[0].length).replace(/\/\s*$/, "").trim();
    const parsedAttrs = rest ? parseAttributes(rest) : [];

    if (tag === "input") {
      const typeAttr = parsedAttrs.find((a) => a.name.toLowerCase() === "type");
      if (!typeAttr || typeAttr.value.trim().toLowerCase() !== "checkbox") {
        continue;
      }
    }

    const keptAttrs: string[] = [];
    for (const attr of parsedAttrs) {
      const name = attr.name.toLowerCase();
      if (name.startsWith("on")) continue;

      if (tag === "a") {
        if (name === "href" && attr.hasValue && isSafeUrl(attr.value, false)) {
          keptAttrs.push(`href="${escapeAttrValue(attr.value.trim())}"`);
        } else if (name === "title" && attr.hasValue) {
          keptAttrs.push(`title="${escapeAttrValue(attr.value)}"`);
        }
      } else if (tag === "img") {
        if (name === "src" && attr.hasValue && isSafeUrl(attr.value, true)) {
          keptAttrs.push(`src="${escapeAttrValue(attr.value.trim())}"`);
        } else if ((name === "alt" || name === "title") && attr.hasValue) {
          keptAttrs.push(`${name}="${escapeAttrValue(attr.value)}"`);
        }
      } else if (tag === "code" || tag === "pre" || tag === "span") {
        if (name === "class" && attr.hasValue) {
          const safeClasses = attr.value
            .split(/\s+/)
            .filter((c) => c === "hljs" || c.startsWith("language-") || c.startsWith("hljs-"));
          if (safeClasses.length > 0) {
            keptAttrs.push(`class="${escapeAttrValue(safeClasses.join(" "))}"`);
          }
        }
      } else if (tag === "input") {
        if (name === "type") {
          keptAttrs.push('type="checkbox"');
        } else if (name === "checked" || name === "disabled") {
          keptAttrs.push(attr.hasValue ? `${name}="${escapeAttrValue(attr.value)}"` : name);
        }
      } else if ((tag === "th" || tag === "td") && name === "align" && attr.hasValue) {
        const align = attr.value.trim().toLowerCase();
        if (["left", "center", "right"].includes(align)) {
          keptAttrs.push(`align="${align}"`);
        }
      }
    }

    out += keptAttrs.length > 0 ? `<${tag} ${keptAttrs.join(" ")}>` : `<${tag}>`;
  }

  return out;
}

/**
 * Sanitize HTML using an allowlist matching backend bleach rules (NFR-05).
 */
export function sanitizeHtml(rawHtml: string): string {
  if (!rawHtml) return "";
  if (typeof window === "undefined" || typeof DOMParser === "undefined") {
    return sanitizeHtmlServerFallback(rawHtml);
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
        if (DROP_CONTAINER_TAGS.has(tag)) {
          el.remove();
          continue;
        }
        if (!ALLOWED_TAGS.has(tag)) {
          const textNode = doc.createTextNode(el.textContent || "");
          el.replaceWith(textNode);
          continue;
        }

        if (tag === "input") {
          const inputType = (el.getAttribute("type") || "").toLowerCase();
          if (inputType !== "checkbox") {
            el.remove();
            continue;
          }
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
          } else if (tag === "input") {
            if (!["type", "checked", "disabled"].includes(name)) {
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
 * Sanitize rendered HTML, apply highlight.js syntax highlighting to fenced code blocks,
 * and re-run sanitizeHtml so NFR-05 guarantees hold end-to-end.
 */
export function highlightAndSanitizeHtml(rawHtml: string): string {
  const safeInitial = sanitizeHtml(rawHtml);
  if (!safeInitial) return "";
  if (typeof window === "undefined" || typeof DOMParser === "undefined") {
    return safeInitial;
  }

  const parser = new DOMParser();
  const doc = parser.parseFromString(safeInitial, "text/html");
  const codeBlocks = Array.from(doc.querySelectorAll("pre > code"));

  for (const codeEl of codeBlocks) {
    const text = codeEl.textContent || "";
    if (!text.trim()) continue;
    const langMatch = /(?:^|\s)language-([a-zA-Z0-9_+-]+)/.exec(codeEl.className || "");
    const lang = langMatch?.[1]?.toLowerCase();

    try {
      const highlighted =
        lang && hljs.getLanguage(lang)
          ? hljs.highlight(text, { language: lang, ignoreIllegals: true })
          : hljs.highlightAuto(text);
      codeEl.innerHTML = highlighted.value;
      const classes = new Set(
        (codeEl.className || "")
          .split(/\s+/)
          .filter((c) => c === "hljs" || c.startsWith("language-"))
      );
      classes.add("hljs");
      if (highlighted.language && !lang) {
        classes.add(`language-${highlighted.language}`);
      }
      codeEl.className = Array.from(classes).join(" ");
    } catch {
      // Keep plain escaped code block if highlight.js throws on unknown input
    }
  }

  return sanitizeHtml(doc.body.innerHTML);
}
