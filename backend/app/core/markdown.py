import re

import bleach
from markdown_it import MarkdownIt

_md = MarkdownIt("commonmark", {"html": True, "linkify": True, "typographer": False})
_md.enable(["table", "strikethrough"])

ALLOWED_TAGS = [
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
]

SAFE_MEDIA_PATH_RE = re.compile(
    r"^/api/v1/media/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def _is_safe_url(value: str, *, allow_local_media: bool = False) -> bool:
    trimmed = value.strip()
    if not trimmed:
        return False
    lower = trimmed.lower()
    if lower.startswith(("http://", "https://")):
        return True
    if allow_local_media and SAFE_MEDIA_PATH_RE.fullmatch(trimmed):
        return True
    if trimmed.startswith("#"):
        return True
    return False


def _filter_a_attrs(_tag: str, name: str, value: str) -> bool:
    if name == "title":
        return True
    if name == "href":
        return _is_safe_url(value, allow_local_media=False)
    return False


def _filter_img_attrs(_tag: str, name: str, value: str) -> bool:
    if name in {"alt", "title"}:
        return True
    if name == "src":
        return _is_safe_url(value, allow_local_media=True)
    return False


def _filter_code_attrs(_tag: str, name: str, value: str) -> bool:
    if name != "class":
        return False
    return all(
        cls.startswith(("language-", "hljs")) or cls == "hljs"
        for cls in value.split()
        if cls
    )


ALLOWED_ATTRIBUTES = {
    "a": _filter_a_attrs,
    "img": _filter_img_attrs,
    "code": _filter_code_attrs,
    "pre": _filter_code_attrs,
    "span": _filter_code_attrs,
    "th": ["align"],
    "td": ["align"],
}


def render_safe_markdown(markdown_text: str) -> str:
    """Render Markdown to sanitized HTML safe against XSS (NFR-05)."""
    if not markdown_text:
        return ""
    raw_html = _md.render(markdown_text)
    cleaned = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=["http", "https"],
        strip=True,
        strip_comments=True,
    )
    return cleaned
