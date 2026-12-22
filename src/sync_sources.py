#!/usr/bin/env python3
"""把「因子字典」引用、但来源库还没有的来源补进「A股因子来源库」（幂等）。

只维护一张显式的来源清单（URL → 标题 / 机构 / 类型），避免靠正则猜标题。
每次跑：按 URL 统计被多少条因子引用，已存在则更新 n_factors 与链接状态，不存在才新增。
数据源：~/Desktop/quant_research/site/factor-db/data/factors.json
写入：   ~/Desktop/factor-lit/data/literature.json + literature.json
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

QR = Path("/Users/hanmingcui/Desktop/quant_research")
LIT = Path("/Users/hanmingcui/Desktop/factor-lit")
F = json.loads((QR / "site/factor-db/data/factors.json").read_text())["factors"]
D = json.loads((LIT / "data/literature.json").read_text())

# 显式来源清单：url -> (标题, 机构/出处, 类型, 默认链接状态)
REGISTRY: dict[str, tuple[str, str, str, str]] = {
    "https://github.com/microsoft/qlib/blob/main/qlib/contrib/data/loader.py":
        ("Qlib Alpha158 / Alpha360 定义源码", "Microsoft Qlib", "代码/因子集", "可打开（源码定义）"),
    "https://www.joinquant.com/help/api/help":
        ("聚宽因子库文档（JQData）", "聚宽 JoinQuant", "平台文档", "平台入口页（需站内检索）"),
    "https://doi.org/10.1016/j.pacfin.2024.102319":
        ("The change in salience and the cross-section of stock returns: Evidence from China A-shares",
         "Pacific-Basin Finance Journal 2024, vol.85", "学术论文（期刊）", "DOI 可解析（跳转出版社）"),
    "https://doi.org/10.1016/j.pacfin.2026.103109":
        ("Abnormal analyst coverage and stock returns", "Pacific-Basin Finance Journal 2026, vol.97",
         "学术论文（期刊）", "DOI 可解析（跳转出版社）"),
    "https://doi.org/10.1145/3845872.3845883":
        ("Liquidity Premiums in China's A-Share Market: Simple Signals and Machine Learning Boundaries",
         "DEIS 2026（ACM）", "学术论文（会议）", "需人工（出版社/机构反爬）"),
    "https://doi.org/10.1080/10293523.2026.2732362":
        ("Driving mechanisms of a new SVR-based trend anomaly in China's A-share market",
         "Investment Analysts Journal 2026", "学术论文（期刊）", "需人工（出版社/机构反爬）"),
    "https://research.cuhk.edu.hk/en/publications/beyond-size-and-value-in-china-a-stochastic-discount-factor-from-/":
        ("Beyond Size and Value in China: A Stochastic Discount Factor from Machine Learning",
         "CUHK & Hankuk Univ. of Foreign Studies", "工作论文", "需人工（出版社/机构反爬）"),
    "https://www.nber.org/papers/w35178":
        ("Earnings Management and Price Informativeness", "NBER Working Paper 35178", "学术论文（NBER）", "可打开（网页实测）"),
    "https://finance.sina.com.cn/roll/2026-12-01/doc-inkarnqf2924307.shtml":
        ("综合量价因子今年以来多空收益 42.34%（方正金工）", "方正证券 2026-11-29", "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://finance.sina.com.cn/roll/2026-12-02/doc-inkatvuy6865307.shtml":
        ("交易行为因子 11 月超额黯淡，录得下半年最弱月度表现", "开源证券 2026-11-30", "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://finance.sina.com.cn/stock/stockzmt/2026-12-04/doc-inkaxhpq8738594.shtml":
        ("文本识势：如何挖掘研报中的非结构化行业信号（大模型系列 9）", "中金公司 2026-12-04", "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://finance.sina.com.cn/stock/stockzmt/2026-12-10/doc-inkcsayh6410798.shtml":
        ("金融垂直方向的专用时序模型 Kronos 预测能力如何（金工因子观察第 16 期）", "申万宏源 2026-12-04", "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://stock.finance.sina.com.cn/stock/go.php/vReport_Show/kind/11/rptid/849880898945/index.phtml":
        ("多因子选股周报：长期动量因子表现出色，沪深300 增强组合本周超额 1.19%", "国信证券 2026-12-06", "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://www.fxbaogao.com/detail/5945784":
        ("量化基本面系列报告之二十八：成长因子的“节气表”：日历效应与动态增强", "华安证券 2026-12-10", "卖方研报（详情页）", "可打开（网页实测）"),
    "https://hanming-c.github.io/factor-lit/pdf/券商研报_华源证券_深度学习因子周报_Score_v5_20261013.pdf":
        ("深度学习因子周报：Score_v5 因子（华源证券）", "华源证券 2026-12-06", "卖方研报（存档）", "可打开（PDF 实测）"),
    "https://stock.finance.sina.com.cn/stock/go.php/vReport_Show/kind/11/rptid/849892482229/index.phtml":
        ("多因子选股周报：长期动量因子表现出色，沪深300 增强组合本周超额 1.19%", "国信证券 2026-12-06（张欣慰/张宇）",
         "卖方研报（摘要页）", "可打开（网页实测）"),
    "https://arxiv.org/abs/2611.25732":
        ("Auto-Alpha: A Framework for Autonomous Factor Research", "arXiv:2611.25732，2026-11-19", "学术论文（arXiv）", "可打开（网页实测）"),
    "https://arxiv.org/abs/2610.14959":
        ("AlphaRLM: Aligning Language Models for Literature-Grounded Symbolic Factor Discovery",
         "哈尔滨工业大学 & 中国科学技术大学，arXiv:2610.14959 v3，2026-10-15", "学术论文（arXiv）", "可打开（网页实测）"),
    "https://arxiv.org/abs/2606.12843":
        ("Interpretable Factor Decomposition for Decision Intelligence: Evidence from China's A-Share Market",
         "arXiv:2606.12843，2026-07-20", "学术论文（arXiv）", "可打开（网页实测）"),
    "https://doi.org/10.70267/fer.v3n8.131150":
        ("Machine Learning and Stock Return Predictability: Out-of-Sample Evidence from China's Growth Boards",
         "Financial Economics Research 2026, 3(8)，Yuanyu Hao", "学术论文（期刊）", "DOI 可解析（跳转出版社）"),
}

# 同一份文档的第二个真实地址（出版社原文 / 存档 PDF），用于把因子库里两种写法都认出来
URL_ALTS: dict[str, list[str]] = {
    "多因子11：华泰单因子测试之海量技术因子":
        ["https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c2cd-4f05-bb6c-e5ac8d216d3d.pdf"],
    "行业轮动3：财务质量因子在行业配置中的应用":
        ["https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-847b-4522-b8a0-14ed9f6f2aef.pdf"],
    "Two Idiosyncratic Volatility Puzzles": ["https://doi.org/10.2139/ssrn.7731819"],
    "Peer-Relative Cash Flows and the Cross-Section of Stock Returns": ["https://doi.org/10.2139/ssrn.7734979"],
    "Across the Capital Structure: Bond Signals and Equity Returns": ["https://doi.org/10.2139/ssrn.7527218"],
}

# 平台 / 公式体系（无单独原文）
PLATFORM = {
    "通达信 88": ("通达信经典技术指标体系（公开公式）", "通达信", 88),
    "Barra CNE5": ("Barra CNE5 中国 A 股风险模型（风格因子）", "MSCI Barra", 11),
    "Quant API 月频（RQData）": ("Quant API 月频因子表（平台字段）", "RQData / Quant API", 33),
    "JQ/GM 风格族": ("聚宽 / 掘金风格因子体系（换手率家族）", "聚宽 / 掘金", 8),
}

def nt(t: str) -> str:
    return "".join(ch for ch in (t or "").lower() if ch.isalnum() or "\u4e00" <= ch <= "\u9fa5")

def find(url: str, title: str):
    for e in D["entries"]:
        for u in (e.get("url"), e.get("file_published")):
            if u and url and (u == url or u in url or url in u):
                return e
    k = nt(title)
    for e in D["entries"]:
        if k and k == nt(e.get("title", "")):
            return e
    return None

alts_done = []
for _t, _urls in URL_ALTS.items():
    for _e in D["entries"]:
        if nt(_t) and nt(_t) in nt(_e.get("title", "")):
            _e["url_alts"] = sorted(set((_e.get("url_alts") or []) + _urls))
            alts_done.append(_t)
            break

counts: dict[str, int] = {}
for f in F:
    seen = set()
    for l in (f.get("source_links") or []):
        u = l.get("url")
        if u and u not in seen:
            counts[u] = counts.get(u, 0) + 1
            seen.add(u)

added, touched = [], 0
for url, (title, inst, kind, status) in REGISTRY.items():
    n = counts.get(url, 0)
    e = find(url, title)
    if e:
        if n:
            e["n_factors"] = n
        e["link_status"] = status
        if not e.get("url"):
            e["url"] = url
        touched += 1
        continue
    if n == 0 and "factor-lit" not in url:
        continue
    D["entries"].append({
        "id": "SRC-" + hashlib.sha1(url.encode()).hexdigest()[:8],
        "title": title, "series": "", "institution": inst, "authors": [], "date": "",
        "type": kind, "url": url, "link_status": status, "n_factors": n,
        "file": None, "file_published": None, "pages": None, "sha256": "", "size": None,
        "n_tables": 0, "n_ic_tables": 0, "n_icir_tables": 0, "factor_rows": 0,
        "ic_tables": [], "meets_standard": False, "std_state": "link",
        "credibility": {"score": None, "grade": "—", "components": {}},
        "summary": f"因子库引用的来源，{n} 条因子使用；{status}",
        "factor_note": "",
    })
    added.append(title)

for fs, (title, inst, n_static) in PLATFORM.items():
    n = sum(1 for x in F if (x.get("factor_set") or "") == fs
            and not any(l.get("url") for l in (x.get("source_links") or [])))
    if not n:
        continue
    e = find("", title)
    if e:
        e["n_factors"] = n
        touched += 1
        continue
    D["entries"].append({
        "id": "SET-" + hashlib.sha1(fs.encode()).hexdigest()[:8],
        "title": title, "series": "", "institution": inst, "authors": [], "date": "",
        "type": "平台/公式体系", "url": "", "link_status": "无公开原文（平台字段/公式体系）",
        "n_factors": n, "file": None, "file_published": None, "pages": None, "sha256": "",
        "size": None, "n_tables": 0, "n_ic_tables": 0, "n_icir_tables": 0, "factor_rows": 0,
        "ic_tables": [], "meets_standard": False, "std_state": "link",
        "credibility": {"score": None, "grade": "—", "components": {}},
        "summary": f"平台字段或公开公式体系，无单独原文；本库 {n} 条因子使用",
        "factor_note": fs,
    })
    added.append(title)

D["generated_at"] = "2026-12-22 15:20"
print(json.dumps({"新增": len(added), "更新": touched, "总计": len(D["entries"]),
                  "补第二地址": alts_done, "明细": added}, ensure_ascii=False, indent=1))
(LIT / "data/literature.json").write_text(json.dumps(D, ensure_ascii=False, indent=1))
(LIT / "literature.json").write_text(json.dumps(D, ensure_ascii=False, indent=1))
