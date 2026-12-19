# 更新日志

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
