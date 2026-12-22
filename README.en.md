# IPF — Incremental Review Framework

**Make your AI coding agent work one small step at a time, with a human checkpoint on every step.**
Replace "rework after the fact" with "confirm before it happens".

Zero-dependency, single-file Python CLI (Python 3.9+) · MIT · agent-agnostic: Claude Code / Codex / Cursor / DSH …

[中文版 README](README.md) · [Changelog](CHANGELOG.md)

> Not a Plan Mode (confirmations do not persist), and not an after-the-fact code review — **a gate both before and after the write**: pending anchors make `gate` exit 1, and the Claude Code PreToolUse hook blocks Write/Edit.

## The problem

When you give an AI agent a long task, it drifts:

- **Context drift** — after a long session or a context compaction, the agent works from its own summary, not from what you actually confirmed;
- **Requirement laundering** — it fills the gaps in your vague request with its own interpretation, then builds on it;
- **Runaway generation** — it writes dozens of files in one go; you only notice the wrong turn later;
- **"Done" with no evidence** — the agent says it's finished, and there is nothing reproducible to check.

IPF is a deliberately boring answer: **go slower, one small step at a time.** Each small unit goes to a human gate first; confirmed decisions are stored as immutable, ID-addressable **anchors** on disk; every later step re-reads the anchor text instead of trusting model memory.

## How it works

| Concept | In one line |
|---|---|
| **Anchor** `anchors/A-0001.json` | A human-confirmed requirement / decision / style, with a unique ID, read verbatim, revisions never overwrite (old → `superseded`) |
| **Traffic light** | Pending anchors = 🛑 red: `anchor add` is refused, `gate` blocks writes inside the project. Cleared = 🟢 green |
| **Review gate** | The human gives each pending card pass / reject / amend. When unsure, the AI submits options; the human picks with `ipf pick` |
| **Minimal unit** | One unit at a time, bound to one question a human can judge at a glance (`--goal`) |
| **Verbatim requirement** | `requirement` cards must carry the human's exact words (`--quote`) and cannot attach artifacts — AI paraphrases cannot pose as requirements |
| **Reproducible proof** | `--proof` runs a command; only exit 0 allows submission. `ipf verify <id>` re-runs it later |
| **Read trace** | Fetching an anchor's full text via the CLI is logged (`.ipf/reads.jsonl`) — the reviewer can see whether the agent actually read the card |

Anchor statuses: `pending` / `active` (fact source) / `rejected` (do not re-walk) / `superseded`.
Anchor types: `requirement` / `decision` / `style` / `convention`.

```
mygame/
├── anchors/        # anchors: the incompressible fact source (one JSON per card)
├── artifacts/      # registered outputs
├── logs/           # process log (archivable)
├── .ipf/           # index, read trace, counters, brief snapshot
└── ipf.config.json
```

## 30-second demo

```console
$ ipf anchor add --type requirement --title "Player movement" \
    --goal "Does 200px/s feel responsive?" --content "Player can move left and right" \
    --quote "Player should run and jump, and feel responsive" --source claude
[ipf] 锚点已建: A-0001 [requirement] Player movement (pending)
[ipf] 待人类评审：`ipf review`。评审前请停下，不要继续产出下一单元。

$ ipf context
🛑 红灯：1 个 pending 未评审。现在只做一件事：把工作挂到已提交的卡上等评审；禁止开始下一单元。

$ ipf gate page.html
🛑 IPF 红灯：项目有未评审锚点 A-0001。……产出请用 `ipf artifact add <文件> --anchor A-0001` 挂到待评审卡上。
$ echo $?
1

$ ipf review        # human: pass | reject <note> | amend <note> (or ipf pick)
```

(The CLI messages are in Chinese for now; commands and flags are ASCII.)

## Quick start

```bash
git clone https://github.com/Jiajihao2005/ai-review-gate.git
alias ipf='python3 /path/to/ipf/ipf.py'

ipf init mygame --mode review
cd mygame

ipf context                # 1. check the traffic light
ipf anchor add ...         # 2. on green: do one minimal unit, submit it as pending
ipf review                 # 3. stop; the human reviews
```

Minimal loop with artifacts:

```bash
# submit a unit with an output file and a reproducible check
ipf anchor add --type decision --title "Movement feel" \
  --goal "Does 200px/s feel responsive?" --content "…" \
  --refs A-0001 --source claude \
  --artifact move_demo.html --desc "minimal movement demo" \
  --proof "node check.js"          # exit 0 required to submit

ipf review                         # pass / reject / amend
ipf verify A-0002                  # re-run the proof command and compare exit code
```

## Plug into your agent (not DSH-only)

```bash
ipf rules install --all   # write the protocol into AGENTS.md / CLAUDE.md / .cursor/rules/ipf.mdc (idempotent)
ipf hook install claude   # Claude Code: PreToolUse denies Write/Edit/MultiEdit/NotebookEdit while red;
                          # SessionStart injects the protocol
ipf hook install git      # git pre-commit: blocks commits while red (--no-verify overrides)
ipf gate path/to/file     # generic write gate: exit 0 allow / exit 1 deny — callable by any tool
ipf protocol              # print the protocol text for any other rules file
```

DSH users: `plugins/ipf-gate` provides the same thing as a mode/preset ("增量评审"), unchanged and independent.

## Main commands

| Command | What it does |
|---|---|
| `ipf init <name> --mode review` | Create a project |
| `ipf context [--ids A-1,A-2] [--type t] [--full]` | Traffic light + fetch anchor text on demand (logged in read trace) |
| `ipf anchor add --type … --title … --content … [--goal …] [--quote …] [--refs …] [--choice …] [--artifact …] [--proof …]` | Submit an anchor; red-light and requirement/quote rules are enforced |
| `ipf review [<id>] [--pass \| --reject <note> \| --amend <note>]` | Human review |
| `ipf pick <id> <label>` | Choose one of the submitted options |
| `ipf artifact add <file> [--anchor <id>]` | Register an output (files inside the project are moved to `artifacts/`, outside files are copied) |
| `ipf anchor revise <id> --content <new>` | Human revision of an active anchor (old → superseded) |
| `ipf brief [--mermaid] [--save]` | Compact status snapshot for AIs; `--mermaid` renders a mind map |
| `ipf verify <id>` | Re-run the anchor's `--proof` command and compare the exit code |
| `ipf check` | Consistency check: unregistered files + broken reference chains |
| `ipf gate <path>` / `ipf protocol` / `ipf rules install` / `ipf hook install claude\|git` | Agent-agnostic gate, protocol and hook integration |

## Why not just…?

- **…stop and ask each step / Plan Mode?** The confirmation is *persisted* as an ID-addressable anchor; after a context compaction or a new session the agent re-reads the original text, and revisions/rejections keep their history.
- **…a hand-written `SPEC.md` / `CLAUDE.md`?** IPF adds a state machine (pending/active/rejected/superseded), non-overwriting revisions, a "rejected — do not re-walk" memory, and reproducible proof checks.
- **…a heavyweight spec tool?** Zero dependencies, one file, no agent lock-in; plugs in via `AGENTS.md` / hooks.
- **…trusting the AI's memory?** The anchor text is the single source of truth; the AI's proposals (`decision`) and the human's rulings are stored separately.

## Honest limitations

- IPF **blocks landing, not generating**: whatever the AI writes in its head or chat is out of reach; the gate acts when files enter the project.
- **Read trace is evidence, not proof**: it shows "fetched via the CLI", not "actually read".
- **"Stop" still relies on protocol + a human present**: the framework can't stop the AI from talking; it only gives its output nowhere to land and makes it visible.
- **The review gate is a protocol constraint, not authentication**: on the same machine an agent can technically bypass it (write via Bash, or call the CLI itself); hooks only cover the tool they are attached to.
- **Single-machine, zero-dependency by design**: search, artifact diff, etc. will grow when real needs arrive.

## Development

```bash
python3 -m py_compile ipf.py        # syntax check
bash tests/smoke.sh                 # smoke tests (40 groups)
```

---

This project is developed with AI assistance and iterated continuously. Issues / PRs / criticism are welcome.

**Other project by the author**: [roundtable-sandbox](https://github.com/Jiajihao2005/roundtable-sandbox) — an AI roundtable behavior sandbox (put a few LLMs at one table and watch them talk / invite / kick).

**Keywords**: incremental review · incremental development · human-in-the-loop · AI coding · Claude Code · Codex · Cursor · DSH · context engineering · spec-driven development · AI coding agents
