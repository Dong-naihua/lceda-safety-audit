# 电气安全裕量审查 Agent：跨手册推理揪出烧板隐患

> 面向自己画板、但没有做电源完整性审查条件的工程师与学生。ERC 能查语法错，查不出电气正确性——本工具从嘉立创 EDA 工程导出网表与 BOM，结合器件手册的电气参数做联合推理，专门揪出那些**能编译、能打板、但上电就烧或间歇死机**的隐藏隐患，并给出带手册出处的修复建议。

`#嘉立创EDA AI生态热身赛`

赛道：**AI Agent 赛道**（对应官方灵感第 9 项"跨手册深度语义与电气安全裕量审查 Agent"的窄域版）

---

## 1. 立项目标

**用户与痛点**：原理图的 ERC（电气规则检查）只查语法——网络名重复、引脚悬空、电源符号冲突。它查不出"这颗 10μF 电容在 12V 偏压下实际只剩 3μF，导致 LDO 环路不稳 oscillate"、"6V 耐压电容被接到 12V 网络"、"MOS 开关瞬间的功率越出 SOA 安全区"。这些错误能顺利通过 ERC、板子能打出来，上电后轻则间歇死机、重则冒烟烧芯片。小团队和学生没有电源完整性工程师，也没有昂贵的仿真工具，只能靠经验。

**目标**：把散在网表和多份器件手册里的参数关联起来做联合推理，输出 ERC 查不出的隐患清单，每条附手册出处与可执行的修复建议，并用注入隐患的评测集证明查得全、判得准。

### 五条可验收目标

| #  | 目标                                             | 证据                                                       | 状态 |
| -- | ---------------------------------------------- | -------------------------------------------------------- | -- |
| G1 | 从 `.eprj3` 经 CLI 导出网表与 BOM，全程可复现               | `tests/case-1-clean/` 的导出命令与 JSON 回执                     | 待填 |
| G2 | 跨电压域直连检出：耐压不足器件接入高压网络，报出器件位号、耐压值、实际网络电压        | `tests/case-2-voltage-soa/` 报告片段 + commit 链接             | 待填 |
| G3 | 电容 DC-Bias 有效容值检出：算出偏压下的实际容值，低于后级要求则报警，附手册曲线出处 | `tests/case-3-dc-bias/` 报告 + `references/capacitors.md`  | **已跑通**：`tests/run_all.py` 双案例 ALL PASS |
| G4 | MOS SOA 越界检出：工作点对照 SOA 曲线判定，报出越界类型（峰值功率/二次击穿）  | `tests/case-2-voltage-soa/` 报告 + `references/mosfets.md` | 待填 |
| G5 | 注入 10 处已知隐患测召回率与误报率；同一组案例在 ≥2 家模型下结论一致         | `docs/model-matrix.md` + `tests/run_all.py` 输出           | 待填 |

> 本表即评分核验表，逐条对应 commit、测试输出、视频时间点。目标刻意限定在可举证范围，**不承诺端到端电源仿真、不承诺替代实测**。

---

## 2. 能力边界（明确不做）

**必须如实声明，藏起来会被判"用预设假结果代替实际运行"：**

- **不做 ERC 能做的事**：悬空网络、未连接引脚、重复网络名——那是 EDA 自带检查，本工具只处理 ERC 之后的电气正确性问题；
- **不做完整裕量审查**：只覆盖下列三类，官方原文提到的**上电时序、总线端接、热降额、阻抗匹配全部不碰**；
- **不做 SPICE 瞬态仿真**：官方 CLI 本身不支持 SPICE；本工具是静态推理，靠手册参数计算，不做波形仿真；
- **不做实测验证**：没有示波器和实物板，"隐患"是依据手册参数的推理结论，不是"已复现的故障"，报告里必须这样表述；
- **手册数据只覆盖 `references/` 中列明的器件**（目标 5–10 款常用件），未收录的器件报"无法判定"，绝不编造参数或外推；
- 产品定位是**审查报告**，不是设计放行证明，不替代工程师终审。

**依赖前提**：器件型号需能从 BOM/网表读到且能在 `references/` 中找到对应手册数据；网络名需能表达电压信息（如 `+12V`、`3V3`），否则该类检查报"无法判定"。

---

## 3. 三类致命问题（本项目全部范围）

### 3.1 跨电压域直连

从网表识别电源网络（`+12V` / `5V` / `3V3` / `1V8`），交叉 BOM 中的耐压参数，检出：

- 不同电压网络被 0Ω 电阻、磁珠或导线直接短接；
- 器件额定耐压低于所在网络电压（例：6.3V 电容接到 12V 网络）；
- 逻辑器件 IO 耐压低于上游信号电平（例：3.3V MCU 的引脚直接接 5V 信号且无分压）。

输出：位号 → 型号 → 额定值 → 所在网络实际电压 → 手册出处。

### 3.2 电容 DC-Bias 有效容值降级

MLCC 的标称容值是在零偏压下测的，加上直流偏压后实际容值会大幅下降（X5R/X7R 在高偏压下可能只剩标称的 20–40%）。流程：

1. 从 BOM 读电容型号、容值、介质、封装；
2. 查 `references/capacitors.md` 中该型号的 DC-Bias 曲线（偏压 → 容值保持率）；
3. 从网表读出该电容两端的直流偏压（接在哪条电源网络）；
4. 算有效容值，对照后级 LDO/DC-DC 手册要求的最小输出电容，不足则报警。

输出：标称值 → 偏压 → 保持率 → 有效值 → 后级要求 → 差距 → 替代型号建议。

### 3.3 MOS 管 SOA 越界

MOSFET 的安全工作区（SOA）曲线限制电压、电流、功率和脉冲宽度的组合。流程：

1. 从网表读 MOS 型号及其漏源电压、负载电流、开关条件；
2. 查 `references/mosfets.md` 中该型号的 SOA 曲线，确定工作点；
3. 判定是否越界，区分**稳态功率越界**、**脉冲峰值越界**、**二次击穿区**三类；
4. 给出改限流电阻、换更大封装或加散热的建议。

输出：工作点 → SOA 边界 → 越界类型 → 依据（手册图号与页号）。

---

## 4. 工作原理：AI 做什么，脚本做什么

这是本作品与"把手册截图贴进对话框问一句"的根本区别——**普通 AI 塞不下几十份手册，更不会系统性地遍历全板网络**。

| 角色                       | 职责                                                                                                         | 为什么                            |
| ------------------------ | ---------------------------------------------------------------------------------------------------------- | ------------------------------ |
| **AI Agent**（`SKILL.md`） | 把网表里的网络与 BOM 里的器件**对应到手册中的参数**（认出这是电源网络、那是去耦电容、后级是 LDO）；跨多份手册联合推理，判断哪些参数组合构成隐患；用自然语言解释根因并生成修复建议；切换多模型做交叉验证 | 语义关联与多文档推理是核心，脚本做不了            |
| **确定性脚本**（`scripts/`）    | 解析网表与 BOM；按手册数据结构化后的参数表做耐压比较、DC-Bias 插值计算、SOA 工作点判定；生成 PASS/FAIL 与 JSON                                    | 数值计算与阈值判断必须固定输入固定输出，不能交给模型自由发挥 |
| **手册数据库**（`references/`） | 5–10 款常用器件的参数摘录，每条注明手册型号、版本、章节、页号                                                                          | 数据来源可追溯，是"不编造参数"的证据            |
| **评测集**（`tests/`）        | 10 处预注入隐患 + 预期输出，统计召回率、误报率                                                                                 | 把"演示一次"变成"可量化验证"               |

一句话：**脚本提供精确数据与计算，AI 完成跨手册关联和判断，测试集证明判断得全。**

### 已跑通的端到端闭环（G3，2026-12-15）

`case-3-dc-bias` 演示了本项目"解决实际问题"的完整形态，不是阈值查表：

```
真实网表 → parse_netlist.py 自动构建拓扑（认出电容接在 3V3、后级是 AMS1117）
        → check_dc_bias.py 查电容手册曲线算有效容值（10µF X5R @3.3V → 7.7µF）
        → 查稳压器手册要求（AMS1117 ≥10µF）
        → 判定不足 → 输出根因 + 修复建议 + 验证方法 + 手册出处
```

单看网表、电容手册、稳压器手册任何一份都推不出"会间歇死机"——必须三份联合。
`python tests/run_all.py` 一键验证：干净案例 0 误报、隐患案例命中 1 处、未知型号不乱猜，**ALL PASS**。

---

## 5. 目录结构

```
lceda-safety-audit/
├── SKILL.md                      # Agent Skill 定义：触发条件、工作流、手册调用约定
├── README.md                     # 本文件
├── scripts/
│   ├── export_project.js         # 经 CLI invoke 导出网表与 BOM
│   ├── parse_netlist.py          # 解析网表，识别电源网络与连接关系
│   ├── parse_bom.py              # 解析 BOM，提取型号、耐压、介质参数
│   ├── check_voltage.py          # 跨电压域直连与耐压不足检查
│   ├── check_dc_bias.py          # DC-Bias 有效容值计算
│   ├── check_soa.py              # MOS SOA 工作点判定
│   └── report.py                 # 汇总 JSON + Markdown 报告
├── references/
│   ├── capacitors.md             # DC-Bias 曲线数据 + 手册出处
│   ├── mosfets.md                # SOA 曲线数据 + 手册出处
│   ├── regulators.md             # LDO/DC-DC 最小电容要求 + 出处
│   └── coverage.md               # 支持器件清单与不支持声明
├── tests/
│   ├── case-1-clean/             # 干净工程：期望 0 隐患（验证无误报）
│   ├── case-2-voltage-soa/       # 注入耐压不足 + MOS SOA 越界
│   ├── case-3-dc-bias/           # 注入 DC-Bias 有效容值不足
│   ├── injected-10/              # 10 处预注入隐患，用于统计召回率
│   └── run_all.py                # 跑全部案例，输出召回率与误报率
├── docs/
│   ├── model-matrix.md           # 多模型实测记录
│   └── demo-script.md            # 演示视频口播稿与时间点
└── assets/                       # 截图、演示视频
```

---

## 6. 环境准备

1. 安装 **嘉立创EDA专业版桌面客户端** v4.1.70+（推荐 4.1.118+），从 `lceda.cn/page/download` 下载。**浏览器版和标准版没有 CLI，不适用。**
2. 安装官方 CLI Skill：从 `github.com/easyeda/easyeda-cli-skill` 下载 ZIP，解压后把文件夹改名为 `easyeda-cli`，放到 `~/.workbuddy/skills/easyeda-cli`（Claude Code 为 `~/.claude/skills/easyeda-cli`），确保 `SKILL.md` 直接位于该目录内。
3. 确认客户端可执行文件在本机 PATH 中。官方文档使用的命令名是 `easyeda-pro`；部分教程写作 `lceda-pro`。**以本机 `--help` 实际输出为准。**
4. Python 3.9+，无需额外重型依赖（解析脚本仅用标准库或轻量库）。

```powershell
Get-Command lceda-pro -ErrorAction SilentlyContinue | Select-Object Name, Source
```

```shell
lceda-pro --help
lceda-pro doctor
```

本机实测（`lceda-pro doctor`）：`ok:true` / `connected:true` / `versionMatch:true`，端点 `JLCEDAPro3e895c85`，运行模式 `HALF_OFFLINE`。

> 所有命令均返回统一 JSON 信封 `{ "ok": true, "value": {...}, "logs": [], "durationMs": 12 }`。**每步都要检查外层 `ok` 字段并核对磁盘产物**；`invoke` 的 `ok:true` 只表示代码执行了，不代表业务成功，需继续检查 `value`。

---

## 7. 快速开始（本机实测命令，非文档照抄）

命令名以本机 `--help` 输出为准：**本机为 `lceda-pro`**（官方文档写 `easyeda-pro`，是同一 CLI 的不同打包名）。执行前用 `lceda-pro --help` 核对。本机工程位于 `C:\Users\lily\Documents\LCEDA-Pro\projects\`（不是文档里的 `EasyEDA-Pro`）。

```shell
# 1) 打开工程，拿到 sessionId
lceda-pro open --path "C:/Users/lily/Documents/LCEDA-Pro/projects/stm32f103-min/stm32f103-min.eprj3"

# 2) 导出网表与 BOM（脚本见 tests/case-1-clean/export_project.js）
lceda-pro invoke --session <sessionId> --code-file scripts/export_project.js --timeout 120000

# 3) 运行安全审查
python scripts/report.py --netlist ./exported/netlist.net --bom ./exported/bom.csv --out ./report.md

# 4) 关闭会话
lceda-pro session close --session <sessionId> --destroy true
```

`scripts/export_project.js` 的真实调用（已在 `E:/dnh/04-Practice/stm32f103-min/tmp/step7d_export_text.js` 实测通过）：

```javascript
const DIR = 'C:/Users/lily/Documents/LCEDA-Pro/projects/stm32f103-min/outputs/';
// 关键 1：网表必须传第二参数格式 'Protel2'；返回 File 对象要先 .text()
const f = await eda.sch_ManufactureData.getNetlistFile('stm32f103min-SCH_NET', 'Protel2');
const txt = await f.text();
const blob = new Blob([txt], { type: 'text/plain' });
// 关键 2：saveFileToFileSystem 第三参数 fileName 必传，否则返回 false
const saved = await eda.sys_FileSystem.saveFileToFileSystem(DIR, blob, 'stm32f103min-SCH_NET.net');
// BOM 同理，先 .text() 再包 Blob
const bf = await eda.sch_ManufactureData.getBomFile('stm32f103min-BOM', 'csv');
const btxt = await bf.text();
await eda.sys_FileSystem.saveFileToFileSystem(DIR, new Blob([btxt], { type: 'text/csv' }), 'stm32f103min-BOM.csv');
return { saved };
```

**实测踩坑（均已验证，详见 `E:/dnh/04-Practice/*/交付报告.md`）**：

- `saveFileToFileSystem` **不覆盖同名文件**，重复导出返回 `false`；第三参数 `fileName` 必传，目录不存在也返回 `false`（接口不建目录）。
- 文本类导出必须先 `.text()` 再 `new Blob([...])` 包装，否则触发 `readAsDataURL` 类型错误。
- 打开工程不等于打开页面。导出前用 `eda.dmt_EditorControl.openDocument(pageUuid)` + `waitForDocumentReady()` 切到原理图页；PCB 态下 `sch_ManufactureData.get*File()` 返回 undefined，会导出 20 字节空文件。
- 引脚功能名在 `pinName` 字段（不是 `name`）；`dmt_Project.save()` 不存在，用 `sch_Document.save()` / `pcb_Document.save()`。

---

## 8. 测试案例

| 案例                   | 输入                                                 | 预期结果                              | 对应目标  |
| -------------------- | -------------------------------------------------- | --------------------------------- | ----- |
| `case-1-clean`       | 自建 stm32f103-min 最小系统（已实测 DRC 0 违规、网表 8803B 导出成功） | 0 隐患，证明无误报                        | G1    |
| `case-2-voltage-soa` | 6.3V 电容接 12V 网络；MOS 工作点越出 SOA                      | 报出 2 处，附耐压值/工作点与手册出处；ERC 对这两处仍为 0 | G2、G4 |
| `case-3-dc-bias`     | 10μF X5R 电容作 AMS1117 输出滤波，3.3V 偏压下有效容值只剩 7.7μF，手册要求 ≥10μF | 报出有效容值不足并给修复建议+验证方法（已实测 ALL PASS） | G3    |
| `injected-10`        | 三类隐患共 10 处预注入                                      | 统计召回率与误报率，与 ERC 命中数（预期 0）对比       | G5    |

运行方式：

```shell
python tests/run_all.py --json-out report.json --md-out report.md
```

`report.json` 含 `recall`、`false_positive_rate`、`erc_hits`（预期 0）、`elapsed_seconds`。**`erc_hits = 0` 且工具命中 > 0，是"超越 ERC"最直接的证据。**

---

## 9. 手册数据来源（不得编造）

> **进度（2026-12-15）**：已完成 6 款器件的数据整理，见 `references/capacitors.md`（DC-Bias 曲线）、
> `references/mosfets.md`（SOA/额定值）、`references/regulators.md`（最小输出电容）、
> `references/coverage.md`（覆盖范围与不支持声明）。每条附手册链接与出处位置，
> 严格区分"手册表格直读 / 曲线旁证 / 未收录"，未取得的数据一律标"无法判定"，不编造不外推。

每款器件在 `references/` 中必须记录：型号、厂商、手册版本、章节、页号、参数摘录方式。

| 类别        | 目标器件            | 关键参数               | 出处              |
| --------- | --------------- | ------------------ | --------------- |
| MLCC      | 3–4 款常用 X5R/X7R | DC-Bias 曲线（偏压→保持率） | 厂商 datasheet 图号 |
| MOS       | 2–3 款常用 N 沟道    | SOA 曲线、峰值功率        | 厂商 datasheet 图号 |
| LDO/DC-DC | 2–3 款常用         | 最小输出电容要求           | 厂商 datasheet 章节 |

未收录器件一律输出"无法判定，需补充手册数据"，**不允许用近似型号外推**。

---

## 10. 多模型验证（兼容性加分）

同一份代码、同一组案例，在 ≥2 家模型下运行，逐家记录。**API Key 绝不写进仓库。**

| 模型 | 版本 | 运行命令 | 案例 1 | 案例 2 | 案例 3 | 结论是否一致 |
| -- | -- | ---- | ---- | ---- | ---- | ------ |
| 待填 | 待填 | 待填   | 待填   | 待填   | 待填   | 待填     |
| 待填 | 待填 | 待填   | 待填   | 待填   | 待填   | 待填     |

详见 `docs/model-matrix.md`。

---

## 11. 演示视频结构（3–5 分钟，不露脸不剪辑）

1. **0:00–0:40** 痛点：一块 ERC 全过的板子，上电就烧。展示"ERC 0 错误"的截图，再展示本工具报出的隐患。
2. **0:40–1:30** 真实输入：`.eprj3` 工程导出网表与 BOM，展示 `ok:true` 与磁盘产物。
3. **1:30–3:00** 三类隐患逐个演示：耐压不足 → DC-Bias 有效容值 → MOS SOA 越界，每条展示手册出处。
4. **3:00–4:00** 量化结果：注入 10 处隐患的召回率、误报率、ERC 命中 0 的对比。
5. **4:00–4:30** 换一家模型再跑，结论一致；说明边界（静态推理，不替代实测）。

视频简介需包含：`#嘉立创EDA AI生态热身赛`

---

## 12. 时间线（真实截止日）

- 2026-12-09 仓库新建，第一条 commit（本 README）
- 2026-12 至 2027-01 完成 CLI 导出链路 + 手册数据整理（5–10 款器件）
- 2027-01 至 2027-02-04 完成三类检查器、评测集、多模型验证、演示视频
- **2027-02-05 至 02-13 春节假期，提交截止 02-12 落在假期内，实际干净工作死线为 02-04**
- 2027-03 公示，成果直接用于暑期实习投递

> commit 必须从赛事期间开始、连续、真实；临近截止一次性上传会被判违规。



---

## 13. 参考资料

- 活动主页：`oshwhub.com/activities/ai-hardware-tool-ecosystem`
- 官方灵感库：`oshwhub.com/article/article_lmecuseu`
- CLI 练习教程：`oshwhub.com/article/article_lbarnkya`
- CLI for AI 官方文档：`prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md`
- 官方 CLI Skill：`github.com/easyeda/easyeda-cli-skill`
- 演示视频：`bilibili.com/video/BV1ihk6zaEys`
- 客户端下载：`lceda.cn/page/download`
