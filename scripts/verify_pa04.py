"""Automated quality, image-hash, and JSON-parity verifier for PA04 deliverables (T20)."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pa04_provenance import collect_code_provenance  # noqa: E402

MD_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.md"
HTML_PATH = ROOT / "submissions" / "PA04" / "24120218_24120486_24120245_24120205.html"

EVIDENCE_JSONS = {
    "t14": ROOT / "tasks" / "pa04-evidence" / "t14" / "results.json",
    "t15": ROOT / "tasks" / "pa04-evidence" / "t15" / "results.json",
    "ops": ROOT / "tasks" / "pa04-evidence" / "t16" / "ops-results.json",
    "perf": ROOT / "tasks" / "pa04-evidence" / "t16" / "perf-results.json",
}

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


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_expected_evidence(
    errors: list[str],
) -> tuple[dict[str, dict], dict[str, str], str, str, str]:
    loaded: dict[str, dict] = {}
    for name, path in EVIDENCE_JSONS.items():
        if not path.is_file():
            errors.append(f"Missing evidence JSON: {path}")
        else:
            loaded[name] = json.loads(path.read_text(encoding="utf-8"))

    if len(loaded) != len(EVIDENCE_JSONS):
        return loaded, {}, "", "", ""

    commits = {d.get("commit", "") for d in loaded.values()}
    commits_full = {d.get("commit_full", "") for d in loaded.values()}
    diffs = {d.get("code_diff_sha256", "") for d in loaded.values()}
    tree_shas = {d.get("source_tree_sha256", "") for d in loaded.values()}
    dirty_flags = {d.get("git_dirty", None) for d in loaded.values()}

    if len(commits) != 1 or not next(iter(commits)):
        errors.append(f"Evidence JSONs have mismatched or empty commits: {commits}")
    if len(commits_full) != 1 or not next(iter(commits_full)):
        errors.append(f"Evidence JSONs have mismatched or empty commit_full values: {commits_full}")
    if diffs != {"clean"}:
        errors.append(f"Evidence JSONs must come from a clean code snapshot (code_diff_sha256='clean'), got: {diffs}")
    if dirty_flags != {False}:
        errors.append(f"Evidence JSONs must have git_dirty=false on CODE_PATHS, got: {dirty_flags}")
    if len(tree_shas) != 1 or not next(iter(tree_shas)):
        errors.append(f"Evidence JSONs have mismatched or empty source_tree_sha256: {tree_shas}")

    commit = next(iter(commits), "")
    diff_sha = next(iter(diffs), "")
    tree_sha = next(iter(tree_shas), "")

    current_prov = collect_code_provenance(ROOT)
    if current_prov["git_dirty"]:
        errors.append("Repository CODE_PATHS contain uncommitted changes; freeze a clean commit before final verification")
    elif tree_sha and current_prov["source_tree_sha256"] != tree_sha:
        errors.append(
            f"Current CODE_PATHS tree SHA ({str(current_prov['source_tree_sha256'])[:12]}) differs from evidence ({tree_sha[:12]})"
        )

    expected_results: dict[str, str] = {}
    for c in loaded["t14"].get("cases", []):
        expected_results[c["id"]] = c["result"]
    for c in loaded["ops"].get("cases", []):
        expected_results[c["id"]] = c["result"]
    expected_results["Q07"] = loaded["perf"].get("result", "")

    ng09_ui_result: str | None = None
    for c in loaded["t15"].get("cases", []):
        if c["id"] == "NG09_UI":
            ng09_ui_result = c["result"]
        else:
            expected_results[c["id"]] = c["result"]

    if ng09_ui_result and ng09_ui_result != "Đạt" and expected_results.get("NG09") == "Đạt":
        expected_results["NG09"] = ng09_ui_result

    missing_cases = [cid for cid in ALL_40_CASES if cid not in expected_results]
    if missing_cases:
        errors.append(f"Evidence JSONs missing case results: {missing_cases}")

    return loaded, expected_results, commit, diff_sha, tree_sha


def _parse_md_table_results(md: str) -> dict[str, str]:
    found: dict[str, str] = {}
    row_re = re.compile(
        r"^\|\s*\*\*([A-Z]{1,2}\d{2})(?:\s*★)?\*\*\s*\|.*\|\s*(Đạt|Không đạt|Bị chặn|Chưa chạy)\s*\|\s*$",
        re.MULTILINE,
    )
    for m in row_re.finditer(md):
        found[m.group(1)] = m.group(2)
    return found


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

    # 1. All 40 test cases present, zero pending test cases
    for cid in ALL_40_CASES:
        if cid not in md:
            errors.append(f"Missing case {cid} in Markdown")
        if cid not in html:
            errors.append(f"Missing case {cid} in HTML")

    if re.search(r'<td>\s*Chưa chạy\s*</td>|class="badge badge-pending"', html):
        errors.append("Found pending status 'Chưa chạy' cell/badge in HTML")
    if re.search(r"\*\*Result:\*\*\s*Chưa chạy", md):
        errors.append("Found pending status 'Chưa chạy' in Markdown deep spec")

    # 2. All 10 deep specs with 6 required fields
    deep_results: dict[str, str] = {}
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
        rm = re.search(r"-\s*\*\*Result:\*\*\s*(Đạt|Không đạt|Bị chặn|Chưa chạy)", block)
        if not rm:
            errors.append(f"Deep spec {cid} missing valid '- **Result:**' line")
        else:
            deep_results[cid] = rm.group(1)

    # 3. Traceability coverage & BR-05/BR-09 definitions
    for req in ALL_US + ALL_BR + ALL_NFR:
        if req not in md:
            errors.append(f"Missing requirement {req} in Markdown traceability")
    if not re.search(r"\*\*BR-05\*\*.*vote và bookmark.*cặp người dùng", md, flags=re.IGNORECASE):
        errors.append("BR-05 definition mismatch: must describe uniqueness of vote & bookmark per user-article pair")
    if not re.search(r"\*\*BR-09\*\*.*tổng upvote trừ tổng downvote", md, flags=re.IGNORECASE):
        errors.append("BR-09 definition mismatch: must describe article score as sum(upvote) - sum(downvote)")

    # 4. Anchor integrity in HTML
    ids = set(re.findall(r'id="([^"]+)"', html))
    hrefs = re.findall(r'href="#([^"]+)"', html)
    for href in hrefs:
        if href not in ids:
            errors.append(f"Broken internal anchor #{href} in HTML")

    # 5. Offline image embedding + 1-to-1 SHA-256 parity with Markdown PNGs
    md_imgs = [
        p
        for p in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", md)
        if not p.startswith(("http://", "https://", "data:"))
    ]
    raw_html_imgs = re.findall(r'<img\s+[^>]*src="([^"]+)"', html)
    html_data_imgs: list[str] = []
    for src in raw_html_imgs:
        if not src.startswith("data:image/"):
            errors.append(f"Non-embedded image src in HTML: {src}")
        else:
            html_data_imgs.append(src)

    if len(md_imgs) != 7:
        errors.append(f"Expected 7 screenshot references in Markdown, found {len(md_imgs)}")
    if len(md_imgs) != len(html_data_imgs):
        errors.append(
            f"Image count mismatch between Markdown ({len(md_imgs)}) and HTML ({len(html_data_imgs)})"
        )
    else:
        for idx, (md_rel, data_uri) in enumerate(zip(md_imgs, html_data_imgs), start=1):
            disk_path = (MD_PATH.parent / md_rel).resolve()
            if not disk_path.is_file():
                errors.append(f"Markdown image #{idx} missing on disk: {disk_path}")
                continue
            b64_part = data_uri.split(",", 1)[1] if "," in data_uri else ""
            try:
                embedded_bytes = base64.b64decode(b64_part, validate=True)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Invalid base64 image #{idx} in HTML: {exc}")
                continue
            disk_sha = _sha256_bytes(disk_path.read_bytes())
            html_sha = _sha256_bytes(embedded_bytes)
            if disk_sha != html_sha:
                errors.append(
                    f"Image SHA-256 mismatch for {md_rel}: disk={disk_sha[:12]} html={html_sha[:12]}"
                )

    # 6. Provenance, 25% Member Contribution Table, Per-Case Result & Key Metric Parity
    loaded, expected_results, commit, diff_sha, tree_sha = _load_expected_evidence(errors)
    if commit and diff_sha and tree_sha:
        commit_line = re.search(r"-\s*\*\*Commit kiểm chứng cuối:\*\*.*", md)
        if not commit_line:
            errors.append("Missing '**Commit kiểm chứng cuối:**' header in Markdown")
        else:
            line = commit_line.group(0)
            if commit not in line or diff_sha not in line or tree_sha[:12] not in line:
                errors.append(
                    f"Commit header missing tested commit {commit}, clean marker '{diff_sha}', or tree sha '{tree_sha[:12]}'"
                )
            if "34fad12" in line or "git_dirty=true" in line:
                errors.append("Tested commit header still cites planning commit 34fad12 or git_dirty=true")

        for name, payload in loaded.items():
            run_id = payload.get("run_id", "")
            if not run_id or run_id not in md:
                errors.append(f"Missing run_id '{run_id}' from {name} in Markdown provenance")

    # Equal 25% member contribution table check (F-04)
    required_members = [
        ("24120218", "Nguyễn Đức Quân"),
        ("24120486", "Trần Nhật Trường"),
        ("24120245", "Trần Lê Đức Việt"),
        ("24120205", "Trần Văn Nguyên"),
    ]
    for mssv, full_name in required_members:
        row_pat = rf"\|\s*{mssv}\s*\|\s*{re.escape(full_name)}\s*\|\s*25%\s*\|"
        if not re.search(row_pat, md):
            errors.append(f"Missing 25% contribution row in Markdown for {mssv} ({full_name})")
        if mssv not in html or full_name not in html:
            errors.append(f"Missing member {mssv} ({full_name}) in HTML contribution table")
    if len(re.findall(r"<td>\s*25%\s*</td>", html)) < 4:
        errors.append("HTML contribution table must render four 25% cells")
    if "100%" not in md or "100%" not in html:
        errors.append("Contribution table missing 100% total row")

    table_results = _parse_md_table_results(md)
    for cid in ALL_40_CASES:
        exp = expected_results.get(cid)
        got = table_results.get(cid)
        if not got:
            errors.append(f"Missing result row for {cid} in Section 3 Markdown tables")
        elif exp and got != exp:
            errors.append(f"Markdown Section 3 mismatch for {cid}: report='{got}' vs JSON='{exp}'")

        if cid in deep_results and exp and deep_results[cid] != exp:
            errors.append(
                f"Markdown Section 4 deep spec mismatch for {cid}: report='{deep_results[cid]}' vs JSON='{exp}'"
            )

    if "t15" in loaded:
        t15_cases = {c["id"]: c.get("details", {}) for c in loaded["t15"].get("cases", [])}
        vi02_matched = t15_cases.get("VI02", {}).get("matched")
        if vi02_matched is not None and f"matched={vi02_matched}" not in md:
            errors.append(f"VI02 matched={vi02_matched} from t15 JSON missing in Markdown")
        vi03_slug = t15_cases.get("VI03", {}).get("published_slug")
        if vi03_slug and vi03_slug not in md:
            errors.append(f"VI03 published_slug '{vi03_slug}' from t15 JSON missing in Markdown")

    if "perf" in loaded:
        perf = loaded["perf"]
        pub_cnt = perf.get("public_articles_count")
        if pub_cnt is not None:
            formatted = f"{pub_cnt:,}".replace(",", ".")
            if str(pub_cnt) not in md and formatted not in md:
                errors.append(f"Q07 public_articles_count ({pub_cnt}) missing in Markdown")
        tot_req = perf.get("total_requests")
        if tot_req is not None and str(tot_req) not in md:
            errors.append(f"Q07 total_requests ({tot_req}) missing in Markdown")
        within_pct = perf.get("overall_within_2s_pct")
        if within_pct is not None and f"{within_pct:.1f}%" not in md:
            errors.append(f"Q07 overall_within_2s_pct ({within_pct:.1f}%) missing in Markdown")

    # 7. Honesty Gate
    not_passed = [cid for cid, res in expected_results.items() if res != "Đạt"]
    if not_passed:
        lower_md = md.lower()
        lower_html = html.lower()
        for forbidden_claim in ("40/40 đạt", "tỷ lệ đạt: 100%", "đủ điều kiện bàn giao"):
            if forbidden_claim in lower_md or forbidden_claim in lower_html:
                errors.append(
                    f"Honesty gate violation: found '{forbidden_claim}' while cases {not_passed} are not Đạt"
                )

    # 8. Secret redaction check
    for forbidden in ("Bearer eyJ", "$argon2id$", "Password123!", "AdminPass123!"):
        if forbidden in md or forbidden in html:
            errors.append(f"Secret/credential string '{forbidden}' leaked in submission")

    if errors:
        print("PA04 Verification FAILED:")
        for e in errors:
            print(f" - {e}")
        return 1

    blocked = [cid for cid, res in expected_results.items() if res == "Bị chặn"]
    passed_count = sum(1 for res in expected_results.values() if res == "Đạt")
    print(
        f"PA04 Verification PASSED: {passed_count}/40 Đạt, {len(blocked)}/40 Bị chặn ({', '.join(blocked)}), "
        f"10/10 deep specs, 11/11 US, 10/10 BR, 12/12 NFR, {len(html_data_imgs)}/7 SHA-256 matched images, "
        f"4x25% contributions, {len(hrefs)} valid anchors, commit {commit} (tree {tree_sha[:12]}), 0 leaked secrets."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
