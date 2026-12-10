#!/usr/bin/env python3
"""Download 华泰金工 reports from the public industry-report/huatai-finengi-report repo
and extract factor test tables (IC / IC_IR) via pdfplumber layout mode.

Stage A: `--probe N` downloads N representative reports and prints parse quality.
Full:   no flags -> downloads every factor-related PDF and writes data/reports.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

REPO = "industry-report/huatai-finengi-report"
RAW = "https://raw.githubusercontent.com/industry-report/huatai-finengi-report/master/"
WORK = Path.home() / "Desktop" / "factor-lit"
PDF_DIR = WORK / "pdf"
DATA = WORK / "data"

FACTOR_KW = ["多因子", "单因子", "因子", "量价", "技术", "选股", "Alpha", "alpha",
             "文本", "情绪", "高频", "人工智能", "Smart", "红利", "轮动"]

# 图表标题里出现这些词，说明是因子测试结果表
CHART_RE = re.compile(r"^图表\s*\d+[：:]\s*(.*)$")
NUM_RE = re.compile(r"^[-\d.]+\s*$")


def list_pdfs() -> list[dict]:
    t = requests.get(f"https://api.github.com/repos/{REPO}/git/trees/HEAD?recursive=1",
                     timeout=30).json()
    out = []
    for x in t["tree"]:
        if x["type"] == "blob" and x["path"].lower().endswith(".pdf"):
            out.append({"path": x["path"], "size": x.get("size", 0),
                        "url": RAW + urllib.parse.quote(x["path"])})
    return sorted(out, key=lambda d: d["path"])


def is_factor_report(path: str) -> bool:
    return any(k in path for k in FACTOR_KW)


def download(item: dict) -> Path:
    dest = PDF_DIR / item["path"]
    if dest.exists() and dest.stat().st_size == item["size"]:
        return dest
    r = requests.get(item["url"], timeout=180)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def parse_tables(pdf_path: Path) -> list[dict]:
    """Return [{caption, page, header, rows:[{name, values[]}]}]"""
    import pdfplumber

    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages, start=1):
            txt = page.extract_text(layout=True) or ""
            lines = [ln.rstrip() for ln in txt.split("\n")]
            cur = None
            for ln in lines:
                s = ln.strip()
                if not s:
                    continue
                m = CHART_RE.match(s)
                if m:
                    cur = {"caption": m.group(1).strip(), "page": pno, "header": None, "rows": []}
                    out.append(cur)
                    continue
                if cur is None:
                    continue
                toks = s.split()
                if cur["header"] is None and len(cur["rows"]) == 0:
                    # first content line after caption = column header(s)
                    cur["header"] = s
                    continue
                # factor row: first token is a name, rest numeric
                if len(s) > 200:
                    cur = None
                    continue
                name = s[: s.find(" ") if " " in s else len(s)]
                rest = s[len(name):].split()
                if name and name[0].isalpha() and len(rest) >= 2 and all(
                        NUM_RE.match(t) or t in {"-", "—"} for t in rest):
                    cur["rows"].append({"name": name, "values": rest})
    # keep only tables that look like factor tests
    keep = []
    for t in out:
        cap = t["caption"]
        if not t["rows"] or len(t["rows"]) < 3:
            continue
        if not any(k in cap for k in ["IC", "IR", "因子", "测试", "收益", "表现"]):
            continue
        keep.append(t)
    return keep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--series", default="")
    args = ap.parse_args()

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    allp = list_pdfs()
    factor = [p for p in allp if is_factor_report(p["path"])]
    print(f"仓库 PDF {len(allp)} 篇，因子相关 {len(factor)} 篇", flush=True)

    if args.series:
        keys=[k.strip() for k in args.series.split(",") if k.strip()]
        targets=[p for p in factor if any(k in p["path"] for k in keys)]
    elif args.only:
        targets = [p for p in factor if args.only in p["path"]]
    elif args.probe:
        picks = ["多因子11", "多因子2", "多因子4", "因子周期1", "人工智能28"]
        targets = []
        for k in picks[: args.probe]:
            hit = [p for p in factor if k in p["path"]]
            targets += hit[:1]
    else:
        targets = factor

    print(f"下载 {len(targets)} 篇 ...", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        paths = list(ex.map(download, targets))
    print(f"下载完成 {time.time()-t0:.1f}s，总体积 "
          f"{sum(p.stat().st_size for p in paths)/1024/1024:.1f} MB", flush=True)

    reports = []
    for item, path in zip(targets, paths):
        try:
            tables = parse_tables(path)
        except Exception as e:
            print(f"  ! {path.name}: {e}", flush=True)
            continue
        rows_total = sum(len(t["rows"]) for t in tables)
        reports.append({
            "file": path.name, "path": item["path"], "size": path.stat().st_size,
            "url": item["url"], "tables": tables,
        })
        print(f"  {path.name[:46]:46s} 表{len(tables):2d} 行{rows_total:4d}", flush=True)

    (DATA / "reports_raw.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n写入 {DATA/'reports_raw.json'}  ({len(reports)} 篇)", flush=True)


if __name__ == "__main__":
    main()
