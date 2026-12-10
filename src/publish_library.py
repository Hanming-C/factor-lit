#!/usr/bin/env python3
"""Publish the whole factor literature library (flat root) to GitHub in one command.

    python3 scripts/lit/publish_library.py --repo Hanming-C/factor-lit [--dry-run]

Auth: $GITHUB_PAT or ~/.hermes/secrets/github_pat (fine-grained PAT with
Contents: Read and write on that one repo). The token is never printed.

Why a script instead of the web uploader: the library is ~50 original PDFs
(~110 MB), which the browser upload handles poorly; the Contents API pushes the
same tree file-by-file and reports per-file results. Skips files whose remote
content already matches, so re-runs only send what changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from add_paper import git_publish, load_token  # noqa: E402

WORK = Path.home() / "Desktop" / "factor-lit"
SKIP_SUFFIX = {".json"}          # local working data, not needed on the site
SKIP_NAMES = {"tables_cache.json", "literature_bundle.json", "reports_raw.json", "tables.json"}


def bundle_files() -> list[tuple[Path, str]]:
    """(本地文件, 仓库内路径) —— PDF 放在 pdf/ 子目录，保持仓库有目录结构。"""
    out: list[tuple[Path, str]] = [(WORK / "index.html", "index.html")]
    if (WORK / "README.md").exists():
        out.append((WORK / "README.md", "README.md"))
    for f in sorted((WORK / "pdf").glob("*.pdf")):
        out.append((f, f"pdf/{f.name}"))
    for extra in ("literature.json",):
        if (WORK / extra).exists():
            out.append((WORK / extra, extra))
    return [(p, r) for p, r in out if p.exists()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="Hanming-C/factor-lit")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--branch", default="main", help="目标分支，例如 gh-pages")
    args = ap.parse_args()

    files = bundle_files()
    total_mb = sum(p.stat().st_size for p, _ in files) / 1024 / 1024
    print(f"待发布 {len(files)} 个文件，共 {total_mb:.1f} MB")
    for p, r in files:
        print(f"  {p.stat().st_size/1024/1024:6.2f} MB  {r}")
    if args.dry_run:
        print("\n[dry-run] 未上传。")
        return

    tok = load_token()
    if not tok:
        print("\n未找到 PAT：请设置 $GITHUB_PAT 或写入 ~/.hermes/secrets/github_pat（chmod 600），"
              "或改用网页上传 https://github.com/%s/upload/main" % args.repo)
        sys.exit(2)

    res = git_publish(files, args.repo, tok,
                      f"lit: publish library ({len(files)} files)", branch=args.branch)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if res["failed"] or not tok:
        sys.exit(1)


if __name__ == "__main__":
    main()
