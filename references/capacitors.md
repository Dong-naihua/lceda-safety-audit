# 电容手册数据：MLCC 直流偏压（DC-Bias）有效容值

`#嘉立创EDA AI生态热身赛` · 供 `scripts/check_dc_bias.py` 使用

> **数据来源纪律**：本文件每个数值都标注取自哪份手册的哪个位置。分三类标记——
> - **[手册表格]** datasheet 中以表格给出的数字，最直接可靠；
> - **[手册曲线/旁证]** 从 datasheet 曲线图读取或第三方权威文章旁证，标"典型值"，非保证值；
> - **[未收录]** 未取得可靠数值，一律输出"无法判定"，**不插值、不外推、不编造**。
>
> 测量条件（村田 SimSurfing 官方说明）：25°C ±3°C、AC 1Vrms、DC 偏压施加 60 秒。实测值随公差、温度、批次变化，判定须保守。

---

## CAP-001：GRM21BR61C106KE15L（村田 Murata）

| 项 | 值 |
|---|---|
| 型号 | GRM21BR61C106KE15L |
| 厂商 | 村田制作所（Murata） |
| 规格 | 10µF ±10% / 16Vdc / X5R / 0805(2012M) |
| 温度特性 | X5R，−55～85°C，容量变化率 ±15% |
| LCSC 料号 | 见立创商城页面（szlcsc.com/p/GRM21BR61C106KE15L_1026.html），有货 |
| 手册 | Murata "GRM21BR61C106KE15# Product Search Data Sheet" |
| 手册链接 | https://www.farnell.com/datasheets/3159154.pdf （Farnell 收录版） |
| 备用链接 | https://docs.rs-online.com/ea1a/0900766b813885d2.pdf （RS 收录的 2014/11/11 版） |

### DC-Bias 有效容值表

| 直流偏压 | 容量变化率 | 有效容值 | 相对标称保持率 | 数据类型 |
|---|---|---|---|---|
| 0V | 0% | 10.0µF | 100% | [手册表格] |
| 2V | −10% | 9.0µF | 90% | [手册表格] |
| 4V | −30% | 7.0µF | 70% | [手册表格] |
| 8V | 约 −70% | 约 3.0µF | 约 30% | [手册曲线/旁证] |
| 12V | 约 −80% | 约 2.0µF | 约 20% | [手册曲线/旁证] |
| 16V（额定） | 约 −85% | 约 1.5µF | 约 15% | [手册曲线/旁证] |

**出处细节**：
- 0/2/4V 三点是 RS 收录 datasheet 第 2 页 "DC bias characteristics" 图表下的原始数据行
  （`line| DC Bias[V] | Cap. Change Rate[%] | 0|0 2|-10 4|-30`），非推算。
- 8/12/16V 三点来自同一手册曲线图的走势读取，与两篇独立旁证吻合：
  - 与非网《电容衰减厉害，为什么实际电容量总是偏小呢？》明确写"12V 直流偏置下电容量只有 2µF 多一点……16V 时约 1.5µF"
    （https://www.cirmall.com/articles/346942）；
  - ADI EngineerZone 讨论中，工程师用村田 SimSurfing 查同型号，称 9V 时约降 80%（约 2µF）
    （https://ez.analog.com/cn/amplifiers/f/q-a/121939/thread）。
- **注意**：Farnell 版曲线图的读取值可能略高于 RS 表格（部分解读给出 4V→−40%、12V→−85%），
  这里采用 RS 表格直读 + 文字旁证的保守组合；不同 datasheet 版本有差异，判定留有余量。
- 官方在线精确读数（需用户自行核对）：村田 SimSurfing https://ds.murata.com/simsurfing/index.html?lcid=zh-cn
  输入型号 → 勾选 `C-DC bias` → Save as CSV，可得任意电压点的 25°C 原始值。

### 用于审查器的数据（JSON 片段）

```json
{
  "id": "CAP-001",
  "part": "GRM21BR61C106KE15L",
  "nominal_uF": 10.0,
  "rated_V": 16,
  "dielectric": "X5R",
  "dc_bias_points": [[0,1.00],[2,0.90],[4,0.70],[8,0.30],[12,0.20],[16,0.15]],
  "point_source": {"0-4":"datasheet table", "8-16":"datasheet curve + independent cross-check"},
  "conditions": "25C, AC 1Vrms, DC applied 60s",
  "tolerance": 0.10,
  "temp_variation": 0.15
}
```

---

## CAP-002：GRM32DR61E106KA12L（村田 Murata，高压替代型号）

| 项 | 值 |
|---|---|
| 型号 | GRM32DR61E106KA12L |
| 厂商 | 村田制作所（Murata） |
| 规格 | 10µF ±10% / 25Vdc / X5R / 1210(3225M) |
| 温度 | −55～85°C |
| 来源 | RS Components 产品页 https://lt.rsdelivers.com/product/murata/grm32dr61e106ka12l/... （RS Stock No. 723-6751） |
| DC-Bias 精确点 | **[未收录]** |

**生命周期（2026-12-15 修正）**：**NRND / 停产不可再订购**。村田官网 SimSurfing 状态栏明确显示
"生産不可再訂購"，DigiKey 标 `不适用于新设计`。**本型号不得再作为推荐替代料**。
（早期据 RS 产品页判断"未见停产"是错的——分销商有页面不等于原厂在产。）

**说明**：本型号原是 CAP-001 报警后的推荐替代方向（更高耐压、更大封装 → DC-Bias 更好），
但因停产已作废。在售替代料见 `寻宝清单.md` 的"CAP-002 的替代料已更换"一节：
首选 Samsung CL32A106KAULNNE（10µF/25V/X5R/1210，DigiKey 现货 181 万个），
或村田 GRM32ER71H106KA12L（10µF/50V，立创有货）。
这些替代型号的 DC-Bias 曲线同样未收录，只能说"规格匹配且在售"，不得套用 CAP-001 曲线。

村田官方 FAQ 的定性规律仍成立：封装越大、介质层越厚，DC-Bias 保持率越好
（https://www.dianyuan.com/eestar/article-1674.html 引述村田对比数据），但只作定性提示，不给具体数值。

> 注：早期笔记里写错过料号 `GRM32ER61E106KA12L`（误把 D 写成 E），已按 RS 产品页更正为 `GRM32DR61E106KA12L`。

---

## CAP-003：X5R/X7R 通用规律（用于未收录器件的定性提示）

村田官方 FAQ 与技术文章确认的**定性**事实，可用于生成"无法判定，但需注意"的提示，不可用于数值判定：

- 高介电常数型（X5R/X7R/Y5V）有 DC-Bias 效应，施加直流电压后有效容值下降；温度补偿型（C0G/NP0）没有。
  来源：https://www.murata.com/en-eu/support/faqs/capacitor/ceramiccapacitor/char/0005
- 同一偏压下，Y5V 衰减比 X5R 更严重（村田示例：6.3V/100µF，1.8V 偏压，X5R 约降 10%，Y5V 约降 40%）。
  来源：https://article.murata.com/zh-TW/article/voltage-characteristics-of-electrostatic-capacitance
- DC-Bias 特性与公差、材质、额定耐压无关；封装越大、介质越厚，特性越好。
  来源：村田对比数据，https://www.dianyuan.com/eestar/article-1674.html

**审查器行为**：BOM 中的电容若不在 CAP-001/CAP-002 之列，输出
`无法判定：型号 X 未收录 DC-Bias 曲线，请查厂商 SimSurfing 或补充到 references/capacitors.md`，
禁止用 X5R 泛指规律估算具体容值。

---

## 本章数据可核对性清单

| 数据 | 出处 | 可在浏览器核对 |
|---|---|---|
| CAP-001 规格 10µF/16V/X5R/0805 | Farnell / RS datasheet 第 2 页 | 是 |
| CAP-001 DC-Bias 0/2/4V 点 | RS datasheet 第 2 页表格 | 是 |
| CAP-001 DC-Bias 12V/16V 旁证 | 与非网文章、ADI 社区 | 是 |
| 测量条件 25°C/1Vrms/60s | 村田 SimSurfing 测量条件 PDF 第 7–8 页 | 是 |
| CAP-002 规格 10µF/25V/X5R/1210 | RS 产品页 | 是 |
| X5R 定性衰减规律 | 村田 FAQ 0005、村田技术文章 | 是 |
