"""Shared git source provenance helper for PA04 runners and submission verifier."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

CODE_PATHS = [
    "backend",
    "frontend",
    "nginx",
    "scripts",
    "tools",
    ".env.example",
    ".nvmrc",
    ".github",
    "docker-compose.yml",
    "README.md",
]


def collect_code_provenance(root_dir: Path) -> dict[str, str | bool]:
    """Return commit, dirty flag, diff digest, and canonical code-tree SHA-256."""
    commit = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], text=True, cwd=root_dir
    ).strip()
    commit_full = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, cwd=root_dir
    ).strip()
    dirty_raw = subprocess.check_output(
        ["git", "status", "--porcelain", "--", *CODE_PATHS],
        text=True,
        cwd=root_dir,
    )
    git_dirty = bool(dirty_raw.strip())
    diff_raw = subprocess.check_output(
        ["git", "diff", "HEAD", "--", *CODE_PATHS],
        cwd=root_dir,
    )
    if diff_raw:
        code_diff_sha256 = hashlib.sha256(diff_raw).hexdigest()[:12]
    elif git_dirty:
        code_diff_sha256 = hashlib.sha256(dirty_raw.encode("utf-8")).hexdigest()[:12]
    else:
        code_diff_sha256 = "clean"

    tree_listing = subprocess.check_output(
        ["git", "ls-tree", "-r", "HEAD", "--", *CODE_PATHS],
        cwd=root_dir,
    )
    tree_hasher = hashlib.sha256(tree_listing)
    if git_dirty:
        tree_hasher.update(b"\0DIRTY\0")
        tree_hasher.update(dirty_raw.encode("utf-8"))
        tree_hasher.update(b"\0")
        tree_hasher.update(diff_raw)

    return {
        "commit": commit,
        "commit_full": commit_full,
        "git_dirty": git_dirty,
        "code_diff_sha256": code_diff_sha256,
        "source_tree_sha256": tree_hasher.hexdigest(),
    }
