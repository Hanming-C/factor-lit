#!/usr/bin/env python3
"""Render the factor literature library site (single-file HTML) + collect original PDFs.

Reads  ~/Desktop/factor-lit/data/literature.json
Writes ~/Desktop/factor-lit/index.html
       ~/Desktop/factor-lit/<normalized>.pdf   (flat, because GitHub's web upload
                                                flattens folders anyway)

The page embeds all metadata as JSON and does search / filter / sort client-side.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

WORK = Path.home() / "Desktop" / "factor-lit"
DATA = WORK / "data"
RAW = WORK / "raw"
EXT = RAW / "external"
PDF = WORK / "pdf"   # 发布用目录：站内链接指向这里


def norm_name(name: str) -> str:
    n = name.replace("【华泰金工】", "华泰金工_")
    n = n.replace("：", "-").replace(":", "-").replace("/", "-")
    n = re.sub(r"\s+", "", n)
    return n


def collect_pdfs(lib: dict) -> dict:
    """Copy every PDF to the bundle root under a normalized name; return rename map."""
    mapping = {}
    for e in lib["entries"]:
        f = e.get("file")
        if not f:
            continue
        src = (EXT / f) if (EXT / f).exists() else (RAW / f)
        dst_name = "pdf/" + norm_name(f)
        if not src.exists():
            # 手工补进来的 PDF 直接放在 pdf/ 里：保留它，不要判成缺失
            if (WORK / dst_name).exists():
                mapping[f] = dst_name
                e["file_published"] = dst_name
                continue
            e["file_published"] = None
            continue
        (WORK / "pdf").mkdir(exist_ok=True)
        shutil.copy2(src, WORK / dst_name)
        mapping[f] = dst_name
        e["file_published"] = dst_name
    return mapping


HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>A股因子来源库 · 原文、链接与 IC/ICIR</title>
<style>
 :root{--fg:#0f172a;--mut:#64748b;--bd:#e2e8f0;--card:#f8fafc;--acc:#4f46e5;--bg:#fff}
 *{box-sizing:border-box}
 body{margin:0;padding:22px 26px 60px;font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;color:var(--fg);background:var(--bg)}
 h1{font-size:21px;margin:0 0 4px} .sub{color:var(--mut);font-size:12.5px;margin-bottom:14px}
 a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
 .bar{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;align-items:center}
 input,select{font:inherit;font-size:13px;padding:6px 9px;border:1px solid var(--bd);border-radius:6px;background:#fff;color:var(--fg)}
 input#q{min-width:280px}
 .chip{display:inline-block;background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:2px 10px;font-size:12px;color:var(--mut)}
 .chip b{color:var(--fg)}
 .tablewrap{overflow-x:auto;border:1px solid var(--bd);border-radius:8px}
 table{border-collapse:collapse;width:100%;font-size:12.5px}
 th,td{padding:7px 9px;border-bottom:1px solid var(--bd);text-align:left;vertical-align:top}
 th{background:var(--card);font-weight:600;position:sticky;top:0;cursor:pointer;white-space:nowrap;font-size:12px}
 tbody tr.exp:hover{background:#f1f5f9;cursor:pointer}
 td.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
 .mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
 .grade{display:inline-block;min-width:20px;text-align:center;border-radius:4px;padding:1px 5px;font-weight:700;font-size:11px}
 .gA{background:#dcfce7;color:#166534}.gB{background:#dbeafe;color:#1e40af}
 .gC{background:#fef3c7;color:#92400e}.gD{background:#fee2e2;color:#991b1b}
 .score{font-variant-numeric:tabular-nums;font-weight:600}
 tr.detail td{background:#fcfcfd;padding:12px 14px}
 dl{display:grid;grid-template-columns:96px 1fr;gap:4px 12px;margin:0;font-size:12.5px}
 dt{color:var(--mut)} dd{margin:0}
 .mini{border-collapse:collapse;width:100%;font-size:11.5px;margin-top:6px}
 .mini th,.mini td{border:1px solid var(--bd);padding:3px 6px;text-align:right}
 .mini th:first-child,.mini td:first-child{text-align:left}
 .rule{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:10px 12px;margin-bottom:14px;font-size:12.5px;color:#334155}
 .rule b{color:var(--fg)}
 .std{display:inline-block;border-radius:3px;padding:0 5px;font-size:10.5px}
 .std.ok{background:#dcfce7;color:#166534} .std.bg{background:#f1f5f9;color:#64748b}
 .std.part{background:#dbeafe;color:#1e40af} .std.img{background:#ffedd5;color:#9a3412}
 .std.warn{background:#fef3c7;color:#92400e}
 .empty{padding:28px;text-align:center;color:var(--mut)}
</style></head><body>
<h1>A股因子来源库 · 原文、链接与 IC/ICIR</h1>
<div class="sub" id="sub"></div>
<div style="margin:-6px 0 10px;font-size:12.5px">相关站点：<a href="https://hanming-c.github.io/factor-catalog/" target="_blank" rel="noopener">A股中低频因子库 · 因子目录（含原文出处）↗</a></div>
<div class="rule" id="rule"></div>
<div class="bar">
  <input id="q" placeholder="搜索标题 / 机构 / 作者 / 系列 / 因子名…">
  <select id="finst"><option value="">全部机构</option></select>
  <select id="ftype"><option value="">全部类型</option></select>
  <select id="fser"><option value="">全部系列</option></select>
  <label class="chip"><input type="checkbox" id="fic"> 仅看有 IC/ICIR 表</label>
  <span id="cnt"></span>
</div>
<div id="wrap"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const E=D.entries;
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function fmt(v,n){ if(v===null||v===undefined||v==='')return '—';
  const x=Number(v); return isNaN(x)? esc(v) : (Math.abs(x)<1? x.toFixed(n??4): x.toFixed(n??3)); }
function stdBadge(e){
  const st=e.std_state||'none';
  const m={ic:['✅','已符合：有 IC/ICIR 表'],test:['🟦','有结果表（非 IC 口径）'],image:['🟧','表格为图片'],
           degraded:['🟨','解析降级'],none:['⬜','背景资料'],link:['🔗','来源收录（仅链接/平台）']};
  const v=m[st]||m.none;
  return `<span title="${esc(v[1])}">${v[0]} ${esc(v[1])}</span>`;
}
let sortKey='score', sortDir=-1;

function initFilters(){
  const uniq=k=>[...new Set(E.map(e=>e[k]).filter(Boolean))].sort();
  const put=(id,arr)=>{const s=document.getElementById(id);
    arr.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;s.appendChild(o);});};
  put('finst',uniq('institution')); put('ftype',uniq('type')); put('fser',uniq('series'));
}
function rows(){
  const q=document.getElementById('q').value.trim().toLowerCase();
  const fi=document.getElementById('finst').value, ft=document.getElementById('ftype').value,
        fs=document.getElementById('fser').value, fic=document.getElementById('fic').checked;
  let r=E.filter(e=>{
    if(fi&&e.institution!==fi)return false;
    if(ft&&e.type!==ft)return false;
    if(fs&&e.series!==fs)return false;
    if(fic&&!(e.n_ic_tables>0))return false;
    if(q){const hay=[e.title,e.institution,e.series,(e.authors||[]).join(' '),
        (e.ic_tables||[]).map(t=>t.rows.map(x=>x.name).join(' ')).join(' ')]
        .join(' ').toLowerCase();
      if(!hay.includes(q))return false;}
    return true;
  });
  const k=sortKey;
  r.sort((a,b)=>{
    let x,y;
    if(k==='score'){const sa=a.credibility&&a.credibility.score, sb=b.credibility&&b.credibility.score;x=(sa==null?-1:sa);y=(sb==null?-1:sb);}
    else if(k==='date'){x=a.date||'';y=b.date||'';}
    else if(k==='factors'){x=a.factor_rows||0;y=b.factor_rows||0;}
    else if(k==='pages'){x=a.pages||0;y=b.pages||0;}
    else {x=String(a[k]||'');y=String(b[k]||'');}
    if(x<y)return -sortDir; if(x>y)return sortDir; return 0;
  });
  return r;
}
function render(){
  const r=rows();
  const nIC=E.filter(e=>e.n_ic_tables>0).length, nICIR=E.filter(e=>e.n_icir_tables>0).length;
  const nStd=E.filter(e=>e.std_state==='ic').length;
  const nTest=E.filter(e=>e.std_state==='test').length, nImg=E.filter(e=>e.std_state==='image').length,
        nDeg=E.filter(e=>e.std_state==='degraded').length;
  document.getElementById('sub').innerHTML=
    `共 <b>${E.length}</b> 篇文献 · 含 IC 测试表 <b>${nIC}</b> 篇 · 含 IC/ICIR 表 <b>${nICIR}</b> 篇 · 符合收录标准（有 IC/ICIR 表）<b>${nStd}</b> 篇 · 仅有结果表（非 IC 口径）<b>${nTest}</b> 篇 · 表格为图片 <b>${nImg}</b> 篇 · 解析降级 <b>${nDeg}</b> 篇 · 仅有链接/平台定义 <b>${E.filter(e=>e.std_state==='link').length}</b> 条 · 原始 PDF 可直接打开 · 生成于 ${esc(D.generated_at)}`;
  const w=D.weights, pc=k=>Math.round(w[k]*100);
  document.getElementById('rule').innerHTML=
    `<b>可信度加权</b>（满分 100）= 机构层级 ${pc('institution')}% + 学术/产业声望 ${pc('reputation')}% + `+
    `可复现性 ${pc('reproducibilty')}% + 方法透明度 ${pc('transparency')}% + 影响力 ${pc('influence')}%。`+
    `　评分标准参照：<b>${esc(D.standard)}</b>——要求给出因子介绍与 IC / ICIR 排名，而非仅罗列因子。 `+
    `点任意一行展开因子测试结果与评分明细。`;
  document.getElementById('cnt').innerHTML=`<span class="chip">显示 <b>${r.length}</b> 篇</span>`;
  if(!r.length){document.getElementById('wrap').innerHTML='<div class="empty">没有匹配的文献。</div>';return;}
  let h=`<div class="tablewrap"><table><thead><tr>
    <th style="width:32%">文献标题 / 系列</th><th onclick="ss('institution')">机构</th>
    <th onclick="ss('date')">日期</th><th onclick="ss('type')">类型</th>
    <th onclick="ss('pages')" style="text-align:right">页数</th>
    <th onclick="ss('factors')" style="text-align:right">因子行</th>
    <th>IC / ICIR</th><th>标准</th>
    <th onclick="ss('score')" style="text-align:right">可信度 ↕</th>
    <th>原文</th></tr></thead><tbody>`;
  r.forEach((e,i)=>{
    const g=e.credibility.grade, tab=e.ic_tables&&e.ic_tables[0];
    const icinfo = e.n_ic_tables
      ? `<span class="mono">IC 表 ${e.n_ic_tables}</span>${e.n_icir_tables?` · <span class="mono">IC/ICIR ${e.n_icir_tables}</span>`:''}`
      : '<span style="color:#94a3b8">无</span>';
    h+=`<tr class="exp" onclick="tog(${i})">
      <td><b>${esc(e.title)}</b>${e.series?`<div style="color:#64748b;font-size:11.5px">${esc(e.series)}</div>`:''}</td>
      <td class="mono" style="font-size:11.5px">${esc(e.institution)}</td>
      <td class="num">${esc(e.date||'—')}</td>
      <td style="font-size:11.5px">${esc(e.type)}${e.n_factors?`<div style="color:#64748b;font-size:11px">引用 ${e.n_factors} 条因子</div>`:''}${e.link_status?`<div style="color:#94a3b8;font-size:10.5px">${esc(e.link_status)}</div>`:''}</td>
      <td class="num">${e.pages||'—'}</td>
      <td class="num">${e.factor_rows||0}</td>
      <td style="font-size:11.5px">${icinfo}</td>
      <td style="font-size:11.5px">${stdBadge(e)}</td>
      <td class="num"><span class="grade g${g}">${g}</span> <span class="score">${e.credibility.score==null?'—':e.credibility.score.toFixed(1)}</span></td>
      <td>${e.file_published? `<a href="${encodeURI(e.file_published)}" download onclick="event.stopPropagation()">PDF</a>`:'—'}</td></tr>`;
    const comp=(e.credibility&&e.credibility.components)||{};
    const compTxt=Object.keys(comp).map(k=>`${({institution:'机构',reputation:'声望',reproducibilty:'可复现',transparency:'透明度',influence:'影响力'})[k]} ${comp[k]}`).join(' · ');
    let tabs='';
    (e.ic_tables||[]).slice(0,3).forEach(t=>{
      tabs+=`<div style="margin-top:8px"><b style="font-size:11.5px">p${t.page} · ${esc(t.caption)}</b>
        <table class="mini"><tbody>`;
      t.rows.slice(0,12).forEach(rw=>{
        tabs+=`<tr><td class="mono">${esc(rw.name)}</td>`+rw.values.map(v=>`<td class="mono">${esc(v)}</td>`).join('')+`</tr>`;
      });
      tabs+=`</tbody></table>${t.rows.length>12?`<div style="font-size:11px;color:#94a3b8">仅显示前 12 行，共 ${t.rows.length} 行，完整表见原文 p${t.page}</div>`:''}</div>`;
    });
    h+=`<tr class="detail" id="d${i}" style="display:none"><td colspan="10"><dl>
      <dt>系列/编号</dt><dd>${esc(e.series||'—')}</dd>
      <dt>作者/机构</dt><dd>${esc((e.authors||[]).join('、')||'—')}　·　${esc(e.institution)}</dd>
      <dt>发布日期</dt><dd>${esc(e.date||'—')}</dd>
      <dt>收录标准</dt><dd>${({ic:'✅ 符合：含 IC / ICIR 测试表',test:'🟦 有结果表但非 IC/ICIR 口径（分层/回测/回归类）',image:'🟧 测试表以图片形式嵌入 PDF，数值需人工核对原文',degraded:'🟨 解析降级：文本层含 IC 数值但未能结构化',none:'⬜ 背景资料：无因子测试表',link:'🔗 来源收录：因子库引用，只有链接或平台定义（无全文）'})[e.std_state||'none']}</dd>
      <dt>可信度</dt><dd><span class="grade g${g}">${g}</span> <b>${e.credibility.score==null?'—':e.credibility.score.toFixed(1)}</b> / 100　（${compTxt}）</dd>
      <dt>内容介绍</dt><dd>${esc(e.summary||'—')}</dd>
      <dt>文献定位</dt><dd>${esc(e.factor_note||'—')}</dd>
      <dt>可核对结果</dt><dd>因子测试行数 ${e.factor_rows||0}；IC 表 ${e.n_ic_tables||0} 个；IC/ICIR 表 ${e.n_icir_tables||0} 个；总表 ${e.n_tables||0} 个</dd>
      <dt>原文</dt><dd>${e.file_published?`<a href="${encodeURI(e.file_published)}" download>下载 PDF（${(e.size/1024/1024).toFixed(2)} MB ${e.pages||''} 页）</a>`:'（PDF 待补）'}
         ${e.url?`· <a href="${esc(e.url)}" target="_blank" rel="noopener">来源链接</a>`:''}</dd>
      ${tabs?`<dt>IC/ICIR 表</dt><dd>${tabs}</dd>`:''}
    </dl></td></tr>`;
  });
  document.getElementById('wrap').innerHTML=h+'</tbody></table></div>';
}
function tog(i){const d=document.getElementById('d'+i);d.style.display=d.style.display==='none'?'table-row':'none';}
function ss(k){sortKey=k;sortDir=-sortDir;render();}
initFilters();
['q','finst','ftype','fser','fic'].forEach(id=>{
  const el=document.getElementById(id);
  el.addEventListener(id==='q'?'input':'change',render);
});
render();
</script></body></html>
"""


README_T = """# A股因子来源库 · 原文、链接与 IC/ICIR

站点：**https://hanming-c.github.io/factor-lit/**

- 来源 **{n}** 条；分档：符合（有 IC/ICIR 表）**{nic}** 篇、有结果表但非 IC 口径 **{ntest}** 篇、表格为图片 **{nimg}** 篇、背景资料 **{nbg}** 篇；另有仅链接/平台定义的来源条目，由 `src/sync_sources.py` 从因子字典自动同步。
- 原文 PDF **{npdf}** 份，合计 **{mb:.1f} MB**（位于 `pdf/` 目录）
- 因子测试可核对行数 **{rows}** 行
- 生成时间：{gen}

## 收录标准

参照 **《【华泰金工】多因子11：华泰单因子测试之海量技术因子》(2019-05-21)**：
一篇文献必须能落到「**具体因子介绍 + IC / ICIR 排名**」。只罗列因子名、或只给定性结论的文献不收录。

## 可信度加权（0–100）

**只有两个维度**，各 0–10 分，`总分 = 10 ×（可复现性 60% + 排名项 40%）`：

| 维度 | 权重 | 判据 |
|---|---|---|
| 可复现性 reproducibilty | **60%** | 六项清单逐条判定「原文里写了没有」：公式/构造 +2、数据口径 +1.5、样本期 +1.5、IC/ICIR +3（仅正文披露记 +1.5）、分层/多空 +1、交易成本 +1；每项判定都存证据片段 |
| 排名项 rank | **40%** | 查 `data/rank_table.json`：券商取新财富最佳分析师·金融工程前五，高校按 QS 区间，期刊按档位；**查不到记 0**（不猜） |

封顶：无 IC/ICIR → 等级最高 **B**；无原文 PDF → 可复现性按上限 **6 分**。
分级：**A ≥80**、**B 65–79**、**C 45–64**、**D <45**。
实现：`src/score_two_dims.py`（每条的 `credibility.repro_items` 里能查到六项得分与证据）。

## 目录结构

```
index.html          # 站点首页（数据内嵌，无外部依赖）
pdf/                # 全部原始文献（规范命名，站内链接指向这里）
literature.json     # 条目元数据（评分、因子表、sha256）
README.md
```

## 更新方式

```bash
# 1) 新增一篇（下载原文 / 去重 / 抓 IC 表 / 打分 / 重建站点）
python3 ~/Desktop/agentmatrix-research/scripts/lit/add_paper.py \
  --title "《标题》" --institution "机构" --type "卖方深度研报" \
  --date 2019-05-21 --authors "作者" --url <原文PDF直链> --note "要点"

# 2) 全库发布（需要 PAT：$GITHUB_PAT 或 ~/.hermes/secrets/github_pat）
python3 ~/Desktop/agentmatrix-research/scripts/lit/publish_library.py --dry-run   # 先看清单
python3 ~/Desktop/agentmatrix-research/scripts/lit/publish_library.py
```

没有 PAT 时用网页上传：`https://github.com/Hanming-C/factor-lit/upload/main`（拖 `~/Desktop/factor-lit/` 里的**内容**，不是文件夹本身）。

## 统计

按机构：{byinst}

按可信度分级：{bygrade}
"""


def write_readme(lib: dict) -> Path:
    from collections import Counter
    E = lib["entries"]
    w = lib["weights"]
    byi = Counter(e["institution"] for e in E)
    byg = Counter(e["credibility"]["grade"] for e in E)
    txt = README_T.format(
        n=len(E), nic=sum(1 for e in E if e["std_state"] == "ic"),
        nicir=sum(1 for e in E if e["n_icir_tables"]),
        ntest=sum(1 for e in E if e["std_state"] == "test"),
        nimg=sum(1 for e in E if e["std_state"] == "image"),
        nbg=sum(1 for e in E if e["std_state"] == "none"),
        npdf=sum(1 for e in E if e.get("file_published")),
        mb=sum((e.get("size") or 0) for e in E) / 1024 / 1024,
        rows=sum(e.get("factor_rows", 0) for e in E),
        gen=lib["generated_at"],
        w0=round(w["institution"] * 100), w1=round(w["reputation"] * 100),
        w2=round(w["reproducibilty"] * 100), w3=round(w["transparency"] * 100),
        w4=round(w["influence"] * 100),
        byinst="、".join(f"{k} {v}" for k, v in byi.most_common()),
        bygrade="、".join(f"{k} {byg[k]} 篇" for k in ("A", "B", "C", "D") if byg[k]),
    )
    p = WORK / "README.md"
    p.write_text(txt, encoding="utf-8")
    return p


def _as_list(v):
    """把历史上存成字符串的 list 字段（authors / ic_tables）还原成真正的列表。"""
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.strip().startswith("["):
        try:
            import ast
            x = ast.literal_eval(v)
            return x if isinstance(x, list) else []
        except Exception:
            return []
    return []


def _normalize(lib: dict) -> None:
    for e in lib.get("entries", []):
        e["authors"] = _as_list(e.get("authors"))
        e["ic_tables"] = _as_list(e.get("ic_tables"))
        if not isinstance(e.get("credibility"), dict):
            e["credibility"] = {"score": None, "grade": "—", "components": {}}
        e["n_factors"] = e.get("n_factors") or 0


def main() -> None:
    lib = json.loads((DATA / "literature.json").read_text(encoding="utf-8"))
    _normalize(lib)
    mapping = collect_pdfs(lib)
    lib["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    (DATA / "literature_bundle.json").write_text(
        json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")
    # keep the canonical metadata file in sync (file_published must survive rebuilds)
    blob = json.dumps(lib, ensure_ascii=False, indent=1)
    (DATA / "literature.json").write_text(blob, encoding="utf-8")
    (WORK / "literature.json").write_text(blob, encoding="utf-8")   # 发布到 GitHub 的副本
    html = HTML.replace("__DATA__", json.dumps(lib, ensure_ascii=False))
    (WORK / "index.html").write_text(html, encoding="utf-8")
    n_pdf = len(list((WORK / "pdf").glob("*.pdf")))
    write_readme(lib)
    print(json.dumps({"html": str(WORK / "index.html"), "readme": str(WORK / "README.md"), "kb": round(len(html) / 1024),
                      "entries": len(lib["entries"]), "pdfs": n_pdf,
                      "renamed": len(mapping)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
