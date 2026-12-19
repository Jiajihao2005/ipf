# IPF 硬闸（IPF gate）

给 [IPF 增量评审创作框架](../../README.md) 配的 DSH 专用硬闸：当配置的 IPF 评审项目里有
`pending`（未评审锚点，红灯）时，**拦截 AI 对项目目录内文件的直接写入**
（`write` / `edit` / `apply_patch`），并把 IPF 操作协议注入系统提示词。

## 行为

- 项目 `anchors/` 里存在 `status: pending` 的锚点 → 对该项目目录的任何文件写入被拒绝，
  拒绝原因直接告诉 AI：先让人类 `ipf review`，产出只能经 `ipf artifact add --anchor <id>`
  挂到待评审卡上。
- 评审清空（绿灯）→ 写入恢复正常。
- 只读工具（read / glob / grep / bash 读取）不受限。
- 系统提示词注入 5 条操作纪律（红灯先 context、一轮一单元、拿不准交选项等）。

## 配置

在 bundle 的 `cordis.patch.yml` 里改：

```yaml
config:
  projects:            # 要硬闸的 IPF 项目目录（绝对路径，可多个）
    - /path/to/project-a
    - /path/to/project-b
  sessionWorkspace: /path/to/workspace   # 相对路径 file_path 按此解析（可选）
```

改配置后需让插件重新加载（重启会话或重装 bundle）。

## 诚实边界（设计上不设防的部分）

- **bash 不受限**：shell 命令无法可靠解析写入路径，AI 仍可用 bash 直写文件绕过。
  配套防线是 CLI 的 `ipf check`（未登记文件现形）和人类评审在场。
- 相对路径写入只有配置了 `sessionWorkspace` 才能命中。
- 只对 DSH 内的 Agent 生效；其他环境请依赖 CLI 硬闸（`anchor add` / `artifact add`
  在红灯时直接拒绝）。
- 协议文本是全局注入的，不区分会话是否真的在项目里工作（v1 简化）。
