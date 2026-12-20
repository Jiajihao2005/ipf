# 更新日志

## 2.1.0（不只 DSH：通用硬闸 + 协议接入）

把原来只在 DSH 插件里的"协议注入 + 红灯写闸"做成任何 Agent / 工具都能调用的 CLI 一等命令：

- **`ipf gate <路径>`**：通用写闸。红灯（有 pending 锚点）且目标在评审项目内 → exit 1 + 原因；否则 exit 0
- **`ipf protocol`**：打印操作协议原文（7 条纪律）
- **`ipf rules install [--claude] [--cursor] [--all]`**：协议写进 `AGENTS.md`（默认）/ `CLAUDE.md` /
  `.cursor/rules/ipf.mdc`，块标记幂等，可重复执行
- **Claude Code 钩子**：`ipf hook install claude` 写项目 `.claude/settings.json`——
  `PreToolUse` 红灯时拒绝 `Write/Edit/MultiEdit/NotebookEdit`，`SessionStart` 自动注入协议；
  入口 `ipf hook claude` 读 stdin JSON，输出 `permissionDecision: deny` / `additionalContext`
- **git 钩子**：`ipf hook install git` 写 `.git/hooks/pre-commit`，红灯时拦截提交（`--no-verify` 可跳过）；
  不覆盖已有非 ipf 的 pre-commit 钩子
- **`ipf verify <id>`**：复核 `--proof` 自证——项目根目录重跑命令、对照提交时记录的 exit code；
  `--proof` 提交时也固定在项目根目录执行，保证可复跑
- **修复**：项目内产出登记后移入 `artifacts/`（此前复制后源文件留在根目录，被 `ipf check` 一直报未登记）；
  移动后清理留下的空目录；项目外文件保持复制语义
- **修复**：`anchor revise` 继承原锚点的 `--quote`（requirement 修订不再丢人类原话）
- **修复**：读痕只记真实调取的锚点（不存在的 ID 不记；默认索引页不写空读痕）
- **修复**：选项卡 `review` 按回车干净退出并提示 `ipf pick`（不再报错）
- **修复**：锚点索引签名细化到每个文件的 文件名+大小+mtime；`ipf check` 不再把 `AGENTS.md` / `CLAUDE.md` /
  `.claude` / `.cursor` / `.codex` / `.git` 等 Agent 配置文件当未登记产出
- **并发**：`next_id` / `log` / `record_read` / 索引 / 产出索引的读-改-写加 `fcntl.flock` 文件锁
  （非 POSIX 环境退化为无锁）；`atomic_write` 临时文件带 PID

## 2.0.0（2026-12-20）

站在前人肩膀上（调研 [Spec Kit](https://github.com/github/spec-kit)、[CodexSpec](https://github.com/Zts0hg/codexspec)、[MemoryMaster](https://pypi.org/project/memorymaster/)、[phases-oss](https://pypi.org/project/phases-oss/)、[EntireContext](https://pypi.org/project/entirecontext/) 等）：

- **`ipf brief`（AI 上工快照）**：紧凑低 token 的项目状态（红绿灯、active 一行一卡、pending、
  最近否决、下一步提示）；`--mermaid` 出人看的思维导图（GitHub 直接渲染）；`--save` 存 `.ipf/`
- **`--proof` 客观自证**：提交时跑可复跑命令，exit 0 才允许挂起，证据存卡并在评审时展示

## 1.0.0（2026-12-19）

首个正式发布。包含 v0.3.0 → v0.7.0 的全部功能：

- **锚点事实源**：一锚点一 JSON（`A-xxxx`），状态 pending / active / rejected / superseded，修订不覆盖、历史全留
- **最小验证单元 + 人类评审门**：评审三类结果（pass / reject / amend）；`--goal` 强制绑定单一验证问题
- **选项卡 + pick**：AI 拿不准时提交"选项+利弊"挂起，人类 `ipf pick <id> <label>` 选定，决议卡直接生效
- **提交硬闸**：红灯（有 pending）时 `anchor add` / `artifact add` 拒绝；`context` 红绿灯
- **需求确认机制**：requirement 必须附人类原话（`--quote`）、不挂产出；amend 修订卡先确认需求再开工
- **读痕**：`context` / `anchor show` 的调取记入 `.ipf/reads.jsonl`，提交与评审时对照"到底读没读"
- **轻评估 / stats 边界画像 / agent 职责声明 / logs 归档压缩**
- **`ipf check`**：未登记文件（疑似绕过 CLI 直写）扫描 + 引用链完整性检查
- **DSH 集成**（`plugins/ipf-gate`）：模式选择器里的 "IPF 增量评审" 模式（agent preset）；选中即注入操作协议并拦截红灯项目内的文件写入，其它模式零干预
- 29 项冒烟测试（`tests/smoke.sh`）
