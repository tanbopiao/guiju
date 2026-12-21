#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规矩 guiju 红蓝自攻测试：正例、边界、恶意输入、MCP 往返。"""
import json
import subprocess
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guiju

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        print(f"FAIL  {name}  {detail}")


SPEC = {
    "direction": "TD",
    "nodes": [
        {"id": "A", "label": "开始", "shape": "stadium"},
        {"id": "B", "label": "处理"},
        {"id": "C", "label": "判定", "shape": "diamond"},
        {"id": "D", "label": "结束", "shape": "stadium"},
    ],
    "edges": [
        {"from": "A", "to": "B"},
        {"from": "B", "to": "C"},
        {"from": "C", "to": "D", "label": "是"},
        {"from": "C", "to": "B", "label": "否", "style": "-.->"},
    ],
}

MMD = """flowchart TD
    A([开始])
    B[处理]
    C{判定}
    D([结束])
    A --> B
    B --> C
    C -->|是| D
    C -.->|否| B
"""

# ---------- 1-6 spec_to_mermaid 正例与拒绝
r = guiju.spec_to_mermaid(SPEC)
check("spec2mmd 正例", r["ok"] and r["data"].startswith("flowchart TD") and "C -->|是| D" in r["data"], str(r)[:120])
check("spec2mmd 非对象拒绝", not guiju.spec_to_mermaid([1])["ok"])
check("spec2mmd 空节点拒绝", not guiju.spec_to_mermaid({"nodes": []})["ok"])
check("spec2mmd id 重复拒绝", not guiju.spec_to_mermaid({"nodes": [{"id": "A"}, {"id": "A"}]})["ok"])
check("spec2mmd 坏 id 拒绝", not guiju.spec_to_mermaid({"nodes": [{"id": "1bad"}]})["ok"])
check("spec2mmd 悬空边拒绝", not guiju.spec_to_mermaid({"nodes": [{"id": "A"}], "edges": [{"from": "A", "to": "X"}]})["ok"])

# ---------- 7-11 validate_mermaid
r = guiju.validate_mermaid(MMD)
check("mmd 校验正例", r["ok"] and r["data"]["valid"] and r["data"]["stats"] == {"nodes": 4, "edges": 4}, str(r)[:150])
r = guiju.validate_mermaid("flowchart TD\n    A[开始\n")
check("mmd 括号不平衡报错", r["ok"] and not r["data"]["valid"] and any("无法解析" in e for e in r["data"]["errors"]))
r = guiju.validate_mermaid("flowchart TD\nflowchart LR\n    A-->B\n")
check("mmd 重复方向声明报错", r["ok"] and not r["data"]["valid"])
r = guiju.validate_mermaid("   ")
check("mmd 空输入拒绝", not r["ok"])
r = guiju.validate_mermaid("flowchart TD\n    A[甲]\n    B[乙]\n")
check("mmd 无边告警", r["ok"] and r["data"]["valid"] and any("没有边" in w for w in r["data"]["warnings"]))

# ---------- 12-16 mermaid_to_drawio
r = guiju.mermaid_to_drawio(MMD)
check("mmd2drawio 正例", r["ok"] and r["data"].startswith("<mxfile") and 'id="C"' in r["data"], str(r)[:120])
check("mmd2drawio 统计", r["ok"] and r["stats"] == {"nodes": 4, "edges": 4})
r = guiju.mermaid_to_drawio("flowchart TD\n    ???\n")
check("mmd2drawio 坏语法拒绝", not r["ok"])
r = guiju.mermaid_to_drawio("flowchart LR\n    A-->B\n    B-->C\n")
check("mmd2drawio LR 横向", r["ok"])
r = guiju.mermaid_to_drawio("flowchart TD\n    A-->A\n")
check("mmd2drawio 自环不崩", r["ok"])

# ---------- 17-24 validate_drawio 红蓝自攻
r = guiju.validate_drawio(guiju.mermaid_to_drawio(MMD)["data"])
check("drawio 校验正例", r["ok"] and r["data"]["valid"] and r["data"]["stats"] == {"vertices": 4, "edges": 4}, str(r)[:200])
check("drawio 空输入拒绝", not guiju.validate_drawio("")["ok"])
check("drawio DOCTYPE 拒收", not guiju.validate_drawio('<!DOCTYPE mxfile><mxfile/>')["ok"]
      and guiju.validate_drawio('<!DOCTYPE mxfile><mxfile/>')["code"] == "doctype")
check("drawio 良构错误报错", not guiju.validate_drawio("<mxfile><unclosed>")["ok"]
      and guiju.validate_drawio("<mxfile><unclosed>")["code"] == "parse")
bad_dup = ('<mxfile><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           '<mxCell id="A" value="x" vertex="1" parent="1"><mxGeometry x="0" y="0" width="10" height="10"/></mxCell>'
           '<mxCell id="A" value="y" vertex="1" parent="1"><mxGeometry x="200" y="0" width="10" height="10"/></mxCell>'
           '</root></mxfile>')
r = guiju.validate_drawio(bad_dup)
check("drawio id 重复报错", r["ok"] and not r["data"]["valid"] and any("id 重复" in e for e in r["data"]["errors"]))
bad_ref = ('<mxfile><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           '<mxCell id="e1" edge="1" parent="1" source="A" target="GHOST"><mxGeometry relative="1"/></mxCell>'
           '</root></mxfile>')
r = guiju.validate_drawio(bad_ref)
check("drawio 悬空引用报错", r["ok"] and not r["data"]["valid"] and any("GHOST" in e for e in r["data"]["errors"]))
bad_overlap = ('<mxfile><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
               '<mxCell id="A" vertex="1" parent="1"><mxGeometry x="0" y="0" width="100" height="50"/></mxCell>'
               '<mxCell id="B" vertex="1" parent="1"><mxGeometry x="10" y="10" width="100" height="50"/></mxCell>'
               '</root></mxfile>')
r = guiju.validate_drawio(bad_overlap)
check("drawio 顶点重叠报错", r["ok"] and not r["data"]["valid"] and any("重叠" in e for e in r["data"]["errors"]))
bad_geo = ('<mxfile><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           '<mxCell id="A" vertex="1" parent="1"><mxGeometry x="0" y="0" width="0" height="50"/></mxCell>'
           '</root></mxfile>')
r = guiju.validate_drawio(bad_geo)
check("drawio 零宽报错", r["ok"] and not r["data"]["valid"] and any("宽高非正" in e for e in r["data"]["errors"]))

# ---------- 25 往返一致性
r = guiju.roundtrip(SPEC)
check("roundtrip 一条龙 valid", r["ok"] and r["data"]["validation"]["valid"], str(r)[:200])

# ---------- 25b 粗线 ==> 断链回归（spec2mmd 产出 ==> 解析端须认得）
THICK_SPEC = {"nodes": [{"id": "A", "label": "甲"}, {"id": "B", "label": "乙"}],
              "edges": [{"from": "A", "to": "B", "label": "是", "style": "==>"}, {"from": "B", "to": "A", "style": "-.->"}]}
r = guiju.validate_mermaid("flowchart TD\n    A[甲]\n    B[乙]\n    A ==>|是| B\n    B -.-> A\n")
check("mmd 粗线 ==> 校验通过", r["ok"] and r["data"]["valid"], str(r)[:150])
r = guiju.roundtrip(THICK_SPEC)
check("roundtrip 含 ==> valid", r["ok"] and r["data"]["validation"]["valid"], str(r)[:200])

# ---------- 26-27 MCP stdio 往返
proc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "guiju.py"), "--mcp"],
                      input="\n".join([
                          json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                          json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                          json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                          json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                      "params": {"name": "guiju_roundtrip", "arguments": {"spec": SPEC}}}),
                          json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                      "params": {"name": "guiju_validate_drawio", "arguments": {"xml": "<!DOCTYPE x><a/>"}}}),
                      ]) + "\n",
                      capture_output=True, text=True, timeout=30)
lines = [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
check("MCP initialize", lines[0]["result"]["serverInfo"]["name"] == "guiju")
check("MCP tools/list 六工具", len(lines[1]["result"]["tools"]) == 6)
rt = json.loads(lines[2]["result"]["content"][0]["text"])
check("MCP roundtrip valid", rt["ok"] and rt["data"]["validation"]["valid"])
dt = json.loads(lines[3]["result"]["content"][0]["text"])
check("MCP DOCTYPE 拒收穿透", not dt["ok"] and dt["code"] == "doctype")

# ---------- 28 边界：大规模不崩
big_nodes = [{"id": f"N{i}", "label": f"节点{i}"} for i in range(200)]
big_edges = [{"from": f"N{i}", "to": f"N{i+1}"} for i in range(199)]
r = guiju.roundtrip({"nodes": big_nodes, "edges": big_edges})
check("200 节点往返 valid", r["ok"] and r["data"]["validation"]["valid"])

print(f"\n{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
