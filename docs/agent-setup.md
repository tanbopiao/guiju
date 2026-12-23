# Agent 自装手册 — guiju

## 1. 环境确认

```bash
python3 --version   # >=3.9
```



## 2. 安装

本仓为 GitHub Actions 探测仓，无 PyPI 包。使用方式：

```bash
git clone https://github.com/tanbopiao/guiju.git
# 在仓库 Secrets 配置 SERVER_HOST（可选，默认 api.huodouai.com）
# 如需重启保险丝，配置 TENCENT_SECRET_ID / TENCENT_SECRET_KEY
# 启用 Actions 即开始按 5 分钟节奏探测
```

## 3. 验证

```bash
python test_guiju.py
```

自检全绿即安装成功。

## 4. 首次调用自检

启用 Actions 后等一轮探测运行，确认运行记录出现且无报错。

## 5. 常见问题

- **安装失败**：确认 Python 版本满足 >=3.9；纯标准库实现，无需额外系统依赖。
- **自检不过**：先确认在仓库根目录或包已正确安装；再对照 README 的「如实边界」节，部分能力有平台降级（如非 Linux 的资源检查占位）。
- **MCP 连不上**：核对配置片段中的路径为绝对路径；stdio 服务启动后无输出属正常，等待客户端握手。
