---
name: guiju
description: 单文件纯标准库图表结构透镜：图规格生成 Mermaid、Mermaid 转 draw.io XML、确定性结构校验（id 重复/悬空引用/几何异常/DOCTYPE 拒收），CLI、MCP stdio、库三形态。需要生成或校验流程图时使用。
---

# guiju

规矩 guiju 只取 next-ai-draw-io 缺的那一层——不依赖视觉模型的确定性校验，独立重写、无任何代码血缘。

## 何时使用

- 需要把图规格 JSON 确定性地生成 Mermaid 或 draw.io XML
- 需要在渲染前静态校验 Mermaid/draw.io 文件的结构合法性
- 需要零依赖的 MCP 图表工具

## 最小用法

```bash
python guiju.py spec2mmd graph.json      # 图规格 JSON -> Mermaid 文本
python guiju.py mmd2drawio diagram.mmd   # Mermaid -> draw.io XML（stdout）
python guiju.py check-drawio page.xml    # draw.io XML 校验（JSON 报告）
python guiju.py roundtrip graph.json     # spec->mermaid->drawio->validate 一条龙
python guiju.py --mcp                    # MCP stdio 服务
```

## 自检

```bash
python test_guiju.py
```
