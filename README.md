# IPF · 增量评审框架

**让 AI 一小步一小步做，每一步先过人这一关——把「事后返工」换成「事前确认」。**

零依赖 · 单文件 Python CLI（3.9+ 可跑）· MIT · 与 Agent 解耦：Claude Code / Codex / Cursor / DSH 都能用

[English](README.en.md) · [更新日志](CHANGELOG.md) · [为什么做它](#为什么做它)

> 你有没有过：AI 说「做好了」，你一看不是你要的；你随口一句需求，它脑补成另一件事，然后一路做下去；上下文一长，它只记得自己的总结，不记得你的原话。
>
> **IPF 就干一件事：让 AI 一小步一小步做，每一步先过人这一关。**
>
> 不是 Plan Mode（确认不落盘、跨会话就忘），也不是 Code Review（那是事后的）—— 是**写之前、写之后都得过的一道闸**：有未评审的卡，`gate` 直接 exit 1；Claude Code 的 PreToolUse 钩子挡住 Write/Edit。

## 为什么做它

我们用 AI 做长项目时，反复踩同一个坑：

- **上下文漂移**：会话一长，AI 只记得自己总结出来的版本，而不是你确认过的原话；
- **需求被转述冒充**：你随口一句需求，被 AI 补全成自己的理解，然后一路做下去；
- **一口气生成一大堆**：做到一半回头一看，不知道从哪一步起已经跑偏；
- **"做好了"没有证据**：AI 说完成了，但没有任何可复核的东西。

IPF 的做法很笨：**慢下来，一小步一小步来。** 每做一小块，先把这一块交到人面前确认；确认过的方向存成不可覆盖的锚点，之后每一步只认锚点原文，不认 AI 的记忆。

它不是银弹，也拦不住 AI 乱想。它只做两件事：让"跑偏的产出"落不了地，让"确认过的话"留得住。

## 30 秒看懂

```console
$ ipf anchor add --type requirement --title "角色移动" \
    --goal "速度 200px/s 是否跟手" --content "角色可以左右移动" \
    --quote "角色要能跑能跳，要跟手" --source claude
[ipf] 锚点已建: A-0001 [requirement] 角色移动 (pending)
[ipf] 待人类评审：`ipf review`。评审前请停下，不要继续产出下一单元。

$ ipf context
🛑 红灯：1 个 pending 未评审。现在只做一件事：把工作挂到已提交的卡上等评审；禁止开始下一单元。

$ ipf gate page.html            # 任何 Agent / 工具动手前自检
🛑 IPF 红灯：项目有未评审锚点 A-0001。……产出请用 `ipf artifact add <文件> --anchor A-0001` 挂到待评审卡上。
$ echo $?
1

$ ipf review                    # 人来看：pass / reject <说明> / amend <说明>
```

有待评审的卡时，新单元提交被拒绝、项目内写文件被拦；人评审通过（或驳回、打回修改）之后才继续。

## 核心概念

| 概念 | 一句话 |
|---|---|
| **锚点** `anchors/A-0001.json` | 人类确认过的需求、决策、风格、约定，存成带唯一 ID 的原文卡片，修订不覆盖（旧→`superseded`） |
| **红绿灯** | 有 pending 未评审 = 🛑 红灯：`anchor add` 被拒、`gate` 拒绝项目内写入；清空 = 🟢 绿灯 |
| **评审门** | 人类对 pending 卡给 pass / reject / amend；AI 拿不准时提交"选项+利弊"，人类 `ipf pick` 选定 |
| **最小验证单元** | 一次只做一个单元，绑定一个人类一眼可判的问题（`--goal`） |
| **需求原话** | requirement 卡必须附人类原话（`--quote`），且不挂产出——需求不被 AI 转述冒充 |
| **客观自证** | `--proof` 命令 exit 0 才允许提交，`ipf verify <id>` 可一键重跑复核 |
| **读痕** | 经 CLI 全文调取锚点会留记录（`.ipf/reads.jsonl`），评审时对照"它到底读没读" |

锚点状态：`pending` 待评审 / `active` 事实源 / `rejected` 被驳回（别重走）/ `superseded` 被新锚点取代（修订或已解答）。
锚点类型：`requirement`（**必须附人类原话**）/ `decision`（AI 提案、人类裁决）/ `style` / `convention`。

```
mygame/
├── anchors/        # 锚点：不可压缩的事实源（一卡一 JSON）
├── artifacts/      # 产出物：登记进来（项目内文件移入，项目外文件复制）
├── logs/           # 过程日志（可归档压缩）
├── .ipf/           # 索引、读痕、计数、brief 快照
└── ipf.config.json
```

## 快速开始

```bash
git clone https://github.com/Jiajihao2005/ai-review-gate.git
alias ipf='python3 /path/to/ipf/ipf.py'      # 或把 ipf.py 放进 PATH

ipf init mygame --mode review
cd mygame
```

每轮循环：

```bash
# 1. 开工先看红绿灯
ipf context
#    🟢 绿灯 = 可以做下一个单元
#    🛑 红灯 = 有 pending 未评审，只许把产出挂到待评审卡上，禁止开新单元（硬闸）

# 2. 绿灯时：做最小验证单元，挂起并绑定单一验证目标
ipf anchor add --type decision \
  --title "角色移动手感" \
  --goal "速度 200px/s 是否跟手" \
  --content "……" \
  --quote "你的原话照录（requirement 必填；decision 可不填）" \
  --refs A-0001 --source claude \
  --artifact move_demo.html --desc "最小移动 demo"

# 3. 停下，等人类评审（红灯从此亮起；通过后自动轻评估，回到 1）
ipf review          # 交互: pass | reject <说明> | amend <说明>（回车=pass，q=退出）

# 拿不准时：提交选项卡挂起，人类用 pick 选定
ipf anchor add --type decision --title "配色方案" --goal "选哪个" \
  --content "两个候选待选" \
  --choice "A|低饱和|耐看|寡淡" --choice "B|高饱和|醒目|腻" --source claude
ipf pick A-0006 B    # 问题卡 → superseded，决议卡（人类裁决）直接 active

# amend 闭环：你 amend 后，AI 读修订卡重做 → 产出挂修订卡 → 你验收修订卡
ipf artifact add new_demo.html --anchor A-0007
ipf review A-0007
```

## 接入你的 Agent（不只 DSH）

```bash
ipf rules install --all       # 协议写进 AGENTS.md / CLAUDE.md / .cursor/rules/ipf.mdc（幂等，可重复执行）
ipf hook install claude       # Claude Code：PreToolUse 红灯拦截 Write/Edit/MultiEdit/NotebookEdit；
                              #             SessionStart 自动注入协议与上工快照
ipf hook install git          # git pre-commit：红灯时拦截提交（--no-verify 可跳过）
ipf gate path/to/file         # 通用写闸：红灯且目标在评审项目内 → exit 1；任何工具/脚本可调
ipf protocol                  # 打印协议原文，DIY 粘贴到任意规则文件
```

DSH 用户：`plugins/ipf-gate` 仍是模式选择器里的"增量评审"模式（协议注入 + 写拦截），与上面几条互不干扰。

## 命令速查

| 命令 | 作用 |
|---|---|
| `ipf init <name> --mode review` | 新建项目（默认建 `./<name>/` 目录；`--path` 指定任意位置） |
| `ipf mode [review\|normal]` | 查看/切换模式（约定：Agent 不偷偷切） |
| `ipf status` | 项目状态、pending 提醒 |
| `ipf context [--type t] [--ids A-1,A-2] [--full] [--source 名]` | 红绿灯 + 按需调取锚点原文（全文展示记入读痕；默认索引页不算"读"） |
| `ipf anchor add --type … --title … --content … [--goal …] [--quote …] [--refs …] [--choice …] [--artifact …] [--proof …] [--source …]` | 提交锚点。review 模式：红灯时**硬拒绝**；--goal 必填；requirement 必须 --quote 且**不挂产出**；--proof 自证命令 exit 0 才可提交 |
| `ipf anchor revise <id> --content <新表述> [--note <原因>]` | 人类修订 active 锚点：旧→superseded，新直接生效（继承人类原话） |
| `ipf anchor list [--status …] [--type …]` | 列出锚点 |
| `ipf anchor show <id>` | 锚点详情 JSON（记入读痕） |
| `ipf review [<id>] [--pass \| --reject <说明> \| --amend <说明>]` | 人类评审（三种结果，flag 互斥；选项卡只许 reject 或退出后 pick） |
| `ipf pick <id> <label>` | 从选项卡选定（独立命令，不占评审结果枚举） |
| `ipf artifact add <文件> [--anchor <id>] [--desc …]` | 登记产出物（项目内的文件移入 `artifacts/`，项目外的复制进来）。红灯时只允许 `--anchor` 指向待评审卡；requirement 卡永不挂产出 |
| `ipf artifact list` | 列出产出物 |
| `ipf assess` | 手动触发轻评估 |
| `ipf check` | 一致性检查：未登记文件（疑似绕过 CLI 直写）+ 引用链完整性 |
| `ipf find <关键词> [--type t]` | 按关键词检索锚点内容（title/content/goal/quote） |
| `ipf brief [--mermaid] [--save]` | AI 上工快照（紧凑低 token）；--mermaid 出人看的思维导图；--save 存 .ipf/ 配合"压缩前先存" |
| `ipf verify <id>` | 复核 `--proof` 自证：项目根目录重跑命令，对照提交时记录的 exit code |
| `ipf gate <路径>` | 通用写闸（非 DSH 环境）：红灯且目标在评审项目内 → exit 1，任何工具都能调 |
| `ipf protocol` | 打印操作协议原文（可贴进任意 Agent 的规则文件） |
| `ipf rules install [--claude] [--cursor] [--all]` | 把协议写进 `AGENTS.md`（默认）/ `CLAUDE.md` / `.cursor/rules/ipf.mdc`，块级幂等 |
| `ipf hook install claude \| git` | 安装 Claude Code 钩子（项目 `.claude/settings.json`：PreToolUse 红灯拦截 + SessionStart 注入协议）或 git pre-commit 钩子（红灯拦截提交） |
| `ipf stats [--by-type]` | 按 source 的评审验收历史（样本<10 会提示不可信） |
| `ipf agent set <name> --desc <职责>` | 手写职责声明（路由不靠 AI 自评） |
| `ipf archive [--days N] [--compress]` | 归档/压缩 logs |

## 和常见做法比，IPF 多了什么

- **相对"每步停下来问" / Plan Mode**：确认结果**落盘**成带 ID 的锚点，跨会话、跨上下文压缩后按 ID 调原文；修订与被否决的方向都有历史。
- **相对手写 `SPEC.md` / `CLAUDE.md`**：状态机（pending/active/rejected/superseded）+ 修订链不覆盖 + "已否决，别重走"记忆 + `--proof` 可复核。
- **相对重量级规格工具**：零依赖、单文件、不绑定某个 Agent；通过 `AGENTS.md` / hooks 直接接入现有工具。
- **相对"让 AI 自己记"**：锚点原文是唯一事实源；AI 的提案（`decision`）和人的裁决分开存，需求只收人的原话。

## 边界（诚实声明）

- IPF **不拦截生成，只拦截落地**：AI 在脑子里或聊天里生成什么，框架管不着；它写进项目文件，闸才起作用。
- **读痕是证据，不是证明**：只能看到"经 CLI 调取过"，看不到"真的读了"。
- **"停下"仍靠协议 + 人在场**：框架拦不住 AI 继续输出，只能让它无处落地，并让你当场看见。
- **评审门是协议约束，不是身份认证**：同一台机器上，Agent 理论上可以绕开协议（用 Bash 直写，或自己调用 CLI）；钩子只覆盖它接入的那个工具。
- **主观/客观的边界由人类裁决**：AI 判不准什么该问；IPF 把"该问的事"做成专门通道，但用不用仍是模型行为。
- **单机零依赖是起点**：检索、artifact diff 等按真实需要长，不提前造。

## 已知缺口（未动）

- bash 直写绕过；钩子未覆盖 shell 命令。
- 检索：已提供 `ipf find` 关键词检索；语义/嵌入检索留给规模真正需要时。
- artifact 无 diff：改版是覆盖还是新登记未定。
- "当前步骤"记录：未做（红绿灯 + pending 已隐含"做到哪"）。
- 信任分级（哪些 Agent/类型可轻审）、source 名单校验：已识别，降级待做。

## 兼容性

- 旧项目无需迁移：所有新字段缺失时自动兜底；已存在的 pending 卡不受新硬闸追溯。
- `ipf.config.json` 的 version 字段只在新项目写入当前版本，旧项目保留旧值（无行为差异）。

## 开发

```bash
python3 -m py_compile ipf.py        # 语法检查
bash tests/smoke.sh                 # 冒烟测试（40 组断言）
```

## 一路怎么走过来的

- **v0.3 → v0.7**：人类评审门（pass/reject/amend）、选项卡 pick、提交硬闸与红绿灯、需求确认（需求卡必须附人类原话）、读痕（到底读没读卡）、一致性检查；
- **v1.x**：锚点索引 + 关键词检索（卡片多了不卡）、代码全量复查（原子写、友好报错、坏输入不烧 ID）；
- **v2.0**：站在前人肩膀上——`ipf brief` 上工快照（给 AI 的紧凑状态）、`--proof` 客观自证；
- **v2.1**：不只 DSH——通用写闸 `ipf gate`、协议写入 `AGENTS.md` / `CLAUDE.md`、Claude Code 钩子（PreToolUse 红灯拦截 + SessionStart 注入）、git pre-commit 钩子；文件锁、`ipf verify` 复核自证；
- **DSH 集成**：模式选择器里的"增量评审"模式（plugin/ipf-gate）。

完整变更见 [CHANGELOG.md](CHANGELOG.md)；各版本的详细说明与设计取舍收在下方折叠区。

<details>
<summary><b>历史版本说明（v0.5.0 – v2.1.0）与设计取舍</b></summary>

### v0.5.0 增量说明（本次交付）

目的对齐：**防"生成一堆不可用"**。上一版只有警告，AI 可以无视；这一版把产出落地变成硬约束。

1. **提交硬闸**：review 模式有 pending 未清时，`anchor add` 直接拒绝；`artifact add` 只允许把产出挂到待评审的卡上。批量发散的产出**落不了地**。
2. **context 红绿灯**：每步开工先看能不能动手（🟢/🛑），不再靠脑补。
3. **requirement 强制 `--quote`**：人的事实源只收人的原话；AI 的提案走 decision。堵死"AI 编的需求被 pass 成事实"。
4. **amend 闭环补全**：修订锚点 = 修改后的要求；AI 读它重做 → 产出挂它 → 人类验收它。之前这个闭环语义是洞。

试跑实证：真实项目 `trial-game` 中，A-0001 未评审时，我尝试提交第二单元、甩产出物文件，**均被硬闸拒绝（exit=1）**——"生成一堆"从"靠自觉"变成"落不了地"。

### 设计取舍（按约定列出）

- **硬闸放在"落地"，不在"生成"**：框架拦不住 AI 脑内/聊天里的批量生成，但拦得住它进入项目。生成一堆废料在聊天里，和落成 20 张卡 20 个文件，是两个问题——后者已封死，前者仍靠协议（见已知缺口）。
- **requirement 强制原话**：宁可让 AI 改走 decision 提案，也不让转述冒充需求。冷启动时 AI 的第一张卡就应该是 decision（提案），不是 requirement。
- **红灯下允许"挂产出到 pending 卡"**：amend 闭环需要这个口子；它不属于"开新单元"，属于"完成已提交的单元"。
- **评审结果仍只有三类**（pass/reject/amend）；pick 是独立命令；stats 不混入 pick。
- **读痕是弱信号，不是证明**：只能证明"近 24h 经 CLI 调取过"；CLI 之外读文件留不下痕。
- **强制 --goal 可能诱发 boilerplate**：接受，失效再改。

### v0.6.0：ipf check + DSH 插件硬闸

目的对齐继续：**防"生成一堆不可用"**。上一版封死了"落地要过闸"；试跑实测发现 AI 还能绕开 CLI 直写文件，这一版把两个口都补上。

CLI（v0.6.0，任何环境有效）：

1. `ipf check`：扫描项目目录里**未登记的文件**（疑似绕过 CLI 直写）和**引用链完整性**（坏引用/坏 parent/文件名与 id 不符/JSON 损坏）。
2. `context` 每步提示未登记文件数量——绕道直写至少**现形**。

DSH 插件硬闸（`plugins/ipf-gate/`，以 agent preset 形态安装，模式选择器里选 "IPF 增量评审" 即启用）：

3. **L3 工具级拦截**：红灯状态下，AI 对项目目录的 `write`/`edit`/`apply_patch` 被
   DSH 工具管线直接拒绝，附言指路"先 review / 用 artifact add 挂产出"。**实测：红灯时我尝试直写
   trial-game 里的文件，被拦（返回拒绝原因）；只读和 CLI 路径不受限。**
4. **L2 协议注入**：IPF 操作纪律（红灯先 context、一轮一单元、拿不准交选项、requirement 必带原话、
   动手先读锚点）注入系统提示词，新会话自动在场（本会话属旧会话，注入效果待新会话验证）。

诚实边界（照说不误）：

- **bash 不受限**：shell 命令无法可靠解析写入路径，AI 仍可用 bash 绕道直写——配套防线是
  `ipf check`（现形）+ 人类评审在场。
- 相对路径写入需配置 `sessionWorkspace` 才命中；插件只对 DSH 内 Agent 生效。
- 插件配置在该模式的 `ipf-gate` 插件 config 里（projects / sessionWorkspace），
  经 DSH 模式编辑器修改；新会话生效。

### v0.7.0：需求确认机制

**需求确认机制**——把"先明确需求再动手"焊进框架，不靠 AI 自觉。
（试跑实证：AI 会把"增量游戏"这种有歧义的需求自己猜一个读法就动手做。）

1. **requirement 卡不挂产出**：`anchor add --artifact` / `artifact add --anchor` 遇到
   requirement 一律拒绝。需求的唯一终点是人类的 pass（= 确认理解一致），确认前 AI 落不了地。
2. **amend 按类型分支**：requirement 修订卡提示"先 review 确认需求（pass 才生效），确认前不产出"；
   其他类型保持重做闭环。
3. **review 展示 requirement 卡时显示【需求确认】**：AI 的理解与人类原话一致才 pass，
   不一致用 amend 说清楚。
4. **L2 插件协议新增第 6 条**：需求未确认不产出；需求有歧义先问人类，不要自己猜。

### v2.0.0：站在前人肩膀上

调研了 Spec Kit / CodexSpec / MemoryMaster / phases-oss / EntireContext / iterion 等
现有工具（见 meta 项目评估卡），借鉴两件并落地：

1. **`ipf brief`（AI 上工快照）**：一行一卡 ≈ 20-40 token，100 张卡 ≈ 2-4k token——
   给 AI 每轮开工、新会话接手、上下文压缩前恢复用；`--mermaid` 出人/GitHub 看的思维导图；
   `--save` 存 `.ipf/brief.md`，为"压缩前先存"做准备。
2. **`--proof` 客观自证**：提交时跑一条可复跑命令，exit 0 才允许挂起，证据存卡、评审展示
   （借鉴 phases-oss 的 proof 机制，把"客观内容自行处理"机械化）。

### v2.1.0：不只 DSH——通用硬闸与协议接入

CLI 本来就不依赖平台；这一版把原来只在 DSH 插件里的两件事——**协议注入 + 红灯写闸**——做成任何 Agent / 工具都能调用的一等命令：

- **`ipf gate <路径>`**：通用写闸。红灯时目标文件在评审项目内 → 退出码 1（拒绝）并说明原因；否则 0。任何工具、钩子、脚本都能调。
- **`ipf protocol`**：打印操作协议原文（7 条纪律）。**`ipf rules install [--claude] [--cursor] [--all]`** 把它写进 `AGENTS.md`（默认）/ `CLAUDE.md` / `.cursor/rules/ipf.mdc`，块级幂等、可重复执行。
- **Claude Code**：`ipf hook install claude` 写入项目 `.claude/settings.json`——
  `PreToolUse` 钩子在红灯时拒绝 `Write / Edit / MultiEdit / NotebookEdit`；
  `SessionStart` 钩子在新会话开始时自动把协议注入上下文（入口命令：`ipf hook claude`，读 stdin JSON）。
- **git**：`ipf hook install git` 写入 `.git/hooks/pre-commit`——评审模式有 pending 时拦截提交（`git commit --no-verify` 可跳过）。
- **DSH 插件不变**（`plugins/ipf-gate`）：仍是模式选择器里"增量评审"模式的硬闸，和上面几条互不干扰。
- 诚实边界不变：Bash 直写拦不住（钩子只覆盖它接入的那个工具）；规则文件只是"注入"，没有强制力，硬闸靠 `gate` / 钩子 / CLI 自身拒绝。

</details>

---

本项目由 AI 辅助开发并持续迭代，欢迎 issue / PR / 挑毛病。

**作者的其他项目**：[roundtable-sandbox](https://github.com/Jiajihao2005/roundtable-sandbox) —— 把几个 AI 放到同一张圆桌的行为实验沙盒（AI 圆桌 / AI 斗蛐蛐）：它们自己聊、自己拉人、自己踢人；可回放、可复盘、能真放权。

**关键词 / Keywords**：增量评审 · 增量开发 · 人机协作 · AI 编程 · Claude Code · Codex · Cursor · DSH · context engineering · human-in-the-loop · spec-driven development · incremental review · AI coding agents
