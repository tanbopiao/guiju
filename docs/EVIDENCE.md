# EVIDENCE · 声称即对账

## 声称即对账表

| 产品声称 | 证据类型 | 如何复现 | 预期结果 |
| --- | --- | --- | --- |
| spec→mermaid→drawio→validate 一条龙往返 | 功能实测 | python guiju.py roundtrip graph.json | 输出 mermaid、drawio 与校验报告，ok: true |
| 确定性校验链：id 重复、悬空引用、零尺寸、负坐标、顶点重叠、DOCTYPE/ENTITY 拒收 | 边界实测 | python test_guiju.py（含恶意输入用例） | 恶意输入被拒收并给出结构化错误 |
| 1500 节点 / 1498 边往返 0.63s，子进程内存峰值 23.2 MB | 性能实测（README 口径） | 构造同规模图重跑 roundtrip | 数量级一致；绝对值随机器浮动 |
| 30 用例自测全绿 | 自测脚本 | python test_guiju.py | 全部用例通过，退出码 0 |

> 性能与规模数字以本机重跑为准；本表不承诺跨机一致的具体数值。

## 一键复现

```bash
python guiju.py spec2mmd graph.json      # 图规格 JSON -> Mermaid 文本
python test_guiju.py
```

## 回链

维护者站点与成果总册：[huodouai.com](https://huodouai.com)