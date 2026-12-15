# 稳压器手册数据：最小输出电容要求

`#嘉立创EDA AI生态热身赛` · 供 `scripts/check_dc_bias.py` 判定"有效容值是否低于后级要求"

> 本节与 `capacitors.md` 联动：电容在直流偏压下有效容值下降，若低于后级 LDO 手册要求的最小输出电容，
> 环路稳定性无法保证。这是本项目最重要的一条跨手册推理链。

---

## REG-001：AMS1117-3.3（及全系列）

| 项 | 值 |
|---|---|
| 型号 | AMS1117-3.3（固定 3.3V）；同系列含 ADJ / 1.8 / 2.5 / 5.0 |
| 厂商（手册原厂） | Advanced Monolithic Systems (AMS，美国)——判据以其原厂 datasheet 为准 |
| 常见兼容厂 | WPM(微源)、Silkor(希尔科)、晶扬电子、JSMSEMI(杰盛微)等，参数可能有差异，立创在售多为兼容版 |
| 类型 | 1A 正向低压差线性稳压器（LDO） |
| 最大输出电流 | 1A（部分版本标 1.4A） |
| 输入电压范围 | 最高 30V |
| 封装 | SOT-223 / TO-252 / SOT-89 |
| **最小输出电容要求** | **≥10µF 钽电容**（datasheet 原文） |
| 输入旁路电容 | 10µF 钽电容（多数应用） |
| datasheet 原文 | "A minimum of 10uF tantalum capacitor is required at the output to improve the transient response and stability." |
| 出处链接 | https://datasheet.eeworld.com.cn/new_part/AMS1117-3.3V,wpm,67217167.html （WPM 版 datasheet 收录） |
| 交叉旁证 | https://m.blog.csdn.net/minghuiw/article/details/8864305 （LM1117/AMS1117 应用指南："输出电容最小值 10µF"） |

### 关键推理点（本项目核心案例）

AMS1117 手册要求输出端 **≥10µF**，而常见设计用 10µF X5R MLCC。问题：

- 若该 10µF 电容是 `CAP-001` GRM21BR61C106KE15L（16V X5R），接在 12V 网络做输入/输出滤波时，
  有效容值只剩约 2µF（12V 偏压），**远低于 10µF 要求**；
- 即便接在 3.3V 输出侧（偏压 3.3V），按 CAP-001 曲线保持率约 75–80%，有效容值约 7.5–8µF，
  **仍可能低于 10µF 要求**（叠加 ±10% 公差后更严重）；
- 结论应写："10µF X5R 在 X V 偏压下有效容值约 YµF，低于 AMS1117 手册要求的 10µF，
  建议换 22µF/相同介质、或更高耐压/更大封装型号、或按手册用钽电容"；

**注意口径**：手册要求的是"10µF **钽电容**"，MLCC 因 DC-Bias 与更高谐振频率，不能简单等价。
报告须写明"手册要求钽电容，用 MLCC 替代时还需核对 ESR 与偏压衰减"，不夸大结论。

### 供脚本使用的数据

```json
{
  "id": "REG-001",
  "part": "AMS1117-3.3",
  "min_output_cap_uF": 10.0,
  "cap_type_required": "tantalum",
  "source": "AMS1117 datasheet (WPM), EEWorld收录",
  "url": "https://datasheet.eeworld.com.cn/new_part/AMS1117-3.3V,wpm,67217167.html",
  "quote": "A minimum of 10uF tantalum capacitor is required at the output"
}
```

---

## REG-002：ME6211（微盟 MICRONE，SOT-23-5）

| 项 | 值 |
|---|---|
| 型号 | ME6211（含 3.3V / 2.8V 等固定输出版本） |
| 厂商 | 南京微盟电子（MICRONE） |
| 类型 | 高精度低功耗 LDO，500mA |
| 最小输出电容要求 | **≥1µF（陶瓷电容可用）** |
| 出处 | 立创商城商品页 datasheet：https://item.szlcsc.com/ （搜索 ME6211 系列，商品编号见商城） |
| 状态 | **[规格旁证，数值未逐字核对 datasheet 原文]** |

> 该型号用于对照：低 ESR 陶瓷电容稳定的新一代 LDO，最小输出电容远小于 AMS1117。
> 因未逐字核对 datasheet 原文，审查器若引用须标注"待核对"，不得作为硬判据。

---

## 数据可核对性清单

| 数据 | 出处 | 可在浏览器核对 |
|---|---|---|
| AMS1117 ≥10µF 钽电容（原文） | EEWorld datasheet 收录 | 是 |
| AMS1117 应用旁证 10µF | CSDN 应用指南 | 是 |
| ME6211 ≥1µF | 立创商城 datasheet | 部分（标待核对） |
