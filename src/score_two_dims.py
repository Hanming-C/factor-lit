#!/usr/bin/env python3
"""按「可复现性 60% + 排名 40%」两维重算来源可信度（唯一口径，无其它维度）。

规则（与 docs/因子文献筛选与可信度加权规范.md 第 2 节一致）
    可复现性（0–10，逐项勾选，每项都要求原文里写没写）
        因子公式 / 构造        +2.0
        数据口径               +1.5
        样本期与市场范围       +1.5
        IC / ICIR 数值         +3.0（表格未提取到、但正文披露数值时记 +1.5）
        分层 / 多空收益        +1.0
        交易成本假设           +1.0
    排名项（0–10）
        取 data/rank_table.json 的机构档位：券商看业界榜单（新财富金融工程前五），
        高校看 QS 世界排名区间，期刊按档位；表里没有的机构记 0（不猜测）。
    总分 = 10 × (0.6 × 可复现性 + 0.4 × 排名项)，A≥80 / B≥65 / C≥45 / D<45
    封顶：无 IC/ICIR 数值 → 等级最高 B；未取得原文 PDF → 可复现性按上限 6 分计

用法
    python3 src/score_two_dims.py            # 重算并写回 literature.json（自动备份）
    python3 src/score_two_dims.py --dry-run  # 只打印结果，不写文件
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

WORK = __import__("pathlib").Path.home() / "Desktop" / "factor-lit"
DATA = WORK / "data"
LIT = WORK / "literature.json"
CACHE = DATA / "text_cache.json"
RANK = WORK / "rank_table.json"          # 跟仓库一起提交，data/ 不入库

RE_FORMULA = re.compile(r"公式|计算方法|计算方式|因子计算|构造方法|构造方式|定义如下|算法步骤|计算步骤|\bwe define\b|\bdefined as\b|\bformula\b", re.I)
RE_FORMULA_MATH = re.compile(r"=")
RE_FORMULA_MATH2 = re.compile(r"\brank\(|Alpha#|Ts_\w+|\bcorr\(|\bstd\(|\bmean\(|除以|之比|比值|倒数|平方根|权重|\bdecile\b|\bquintile\b", re.I)
RE_DATA = re.compile(r"Wind|朝阳永续|数据来源|聚源|CSMAR|同花顺|iFinD|Choice|彭博|Bloomberg|\bCRSP\b|\bCompustat\b|\bDatastream\b|\bdata source\b", re.I)
RE_SAMPLE = re.compile(r"20\d{2}\s*年\s*\d{1,2}\s*月\s*[/\-—~至到]\s*20\d{2}\s*年\s*\d{1,2}\s*月"
                       r"|\b(19|20)\d{2}\s*[-—~至到]\s*(19|20)\d{2}\b|检验时间|回测时间|测试时间|样本(区间|期|空间)|回测(区间|期)"
                       r"|\bsample period\b|\bfrom\s+(19|20)\d{2}\s+to\s+(19|20)\d{2}", re.I)
RE_IC_TEXT = re.compile(r"(Rank\s*IC|ICIR|IC_IR|信息系数|IC均值|IC\s*均值|IC值)", re.I)
RE_IC_NUM = re.compile(r"(Rank\s*IC|ICIR|IC_IR|信息系数|IC均值|IC值|information coefficient)[^。；;]{0,40}?[-+]?\d*\.\d+", re.I)
RE_TEST = re.compile(r"多空|分层|分组|分位|十分组|五分位|组合收益|超额收益|\blong[- ]short\b|\bdecile\b|\bquintile\b|\btercile\b", re.I)
RE_COST = re.compile(r"交易成本|手续费|佣金|双边|单边|成本假设|费用率|\btransaction cost\b|\btrading cost\b|\bcommission\b", re.I)

# 机构名归一：去掉日期尾巴与「金工 / 金融工程」等行业后缀
RE_DATE_TAIL = re.compile(r"[\s，,]*20\d{2}[-年].*$")
RE_SUFFIX = re.compile(r"(证券)?(金融工程|金工|研究部|研究所|研究小组)$")


def org_of(inst: str) -> str:
    s = (inst or "").strip()
    s = RE_DATE_TAIL.sub("", s)
    s = s.split("（")[0].split("(")[0].strip()
    return s


def text_of(entry: dict, cache: dict) -> str:
    """取原文文本：① 缓存 ② PDF 现抽（raw / raw/external / pdf） ③ 没有 PDF 时抓网页正文（摘要页）。"""
    f = (entry.get("file") or "").strip()
    if f:
        for k, v in cache.items():
            if k.split("|")[0] == f:
                return v or ""
        for d in (WORK / "raw", WORK / "raw" / "external", WORK / "pdf"):
            p = d / f
            if p.exists():
                try:
                    import pymupdf
                    with pymupdf.open(p) as doc:
                        txt = "\n".join(page.get_text() for page in doc)
                    cache[f"{f}|{p.stat().st_size}|{int(p.stat().st_mtime)}"] = txt
                    return txt
                except Exception:
                    break
    url = (entry.get("url") or "").strip()
    if not url.startswith("http"):
        return ""
    cache_path = WORK / "data" / "web_cache.json"
    store = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    if url in store:
        return store[url]
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=25).read()
        html = ""
        for enc in ("gb18030", "utf-8"):
            try:
                html = raw.decode(enc)
                break
            except Exception:
                continue
        if not html:
            html = raw.decode("utf-8", "ignore")
        txt = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", html)
        txt = re.sub(r"(?s)<[^>]+>", " ", txt)
        txt = re.sub(r"\s+", " ", txt)
        store[url] = txt
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
        return txt
    except Exception:
        return ""


def repro_items(entry: dict, text: str) -> tuple[float, dict]:
    """按 6 项清单给分，返回（总分, 每项证据）"""
    items: dict[str, dict] = {}

    def add(name: str, pts: float, hit: bool, ev: str = ""):
        items[name] = {"得分": round(pts if hit else 0.0, 1), "满分": pts,
                       "命中": bool(hit), "证据": (ev or "")[:120]}

    has_pdf = bool(entry.get("file"))
    has_text = bool(text.strip())
    # ① 公式 / 构造
    m = RE_FORMULA.search(text) or RE_FORMULA_MATH2.search(text)
    hit = bool((RE_FORMULA.search(text) and RE_FORMULA_MATH.search(text))
               or (RE_FORMULA_MATH2.search(text) and len(text) > 3000))
    ev = text[max(0, m.start() - 20): m.start() + 60].replace("\n", " ") if (hit and m) else ""
    add("公式/构造", 2.0, hit, ev)

    # ② 数据口径
    m = RE_DATA.search(text)
    add("数据口径", 1.5, bool(m), text[m.start(): m.start() + 40].replace("\n", " ") if m else "")

    # ③ 样本期与市场范围
    m = RE_SAMPLE.search(text)
    add("样本期/市场", 1.5, bool(m), text[max(0, m.start() - 10): m.start() + 50].replace("\n", " ") if m else "")

    # ④ IC / ICIR：表格提取到记满 3 分；只有正文数值记 1.5
    if entry.get("n_ic_tables"):
        add("IC/ICIR", 3.0, True, f"表格提取到 IC 表 {entry['n_ic_tables']} 个")
    else:
        m = RE_IC_NUM.search(text)
        add("IC/ICIR", 3.0, False, "")
        items["IC/ICIR"]["部分得分"] = 1.5 if m else 0.0
        if m:
            items["IC/ICIR"]["证据"] = text[max(0, m.start() - 10): m.start() + 50].replace("\n", " ")
        items["IC/ICIR"]["得分"] = 1.5 if m else 0.0

    # ⑤ 分层 / 多空
    m = RE_TEST.search(text)
    add("分层/多空", 1.0, bool(m), text[max(0, m.start() - 10): m.start() + 40].replace("\n", " ") if m else "")

    # ⑥ 交易成本
    m = RE_COST.search(text)
    add("交易成本", 1.0, bool(m), text[max(0, m.start() - 10): m.start() + 40].replace("\n", " ") if m else "")

    total = sum(v["得分"] for v in items.values())
    if not has_text:                       # 既无 PDF 也无网页正文：按规范 2.4「无原文封顶 6 分」
        total = min(total, 6.0) if total else 6.0
        items = {"_封顶": {"说明": "未取得原文（无 PDF、网页也取不到正文），可复现性按上限 6 分计，无法逐项核对",
                          "得分": round(total, 1), "满分": 10.0, "命中": None, "证据": ""}}
    elif not has_pdf:
        items["_来源"] = {"说明": "依据研报摘要页正文判定（无 PDF 原件）", "得分": None, "满分": None,
                        "命中": None, "证据": ""}
    return round(total, 1), items


def main() -> None:
    lit = json.loads(LIT.read_text(encoding="utf-8"))
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    rank_tbl = json.loads(RANK.read_text(encoding="utf-8")) if RANK.exists() else {}
    rank_lookup = {}
    for k, v in rank_tbl.items():
        rank_lookup[k] = v
        rank_lookup.setdefault(org_of(k), v)

    before = {}
    rows = []
    for e in lit["entries"]:
        c = e.get("credibility") or {}
        before[e["id"]] = c.get("score")
        text = text_of(e, cache)
        repro, items = repro_items(e, text)
        org = org_of(e.get("institution") or "")
        rk = rank_lookup.get(org) or rank_lookup.get((e.get("institution") or "").strip())
        if not rk:      # 复合机构名（如「CUHK & Hankuk Univ.」）按最长子串匹配
            cands = [(len(k), v) for k, v in rank_lookup.items() if k and k in (e.get("institution") or "")]
            if cands:
                rk = max(cands)[1]
        rank = float(rk["rank"]) if rk else 0.0
        score = round(10 * (0.6 * repro + 0.4 * rank), 1)
        grade = "A" if score >= 80 else "B" if score >= 65 else "C" if score >= 45 else "D"
        capped = False
        if grade == "A" and not e.get("n_ic_tables"):
            grade = "B"
            capped = True
        e.pop("transparency_hits", None)   # 五维时代的原始命中记录，已由 repro_items 取代
        e.pop("overrides", None)      # 五维时代的机构/声望覆盖值，已废弃，不再保留
        e.pop("_comp", None)
        e["credibility"] = {
            "score": score, "grade": grade,
            "components": {"reproducibilty": repro, "rank": rank},
            "weights": {"reproducibilty": 0.6, "rank": 0.4},
            "rank_source": (rk or {}).get("rank_basis") or (rk or {}).get("source") or "无公开排名（记 0）",
            "repro_items": items,
            "capped": capped,
            "meets_standard": bool(e.get("n_ic_tables")) or (e.get("n_test_tables", 0) >= 3),
            **(e["credibility"].get("note") and {"note": e["credibility"]["note"]} or {}),
        }
        rows.append(e)

    lit["weights"] = {"reproducibilty": 0.6, "rank": 0.4}
    lit["rubric"] = {
        "version": "v2",
        "note": "华泰多因子11 仅作参考样例，非硬性门槛",
        "reproducibilty": {"weight": 0.6, "items": {
            "公式/构造": 2.0, "数据口径": 1.5, "样本期/市场": 1.5,
            "IC/ICIR": 3.0, "分层/多空": 1.0, "交易成本": 1.0}},
        "rank": {"weight": 0.4, "source": "rank_table.json：券商=新财富金融工程前五；高校=QS 区间；期刊=档位；查不到记 0"},
        "caps": ["无 IC/ICIR 数值 → 等级最高 B", "未取得原文 PDF → 可复现性上限 6 分"],
        "grades": {"A": 80, "B": 65, "C": 45},
    }
    dist = Counter(x["credibility"]["grade"] for x in rows)
    print(f"重算 {len(rows)} 条：A{dist['A']} B{dist['B']} C{dist['C']} D{dist['D']}")
    print(f"就业平均分 {sum(x['credibility']['score'] for x in rows)/len(rows):.1f}")
    changed = [(x["title"], before[x["id"]], x["credibility"]["score"]) for x in rows if before[x["id"]] != x["credibility"]["score"]]
    print(f"分数变化 {len(changed)} 条")
    for t, b, a in sorted(changed, key=lambda r: -(abs((r[2] or 0) - (r[1] or 0))))[:10]:
        print(f"   {t[:44]:44s} {b} → {a}")
    if "--dry-run" in sys.argv:
        print("dry-run：未写入")
        return
    shutil.copy2(LIT, DATA / f"_archive_literature_{datetime.now():%Y%m%d_%H%M}.json")
    blob = json.dumps(lit, ensure_ascii=False, indent=1)
    LIT.write_text(blob, encoding="utf-8")
    (DATA / "literature.json").write_text(blob, encoding="utf-8")


if __name__ == "__main__":
    main()
