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
- 系统提示词注入 7 条操作纪律（红灯先 context、一轮一单元、拿不准交选项等）。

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
- 只对 DSH 内的 Agent 生效；其他环境请看下面的"非 DSH 接入"。
- 协议文本是全局注入的，不区分会话是否真的在项目里工作（v1 简化）。

## 非 DSH 接入（v2.1.0 起，CLI 自带）

不用本插件也能拿到同样的"协议注入 + 红灯写闸"：

- `ipf gate <路径>`：通用写闸，红灯且目标在评审项目内 → exit 1；任何工具/钩子可调。
- `ipf rules install [--claude] [--cursor] [--all]`：协议写进 `AGENTS.md` / `CLAUDE.md` / `.cursor/rules/ipf.mdc`。
- `ipf hook install claude`：写入项目 `.claude/settings.json`（PreToolUse 红灯拦截 + SessionStart 注入协议）。
- `ipf hook install git`：写入 `.git/hooks/pre-commit`，红灯时拦截提交（`--no-verify` 可跳过）。
- 边界同上：钩子只覆盖它接入的那个工具；Bash 直写仍拦不住。
