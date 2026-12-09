"""Automated quality & parity verifier for PA04 deliverables (T20)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.md"
HTML_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.html"

ALL_40_CASES = (
    [f"Q{i:02d}" for i in range(1, 9)]
    + [f"TR{i:02d}" for i in range(1, 13)]
    + [f"VI{i:02d}" for i in range(1, 9)]
    + [f"NG{i:02d}" for i in range(1, 13)]
)
DEEP_10_CASES = ["Q03", "Q06", "TR03", "TR06", "TR08", "VI03", "VI04", "NG02", "NG06", "NG11"]
ALL_US = [f"US-{i:02d}" for i in range(1, 12)]
ALL_BR = [f"BR-{i:02d}" for i in range(1, 11)]
ALL_NFR = [f"NFR-{i:02d}" for i in range(1, 13)]
DEEP_FIELDS = ["Context", "Input", "Expected Output", "Steps", "Actual Output", "Result"]


def main() -> int:
    errors: list[str] = []
    if not MD_PATH.is_file():
        errors.append(f"Missing Markdown submission: {MD_PATH}")
    if not HTML_PATH.is_file():
        errors.append(f"Missing HTML submission: {HTML_PATH}")
    if errors:
        print("\n".join(errors))
        return 1

    md = MD_PATH.read_text(encoding="utf-8")
    html = HTML_PATH.read_text(encoding="utf-8")

    # 1. All 40 test cases present, none pending
    for cid in ALL_40_CASES:
        if cid not in md:
            errors.append(f"Missing case {cid} in Markdown")
        if cid not in html:
            errors.append(f"Missing case {cid} in HTML")

    if "Chưa chạy" in md or "Chưa chạy" in html:
        errors.append("Found pending status 'Chưa chạy' in final report")

    # 2. All 10 deep specs with 6 required sections
    for cid in DEEP_10_CASES:
        pattern = rf"###\s+{cid}\b.*?(?=\n###\s+|\n##\s+|\Z)"
        m = re.search(pattern, md, flags=re.DOTALL)
        if not m:
            errors.append(f"Missing deep spec heading for {cid}")
            continue
        block = m.group(0)
        for field in DEEP_FIELDS:
            if field not in block:
                errors.append(f"Deep spec {cid} missing field '{field}'")

    # 3. Traceability coverage
    for req in ALL_US + ALL_BR + ALL_NFR:
        if req not in md:
            errors.append(f"Missing requirement {req} in Markdown traceability")

    # 4. Anchor integrity in HTML
    ids = set(re.findall(r'id="([^"]+)"', html))
    hrefs = re.findall(r'href="#([^"]+)"', html)
    for href in hrefs:
        if href not in ids:
            errors.append(f"Broken internal anchor #{href} in HTML")

    # 5. Offline image embedding check
    img_srcs = re.findall(r'<img\s+[^>]*src="([^"]+)"', html)
    for src in img_srcs:
        if not src.startswith("data:image/"):
            errors.append(f"Non-embedded image src in HTML: {src}")
    if len(img_srcs) == 0:
        errors.append("Expected embedded UI evidence screenshots in PA04 HTML")

    # 6. Secret redaction check
    for forbidden in ("Bearer eyJ", "$argon2id$", "Password123!", "AdminPass123!"):
        if forbidden in md or forbidden in html:
            errors.append(f"Secret/credential string '{forbidden}' leaked in submission")

    if errors:
        print("PA04 Verification FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1

    print(
        f"PA04 Verification PASSED: 40/40 cases, 10/10 deep specs, 11/11 US, 10/10 BR, 12/12 NFR, "
        f"{len(img_srcs)} embedded images, {len(hrefs)} valid anchors, 0 leaked secrets."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
