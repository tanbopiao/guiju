# AGENTS.md — 给智能体的仓库说明

**guiju**：规矩 guiju 只取 next-ai-draw-io 缺的那一层——不依赖视觉模型的确定性校验，独立重写、无任何代码血缘。

## 仓库结构

- `guiju.py（单文件主体：生成＋转换＋校验＋MCP）`
- `test_guiju.py（30 用例：正例、边界、恶意输入、MCP 往返）`
- `pyproject.toml`
- `server.json`

## 常用命令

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

## 约定

- 修改代码后先跑自检再提交；自检命令见上。
- 只注入缺失项，已有内容只增不改不删。
- 公开仓不含凭据、内部标识与数据目录；push 前核对 `git status`。

## 归属与上游

灵感来自 DayuanJiang/next-ai-draw-io（Apache-2.0）；独立重写，无代码血缘。

## 给智能体的提示

- 本仓定位与用法以 README 为准；接入步骤见 `docs/agent-setup.md`；声称与对账见 `docs/EVIDENCE.md`。
