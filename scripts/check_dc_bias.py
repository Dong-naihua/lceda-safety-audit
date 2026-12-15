#!/usr/bin/env python3
"""DC-Bias 跨手册推理引擎 —— 解决"上电间歇死机"的真实问题。

推理链（普通 ERC 和普通 AI 对话都做不到）：
  1. 从网表拓扑读出某电容的直流偏压（它接在哪条电源网络）
  2. 查电容手册曲线 → 算出偏压下的有效容值
  3. 找到与该电容同一网络的下级稳压器 → 查稳压器手册的最小输出电容要求
  4. 有效容值 < 要求 → 报隐患，并输出根因 / 修复建议 / 验证方法

数据纪律：手册未收录的型号一律 unable_to_judge，不插值不外推；
C0G/NP0 明确判 pass；每条结论附手册出处。

用法:
    python check_dc_bias.py --topo topology.json [--data references/data.json] \
        [--json-out findings.json] [--md-out report.md]
"""

import argparse
import json
from pathlib import Path

# 无 DC-Bias 效应的介质（温度补偿型）
NO_BIAS_DIELECTRICS = ("C0G", "NP0", "COG")

SEVERITY = {
    "critical": "致命",
    "high": "高危",
    "medium": "中风险",
}


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def match_cap_in_db(part: str, db: dict):
    """按型号或别名在手册库中匹配电容，返回记录或 None。"""
    p = part.strip().upper()
    for rec in db["capacitors"]:
        names = [rec["part"].upper()] + [a.upper() for a in rec.get("aliases", [])]
        if p in names:
            return rec
    return None


def match_reg_in_db(part: str, db: dict):
    p = part.strip().upper()
    for rec in db["regulators"]:
        names = [rec["part"].upper()] + [a.upper() for a in rec.get("aliases", [])]
        if p in names:
            return rec
    return None


def interpolate_retention(points, bias_v: float):
    """在 DC-Bias 曲线上线性插值保持率。 points=[[V, retention], ...]。
    超过最大偏压点用最后一点（保守，不外推）。"""
    pts = sorted(points, key=lambda x: x[0])
    if bias_v <= pts[0][0]:
        return pts[0][1]
    for (v0, r0), (v1, r1) in zip(pts, pts[1:]):
        if v0 <= bias_v <= v1:
            frac = (bias_v - v0) / (v1 - v0)
            return r0 + frac * (r1 - r0)
    return pts[-1][1]  # 超过量程，取最后一点，不外推


def is_c0g(dielectric: str) -> bool:
    d = dielectric.upper()
    return any(tag in d for tag in NO_BIAS_DIELECTRICS)


def analyze(topo: dict, db: dict) -> dict:
    findings = []
    undetermined = []

    regs = topo.get("regulators", [])
    caps = topo.get("capacitors", [])

    for cap in caps:
        desig = cap["designator"]
        part = cap["part"]
        dielectric = cap.get("dielectric", "")

        # 规则 1：C0G/NP0 无 DC-Bias → 明确 pass
        if is_c0g(dielectric):
            findings.append({
                "type": "dc_bias",
                "status": "pass",
                "severity": "info",
                "designator": desig,
                "part": part,
                "reason": f"{dielectric} 为温度补偿型介质，无直流偏压容值衰减效应",
            })
            continue

        # 规则 2：手册未收录 → 无法判定，不猜
        cap_rec = match_cap_in_db(part, db)
        if not cap_rec:
            undetermined.append({
                "type": "dc_bias",
                "designator": desig,
                "part": part,
                "reason": "型号未收录 DC-Bias 曲线，禁止用 X5R/X7R 泛指规律估算容值",
                "next_step": "查厂商 SimSurfing 导出 CSV，或补充到 references/capacitors.md",
            })
            continue

        # 规则 3：偏压无法判定（网络名没有明确电压）→ 无法判定
        bias = cap.get("dc_bias_V")
        if bias is None:
            undetermined.append({
                "type": "dc_bias",
                "designator": desig,
                "part": part,
                "reason": "两端网络的直流电压无法从网络名判定（如 VCC/OSC_IN），不做猜测",
                "next_step": "在网络名中标注电压（如 +12V/3V3），或人工提供该网络直流电压",
            })
            continue

        # 规则 4：算有效容值
        nominal = cap_rec["nominal_uF"]
        retention = interpolate_retention(cap_rec["dc_bias_points"], bias)
        effective = round(nominal * retention, 2)
        tol = cap_rec.get("tolerance", 0)
        effective_worst = round(effective * (1 - tol), 2)

        # 规则 5：找同网络的后级稳压器，查其最小输出电容要求
        connected = cap.get("connected_regulators", [])
        checked_downstream = False
        for link in connected:
            reg_rec = match_reg_in_db(link["part"], db)
            if not reg_rec:
                continue
            checked_downstream = True
            required = reg_rec["min_output_cap_uF"]
            if effective_worst < required:
                shortfall_pct = round((1 - effective_worst / required) * 100, 1)
                findings.append({
                    "type": "dc_bias",
                    "status": "fail",
                    "severity": "high",
                    "designator": desig,
                    "part": part,
                    "bias_V": bias,
                    "nominal_uF": nominal,
                    "retention": round(retention, 3),
                    "effective_uF": effective,
                    "effective_worst_uF": effective_worst,
                    "downstream": {
                        "designator": link["designator"],
                        "part": link["part"],
                        "shared_nets": link["shared_nets"],
                        "min_output_cap_uF": required,
                        "cap_type_required": reg_rec.get("cap_type_required", ""),
                    },
                    "shortfall_pct": shortfall_pct,
                    "root_cause": (
                        f"{desig}({part}, {nominal}µF {cap_rec['dielectric']}) 接在 {bias}V 直流偏压下，"
                        f"按手册曲线保持率约 {round(retention*100)}%，有效容值仅 {effective}µF"
                        f"（叠加 ±{int(tol*100)}% 公差最差 {effective_worst}µF），"
                        f"低于后级 {link['part']} 手册要求的最小输出电容 {required}µF，"
                        f"环路稳定性无法保证，可能导致上电间歇死机或输出振荡。"
                    ),
                    "fix": (
                        f"将 {desig} 换成更大容值/更高耐压/更大封装的 MLCC（如 22µF 或 25V 1210 封装），"
                        f"或按 {link['part']} 手册改用 {reg_rec.get('cap_type_required','钽')}电容；"
                        f"换 MLCC 时须同时核对 ESR 与偏压衰减。"
                    ),
                    "verify": (
                        "验证方法：示波器测稳压器输出纹波与负载阶跃响应，确认无振荡；"
                        "用 LCR 表在直流偏置下实测容值；或查原厂 SimSurfing 导出该型号 C-DC bias CSV 复核。"
                    ),
                    "sources": [cap_rec["source_file"], reg_rec["source_file"]],
                    "source_urls": [cap_rec.get("source_url", ""), reg_rec.get("source_url", "")],
                })
            else:
                findings.append({
                    "type": "dc_bias",
                    "status": "pass",
                    "severity": "info",
                    "designator": desig,
                    "part": part,
                    "reason": (
                        f"{bias}V 偏压下有效容值 {effective_worst}µF ≥ {link['part']} 要求的 {required}µF"
                    ),
                })
        if not checked_downstream:
            # 有曲线、有偏压，但没找到后级稳压器要求 → 只报有效容值，不下稳定性结论
            undetermined.append({
                "type": "dc_bias",
                "designator": desig,
                "part": part,
                "reason": (
                    f"算出 {bias}V 偏压下有效容值约 {effective}µF，但未关联到手册已收录的稳压器，"
                    f"无法判断该容值是否满足后级要求"
                ),
                "next_step": "确认后级稳压器型号并补充到 references/regulators.md",
            })

    fails = [f for f in findings if f["status"] == "fail"]
    passes = [f for f in findings if f["status"] == "pass"]
    return {
        "engine": "check_dc_bias",
        "summary": {
            "total_capacitors": len(caps),
            "findings_fail": len(fails),
            "findings_pass": len(passes),
            "undetermined": len(undetermined),
        },
        "findings": findings,
        "undetermined": undetermined,
    }


def render_markdown(result: dict) -> str:
    s = result["summary"]
    lines = [
        "# DC-Bias 跨手册审查报告",
        "",
        f"审查电容 {s['total_capacitors']} 颗：命中隐患 **{s['findings_fail']}** 处，"
        f"通过 {s['findings_pass']} 处，无法判定 {s['undetermined']} 处。",
        "",
        "> 本报告为基于手册参数的静态推理结论，不是实测复现的故障；"
        "未收录器件一律标注无法判定，不编造不外推。",
        "",
        "## 命中隐患",
        "",
    ]
    fails = [f for f in result["findings"] if f["status"] == "fail"]
    if not fails:
        lines.append("无。")
    for f in fails:
        ds = f["downstream"]
        lines += [
            f"### {f['severity']} · {f['designator']} {f['part']}",
            "",
            f"**根因**：{f['root_cause']}",
            "",
            f"- 标称 {f['nominal_uF']}µF → {f['bias_V']}V 偏压 → 保持率 {round(f['retention']*100)}% "
            f"→ 有效 {f['effective_uF']}µF（最差 {f['effective_worst_uF']}µF）",
            f"- 后级 {ds['designator']} {ds['part']} 要求 ≥{ds['min_output_cap_uF']}µF "
            f"({ds['cap_type_required']})，缺口 {f['shortfall_pct']}%",
            f"- **修复**：{f['fix']}",
            f"- **验证**：{f['verify']}",
            f"- 手册出处：{', '.join(f['sources'])}",
            "",
        ]
    lines += ["## 无法判定（需补手册数据）", ""]
    if not result["undetermined"]:
        lines.append("无。")
    for u in result["undetermined"]:
        lines.append(f"- {u['designator']} {u['part']}：{u['reason']} → {u['next_step']}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="DC-Bias 跨手册推理引擎")
    ap.add_argument("--topo", required=True, help="parse_netlist.py 输出的 topology.json")
    ap.add_argument("--data", default="references/data.json", help="手册结构化数据")
    ap.add_argument("--json-out", help="findings JSON 输出路径")
    ap.add_argument("--md-out", help="Markdown 报告输出路径")
    args = ap.parse_args()

    topo = load_json(args.topo)
    db = load_json(args.data)
    result = analyze(topo, db)

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(render_markdown(result), encoding="utf-8")

    s = result["summary"]
    print(f"[ok] fail={s['findings_fail']} pass={s['findings_pass']} "
          f"undetermined={s['undetermined']}")
    for f in result["findings"]:
        if f["status"] == "fail":
            print(f"  [FAIL] {f['designator']} {f['part']}: {f['bias_V']}V -> "
                  f"{f['effective_uF']}uF < {f['downstream']['min_output_cap_uF']}uF")


if __name__ == "__main__":
    main()
