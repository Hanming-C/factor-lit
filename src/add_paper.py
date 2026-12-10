#!/usr/bin/env python3
"""Add one paper/report to the factor literature library (intake + optional publish).

The two digest skills (university-paper-discovery / securities-factor-direction) call
this after a scan so a vetted article lands in the library without manual steps.

    python3 scripts/lit/add_paper.py \
        --title "..." --institution "华泰证券金融工程" --date 2019-05-21 \
        --type "卖方深度研报" --url https://.../x.pdf --authors "林晓明,陈烨" \
        --note "101 个技术因子的单因子测试" [--publish]

Behaviour
 1. download the PDF (skip if --file given or the url is a landing page)
 2. dedupe by sha256 first, then by normalized title
 3. extract IC / IC_IR tables and compute the credibility score
 4. append to ~/Desktop/factor-lit/data/literature.json, rebuild index.html + bundle
 5. with --publish: push the changed files to GitHub via the Contents API using a
    fine-grained PAT read from $GITHUB_PAT or ~/.hermes/secrets/github_pat
    (never echoed, never written to logs)

Prints one JSON object so a cron job can quote the result.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import requests
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_literature as BL  # noqa: E402
from extract_tables import extract  # noqa: E402

WORK = Path.home() / "Desktop" / "factor-lit"
DATA = WORK / "data"
EXT = WORK / "raw" / "external"
PAT_FILES = [Path.home() / ".hermes" / "secrets" / "github_pat"]
DEFAULT_REPO = "Hanming-C/factor-lit"


def load_token() -> str:
    tok = os.environ.get("GITHUB_PAT", "").strip()
    if tok:
        return tok
    for p in PAT_FILES:
        if p.exists():
            return p.read_text().strip()
    return ""


def norm_title(t: str) -> str:
    return re.sub(r"[\s\W_]+", "", (t or "").lower())


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def download(url: str, dest_dir: Path, slug: str) -> Path | None:
    r = requests.get(url, timeout=180, headers={"User-Agent": "Mozilla/5.0"})
    if r.status_code != 200:
        return None
    if not r.content[:5].startswith(b"%PDF"):
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{slug}.pdf"
    dest.write_bytes(r.content)
    return dest


def score_entry(pdf: Path | None, meta: dict) -> dict:
    rec = {
        "id": meta.get("id") or f"ADD-{datetime.now():%Y%m%d%H%M}",
        "title": meta["title"], "series": meta.get("series", ""),
        "institution": meta["institution"], "authors": meta.get("authors", []),
        "date": meta.get("date", ""), "type": meta.get("type", "未分类"),
        "factor_note": meta.get("note", ""), "url": meta.get("url", ""),
        "pages": 0, "sha256": "", "size": 0, "n_tables": 0,
        "n_ic_tables": 0, "n_icir_tables": 0, "factor_rows": 0, "ic_tables": [],
    }
    if pdf and pdf.exists():
        rec["sha256"] = sha256_bytes(pdf.read_bytes())[:16]
        rec["size"] = pdf.stat().st_size
        try:
            rec["pages"] = BL.first_page(pdf)[1]
            tabs = extract(pdf)
            ic = [t for t in tabs if re.search(r"\bIC\b|IC_IR", t["caption"], re.I)]
            rec["ic_tables"] = ic[:6]
            rec["n_tables"] = len(tabs)
            rec["n_ic_tables"] = len(ic)
            rec["n_icir_tables"] = sum(1 for t in ic if re.search(r"IC_IR|ICIR|\bIR\b", t["caption"], re.I))
            rec["factor_rows"] = sum(len(t["rows"]) for t in ic)
        except Exception:
            pass
    comp = {"institution": BL.INST_SCORE.get(meta["institution"], 6.0), "reputation": 6.5,
            "reproducibilty": 9.0 if rec["n_icir_tables"] else (7.0 if rec["n_ic_tables"] else 4.0),
            "transparency": 6.0, "influence": 6.0}
    comp.update(meta.get("overrides", {}))
    rec["_comp"] = comp
    return BL.score(rec)


def git_publish(items, repo: str, token: str, message: str,
                branch: str = "main") -> dict:
    """Create-or-update files at arbitrary repo paths (folders supported) via the Contents API.

    `items` is a list of Path or (Path, repo_path) tuples; a bare Path keeps its filename
    at the repo root. The token is used only in the Authorization header and never logged.
    """
    api = f"https://api.github.com/repos/{repo}/contents/"
    hdr = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    out = {"pushed": [], "skipped": [], "failed": []}
    for item in items:
        local, repo_path = item if isinstance(item, tuple) else (item, Path(item).name)
        local = Path(local)
        if not local.exists():
            continue
        enc = "/".join(quote(seg) for seg in str(repo_path).split("/"))
        mine = base64.b64encode(local.read_bytes()).decode()
        cur = requests.get(api + enc, headers=hdr, params={"ref": branch}, timeout=30)
        body = {"message": message, "content": mine, "branch": branch}
        if cur.status_code == 200:
            j = cur.json()
            if (j.get("content") or "").replace("\n", "") == mine:
                out["skipped"].append(repo_path)
                continue
            body["sha"] = j["sha"]
        elif cur.status_code != 404:
            out["failed"].append({"file": repo_path, "status": cur.status_code,
                                  "msg": (cur.json() or {}).get("message", "")[:120]})
            continue
        r = requests.put(api + enc, headers=hdr, json=body, timeout=180)
        if r.status_code in (200, 201):
            out["pushed"].append(repo_path)
        else:
            out["failed"].append({"file": repo_path, "status": r.status_code,
                                  "msg": (r.json() or {}).get("message", "")[:120]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--institution", required=True)
    ap.add_argument("--type", default="未分类")
    ap.add_argument("--date", default="")
    ap.add_argument("--authors", default="")
    ap.add_argument("--series", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--file", default="", help="local PDF path (skips download)")
    ap.add_argument("--note", default="")
    ap.add_argument("--overrides", default="", help="institution=9,reputation=8")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    args = ap.parse_args()

    lib_path = DATA / "literature.json"
    lib = json.loads(lib_path.read_text(encoding="utf-8")) if lib_path.exists() else {
        "generated_at": "", "standard": "", "weights": BL.WEIGHTS, "entries": []}

    ov = {}
    for part in filter(None, args.overrides.split(",")):
        k, _, v = part.partition("=")
        ov[k.strip()] = float(v)

    meta = {"title": args.title, "institution": args.institution, "type": args.type,
            "date": args.date, "series": args.series,
            "authors": [a for a in re.split(r"[,，、]", args.authors) if a.strip()],
            "url": args.url, "note": args.note, "overrides": ov}

    pdf = None
    if args.file:
        pdf = Path(args.file)
    elif args.url:
        slug = re.sub(r"[^\w\u4e00-\u9fa5]+", "_", args.title)[:60]
        pdf = download(args.url, EXT, slug)

    sha = sha256_bytes(pdf.read_bytes())[:16] if (pdf and pdf.exists()) else ""
    nt = norm_title(args.title)
    for e in lib["entries"]:
        if (sha and e.get("sha256") == sha) or norm_title(e.get("title", "")) == nt:
            print(json.dumps({"status": "duplicate", "id": e.get("id"),
                              "title": e.get("title"),
                              "score": e["credibility"]["score"]}, ensure_ascii=False))
            return

    rec = score_entry(pdf if (pdf and pdf.exists()) else None, meta)
    lib["entries"].append(rec)
    lib["entries"].sort(key=lambda r: -r["credibility"]["score"])
    lib["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    DATA.mkdir(parents=True, exist_ok=True)
    lib_path.write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")

    # rebuild bundle + site
    import render_lit_site as R
    R.main()

    result = {"status": "added", "id": rec["id"], "title": rec["title"],
              "score": rec["credibility"]["score"], "grade": rec["credibility"]["grade"],
              "pages": rec["pages"], "n_ic_tables": rec["n_ic_tables"],
              "factor_rows": rec["factor_rows"], "pdf": bool(pdf and pdf.exists()),
              "entries": len(lib["entries"])}

    if args.publish:
        tok = load_token()
        if not tok:
            result["publish"] = {"status": "skipped", "reason": "no PAT (set $GITHUB_PAT or ~/.hermes/secrets/github_pat)"}
        else:
            rel = [p for p in [rec.get("file_published")] if p]
            items = [(WORK / "index.html", "index.html")] + [(WORK / p, p) for p in rel]
            result["publish"] = git_publish([i for i in items if i[0].exists()],
                                            args.repo, tok,
                                            f"lit: add {rec['title'][:40]}")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
