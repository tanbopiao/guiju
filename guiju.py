#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规矩 guiju 0.1.0 —— 单文件纯标准库图表结构透镜。

「不以规矩，不能成方圆。」——《孟子·离娄上》

三种形态：
  1. CLI      python guiju.py <子命令> ...
  2. MCP stdio python guiju.py --mcp   （JSON-RPC 2.0，工具均 guiju_ 前缀）
  3. 库       import guiju

能力（对标 next-ai-draw-io 缺失的确定性校验层，独立重写、无代码血缘）：
  - spec_to_mermaid   图规格 JSON -> Mermaid flowchart 文本
  - mermaid_to_drawio Mermaid flowchart -> draw.io mxGraphModel XML（确定性分层布局）
  - validate_mermaid  Mermaid 语法/引用静态校验
  - validate_drawio   draw.io XML 结构校验（id 重复/悬空引用/坐标越界与重叠/空标签）
  - reference         能力说明

边界：仅支持 flowchart 子集（节点/边/标签/方向）；不渲染图像；不模拟渲染器差异。
"""

import json
import re
import sys
import xml.etree.ElementTree as ET

__version__ = "0.1.0"

# ---------------------------------------------------------------- 基础工具

def _ok(data, **meta):
    out = {"ok": True, "data": data}
    out.update(meta)
    return out


def _err(msg, code="invalid", **meta):
    out = {"ok": False, "error": msg, "code": code}
    out.update(meta)
    return out


def _xml_escape(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


# ---------------------------------------------------------------- 图规格 -> Mermaid

_SHAPE_OPEN = {"rect": "[", "round": "(", "stadium": "([", "diamond": "{",
               "circle": "((", "hex": "{{"}


def _mermaid_node_def(nid, label, shape):
    opener = _SHAPE_OPEN.get(shape, "[")
    closer = {"[": "]", "(": ")", "([": "])", "{": "}", "((": "))", "{{": "}}"}[opener]
    return f"{nid}{opener}{label}{closer}"


def spec_to_mermaid(spec):
    """图规格 dict -> Mermaid flowchart 文本。spec: {direction?, nodes:[{id,label,shape?}], edges:[{from,to,label?,style?}]}"""
    if not isinstance(spec, dict):
        return _err("spec 必须是 JSON 对象")
    nodes = spec.get("nodes")
    edges = spec.get("edges")
    if not isinstance(nodes, list) or not nodes:
        return _err("spec.nodes 必须是非空数组")
    if edges is None:
        edges = []
    if not isinstance(edges, list):
        return _err("spec.edges 必须是数组")
    direction = spec.get("direction", "TD")
    if direction not in ("TD", "LR", "BT", "RL"):
        return _err(f"direction 仅支持 TD/LR/BT/RL，得到 {direction!r}")

    seen = {}
    for i, n in enumerate(nodes):
        if not isinstance(n, dict) or "id" not in n:
            return _err(f"nodes[{i}] 缺 id")
        nid = str(n["id"])
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nid):
            return _err(f"节点 id {nid!r} 不合法（需字母开头，字母数字下划线）")
        if nid in seen:
            return _err(f"节点 id 重复：{nid}")
        seen[nid] = str(n.get("label", nid))
    for i, e in enumerate(edges):
        if not isinstance(e, dict) or "from" not in e or "to" not in e:
            return _err(f"edges[{i}] 缺 from/to")
        if e["from"] not in seen:
            return _err(f"edges[{i}].from 引用未定义节点 {e['from']!r}")
        if e["to"] not in seen:
            return _err(f"edges[{i}].to 引用未定义节点 {e['to']!r}")

    lines = [f"flowchart {direction}"]
    for n in nodes:
        shape = n.get("shape", "rect")
        if shape not in _SHAPE_OPEN:
            return _err(f"节点 {n['id']} shape {shape!r} 不支持（{','.join(_SHAPE_OPEN)}）")
        lines.append(f"    {_mermaid_node_def(str(n['id']), seen[str(n['id'])], shape)}")
    for e in edges:
        style = e.get("style", "-->")
        if style not in ("-->", "---", "==>", "-.->", "-. -", "~~~"):
            return _err(f"边 style {style!r} 不支持（--> --- ==> -.-> ~~~）")
        label = e.get("label")
        if label:
            lines.append(f"    {e['from']} {style}|{_xml_escape(str(label))}| {e['to']}")
        else:
            lines.append(f"    {e['from']} {style} {e['to']}")
    return _ok("\n".join(lines))


# ---------------------------------------------------------------- Mermaid 解析与校验

_EDGE_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(-->|---|===|==>|-\.-\s*>|-\. -|~~~)\s*(?:\|([^|]*)\|\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*$")
_NODE_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(\(\[|\(\(|\{\{|\[|\(|\{)(.*?)(\]\)|\)\)|\}\}|\]|\)|\})\s*$")
_DIR_RE = re.compile(r"^flowchart\s+(TD|LR|BT|RL)\s*$")


def _match_node(line):
    m = _NODE_RE.match(line)
    if not m:
        return None
    nid, opener, label, closer = m.groups()
    pairs = {"[": "]", "(": ")", "{": "}", "([": "])", "((": "))", "{{": "}}"}
    if pairs.get(opener) != closer:
        return None
    return nid, label.strip()


def validate_mermaid(text):
    """Mermaid flowchart 静态校验。返回 {errors:[], warnings:[], stats:{}}"""
    if not isinstance(text, str) or not text.strip():
        return _err("输入为空")
    errors, warnings, defined = [], [], set()
    edge_count = 0
    direction = None
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("%%"):
            continue
        if _DIR_RE.match(line):
            if direction:
                errors.append(f"第{ln}行：重复的 flowchart 声明")
            direction = _DIR_RE.match(line).group(1)
            continue
        m = _EDGE_RE.match(line)
        if m:
            src, _style, _lab, dst = m.groups()
            edge_count += 1
            for ref in (src, dst):
                if ref not in defined:
                    warnings.append(f"第{ln}行：边引用节点 {ref} 此前无显式定义（Mermaid 会隐式创建）")
                    defined.add(ref)
            continue
        nm = _match_node(line)
        if nm:
            nid, label = nm
            if nid in defined:
                errors.append(f"第{ln}行：节点 {nid} 重复定义")
            else:
                defined.add(nid)
            if not label:
                warnings.append(f"第{ln}行：节点 {nid} 标签为空")
            continue
        errors.append(f"第{ln}行：无法解析的语句 {line[:60]!r}")
    if edge_count == 0 and len(defined) > 1:
        warnings.append("图中没有边，存在孤立节点")
    if errors:
        return _ok({"valid": False, "errors": errors, "warnings": warnings,
                    "stats": {"nodes": len(defined), "edges": edge_count}})
    return _ok({"valid": True, "errors": [], "warnings": warnings,
                "stats": {"nodes": len(defined), "edges": edge_count}})


# ---------------------------------------------------------------- Mermaid -> draw.io

_W = 160.0
_H = 48.0
_GAP_X = 60.0
_GAP_Y = 80.0

_STYLE_MAP = {"rect": "rounded=0;", "round": "rounded=1;", "stadium": "rounded=1;arcSize=50;",
              "diamond": "rhombus;", "circle": "ellipse;", "hex": "shape=hexagon;"}


def _parse_mermaid_nodes_edges(text):
    """宽松解析：返回 (nodes{id:label,shape}, edges[(src,dst,label)], direction) 或抛 ValueError。"""
    nodes, edges, direction = {}, [], "TD"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("%%"):
            continue
        if _DIR_RE.match(line):
            direction = _DIR_RE.match(line).group(1)
            continue
        m = _EDGE_RE.match(line)
        if m:
            src, style, lab, dst = m.groups()
            label = (lab or "").strip()
            edges.append((src, dst, label, style))
            for ref in (src, dst):
                nodes.setdefault(ref, (ref, "rect"))
            continue
        nm = _match_node(line)
        if nm:
            nid, label = nm
            opener = _NODE_RE.match(line).group(2)
            shape = {v: k for k, v in _SHAPE_OPEN.items()}.get(opener, "rect")
            nodes[nid] = (label or nid, shape)
            continue
        raise ValueError(f"无法解析的语句：{line[:60]!r}")
    if not nodes:
        raise ValueError("图中没有节点")
    return nodes, edges, direction


def _layer_layout(nodes, edges):
    """确定性分层布局：最长路径分层，层内按定义序排开。返回 {id:(x,y)}"""
    ids = list(nodes)
    succ = {i: [] for i in ids}
    indeg = {i: 0 for i in ids}
    for s, d, _l, _st in edges:
        if d not in [t for t in succ[s]]:
            succ[s].append(d)
            indeg[d] += 1
    layer = {i: 0 for i in ids}
    queue = [i for i in ids if indeg[i] == 0]
    order = []
    while queue:
        n = queue.pop(0)
        order.append(n)
        for t in succ[n]:
            layer[t] = max(layer[t], layer[n] + 1)
            indeg[t] -= 1
            if indeg[t] == 0:
                queue.append(t)
    if len(order) != len(ids):  # 有环：按定义序兜底
        for i in ids:
            layer.setdefault(i, 0)
    pos = {}
    by_layer = {}
    for i in ids:
        by_layer.setdefault(layer[i], []).append(i)
    for lv, members in sorted(by_layer.items()):
        for col, nid in enumerate(members):
            x = _GAP_X + col * (_W + _GAP_X)
            y = _GAP_Y + lv * (_H + _GAP_Y)
            pos[nid] = (x, y)
    return pos


def mermaid_to_drawio(text, title="page 1"):
    """Mermaid flowchart -> draw.io mxfile XML（确定性布局）。"""
    if not isinstance(text, str) or not text.strip():
        return _err("输入为空")
    try:
        nodes, edges, direction = _parse_mermaid_nodes_edges(text)
    except ValueError as e:
        return _err(str(e))
    pos = _layer_layout(nodes, edges)
    if direction in ("LR", "RL"):
        # 横向：层作列、层内作行
        pos = {k: (v[1], v[0]) for k, v in pos.items()}
    cells = []
    for idx, (nid, (label, shape)) in enumerate(nodes.items(), 2):
        x, y = pos[nid]
        cells.append(
            f'        <mxCell id="{_xml_escape(nid)}" value="{_xml_escape(label)}" '
            f'style="{_STYLE_MAP.get(shape, "rounded=0;")}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:g}" y="{y:g}" width="{_W:g}" height="{_H:g}" as="mxGraphModel"/></mxCell>')
    for idx, (s, d, label, style) in enumerate(edges, len(nodes) + 2):
        style_map = {"-->": "edgeStyle=orthogonalEdgeStyle;", "---": "edgeStyle=orthogonalEdgeStyle;endArrow=none;",
                     "==>": "edgeStyle=orthogonalEdgeStyle;strokeWidth=2;", "-.->": "edgeStyle=orthogonalEdgeStyle;dashed=1;",
                     "-. -": "edgeStyle=orthogonalEdgeStyle;dashed=1;endArrow=none;",
                     "~~~": "edgeStyle=orthogonalEdgeStyle;dashed=1;endArrow=none;"}
        lab_attr = f' value="{_xml_escape(label)}"' if label else ""
        cells.append(
            f'        <mxCell id="e{idx}"{lab_attr} style="{style_map.get(style, "edgeStyle=orthogonalEdgeStyle;")}" '
            f'edge="1" parent="1" source="{_xml_escape(s)}" target="{_xml_escape(d)}">'
            f'<mxGeometry relative="1" as="mxGraphModel"/></mxCell>')
    xml = (
        '<mxfile host="guiju">\n'
        f'  <diagram id="guiju" name="{_xml_escape(title)}">\n'
        '    <mxGraphModel dx="800" dy="600" grid="1" page="1" math="0" shadow="0">\n'
        '      <root>\n'
        '        <mxCell id="0"/>\n'
        '        <mxCell id="1" parent="0"/>\n'
        + "\n".join(cells) + "\n"
        '      </root>\n'
        '    </mxGraphModel>\n'
        '  </diagram>\n'
        '</mxfile>')
    return _ok(xml, stats={"nodes": len(nodes), "edges": len(edges)})


# ---------------------------------------------------------------- draw.io 校验

def validate_drawio(xml_text, overlap_tolerance=1.0):
    """draw.io XML 结构校验：良构、DOCTYPE 拒收、id 重复、悬空引用、几何异常、顶点重叠。"""
    if not isinstance(xml_text, str) or not xml_text.strip():
        return _err("输入为空")
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        return _err("检测到 DOCTYPE/ENTITY 声明，出于安全拒收", code="doctype")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        return _err(f"XML 良构性错误：{e}", code="parse")
    errors, warnings = [], []
    cells = root.findall(".//mxCell") + root.findall(".//{http://www.w3.org/1999/xhtml}mxCell")
    if not cells:
        cells = list(root.iter("mxCell"))
    seen_ids, vertices, edges_l = {}, [], []
    for c in cells:
        cid = c.get("id")
        if cid is None:
            errors.append("存在缺 id 的 mxCell")
            continue
        if cid in seen_ids:
            errors.append(f"id 重复：{cid}")
        seen_ids[cid] = c
        if c.get("vertex") == "1":
            vertices.append(c)
        if c.get("edge") == "1":
            edges_l.append(c)
    for e in edges_l:
        for attr in ("source", "target"):
            ref = e.get(attr)
            if ref is None:
                warnings.append(f"边 {e.get('id')} 缺 {attr}")
            elif ref not in seen_ids:
                errors.append(f"边 {e.get('id')} 的 {attr}={ref} 引用不存在的 id")
    geo_map = {}
    for v in vertices:
        g = v.find("mxGeometry")
        if g is None:
            warnings.append(f"顶点 {v.get('id')} 缺几何信息")
            continue
        try:
            x, y = float(g.get("x", 0)), float(g.get("y", 0))
            w, h = float(g.get("width", 0)), float(g.get("height", 0))
        except (TypeError, ValueError):
            errors.append(f"顶点 {v.get('id')} 几何属性非数值")
            continue
        if w <= 0 or h <= 0:
            errors.append(f"顶点 {v.get('id')} 宽高非正（{w:g}x{h:g}）")
        if x < 0 or y < 0:
            warnings.append(f"顶点 {v.get('id')} 坐标为负（{x:g},{y:g}）")
        geo_map[v.get("id")] = (x, y, w, h)
    ids_list = list(geo_map)
    for i in range(len(ids_list)):
        for j in range(i + 1, len(ids_list)):
            a, b = geo_map[ids_list[i]], geo_map[ids_list[j]]
            ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
            oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            if ox > overlap_tolerance and oy > overlap_tolerance:
                errors.append(f"顶点重叠：{ids_list[i]} 与 {ids_list[j]}（交叠 {ox:g}x{oy:g}）")
    if not edges_l and len(vertices) > 1:
        warnings.append("图中没有边")
    valid = not errors
    return _ok({"valid": valid, "errors": errors, "warnings": warnings,
                "stats": {"vertices": len(vertices), "edges": len(edges_l)}})


# ---------------------------------------------------------------- 往返自检

def roundtrip(spec):
    """spec -> mermaid -> drawio -> validate，一条龙自检。"""
    r1 = spec_to_mermaid(spec)
    if not r1.get("ok"):
        return r1
    r2 = mermaid_to_drawio(r1["data"])
    if not r2.get("ok"):
        return r2
    r3 = validate_drawio(r2["data"])
    if not r3.get("ok"):
        return r3
    return _ok({"mermaid": r1["data"], "drawio": r2["data"], "validation": r3["data"]})


# ---------------------------------------------------------------- MCP stdio

_TOOLS = [
    {"name": "guiju_spec_to_mermaid", "description": "图规格 JSON（nodes/edges）转 Mermaid flowchart 文本",
     "inputSchema": {"type": "object", "properties": {
         "spec": {"type": "object", "description": "{direction?,nodes:[{id,label,shape?}],edges:[{from,to,label?,style?}]}"}},
         "required": ["spec"]}},
    {"name": "guiju_mermaid_to_drawio", "description": "Mermaid flowchart 转 draw.io mxfile XML（确定性分层布局）",
     "inputSchema": {"type": "object", "properties": {
         "mermaid": {"type": "string"}, "title": {"type": "string"}},
         "required": ["mermaid"]}},
    {"name": "guiju_validate_mermaid", "description": "Mermaid flowchart 语法与引用静态校验",
     "inputSchema": {"type": "object", "properties": {"mermaid": {"type": "string"}}, "required": ["mermaid"]}},
    {"name": "guiju_validate_drawio", "description": "draw.io XML 结构校验：id 重复/悬空引用/几何异常/顶点重叠",
     "inputSchema": {"type": "object", "properties": {"xml": {"type": "string"}}, "required": ["xml"]}},
    {"name": "guiju_roundtrip", "description": "spec->mermaid->drawio->validate 一条龙自检",
     "inputSchema": {"type": "object", "properties": {"spec": {"type": "object"}}, "required": ["spec"]}},
    {"name": "guiju_reference", "description": "规矩能力与边界说明", "inputSchema": {"type": "object", "properties": {}}},
]


def _dispatch(name, args):
    args = args or {}
    if name == "guiju_spec_to_mermaid":
        return spec_to_mermaid(args.get("spec"))
    if name == "guiju_mermaid_to_drawio":
        return mermaid_to_drawio(args.get("mermaid", ""), args.get("title", "page 1"))
    if name == "guiju_validate_mermaid":
        return validate_mermaid(args.get("mermaid", ""))
    if name == "guiju_validate_drawio":
        return validate_drawio(args.get("xml", ""))
    if name == "guiju_roundtrip":
        return roundtrip(args.get("spec"))
    if name == "guiju_reference":
        return _ok({"name": "规矩 guiju", "version": __version__, "tools": [t["name"] for t in _TOOLS],
                    "boundary": "仅 flowchart 子集；确定性布局；不渲染图像；DOCTYPE 拒收"})
    return _err(f"未知工具：{name}", code="unknown_tool")


def serve_mcp():
    """JSON-RPC 2.0 over stdio（零依赖）。"""
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700, "message": f"解析错误：{e}"}}), flush=True)
            continue
        rid, method = req.get("id"), req.get("method", "")
        if method == "initialize":
            resp = {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "guiju", "version": __version__}}}
        elif method == "notifications/initialized" or method.startswith("notifications/"):
            continue
        elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": rid, "result": {"tools": _TOOLS}}
        elif method == "tools/call":
            params = req.get("params", {})
            out = _dispatch(params.get("name", ""), params.get("arguments"))
            resp = {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}}
        else:
            resp = {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32601, "message": f"未知方法：{method}"}}
        print(json.dumps(resp, ensure_ascii=False), flush=True)


# ---------------------------------------------------------------- CLI

_REFERENCE = """规矩 guiju —— 图表结构透镜（Mermaid 生成 / draw.io 转换 / 确定性校验）

子命令：
  spec2mmd <spec.json>          图规格 JSON -> Mermaid 文本
  mmd2drawio <diagram.mmd>      Mermaid -> draw.io XML（stdout）
  check-mmd <diagram.mmd>       Mermaid 校验（JSON 报告）
  check-drawio <page.xml>       draw.io XML 校验（JSON 报告）
  roundtrip <spec.json>         一条龙自检
  --mcp                         MCP stdio 服务模式

边界：仅 flowchart 子集；不渲染；DOCTYPE 拒收；重叠判定容差 1px。
"""


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(_REFERENCE)
        return 0
    if argv[0] == "--mcp":
        serve_mcp()
        return 0
    if len(argv) < 2:
        print(_REFERENCE)
        return 2
    cmd, path = argv[0], argv[1]
    with open(path, encoding="utf-8") as f:
        content = f.read()
    if cmd == "spec2mmd":
        out = spec_to_mermaid(json.loads(content))
    elif cmd == "mmd2drawio":
        out = mermaid_to_drawio(content)
    elif cmd == "check-mmd":
        out = validate_mermaid(content)
    elif cmd == "check-drawio":
        out = validate_drawio(content)
    elif cmd == "roundtrip":
        out = roundtrip(json.loads(content))
    else:
        print(f"未知子命令：{cmd}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
