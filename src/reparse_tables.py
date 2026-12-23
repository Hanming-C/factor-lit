#!/usr/bin/env python3
"""给「有原文但没解析到表」的条目补一次表格解析，把 IC 表数写回 literature.json。

背景：build_literature.py 的 parse_external 不抽表，导致部分研报的 IC 表数一直是 0，
可信度里的「IC/ICIR 数值」一项会被判成没有。这里对这批条目重新跑 extract_tables。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SRC = Path("/Users/hanmingcui/Desktop/factor-lit/src")
sys.path.insert(0, str(SRC))
import extract_tables  # noqa: E402

W = Path.home() / "Desktop" / "factor-lit"
LIT = W / "literature.json"


def find_pdf(name: str):
    for d in (W / "raw", W / "raw" / "external", W / "pdf"):
        p = d / name
        if p.exists():
            return p
    return None


def main() -> None:
    lit = json.loads(LIT.read_text(encoding="utf-8"))
    todo = [e for e in lit["entries"] if e.get("file") and not e.get("n_ic_tables")]
    print(f"待解析 {len(todo)} 条")
    changed = []
    for i, e in enumerate(todo, 1):
        p = find_pdf(e["file"])
        if not p:
            print(f"  [{i}/{len(todo)}] 缺文件 {e['file']}")
            continue
        try:
            tabs = extract_tables.extract(p)
        except Exception as ex:  # noqa: BLE001
            print(f"  [{i}/{len(todo)}] 失败 {e['file']}: {ex}")
            continue
        def has(cols, keys):
            return any(any(k.lower() in str(c).lower() for k in keys) for c in cols)
        ic = [t for t in tabs if has(t.get("columns", []), ["ic"])]
        icir = [t for t in tabs if has(t.get("columns", []), ["icir", "ic_ir", "ir"])]
        if len(tabs) != e.get("n_tables") or ic or icir:
            e["n_tables"] = max(e.get("n_tables") or 0, len(tabs))
            e["n_ic_tables"] = max(e.get("n_ic_tables") or 0, len(ic))
            e["n_icir_tables"] = max(e.get("n_icir_tables") or 0, len(icir))
            changed.append((e["title"][:40], len(tabs), len(ic), len(icir)))
        print(f"  [{i}/{len(todo)}] {e['file'][:38]:38s} 表{len(tabs):2d} IC{len(ic)} ICIR{len(icir)}")
    blob = json.dumps(lit, ensure_ascii=False, indent=1)
    LIT.write_text(blob, encoding="utf-8")
    (W / "data" / "literature.json").write_text(blob, encoding="utf-8")
    print(f"\n更新 {len(changed)} 条：")
    for t, n, ic, ir in changed:
        print(f"   {t:40s} 表{n:2d} IC{ic} ICIR{ir}")


if __name__ == "__main__":
    main()
