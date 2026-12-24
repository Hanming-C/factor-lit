# A股因子来源库 · 原文、链接与 IC/ICIR

站点：**https://hanming-c.github.io/factor-lit/**

- 来源 **128** 条；分档：符合（有 IC/ICIR 表）**20** 篇、有结果表但非 IC 口径 **4** 篇、表格为图片 **7** 篇、背景资料 **24** 篇；另有仅链接/平台定义的来源条目，由 `src/sync_sources.py` 从因子字典自动同步。
- 原文 PDF **65** 份，合计 **140.5 MB**（位于 `pdf/` 目录）
- 因子测试可核对行数 **1798** 行
- 生成时间：2026-12-24 15:11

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
python3 ~/Desktop/agentmatrix-research/scripts/lit/add_paper.py   --title "《标题》" --institution "机构" --type "卖方深度研报"   --date 2019-05-21 --authors "作者" --url <原文PDF直链> --note "要点"

# 2) 全库发布（需要 PAT：$GITHUB_PAT 或 ~/.hermes/secrets/github_pat）
python3 ~/Desktop/agentmatrix-research/scripts/lit/publish_library.py --dry-run   # 先看清单
python3 ~/Desktop/agentmatrix-research/scripts/lit/publish_library.py
```

没有 PAT 时用网页上传：`https://github.com/Hanming-C/factor-lit/upload/main`（拖 `~/Desktop/factor-lit/` 里的**内容**，不是文件夹本身）。

## 统计

按机构：华泰证券金融工程 41、The Journal of Finance 7、Journal of Financial Economics 6、西南证券金融工程 3、聚宽 JoinQuant 3、东吴证券金融工程 2、MSCI Barra 2、未核实（arXiv 无机构标注） 2、The Journal of Finance 1996 2、海通证券金工 1、中金公司 2026-12-04 1、New York University 1、申万宏源金工 1、国泰君安证券金融工程 1、University of Chicago, Booth School of Business 1、King's College London / University of Cambridge 1、CUHK & Hankuk Univ. of Foreign Studies 1、延世大学（Yonsei University）商学院 1、方正证券 2026-11-29 1、东方证券金工 1、清华大学经济管理学院 1、Boston University 1、浙商证券金工 1、申万宏源 2026-12-04 1、Humboldt-Universität zu Berlin / University of Copenhagen 1、NBER Working Paper 1、香港中文大学商学院金融系 1、西南大学学报（自然科学版） 1、Singapore Management University 1、Investment Analysts Journal 2026 1、开源证券 2026-11-30 1、Financial Economics Research 2026, 3(8)，Yuanyu Hao 1、Indian Institute of Technology Guwahati 1、浙江理工大学 / 西交利物浦大学 1、Baylor University, Hankamer School of Business 1、Central Connecticut State University / University of Hartford / University of Idaho 1、UC San Diego / CUHK / Washington University in St. Louis 1、国信证券 2026-12-06 1、NBER Working Paper 35178 1、DEIS 2026（ACM） 1、通达信 1、RQData / Quant API 1、聚宽 / 掘金 1、哈尔滨工业大学 & 中国科学技术大学，arXiv:2610.14959 v3，2026-10-15 1、华源证券金融工程 1、山东大学金融研究院 / 中国科学院大学 1、Tushare Pro 官方文档 1、华安证券 2026-12-10 1、Pacific-Basin Finance Journal 2024, vol.85 1、Pacific-Basin Finance Journal 2026, vol.97 1、arXiv:2606.12843，2026-07-20 1、WorldQuant / arXiv 1、Microsoft Qlib 1、arXiv:2611.25732，2026-11-19 1、ICIFDE 2026（Atlantis Press） 1、The Accounting Review 1、Journal of Accounting Research 1、Journal of Political Economy 1、Journal of Financial Markets 1、天风证券金融工程 2026-12-08 1、开源证券金融工程 1、天津大学学报（社会科学版）2023 年第 26 卷第 6 期 1、东方财富证券 2024-04-09 1、The Journal of Finance 1994 1、Journal of Accounting Research 2000 1、The Journal of Finance 1999 1、The Journal of Finance 2006 1、Journal of Financial Markets 1998 1、东吴证券金融工程 2026-12-03 1

按可信度分级：A 20 篇、B 38 篇、C 15 篇、D 27 篇
