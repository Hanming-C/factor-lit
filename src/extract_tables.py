#!/usr/bin/env python3
"""Robust table extraction from 华泰金工 PDF reports.

Uses pdfplumber word coordinates instead of layout text, so factor names are
never truncated by column padding:
  words -> group by y (row) -> sort by x (cells) -> attach rows to nearest
  caption line containing 图表N： above the block.

Output per report: tables[] = {caption, page, rows:[{name, values[]}]}
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CAP_RE = re.compile(r"图表\s*\d+[:：]\s*(.+)")
NUM = re.compile(r"^[−\-–]?\d+(?:\.\d+)?%?$|^[-—]$")


def _rows_from_page(page, y_tol: float = 3.0, x_tol: float = 1.5) -> list[dict]:
    words = page.extract_words(x_tolerance=x_tol, y_tolerance=2, keep_blank_chars=False)
    if not words:
        return []
    # cluster words into rows by vertical position
    buckets: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        placed = False
        for b in buckets:
            if abs(b[0]["top"] - w["top"]) <= y_tol:
                b.append(w)
                placed = True
                break
        if not placed:
            buckets.append([w])
    rows = []
    for b in buckets:
        b.sort(key=lambda w: w["x0"])
        rows.append({
            "top": min(w["top"] for w in b),
            "cells": [w["text"] for w in b],
            "xs": [round(w["x0"], 1) for w in b],
        })
    return sorted(rows, key=lambda r: r["top"])


def _is_num(tok: str) -> bool:
    return bool(NUM.match(tok.replace(",", "")))


def _split_name_num(cells: list[str]) -> tuple[str, list[str]] | None:
    """Row cells -> (factor name, numeric values). Handles names split across cells."""
    name_parts: list[str] = []
    i = 0
    while i < len(cells) and not _is_num(cells[i]):
        name_parts.append(cells[i])
        i += 1
    if not name_parts or i >= len(cells) - 1:
        return None
    name = "".join(name_parts).strip()
    vals = [c for c in cells[i:]]
    if sum(1 for v in vals if _is_num(v)) < 2:
        return None
    return name, vals


def extract(pdf_path: Path, max_tables: int = 45, max_pages: int = 0,
            x_tol: float = 1.5, y_tol: float = 3.0) -> list[dict]:
    import pdfplumber

    tables: list[dict] = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages, start=1):
            if max_pages and pno > max_pages:
                break
            if len(tables) >= max_tables:
                break
            rows = _rows_from_page(page, y_tol=y_tol, x_tol=x_tol)
            if not rows:
                continue
            caption = ""
            block: list[dict] = []

            def flush():
                nonlocal block, caption
                if len(block) >= 3:
                    tables.append({
                        "caption": caption, "page": pno,
                        "rows": block,
                        "n_cols": max(len(r["values"]) for r in block),
                    })
                block = []

            for r in rows:
                line = " ".join(r["cells"])
                cap = CAP_RE.search(line)
                if cap:
                    flush()
                    caption = cap.group(1).strip()
                    continue
                parsed = _split_name_num(r["cells"])
                if parsed:
                    nm, vals = parsed
                    block.append({"name": nm, "values": vals})
                else:
                    # a prose / header line ends the current block unless it's a header
                    if block and len(block) >= 1:
                        if len(line) > 120 or line.count(" ") > 18:
                            flush()
            flush()
    # factor-relevance filter
    keep = []
    for t in tables:
        cap = t["caption"]
        if not any(k in cap for k in ["IC", "IR", "因子", "测试", "相关系数", "收益率", "表现", "分组"]):
            continue
        keep.append(t)
    return keep


def main() -> None:
    import sys

    src = Path(sys.argv[1] if len(sys.argv) > 1 else
               str(Path.home() / "Desktop" / "factor-lit" / "pdf"))
    out = Path(sys.argv[2] if len(sys.argv) > 2 else
               str(Path.home() / "Desktop" / "factor-lit" / "data" / "tables.json"))
    res = {}
    for p in sorted(src.glob("*.pdf")):
        try:
            t = extract(p)
        except Exception as e:  # noqa: BLE001
            print(f"  ! {p.name}: {e}")
            t = []
        res[p.name] = t
        print(f"{p.name[:52]:52s} 表{len(t):2d} 行{sum(len(x['rows']) for x in t):4d}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
