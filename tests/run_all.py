#!/usr/bin/env python3
"""一键跑通所有 DC-Bias 案例，输出召回/误报核查所需的机器可读结果。

这是 G5 评测的执行入口：同一套脚本跑干净案例与隐患案例，
证明"干净案例 0 误报、隐患案例能命中"，并保留 JSON 证据。

用法:
    python tests/run_all.py
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
DATA = ROOT / "references" / "data.json"
TMP = ROOT / "tests" / "_tmp"
TMP.mkdir(exist_ok=True)

CASES = [
    {
        "name": "case-1-clean",
        "netlist": ROOT / "tests/case-1-clean/fixtures/stm32f103min-SCH_NET.net",
        "expect_fail": 0,
        "note": "真实 stm32f103-min 工程；网络名无电压标注，零误报",
    },
    {
        "name": "case-3-dc-bias",
        "netlist": ROOT / "tests/case-3-dc-bias/fixtures/case3-SCH_NET.net",
        "expect_fail": 1,
        "note": "注入 10uF X5R 接 AMS1117 输出；应报 1 处 DC-Bias 隐患",
    },
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[ERROR] {' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
        sys.exit(1)
    print(r.stdout.strip())


def main():
    results = []
    for case in CASES:
        topo = TMP / f"{case['name']}.topo.json"
        findings = TMP / f"{case['name']}.findings.json"
        print(f"\n===== {case['name']} =====")
        run([sys.executable, str(SCRIPTS / "parse_netlist.py"),
             str(case["netlist"]), "--json-out", str(topo)])
        run([sys.executable, str(SCRIPTS / "check_dc_bias.py"),
             "--topo", str(topo), "--data", str(DATA), "--json-out", str(findings)])

        data = json.loads(findings.read_text(encoding="utf-8"))
        actual_fail = data["summary"]["findings_fail"]
        ok = actual_fail == case["expect_fail"]
        results.append({
            "case": case["name"],
            "note": case["note"],
            "expect_fail": case["expect_fail"],
            "actual_fail": actual_fail,
            "undetermined": data["summary"]["undetermined"],
            "pass": ok,
        })
        print(f"  expect fail={case['expect_fail']}, actual fail={actual_fail} -> "
              f"{'PASS' if ok else 'FAIL'}")

    out = ROOT / "tests" / "run_all_result.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    all_ok = all(r["pass"] for r in results)
    print(f"\n===== 总判定: {'ALL PASS' if all_ok else 'HAS FAILURE'} =====")
    print(f"证据: {out.relative_to(ROOT)}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
