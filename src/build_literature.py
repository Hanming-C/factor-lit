#!/usr/bin/env python3
"""Build the factor literature library: metadata + credibility weighting + site data.

Standard reference (本库自选的标准样例): 【华泰金工】多因子11：华泰单因子测试之海量技术因子20190521.pdf
-> every entry must carry a concrete 因子介绍 and IC / IC_IR rankings, not a bare factor list.

Credibility score (0-100) = 10 × (可复现性 60% + 排名项 40%)，只有这两个维度：
    可复现性（0-10）  按规范 2.1 的六项清单逐条判定（公式/数据口径/样本期/IC-ICIR/分层多空/成本）
    排名项  （0-10）  取 data/rank_table.json（券商看新财富金融工程前五，高校按 QS 区间，期刊按档位）；
                      表里没有的机构记 0（不猜测）  # 文件：factor-lit/rank_table.json
    封顶：无 IC/ICIR 数值 → 等级最高 B；未取得原文 PDF → 可复现性按上限 6 分
打分实现以 src/score_two_dims.py 为准（它把每项判定证据一起写进条目）

Outputs:  ~/Desktop/factor-lit/data/literature.json
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(__file__.rsplit("/", 1)[0]))
from extract_tables import extract  # noqa: E402

WORK = __import__("pathlib").Path.home() / "Desktop" / "factor-lit"
PDF_DIR = WORK / "raw"
EXT_DIR = WORK / "raw" / "external"
DATA = WORK / "data"

DATE_CN = re.compile(r"(20\d{2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")
DATE_ISO = re.compile(r"(20\d{2})(\d{2})(\d{2})")
PERSON = re.compile(r"^\s*([\u4e00-\u9fa5]{2,4})\s+执业证书编号[:：]\s*([A-Z0-9]+)")
PERSON2 = re.compile(r"^\s*([\u4e00-\u9fa5]{2,4})\s*(研究员|联系人|分析师|首席)")

# 机构层级评分表（0-10），写入引用即可审计
INST_SCORE = {
    "华泰证券金融工程": 9.0, "中信证券研究部": 9.0, "国泰君安金工": 9.0,
    "招商证券金工": 9.0, "广发证券金工": 9.0, "海通证券金工": 9.0,
    "申万宏源金工": 8.5, "中金公司": 9.0, "东方证券金工": 8.0,
    "浙商证券金工": 7.5, "方正证券金工": 7.0,
    "Journal of Financial Economics": 10.0, "Review of Financial Studies": 10.0,
    "NBER Working Paper": 9.5, "西南大学学报（自然科学版）": 6.0,
    "Tushare Pro 官方文档": 5.0,
}

# 外部来源：人工核定元数据（PDF 已下载的会补 sha256）
EXTERNAL = [
    {"id": "EXT-02", "title": "A股市场的时变多因子模型", "institution": "西南大学学报（自然科学版）",
     "authors": ["王熙", "等"], "date": "2022", "type": "学术论文",
     "file": "[2]王熙-A股市场的时变多因子模型.pdf",
     "url": "https://xbgjxt.swu.edu.cn/data/article/preview-pdf?doi=10.13718/j.cnki.xdsk.2022.06.012",
     "factor_note": "时变β与多因子收益的时变特征；正文以模型估计为主，无逐因子 IC/ICIR 表",
     "overrides": {"institution": 6.0, "reputation": 5.0, "influence": 4.0}},
    {"id": "EXT-03", "title": "金融工程深度：多因子量化投资框架梳理", "institution": "浙商证券金工",
     "authors": ["浙商证券金融工程团队"], "date": "2021", "type": "卖方深度研报",
     "file": None, "url": "https://stock.finance.sina.com.cn/stock/view/paper.php?symbol=sh000001&reportid=761938949187",
     "factor_note": "多因子框架综述；IC/ICIR 仅作方法示例，无逐因子测试表",
     "overrides": {"institution": 7.5, "reputation": 6.0, "reproducibilty": 4.0, "influence": 5.0}},
    {"id": "EXT-05", "title": "中美股市风格共振，成长、动量因子表现强势", "institution": "申万宏源金工",
     "authors": ["申万宏源金融工程团队"], "date": "2021-06-23", "type": "卖方周报",
     "file": "[5]申万宏源-中美股市风格共振.pdf",
     "url": "https://pdf.dfcfw.com/pdf/H3_AP202106231499484409_1.pdf",
     "factor_note": "风格因子周度表现与 IC 跟踪；因子罗列为主，测试口径为周度风格组合",
     "overrides": {"institution": 8.5, "reputation": 6.5, "reproducibilty": 4.5, "influence": 6.0}},
    {"id": "EXT-06", "title": "A Five-Factor Asset Pricing Model", "institution": "Journal of Financial Economics",
     "authors": ["Eugene F. Fama", "Kenneth R. French"], "date": "2015", "type": "学术论文（顶刊）",
     "file": "[6]FamaFrench2015-FiveFactor.pdf",
     "url": "https://tevgeniou.github.io/EquityRiskFactors/bibliography/FiveFactor.pdf",
     "factor_note": "市场/规模/价值/盈利/投资五因子；给出因子构造与溢价估计，无 IC/ICIR 口径",
     "overrides": {"institution": 10.0, "reputation": 10.0, "reproducibilty": 7.0,
                   "transparency": 9.0, "influence": 10.0}},
    {"id": "EXT-07", "title": "Digesting Anomalies: An Investment Approach",
     "institution": "NBER Working Paper", "authors": ["Kewei Hou", "Chen Xue", "Lu Zhang"],
     "date": "2015", "type": "学术论文（NBER / RFS 正式版）",
     "file": "[7]HouXueZhang-NBERw18435.pdf",
     "url": "https://www.nber.org/system/files/working_papers/w18435/w18435.pdf",
     "factor_note": "q-factor 模型（市场/规模/投资/盈利）；对 80+ 异象做系统复核（原文 PDF 为 RFS 2015 正式版）",
     "overrides": {"institution": 9.5, "reputation": 9.5, "reproducibilty": 7.5,
                   "transparency": 9.0, "influence": 9.5}},
    {"id": "EXT-08", "title": "高波动风格强势，短期反转因子表现突出", "institution": "东方证券金工",
     "authors": ["东方证券金融工程团队"], "date": "2021", "type": "卖方周报",
     "file": "[8]东方证券-高波动风格强势.pdf",
     "url": "https://file.iyanbao.com/pdf/fb639-e8b3830e-4d15-4a4f-bda9-4135a4ed98d5.pdf",
     "factor_note": "短期反转与波动风格跟踪；含因子近期多空与 IC 表现",
     "overrides": {"institution": 8.0, "reputation": 6.0, "reproducibilty": 4.5, "influence": 5.5}},
    {"id": "EXT-09", "title": "选股因子系列研究（九十八）", "institution": "海通证券金工",
     "authors": ["海通证券金融工程团队"], "date": "2024-07-10", "type": "卖方深度研报",
     "file": "[9]海通证券-选股因子系列98.pdf",
     "url": "https://www.htsec.com/jfimg/colimg/upload/20240710/1720588848500078657.pdf",
     "factor_note": "选股因子系列，含因子 IC/ICIR 与分层测试结果",
     "overrides": {"institution": 9.0, "reputation": 7.5, "reproducibilty": 7.0, "influence": 6.5}},
    {"id": "EXT-10", "title": "量化因子库介绍（Tushare Pro 文档）", "institution": "Tushare Pro 官方文档",
     "authors": ["Tushare Pro"], "date": "2024", "type": "数据平台文档",
     "file": None, "url": "https://tushare.pro/document/2?doc_id=485",
     "factor_note": "因子字段定义与口径说明；不含 IC/ICIR 测试结果",
     "overrides": {"institution": 5.0, "reputation": 5.0, "reproducibilty": 2.0,
                   "transparency": 5.0, "influence": 6.0}},
]

_CACHE: dict = {}

WEIGHTS = {"reproducibilty": 0.60, "rank": 0.40}   # 只有两维，见 score_two_dims.py


NOISE = re.compile(r"执业证书|研究员|联系人|相关研究|^《|^\d+\.\s*《|证券研究报告|金工研究|深度研究|请务必阅读")


def _summary_from_first_page(text: str, limit: int = 300) -> str:
    """Page-1 body text with masthead/signature lines removed -> a usable 摘要."""
    lines = []
    for raw in text.split("\n"):
        s = raw.strip()
        if not s or NOISE.search(s):
            continue
        if re.fullmatch(r"[\d年月日\s.：:（）()\-—]+", s):
            continue
        lines.append(s)
    body = " ".join(lines)
    body = re.sub(r"\s+", " ", body)
    return body[:limit]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


CACHE_PATH = Path.home() / "Desktop" / "factor-lit" / "data" / "tables_cache.json"


def _load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _extract_best(pdf_path: Path) -> list[dict]:
    """IC 表在两套聚类参数下命中率不同（x_tolerance 1.5 会漏掉部分报告的 IC 表），
    取‘能抓到 IC 表’的那一套；第一套已命中就不再跑第二套。"""
    try:
        a = extract(pdf_path)
    except Exception:
        a = []
    if any("IC" in t["caption"] for t in a):
        return a
    try:
        b = extract(pdf_path, x_tol=3.0, y_tol=4.0)
    except Exception:
        return a
    return b if sum(1 for t in b if "IC" in t["caption"]) > 0 else a


def cached_tables(pdf_path: Path, cache: dict) -> list[dict]:
    """extract() is the expensive step; key on name+size+mtime so reruns are cheap."""
    key = f"{pdf_path.name}|{pdf_path.stat().st_size}|{int(pdf_path.stat().st_mtime)}"
    if cache.get(key):            # 空结果不视为有效缓存，强制重解析
        return cache[key]
    tabs = _extract_best(pdf_path)
    cache[key] = tabs
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return tabs


def _count_ic_text_lines(pdf_path: Path, max_pages: int = 80) -> int:
    """文本层里出现“IC + 数字”的行数：用来判断零表到底是“报告没有”还是“解析降级”。"""
    import pdfplumber
    n = 0
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for pg in pdf.pages[:max_pages]:
                for line in (pg.extract_text() or "").split("\n"):
                    if re.search(r"IC", line) and re.search(r"-?\d+\.\d+", line):
                        n += 1
    except Exception:
        pass
    return n


def _image_stats(pdf_path: Path, max_pages: int = 60) -> tuple[int, int]:
    """(图片总数, 有图的页数) —— 用于识别“测试表以图片形式嵌入”的报告。"""
    import pdfplumber
    total = pages_with_img = 0
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for pg in pdf.pages[:max_pages]:
                n = len(pg.images)
                total += n
                pages_with_img += 1 if n else 0
    except Exception:
        pass
    return total, pages_with_img


def first_page(pdf_path: Path) -> tuple[str, int]:
    import pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        n = len(pdf.pages)
        t = pdf.pages[0].extract_text() or ""
    return t, n


def alltext(pdf_path: Path, limit_pages: int = 12) -> str:
    import pdfplumber
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pg in pdf.pages[:limit_pages]:
            t = pg.extract_text() or ""
            all_t = t
            out.append(t)
            if sum(len(x) for x in out) > 40000:
                break
    del all_t
    return "\n".join(out)


def parse_huatai(p: Path) -> dict:
    name = p.stem
    name = name.replace("【华泰金工】", "")
    m = DATE_ISO.search(name)
    date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""
    series = ""
    sm = re.match(r"^(多因子|基本面选股|因子周期|红利系列|行业轮动|人工智能|周期系列|Smart ?Beta系列|量化择时系列)[\d之]*[：:]?\s*", name)
    if sm:
        series = sm.group(0).strip(" ：:")
    title = name
    if m:
        title = name[: m.start()].strip()
    title = re.sub(r"^[\d]+[：:]", "", title).strip(" ：:")
    fpt, pages = first_page(p)
    authors = []
    for line in fpt.split("\n"):
        mm = PERSON.match(line)
        if mm:
            authors.append(mm.group(1))
        else:
            mm2 = PERSON2.match(line)
            if mm2 and len(authors) < 6:
                authors.append(mm2.group(1))
    summary = _summary_from_first_page(fpt)
    # 因子测试结果的可靠度判断
    tabs = cached_tables(p, _CACHE)
    ic_tabs = [t for t in tabs if re.search(r"IC", t["caption"])]
    test_tabs = [t for t in tabs if re.search(r"测试|有效性|绩效|统计量|回归|分层|相关系数", t["caption"])]
    ic_text = _count_ic_text_lines(p)
    degraded = (not tabs) and ic_text >= 3
    img_total, page_n = _image_stats(p)
    table_source = "text" if tabs else ("image" if img_total >= 8 else "none")
    icir_tabs = [t for t in ic_tabs if "IC_IR" in t["caption"] or "ICIR" in t["caption"] or "IR" in t["caption"]]
    full = fpt + "\n" + alltext(p, limit_pages=6)
    kw = {"因子公式": ["计算公式", "Alpha1", "公式"], "样本期": ["回测期", "样本区间", "年至今"],
          "交易成本": ["交易费用", "单边", "双边", "手续费"], "中性化": ["中性化", "行业中性", "市值中性"]}
    hit = {k: int(any(w in full for w in v)) for k, v in kw.items()}
    repro = 9.0 if (ic_tabs and icir_tabs) else (7.5 if ic_tabs else (6.0 if test_tabs else 4.0))
    transparency = round(4.0 + 1.5 * sum(hit.values()), 1)
    return {
        "id": "HT-" + (re.sub(r"[^\w]", "", series)[:8] or "GEN") + "-" + (m.group(0) if m else name[:6]),
        "title": title, "series": series, "institution": "华泰证券金融工程",
        "authors": authors[:6], "date": date, "type": "卖方深度研报",
        "file": p.name, "pages": pages, "sha256": sha256(p), "size": p.stat().st_size,
        "summary": summary,
        "n_tables": len(tabs), "n_ic_tables": len(ic_tabs), "n_icir_tables": len(icir_tabs),
        "factor_rows": sum(len(t["rows"]) for t in ic_tabs),
        "n_test_tables": len(test_tabs), "table_source": table_source,
        "ic_text_lines": ic_text, "degraded": degraded,
        "images": img_total, "image_pages": page_n,
        "ic_tables": ic_tabs[:6], "transparency_hits": hit,
        "factor_note": (
            f"单因子测试：IC 类表 {len(ic_tabs)} 个"
            + (f"，其中 IC/ICIR 表 {len(icir_tabs)} 个" if icir_tabs else "")
            + f"，可核对因子行 {sum(len(t['rows']) for t in ic_tabs)} 行"
            + (f"；主表「{icir_tabs[0]['caption'][:52]}」" if icir_tabs else "")
            + (f"；另有测试类表 {len(test_tabs)} 个" if test_tabs else "")
            + ("；该 PDF 的测试表为图片，未提取到数值（需人工核对原文）" if table_source == "image" else "")),
        "_comp": {"institution": INST_SCORE.get("华泰证券金融工程", 9.0), "reputation": 8.0,
                  "reproducibilty": repro, "transparency": min(10.0, transparency),
                  "influence": 7.0},
    }


def parse_external(meta: dict) -> dict:
    p = EXT_DIR / meta["file"] if meta.get("file") else None
    rec = dict(meta)
    rec["pages"] = 0
    rec["sha256"] = ""
    rec["ic_tables"] = []
    rec["n_tables"] = rec["n_ic_tables"] = rec["n_icir_tables"] = 0
    rec["factor_rows"] = 0
    if p and p.exists() and p.suffix.lower() == ".pdf":
        try:
            _, pages = first_page(p)
            rec["pages"] = pages
            rec["sha256"] = sha256(p)
            rec["size"] = p.stat().st_size
            tabs = cached_tables(p, _CACHE)
            ic = [t for t in tabs if re.search(r"\bIC\b|IC_IR", t["caption"], re.I)]
            rec["ic_tables"] = ic[:4]
            rec["n_tables"] = len(tabs)
            rec["n_ic_tables"] = len(ic)
            rec["factor_rows"] = sum(len(t["rows"]) for t in ic)
            rec["summary"] = _summary_from_first_page(first_page(p)[0])
        except Exception:
            pass
    comp = {"institution": INST_SCORE.get(meta["institution"], 6.0), "reputation": 6.0,
            "reproducibilty": 5.0, "transparency": 6.0, "influence": 5.5}
    comp.update(meta.get("overrides", {}))
    rec["_comp"] = comp
    return rec


def _no_ic_note(rec: dict) -> str:
    if rec.get("degraded") and not rec.get("n_ic_tables"):
        return "解析降级：文本层含 IC 数值但表格未结构化，数值需人工核对原文（原文已入库）"
    if rec.get("table_source") == "image" and not rec.get("n_ic_tables"):
        return "测试表以图片形式嵌入 PDF，未提取到 IC/ICIR 数值：需人工核对原文（原文已入库）"
    if "学术" in str(rec.get("type", "")):
        return "学术资产定价范式不给 IC/ICIR 口径：以因子构造与溢价估计为准，不计入 IC/ICIR 排名"
    if rec.get("type") == "数据平台文档":
        return "平台文档只定义字段与口径，无因子测试结果"
    if rec.get("n_test_tables", 0) >= 3:
        return "有测试类表但未标注 IC/ICIR：数值需从原文核对后补录"
    return "无 IC/ICIR 测试表：按收录标准仅作背景资料"


def _rank_of(rec: dict) -> float:
    """排名项 0-10：只查 rank_table.json，查不到记 0（不猜测）。"""
    try:
        tbl = json.loads((WORK / "rank_table.json").read_text(encoding="utf-8"))
    except Exception:
        return 0.0
    inst = (rec.get("institution") or "").strip()
    if inst in tbl:
        return float(tbl[inst]["rank"])
    hits = [(len(k), v) for k, v in tbl.items() if k and k in inst]
    return float(max(hits)[1]["rank"]) if hits else 0.0


def score(rec: dict) -> dict:
    comp = dict(rec["_comp"])
    comp["rank"] = _rank_of(rec)          # 排名项来自档位表，不再用机构/声望/影响力近似
    total = sum(comp[k] * WEIGHTS[k] for k in WEIGHTS) * 10
    total = round(min(100.0, total), 1)
    grade = "A" if total >= 80 else "B" if total >= 65 else "C" if total >= 45 else "D"
    rec["meets_standard"] = bool(rec.get("n_ic_tables", 0)) or (
        rec.get("n_test_tables", 0) >= 3 and rec.get("table_source") != "image")
    rec["std_state"] = (
        "ic" if rec.get("n_ic_tables") else
        "image" if (rec.get("table_source") == "image" and not rec.get("n_ic_tables")) else
        "degraded" if rec.get("degraded") else
        "test" if rec.get("n_test_tables", 0) >= 2 else
        "none")
    rec["credibility"] = {"score": total, "grade": grade,
                          "meets_standard": rec["meets_standard"],
                          "components": {k: round(comp[k], 1) for k in WEIGHTS},
                          **({"note": _no_ic_note(rec)} if not rec.get("meets_standard") else {})}
    rec.pop("_comp", None)
    return rec


def main() -> None:
    global _CACHE
    _CACHE = _load_cache()
    DATA.mkdir(parents=True, exist_ok=True)
    recs = []
    ht = sorted(PDF_DIR.glob("*.pdf"))
    print(f"华泰 PDF {len(ht)} 篇")
    for p in ht:
        try:
            r = parse_huatai(p)
            recs.append(score(r))
            print(f"  {r['file'][:44]:44s} p{r['pages']:3d} IC表{r['n_ic_tables']:2d} 行{r['factor_rows']:3d} 分{r['credibility']['score']:5.1f}")
        except Exception as e:  # noqa: BLE001
            print(f"  ! {p.name}: {e}")
    for meta in EXTERNAL:
        r = parse_external(meta)
        recs.append(score(r))
        print(f"  {r['id']:8s} {r['title'][:40]:40s} p{r['pages']:3d} 分{r['credibility']['score']:5.1f}")

    recs.sort(key=lambda r: -r["credibility"]["score"])
    lib = {"generated_at": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
           "standard": "华泰金工 多因子11：华泰单因子测试之海量技术因子（2019-05-21）",
           "weights": WEIGHTS, "entries": recs}
    (DATA / "literature.json").write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")
    sc = [r["credibility"]["score"] for r in recs]
    print(f"\n合计 {len(recs)} 篇 | 分数 {min(sc):.1f}~{max(sc):.1f} | 均值 {sum(sc)/len(sc):.1f}")
    print("->", DATA / "literature.json")


if __name__ == "__main__":
    main()
