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

export function isSafeUrl(url: string, allowLocalMedia = false): boolean {
  const trimmed = url.trim();
  if (!trimmed) return false;
  const lower = trimmed.toLowerCase();
  if (lower.startsWith("http://") || lower.startsWith("https://")) return true;
  if (allowLocalMedia && MEDIA_PATH_RE.test(trimmed)) return true;
  if (trimmed.startsWith("#")) return true;
  return false;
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
