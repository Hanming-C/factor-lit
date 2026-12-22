# A股因子来源库 · 原文、链接与 IC/ICIR

站点：**https://hanming-c.github.io/factor-lit/**

- 来源 **97** 条；分档：符合（有 IC/ICIR 表）**20** 篇、有结果表但非 IC 口径 **4** 篇、表格为图片 **7** 篇、背景资料 **21** 篇；另有仅链接/平台定义的来源条目，由 `src/sync_sources.py` 从因子字典自动同步。
- 原文 PDF **64** 份，合计 **139.2 MB**（位于 `pdf/` 目录）
- 因子测试可核对行数 **1798** 行
- 生成时间：2026-12-22 17:07

## 收录标准

参照 **《【华泰金工】多因子11：华泰单因子测试之海量技术因子》(2019-05-21)**：
一篇文献必须能落到「**具体因子介绍 + IC / ICIR 排名**」。只罗列因子名、或只给定性结论的文献不收录。

## 可信度加权（0–100）

五个维度各 0–10 分，加权求和 ×10：

| 维度 | 权重 | 判据 |
|---|---|---|
| 机构层级 institution | 30% | 头部券商金工 / 顶刊 / NBER / QS 世界前 100 高校 = 9–10；中型券商 / QS 101–300 = 7–8；其他 = 4–6 |
| 学术与产业声望 reputation | 25% | 被后续研报或论文沿用、有执业资质编号、进入公开因子库或教学材料 |
| 可复现性 reproducibilty | 20% | 是否给出完整 IC / ICIR / 分层 / 多空收益等可核对结果；只给定性结论 ≤4 |
| 方法透明度 transparency | 15% | 因子公式 / 数据口径 / 样本期 / 成本假设 四项各 +1.5（基准 4） |
| 影响力 influence | 10% | 被谁引用、是否形成事实标准 |

分级：**A ≥80**、**B 65–79**、**C 45–64**、**D <45**。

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

按机构：华泰证券金融工程 41、西南证券金融工程 3、东吴证券金融工程 2、未核实（arXiv 无机构标注） 2、New York University 1、清华大学经济管理学院 1、香港中文大学商学院金融系 1、Journal of Financial Economics 1、海通证券金工 1、UC San Diego / CUHK / Washington University in St. Louis 1、NBER Working Paper 1、申万宏源金工 1、Humboldt-Universität zu Berlin / University of Copenhagen 1、Boston University 1、Indian Institute of Technology Guwahati 1、东方证券金工 1、西南大学学报（自然科学版） 1、Singapore Management University 1、浙江理工大学 / 西交利物浦大学 1、国泰君安证券金融工程 1、WorldQuant / arXiv 1、ICIFDE 2026（Atlantis Press） 1、University of Chicago, Booth School of Business 1、延世大学（Yonsei University）商学院 1、King's College London / University of Cambridge 1、华源证券金融工程 1、山东大学金融研究院 / 中国科学院大学 1、Tushare Pro 官方文档 1、浙商证券金工 1、Baylor University, Hankamer School of Business 1、Central Connecticut State University / University of Hartford / University of Idaho 1、Microsoft Qlib 1、聚宽 JoinQuant 1、Pacific-Basin Finance Journal 2024, vol.85 1、Pacific-Basin Finance Journal 2026, vol.97 1、DEIS 2026（ACM） 1、Investment Analysts Journal 2026 1、CUHK & Hankuk Univ. of Foreign Studies 1、NBER Working Paper 35178 1、方正证券 2026-11-29 1、开源证券 2026-11-30 1、中金公司 2026-12-04 1、申万宏源 2026-12-04 1、国信证券 2026-12-06 1、华安证券 2026-12-10 1、通达信 1、MSCI Barra 1、RQData / Quant API 1、聚宽 / 掘金 1、arXiv:2611.25732，2026-11-19 1、哈尔滨工业大学 & 中国科学技术大学，arXiv:2610.14959 v3，2026-10-15 1、arXiv:2606.12843，2026-07-20 1、Financial Economics Research 2026, 3(8)，Yuanyu Hao 1

按可信度分级：A 20 篇、B 36 篇、C 9 篇、D 10 篇
