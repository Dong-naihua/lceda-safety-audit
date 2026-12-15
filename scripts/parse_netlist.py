#!/usr/bin/env python3
"""Protel 网表解析 + 板级拓扑构建。

把嘉立创 EDA CLI 导出的 Protel 2.0 网表解析成结构化拓扑，供跨手册推理使用。
这是脚本负责的确定性部分：解析、电压域识别、元件-网络关联。
语义判断（这是电源网络吗、后级是什么器件）由 Agent 在 SKILL.md 中完成。

用法:
    python parse_netlist.py <netlist.net> [--json-out topology.json]
"""

import argparse
import json
import re
import sys
from pathlib import Path


# 网络名 -> 直流电压（伏特）。无法判定的返回 None。
# 这是保守的确定性推断：只认明确的电压标记，VCC/NET 等模糊名不猜。
VOLTAGE_PATTERNS = [
    (re.compile(r"^\+?12V$", re.I), 12.0),
    (re.compile(r"^\+?5V0?$", re.I), 5.0),
    (re.compile(r"^\+?3V3$", re.I), 3.3),
    (re.compile(r"^\+?1V8$", re.I), 1.8),
    (re.compile(r"^\+?1V2$", re.I), 1.2),
    (re.compile(r"^VBUS$", re.I), 5.0),
    (re.compile(r"^VBAT$", re.I), 3.7),  # 单节锂电标称，仅作提示
    (re.compile(r"^GND$|^VSS$|^0V$", re.I), 0.0),
]

# 稳压器型号识别（用于把输出电容和后级 LDO 关联起来）
REGULATOR_HINTS = ("AMS1117", "LM1117", "ME6211", "LM2940", "XC6206", "AP2112")


def infer_net_voltage(name: str):
    """从网络名推断直流电压。模糊网络名返回 None（报无法判定）。"""
    name = name.strip()
    for pattern, volts in VOLTAGE_PATTERNS:
        if pattern.match(name):
            return volts
    return None


def parse_netlist(path: str):
    """解析 Protel 网表，返回 (components, nets)。

    components: {designator: {attr: value, ...}}
    nets: {net_name: [{"designator":..,"pin":..,"pin_name":..,"direction":..}, ...]}
    """
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    components = {}
    nets = {}

    # 元件块: [ ... ]
    for block in re.findall(r"\[(.*?)\]", text, re.S):
        lines = [ln.rstrip() for ln in block.strip().splitlines()]
        attrs = {}
        i = 0
        while i < len(lines) - 1:
            key = lines[i].strip()
            val = lines[i + 1].strip()
            i += 2
            if not key or key == "*":
                continue
            attrs[key] = val
        desig = attrs.get("DESIGNATOR")
        if desig:
            components[desig] = attrs

    # 网络块: ( ... ) —— 用括号行定位，避免与元件属性中的括号混淆
    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if line.strip() == "(":
            idx += 1
            if idx >= len(lines):
                break
            net_name = lines[idx].strip()
            members = []
            idx += 1
            while idx < len(lines) and lines[idx].strip() != ")":
                parts = lines[idx].split()
                if len(parts) >= 1 and "-" in parts[0]:
                    designator, pin = parts[0].rsplit("-", 1)
                    pin_name = parts[1] if len(parts) >= 2 else ""
                    direction = parts[2] if len(parts) >= 3 else ""
                    members.append({
                        "designator": designator,
                        "pin": pin,
                        "pin_name": pin_name,
                        "direction": direction,
                    })
                idx += 1
            nets[net_name] = members
        idx += 1

    return components, nets


def _part_of(comp: dict) -> str:
    """取元件型号：优先 Manufacturer Part，其次 PARTTYPE/Device。"""
    for key in ("Manufacturer Part", "PARTTYPE", "Device", "Name"):
        val = comp.get(key, "").strip()
        if val:
            return val
    return ""


def build_topology(components: dict, nets: dict) -> dict:
    """构建板级拓扑：标注电源网络、电容接线、稳压器输出网络。"""
    net_voltages = {}
    for name in nets:
        v = infer_net_voltage(name)
        if v is not None:
            net_voltages[name] = v

    # 每个元件引脚接到哪个网络
    pin_to_net = {}
    for net_name, members in nets.items():
        for m in members:
            pin_to_net[(m["designator"], m["pin"])] = net_name

    capacitors = []
    regulators = []
    for desig, comp in components.items():
        part = _part_of(comp)
        dielectric = comp.get("Temperature Coefficient", "")
        value = comp.get("Value", "") or comp.get("LCSC Part Name", "")
        voltage_rating = comp.get("Voltage Rating", "")

        # 电容：型号以 C 开头且属性含容值，或介质字段有值
        is_cap = bool(dielectric) and bool(value) and (
            part.startswith("C") or "pF" in value or "nF" in value or "uF" in value or "µF" in value
        )
        if is_cap:
            cap_nets = {}
            for (d, pin), net_name in pin_to_net.items():
                if d == desig:
                    cap_nets[pin] = net_name
            voltages = {pin: net_voltages.get(net) for pin, net in cap_nets.items()}
            known = [v for v in voltages.values() if v is not None]
            bias = round(max(known) - min(known), 3) if len(known) >= 2 else None
            capacitors.append({
                "designator": desig,
                "part": part,
                "value": value,
                "dielectric": dielectric,
                "voltage_rating": voltage_rating,
                "pins": cap_nets,
                "pin_voltages": voltages,
                "dc_bias_V": bias,
            })
            continue

        # 稳压器：型号命中提示词
        if any(h in part.upper() for h in REGULATOR_HINTS):
            reg_nets = {}
            for (d, pin), net_name in pin_to_net.items():
                if d == desig:
                    reg_nets[pin] = net_name
            regulators.append({
                "designator": desig,
                "part": part,
                "pins": reg_nets,
            })

    # 把电容关联到稳压器的输出网络（两者接同一个网络 → 视为该稳压器的输出电容）
    for cap in capacitors:
        cap["connected_regulators"] = []
        cap_net_set = set(cap["pins"].values())
        for reg in regulators:
            shared = cap_net_set & set(reg["pins"].values())
            # 排除 GND，剩下的是信号/电源网络
            shared = {n for n in shared if not re.match(r"^GND$|^VSS$|^0V$", n, re.I)}
            if shared:
                cap["connected_regulators"].append({
                    "designator": reg["designator"],
                    "part": reg["part"],
                    "shared_nets": sorted(shared),
                })

    return {
        "net_voltages": net_voltages,
        "nets": nets,
        "capacitors": capacitors,
        "regulators": regulators,
        "statistics": {
            "components": len(components),
            "nets": len(nets),
            "power_nets": len(net_voltages),
            "capacitors": len(capacitors),
            "regulators": len(regulators),
        },
    }


def main():
    ap = argparse.ArgumentParser(description="解析 Protel 网表并构建板级拓扑")
    ap.add_argument("netlist", help="网表文件路径")
    ap.add_argument("--json-out", help="拓扑 JSON 输出路径（不指定则打印到 stdout）")
    args = ap.parse_args()

    components, nets = parse_netlist(args.netlist)
    topo = build_topology(components, nets)
    payload = json.dumps(topo, ensure_ascii=False, indent=2)

    if args.json_out:
        Path(args.json_out).write_text(payload, encoding="utf-8")
        print(f"[ok] components={topo['statistics']['components']} "
              f"nets={topo['statistics']['nets']} caps={topo['statistics']['capacitors']} "
              f"regs={topo['statistics']['regulators']} -> {args.json_out}")
    else:
        print(payload)


if __name__ == "__main__":
    main()
