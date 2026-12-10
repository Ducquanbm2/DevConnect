"""Build self-contained offline HTML for PA04 submission from canonical Markdown."""

from __future__ import annotations

import base64
import html
import re
import unicodedata
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.md"
HTML_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.html"


def slugify_heading(text: str) -> str:
    clean = re.sub(r"<[^>]+>", "", text)
    clean = html.unescape(clean)
    clean = re.sub(r"`([^`]+)`", r"\1", clean)
    clean = unicodedata.normalize("NFKD", clean)
    clean = "".join(ch for ch in clean if not unicodedata.combining(ch))
    clean = clean.replace("đ", "d").replace("Đ", "D").lower()
    clean = re.sub(r"[^\w\s-]", "", clean)
    clean = re.sub(r"[-\s]+", "-", clean).strip("-")
    return clean or "section"


def embed_local_images(html_body: str, base_dir: Path) -> str:
    def _replace_img(match: re.Match[str]) -> str:
        full_tag = match.group(0)
        src = match.group(1)
        if src.startswith(("data:", "http://", "https://")):
            return full_tag
        candidate = (base_dir / src).resolve()
        if not candidate.is_file():
            raise FileNotFoundError(f"Missing referenced image for PA04 HTML: {src} -> {candidate}")
        b64 = base64.b64encode(candidate.read_bytes()).decode("ascii")
        ext = candidate.suffix.lower().lstrip(".") or "png"
        mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
        return full_tag.replace(f'src="{src}"', f'src="data:{mime};base64,{b64}"')

    return re.sub(r'<img\s+[^>]*src="([^"]+)"[^>]*>', _replace_img, html_body)


def add_heading_ids(html_body: str) -> str:
    used: dict[str, int] = {}

    def _repl(match: re.Match[str]) -> str:
        level = match.group(1)
        inner = match.group(2)
        base = slugify_heading(inner)
        cnt = used.get(base, 0)
        used[base] = cnt + 1
        slug = base if cnt == 0 else f"{base}-{cnt}"
        return f'<h{level} id="{html.escape(slug)}">{inner}</h{level}>'

    return re.sub(r"<h([1-6])>(.*?)</h\1>", _repl, html_body, flags=re.DOTALL)


def style_result_badges(html_body: str) -> str:
    html_body = re.sub(
        r"<td>\s*Đạt\s*</td>",
        '<td><span class="badge badge-pass">Đạt</span></td>',
        html_body,
    )
    html_body = re.sub(
        r"<td>\s*Không đạt\s*</td>",
        '<td><span class="badge badge-fail">Không đạt</span></td>',
        html_body,
    )
    html_body = re.sub(
        r"<td>\s*Chưa chạy\s*</td>",
        '<td><span class="badge badge-pending">Chưa chạy</span></td>',
        html_body,
    )
    html_body = re.sub(
        r"<td>\s*Bị chặn\s*</td>",
        '<td><span class="badge badge-blocked">Bị chặn</span></td>',
        html_body,
    )
    return html_body


def build_html() -> Path:
    md_text = MD_PATH.read_text(encoding="utf-8")
    md = MarkdownIt("commonmark", {"html": True, "linkify": True})
    md.enable(["table", "strikethrough"])
    rendered = md.render(md_text)
    rendered = add_heading_ids(rendered)
    rendered = embed_local_images(rendered, MD_PATH.parent)
    rendered = style_result_badges(rendered)

    doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DevConnect — Báo cáo Kiểm thử Phần mềm (PA04)</title>
  <style>
    :root {{
      --bg: #ffffff;
      --subtle: #f7fbfe;
      --ink: #0f2948;
      --body: #102033;
      --muted: #64748b;
      --border: #cbd5e1;
      --brand: #0b8acb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 2rem 1.25rem 4rem;
      background: #f8fafc;
      color: var(--body);
      font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
      line-height: 1.65;
    }}
    .container {{
      max-width: 1080px;
      margin: 0 auto;
      background: var(--bg);
      border: 1px solid #e2e8f0;
      border-radius: 16px;
      padding: 2.5rem 2.75rem;
      box-shadow: 0 4px 20px rgba(15, 41, 72, 0.05);
    }}
    h1, h2, h3, h4 {{
      color: var(--ink);
      margin-top: 1.75rem;
      margin-bottom: 0.65rem;
      line-height: 1.3;
    }}
    h1 {{ font-size: 1.9rem; border-bottom: 2px solid var(--brand); padding-bottom: 0.5rem; margin-top: 0; }}
    h2 {{ font-size: 1.4rem; border-bottom: 1px solid #e2e8f0; padding-bottom: 0.35rem; }}
    h3 {{ font-size: 1.15rem; color: #0878b5; }}
    a {{ color: var(--brand); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1rem 0 1.5rem;
      font-size: 0.9rem;
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 0.55rem 0.7rem;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: var(--subtle);
      color: var(--ink);
      font-weight: 700;
    }}
    tr:nth-child(even) td {{ background: #fcfdff; }}
    code {{
      font-family: "JetBrains Mono", Consolas, monospace;
      font-size: 0.86em;
      background: #f1f5f9;
      padding: 0.12rem 0.35rem;
      border-radius: 4px;
    }}
    pre {{
      background: #0f172a;
      color: #f8fafc;
      padding: 1rem;
      border-radius: 10px;
      overflow-x: auto;
      font-size: 0.85rem;
    }}
    pre code {{ background: transparent; padding: 0; color: inherit; }}
    blockquote {{
      margin: 1rem 0;
      padding: 0.75rem 1rem;
      border-left: 4px solid var(--brand);
      background: var(--subtle);
    }}
    figure {{
      margin: 1.25rem 0;
      padding: 0.75rem;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      background: var(--subtle);
      text-align: center;
    }}
    img {{
      max-width: 100%;
      height: auto;
      border-radius: 8px;
      border: 1px solid #cbd5e1;
    }}
    figcaption {{
      margin-top: 0.5rem;
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .badge {{
      display: inline-block;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 700;
      white-space: nowrap;
    }}
    .badge-pass {{ background: #dcfce7; color: #166534; border: 1px solid #86efac; }}
    .badge-fail {{ background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }}
    .badge-pending {{ background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }}
    .badge-blocked {{ background: #ffedd5; color: #9a3412; border: 1px solid #fdba74; }}
    @media (max-width: 720px) {{
      .container {{ padding: 1.25rem; }}
      table {{ display: block; overflow-x: auto; }}
    }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .container {{ border: none; box-shadow: none; padding: 0; }}
    }}
  </style>
</head>
<body>
  <main class="container">
    {rendered}
  </main>
</body>
</html>
"""
    HTML_PATH.write_text(doc, encoding="utf-8")
    print(f"Built self-contained PA04 HTML ({len(doc):,} bytes) -> {HTML_PATH}")
    return HTML_PATH


if __name__ == "__main__":
    build_html()
