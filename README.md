<!-- mcp-name: io.github.tanbopiao/guiju -->
# 规矩 guiju

> 不以规矩，不能成方圆。——《孟子·离娄上》

单文件纯标准库的**图表结构透镜**：图规格生成 Mermaid、Mermaid 转 draw.io XML、以及一条确定性的结构校验链（id 重复、悬空引用、几何异常、顶点重叠、DOCTYPE 拒收）。CLI、MCP stdio、库三种形态，零依赖。

## 出处与上游取舍

灵感来自 [DayuanJiang/next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io)（Apache-2.0，对话生成 draw.io 图）：它让 LLM 直改 mxGraph XML，靠截图自检与版本卡做三层修正，但缺一个**不依赖视觉模型的确定性校验层**。

规矩只取这一层，独立重写、无任何代码血缘：

| | next-ai-draw-io | 规矩 guiju |
|---|---|---|
| 形态 | Next.js 全栈应用 + Playwright 截图 | 单文件纯标准库（~470 行） |
| 校验 | 视觉模型看截图 | 确定性规则：XML 良构 / id 重复 / 悬空引用 / 零尺寸 / 负坐标 / 顶点重叠 |
| 依赖 | Node 全家桶 + 浏览器 | 无 |
| 定位 | 生成与迭代 | 生成前置校验 + 任意 draw.io 文件的静态体检 |

## 用法

### CLI

```bash
python guiju.py spec2mmd graph.json      # 图规格 JSON -> Mermaid 文本
python guiju.py mmd2drawio diagram.mmd   # Mermaid -> draw.io XML（stdout）
python guiju.py check-mmd diagram.mmd    # Mermaid 校验（JSON 报告）
python guiju.py check-drawio page.xml    # draw.io XML 校验（JSON 报告）
python guiju.py roundtrip graph.json     # spec->mermaid->drawio->validate 一条龙
python guiju.py --mcp                    # MCP stdio 服务
```

图规格格式：`{"direction":"TD","nodes":[{"id":"A","label":"开始","shape":"stadium"}],"edges":[{"from":"A","to":"B","label":"下一步","style":"-->"}]}`。
节点 shape 支持 `rect / round / stadium / diamond / circle / hex`；边 style 支持 `--> / --- / ==> / -.-> / -. - / ~~~`。

### MCP stdio

六个工具，均 `guiju_` 前缀：`guiju_spec_to_mermaid`、`guiju_mermaid_to_drawio`、`guiju_validate_mermaid`、`guiju_validate_drawio`、`guiju_roundtrip`、`guiju_reference`。JSON-RPC 2.0 over stdio，零依赖，`initialize → tools/list → tools/call`。

### 库

```python
import guiju
r = guiju.roundtrip(spec)   # {"ok": True, "data": {"mermaid":…, "drawio":…, "validation":…}}
```

## Agent 一键接入

```bash
# 启用 Actions 即开始按 5 分钟节奏探测（配置见 README）
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)

## 如实边界

- 仅支持 Mermaid **flowchart 子集**（节点/边/标签/方向/六种形状/六种连线），不支持子图、样式类、交互；
- 布局为确定性最长路径分层，不追求美观，追求可复现与零重叠；
- 校验是静态规则，不渲染图像，不模拟 draw.io 渲染器差异；
- 出于安全，含 `<!DOCTYPE` / `<!ENTITY` 的 XML 一律拒收；
- 重叠判定容差 1px，可调。

## 自测

```bash
python test_guiju.py   # 30 用例：正例、边界、恶意输入（DOCTYPE/坏XML/悬空引用）、MCP 往返
```

性能实测：1500 节点 / 1498 边往返 0.63s，子进程内存峰值 23.2 MB。

## 复刻哲学

功能可以复刻、架构可以复刻、逻辑可以复刻——代码算子由自己生成完善，达到同样的功能与能力，而资源占用降低一个数量级。

## 致谢

- [next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io)（Apache-2.0）：对话生图的赛道启发与「缺校验层」的差距结论来源。本项目与其无代码血缘。
- 命名出自《孟子·离娄上》：「不以规矩，不能成方圆。」

## 许可证

MIT

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（44 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
