# case-3-dc-bias：跨手册推理隐患案例

## 它解决什么真实问题

学生画一块 12V 转 3.3V 的电源，输出滤波用了一颗常见的 10µF X5R 电容（GRM21BR61C106KE15L）。
原理图 ERC 全过、板子能打出来，但上电后 MCU 间歇重启。原因是：

- 这颗电容标称 10µF，但 X5R 介质在 3.3V 直流偏压下容值只剩约 77%（≈7.7µF）；
- 后级 AMS1117-3.3 手册明确要求输出 ≥10µF 以保证环路稳定；
- 7.7µF < 10µF → 环路不稳 → 间歇死机。

三份资料必须**联合**才推得出这个结论：网表（电容接在哪、后级是谁）+
电容手册（偏压曲线）+ 稳压器手册（最小电容要求）。单看任何一份都不知道。

## 本案例验证的三件事

| 电容 | 型号 | 引擎判定 | 意义 |
|---|---|---|---|
| C5 | GRM21BR61C106KE15L (10µF X5R) | **FAIL**：7.7µF < 10µF | 跨手册命中真隐患 |
| C6 | CC0603KRX7R9BB104 (100nF X7R) | 无法判定 | 型号未收录 → 不猜不外推 |
| C7 | C0402C0G1C200G (20pF C0G) | PASS | 无 DC-Bias 效应 → 不误报 |

即同时证明：**查得准 + 不误报 + 不编造**。

## 复现

```shell
python tests/run_all.py
# 期望: case-1-clean fail=0, case-3-dc-bias fail=1, 总判定 ALL PASS
```

产物：`findings.json`（结构化判定）、`report.md`（根因/修复/验证人读报告）、
`../run_all_result.json`（双案例汇总证据）。

## 数据来源

- CAP-001 偏压曲线：`references/capacitors.md`（0/2/4V 手册表格直读；8/12/16V 曲线+旁证）
- REG-001 最小输出电容：`references/regulators.md`（datasheet 原文 "minimum of 10uF tantalum"）
- 机器可读版：`references/data.json`
