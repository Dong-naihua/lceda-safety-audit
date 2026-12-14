# case-1-clean：正常场景（验证无误报）

`#嘉立创EDA AI生态热身赛` · 对应目标 **G1**（从 `.eprj3` 经 CLI 导出网表与 BOM，全程可复现）

> 本目录存放**真实导出产物与回执**，不是手写假数据。所有文件复制自 `E:/dnh/04-Practice/stm32f103-min/`（2026-12-14 实测）。

---

## 一、输入工程

| 项 | 值 |
|---|---|
| 工程名 | `stm32f103-min`（STM32F103C8T6 最小系统） |
| UUID | `6b9e04ae2cb07d69d947ce13d78f1e083bd100e7f5699059b8cded3ce25e504d` |
| 工程文件 | `C:\Users\lily\Documents\LCEDA-Pro\projects\stm32f103-min\stm32f103-min.eprj3` |
| 器件 | 9 颗真实料号（U1 STM32F103C8T6 / Y1 8MHz / C×4 / R×2 / D1 LED） |
| DRC | 0 违规（见 `evidence/` 说明） |

---

## 二、目录内容

```
case-1-clean/
├── README.md                  本说明
├── export_project.js          实际跑通的导出脚本（网表+BOM，文本先 .text() 再包 Blob）
├── fixtures/
│   ├── stm32f103min-SCH_NET.net   真实网表 8803 B（含 VCC/GND/OSC/NRST/LED 网络）
│   └── stm32f103min-BOM.csv       真实 BOM 604 B（9 颗器件、LCSC 料号齐全）
└── evidence/
    ├── step1_result.json       打开工程：ok:true，返回工程 UUID
    ├── step7c_result.json      PCB 态导出：Gerber/坐标/BOM.xlsx 均 saved:true
    ├── step7e_result.json      原理图态导出：网表 8803B / BOM 604B 均 saved:true
    └── troubleshooting/
        └── step5b_result.json  踩坑回执（见第四节，勿当作成功证据）
```

---

## 三、回执怎么读（关键，避免误判）

| 回执 | 结论 | 证据字段 |
|---|---|---|
| `step1_result.json` | 工程成功打开 | `ok:true`，`value.uuid` 与输入工程一致 |
| `step7c_result.json` | **PCB 态**制造文件导出成功 | `gerber/pnp/bom_xlsx` 均 `saved:true`（19438/3826/7262 B） |
| `step7e_result.json` | **原理图态**网表与 BOM 导出成功 | `netlist.saved:true, bytes:8803`；`bom_csv.saved:true, bytes:604` |

> 注意 `step7c` 里的 `netlist/bom_csv` 是 `error`——那是**在 PCB 页面活动状态下调用原理图 API** 的预期失败，正好印证"必须在原理图页导出"这条规则；同一次运行里 Gerber/坐标/BOM.xlsx 是成功的。`step7e` 切回原理图页后才拿到网表与 BOM。两份回执合起来是完整的证据链，不要只看单份。

---

## 四、踩坑记录（失败回执的价值）

`evidence/troubleshooting/step5b_result.json` 等失败回执刻意保留，用于证明这些坑是实测踩出来的、不是编的：

1. 网表/BOM 必须在**原理图页面活动状态**导出，PCB 态下 `sch_ManufactureData.get*File()` 返回 undefined 或只出 20 字节空文件（`PROTEL NETLIST 2.0\r\n`）；
2. `saveFileToFileSystem(目录URI, file)` 必须给第三参数 `fileName`，目录不存在或不传都返回 `false`；
3. 文本类 File 直接存会触发 `readAsDataURL` 类型错误，须先 `.text()` 再 `new Blob([txt])`；
4. `dmt_Project.save()` 不存在，用 `sch_Document.save()` / `pcb_Document.save()`；
5. 密脚连线用 `sch_SourcePrimitiveAttribute.addNetLabel` 比画线可靠，DRC 才过得去。

---

## 五、复现步骤

```shell
# 1) 打开工程（本机命令名是 lceda-pro，不是文档里的 easyeda-pro）
lceda-pro open --path "C:/Users/lily/Documents/LCEDA-Pro/projects/stm32f103-min/stm32f103-min.eprj3"

# 2) 导出网表与 BOM
lceda-pro invoke --session <sessionId> --code-file tests/case-1-clean/export_project.js --timeout 120000

# 3) 关闭会话
lceda-pro session close --session <sessionId> --destroy true
```

期望：磁盘产物与本目录 `fixtures/` 中的文件字节数一致（网表 8803 B、BOM 604 B），回执字段与 `evidence/step7e_result.json` 一致。

---

## 六、与后续检查器的关系

本案例是**正常场景**，期望审查器报 0 隐患（`findings=0`、`false_positive_rate=0`）。
审查器完成后，用同一份网表/BOM 跑 `scripts/report.py`，把输出追加到本目录，即形成"合规工程无误报"的完整证据。
