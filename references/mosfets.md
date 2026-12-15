# MOS 管手册数据：安全工作区（SOA）判定

`#嘉立创EDA AI生态热身赛` · 供 `scripts/check_soa.py` 使用

> **数据来源纪律**：优先用厂商官网 datasheet 的绝对最大额定值与热参数；SOA 曲线的**图形边界数值**
> 若无法从文本解析（曲线是图片），一律标 **[曲线未数字化]**，判定脚本只用可核对的
> **电压/电流/功率额定值 + 结温降额**做保守判定，不编造曲线拐点坐标。

---

## MOS-001：AO3400A（AOS / 友台 UMW，SOT-23）

| 项 | 值 | 出处 |
|---|---|---|
| 型号 | AO3400A（科信同款标 KO3400A） | 捷配数据手册 https://pdf.jiepei.com/ao3400a(ko3400a)-48739231.html |
| 厂商（手册原厂） | AOS 万代半导体（Alpha & Omega，美国） | AOS 官网 https://aosmd.com/products/mosfets/low-voltage-mosfets-12v-30v/ao3400a |
| 立创在售版本 | UMW(友台) 兼容版 C347475，**非 AOS 原厂** | 立创 https://item.szlcsc.com/324135.html |
| 类型 | N 沟道，逻辑电平 | — |
| VDS | 30 V | datasheet 绝对最大额定值 |
| VGS | ±12 V | 同上 |
| ID @25°C | 5.7 A (VGS=10V) / 4.7 A (TA=70°C) | 同上 |
| IDM（脉冲） | 30 A | 同上 |
| PD @25°C | 1.4 W (t≤10s)；TA=70°C 时 0.9 W | 同上 |
| RthJA | 125 °C/W（稳态） | 同上 |
| RthJL | 80 °C/W | 同上 |
| Tj | 150 °C | 同上 |
| RDS(on) | <26.5mΩ@10V / <32mΩ@4.5V / <48mΩ@2.5V | 同上 |
| SOA 曲线边界 | **[曲线未数字化]** | datasheet 第 4 页有 SOA 图，文本无法解析坐标 |

**审查器可用的保守判定**（详见 `check_soa.py` 策略）：
- 稳态：VDS > 30V → 越界；ID > 5.7A → 越界；P = VDS×ID > 1.4W → 越界；
- 高温降额：TA=70°C 时 PD 降到 0.9W，若工作在此温度按 0.9W 判；
- 脉冲：IDM 30A 仅适用于 t≤10s 短脉冲，不能在稳态判定中引用。

---

## MOS-002：IRLZ44N（英飞凌 Infineon，TO-220）

| 项 | 值 | 出处 |
|---|---|---|
| 型号 | IRLZ44N（推荐 OPN: IRLZ44NPBF） | 英飞凌官网 https://www.infineon.com/cms/cn/product/power/mosfet/n-channel/irlz44n/ |
| 厂商 | Infineon Technologies（原 IR） | 同上 |
| 类型 | N 沟道功率 MOS，逻辑电平，"Planar cell structure for wide SOA" | 同上 |
| VDS | 55 V | 同上 |
| VGS | ±16 V | 同上 |
| ID @25°C | 47 A | 同上 |
| IDM（脉冲） | 188 A（t≤10ms，第三方 datasheet 汇编） | https://fr.ovaga.com/blog/transistor/irlz44n-mosfet-datasheet-circuit-equivalent-pinout |
| Ptot @25°C | 83 W | 英飞凌官网 |
| RthJC | 1.8 K/W | 英飞凌官网 |
| Tj max | 175 °C | 英飞凌官网 |
| RDS(on) | max 22mΩ@10V / 35mΩ@4.5V | 英飞凌官网 |
| VGS(th) | 1–2V（typ 1.5V） | 英飞凌官网 |
| SOA 曲线边界 | **[曲线未数字化]** | datasheet 有典型 SOA 图，厂商官网未给文本坐标 |

**注意额定值冲突**：部分第三方页面给 Ptot=150W、Tj=175℃、VGS(th)=2–4V，与英飞凌官网的 83W / 1–2V 不符。
**以厂商官网为准**，第三方页面仅作 IDM 旁证。这也说明手册数据必须标注来源与版本。

**审查器可用保守判定**：VDS>55V / ID>47A / P=VDS×ID>83W → 越界；
TO-220 的 RthJC 1.8K/W 可用于估算温升 ΔT=P×RthJC（忽略散热器时为保守上界）。

---

## SOA 三类越界的定义（供报告用语统一）

| 类型 | 判据（静态推理，非波形仿真） | 报告措辞 |
|---|---|---|
| 稳态功率越界 | VDS×ID > PD(降额后)，且持续时间按稳态处理 | "稳态功耗超出额定 PD，需加散热或降额" |
| 脉冲峰值越界 | 峰值电流/电压超过 IDM/VDS 额定 | "瞬态峰值超出绝对最大额定" |
| 二次击穿区 | **[本工具不判定]** 需真实 SOA 曲线与脉冲宽度，静态推理无法覆盖 | "无法判定：需查 datasheet SOA 曲线确认是否进入二次击穿区" |

> 能力边界重申：本工具不做 SPICE 瞬态仿真，SOA 判定只用可核对的额定值与热参数做保守筛查。
> 报告必须写明"静态推理结论，需查手册 SOA 曲线/实测确认"，不得声称已复现二次击穿故障。

---

## 数据可核对性清单

| 数据 | 出处 | 可在浏览器核对 |
|---|---|---|
| AO3400A VDS/ID/PD/Rth | 捷配 datasheet + 立创商城 | 是 |
| IRLZ44N VDS/ID/Ptot/RthJC/Tj | 英飞凌官网产品页 | 是 |
| IRLZ44N IDM 188A | Ovaga datasheet 汇编 | 是（旁证，非官网） |
| SOA 曲线精确拐点 | 未取得文本坐标 | 否 → 工具不编造 |
