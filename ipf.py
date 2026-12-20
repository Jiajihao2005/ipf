#!/usr/bin/env python3
"""ipf - 增量评审创作框架 CLI

核心原则：
  锚点 = 不可压缩层（方向判断，带ID，原文调取；修订不覆盖，历史全留）
  logs = 可压缩层（过程，可归档）
  不依赖模型记忆，每步读相关锚点原文

v0.3.0 相对 v0.2.0 的变更：
  + anchor revise <id>：人类修订 active 锚点（旧→superseded，新锚点直接 active）
  + review 时展示引用锚点原文（--refs 对照）
  + anchor add 校验 --refs / --parent 必须存在，坏引用不再静默入库
  + 轻评估不再生成锚点：写入 .ipf/assessments.jsonl，避免污染索引与自身指标
  + context 默认索引排除 assessment；新增"已否决"紧凑列表（防重走老路）
  + artifact add 先校验锚点再拷贝；评审模式有 pending 时提示
  + amend 修订锚点带 refs=[原锚点]
  + stats 排除 source=human/system（边界画像只给 AI 画）
  + 修复 init <name> 不建子目录的问题（与文档用法 `init mygame; cd mygame` 不符）

v0.4.0 相对 v0.3.0 的变更：
  + 读痕：context/anchor show 的调取记入 .ipf/reads.jsonl（只有全文展示才算调取）；
    anchor add 对"声明引用但近24h无调取记录"打警告（读痕已建立时）；
    review 时每个引用锚点旁显示最近调取时间（"没真读卡"从不可见变成可核对；
    证据不是证明，CLI 之外读文件留不下痕，仍靠人类裁决）
  + 选项卡 + pick（独立命令，经设计审查修正）：不确定处提交带 --choice 选项的
    pending 卡，人类 `ipf pick <id> <label>` 直接生成 active 决议卡
    （人类裁决=事实源），问题卡 → superseded；评审结果仍只有三类，边界不变
  + 对选项卡 pass/amend 直接报错（防"待选问题"变成"事实源"）；review 三个 flag 互斥
  + review 模式强制 --goal 非空（最小验证单元 = 绑定一个人类一眼可判的问题）
  + --quote 字段存人类原话（可选；requirement/convention 缺 quote 时警告，不强制）

v0.5.0 相对 v0.4.0 的变更（目的对齐：防"生成一堆不可用"）：
  + 提交硬闸：review 模式有 pending 未清时，anchor add 直接拒绝；
    artifact add 只允许把产出挂到待评审的卡上，禁止开新单元
  + context 红绿灯：每步先看能不能动手
  + requirement 强制 --quote：人的事实源只收人的原话，AI 提案走 decision
  + amend 闭环补全：修订锚点=修改后的要求，产出挂它、人验收它

v0.6.0 相对 v0.5.0 的变更：
  + ipf check：未登记文件扫描（疑似绕过 CLI 直写）+ 引用链完整性
  + context 提示项目目录里的未登记文件数量（绕道直写至少现形）

v0.7.0 相对 v0.6.0 的变更（需求确认机制：把"先明确需求再动手"焊进框架，
而不是靠 AI 自觉——试跑实证：AI 会拿不准就猜）：
  + requirement 卡不挂产出：anchor add --artifact / artifact add --anchor
    遇到 requirement 一律拒绝（需求先 pass 确认，再开工做单元）
  + amend 按类型分支：requirement 的修订卡走"先确认需求"（pass 才生效），
    不提示"重做本单元"；其他类型保持重做闭环
  + review 展示 requirement 卡时加"需求确认"提示：AI 理解与人类原话一致才 pass

v1.0.0 = 首个正式发布（内容为 v0.3.0 ~ v0.7.0 全部变更）。

v1.0.1：
  + 评估先行：init 与 context 提示"项目第一步先评估（范围/现状/路线），
    评估卡经人类确认后再开工"

v1.1.0：
  + 锚点索引：.ipf/index.json 缓存元数据（目录签名陈旧检测，手改文件自动重建）；
    context/status/review/add 等高频读不再全量扫描锚点文件
  + ipf find <关键词>：锚点内容关键词检索（title/content/goal/quote）

v1.1.1（代码全量复查）：
  + 原子写：锚点/配置/计数器/索引写入走临时文件+替换，防中断损坏
  + 配置损坏时报友好错误，不再裸堆栈
  + anchor add 先校验 --artifact 文件存在（不烧 ID、不留半成品锚点）
  + agent set 必须带 --desc；archive --compress 只打包本次归档文件
  + last_fetch 倒序扫描（时间有序时早停）

v2.0.0（站在前人肩膀上）：
  + ipf brief --mermaid：项目总览思维导图（GitHub 直接渲染），一眼看全貌
  + --proof 客观自证：提交时跑一条可复跑命令，exit 0 才允许挂起，
    结果存卡；评审时摆出自证证据（"客观内容自行处理"机械化）

v2.1.0（不只 DSH：通用硬闸 + 协议接入）：
  + ipf gate <路径>：通用写闸（红灯且目标在评审项目内 → exit 1），任何外部工具可调
  + ipf protocol / ipf rules install：协议原文打印 + 写入 AGENTS.md / CLAUDE.md /
    .cursor/rules/ipf.mdc（块级幂等）
  + ipf hook claude（PreToolUse 拦截 + SessionStart 注入）/ ipf hook install claude|git
  + ipf verify <id>：复核 --proof 自证（项目根目录重跑命令、对照提交时 exit code）
  + 修复：项目内产出登记后移入 artifacts/（check 不再误报）；anchor revise 继承 quote；
    读痕只记真实调取的锚点；并发写加文件锁（fcntl.flock，非 POSIX 退化无锁）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows 等非 POSIX 环境：退化为无锁
    fcntl = None

VERSION = "2.1.0"
CONFIG = "ipf.config.json"
META = ".ipf"
TYPES = ("requirement", "decision", "style", "convention", "assessment")
STATUSES = ("pending", "active", "rejected", "superseded")
MARKS = {"pending": "[待]", "active": "[✓]", "rejected": "[✗]",
         "superseded": "[→]"}


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def die(msg: str, code: int = 1):
    print(f"[ipf] 错误: {msg}", file=sys.stderr)
    sys.exit(code)


def atomic_write(p: Path, text: str):
    """临时文件 + 原子替换：写一半崩溃也不会损坏原文件。"""
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


@contextmanager
def file_lock(root: Path):
    """跨进程互斥（.ipf/.lock，fcntl.flock）。非 POSIX 环境退化为无锁。"""
    if fcntl is None:
        yield
        return
    p = meta(root, ".lock")
    with open(p, "a+", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def root_of(start: str | None = None) -> Path:
    p = Path(start or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        if (d / CONFIG).is_file():
            return d
    die("未找到项目。请先 `ipf init <name>`，或在项目目录内运行。")


def load_cfg(root: Path) -> dict:
    try:
        return json.loads((root / CONFIG).read_text(encoding="utf-8"))
    except Exception as e:
        die(f"配置文件损坏: {root / CONFIG}（{e}）")


def save_cfg(root: Path, cfg: dict):
    atomic_write(root / CONFIG,
                 json.dumps(cfg, ensure_ascii=False, indent=2))


def meta(root: Path, name: str) -> Path:
    d = root / META
    d.mkdir(exist_ok=True)
    return d / name


def next_id(root: Path, prefix: str) -> str:
    # v2.1.0: 读-改-写整段加锁，多进程并发不会撞号
    p = meta(root, "counters.json")
    with file_lock(root):
        c = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        n = c.get(prefix, 0) + 1
        c[prefix] = n
        atomic_write(p, json.dumps(c))
    return f"{prefix}-{n:04d}"


def log(root: Path, action: str, detail: dict | None = None):
    d = root / "logs"
    d.mkdir(exist_ok=True)
    day = datetime.now().strftime("%Y-%m-%d")
    line = {"ts": now(), "action": action, "detail": detail or {}}
    with file_lock(root), open(d / f"{day}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


# ---------------- 锚点 ----------------

def anchors_dir(root: Path) -> Path:
    d = root / "anchors"
    d.mkdir(exist_ok=True)
    return d


def all_anchors(root: Path, status: str | None = None,
                atype: str | None = None) -> list[dict]:
    out = []
    for f in sorted(anchors_dir(root).glob("A-*.json")):
        try:
            a = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if status and a.get("status") != status:
            continue
        if atype and a.get("type") != atype:
            continue
        out.append(a)
    return out


def get_anchor(root: Path, aid: str) -> dict | None:
    f = anchors_dir(root) / f"{aid}.json"
    if not f.is_file():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


def save_anchor(root: Path, a: dict):
    atomic_write(anchors_dir(root) / f"{a['id']}.json",
                 json.dumps(a, ensure_ascii=False, indent=2))


def new_anchor(root: Path, atype: str, title: str, content: str, status: str,
               source: str = "agent", parent: str | None = None,
               refs: list[str] | None = None, goal: str = "",
               quote: str = "", choices: list[dict] | None = None,
               proof: dict | None = None) -> dict:
    a = {
        "id": next_id(root, "A"),
        "type": atype,
        "status": status,
        "title": title,
        "content": content,
        "goal": goal,
        "quote": quote or None,
        "choices": choices or [],
        "proof": proof,
        "source": source,
        "created_at": now(),
        "review": None,
        "parent": parent,
        "references": refs or [],
        "related_artifacts": [],
    }
    save_anchor(root, a)
    return a


# ---------------- 读痕 ----------------
# v0.4.0: context / anchor show 的调取记录。证据，不是证明：
# 只能证明"通过 CLI 调取过"，证明不了"真的读了"；但"没记录"本身
# 就是可核对的事实，让"提交前没读卡"从不可见变成可见。

def record_read(root: Path, ids: list[str] | None = None,
                source: str = ""):
    line = {"ts": now(), "ids": ids or [], "source": source or "unknown"}
    with file_lock(root), open(meta(root, "reads.jsonl"), "a",
                               encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def last_fetch(root: Path, aid: str, hours: int = 24) -> str | None:
    """aid 在最近 hours 小时内是否被 context/show 调取过原文；返回最近时间。"""
    p = meta(root, "reads.jsonl")
    if not p.exists():
        return None
    lines = p.read_text(encoding="utf-8").splitlines()
    if not lines:
        return None
    cutoff = datetime.now().astimezone() - timedelta(hours=hours)
    best = None

    def ts_of(line: str):
        try:
            return datetime.fromisoformat(json.loads(line).get("ts", ""))
        except Exception:
            return None

    first = ts_of(lines[0])
    last = ts_of(lines[-1])
    # v1.1.1: 追加写的时间戳通常有序——有序时倒序早停，避免全量扫描。
    if first is not None and last is not None and first <= last:
        for line in reversed(lines):
            try:
                rec = json.loads(line)
                ts = datetime.fromisoformat(rec.get("ts", ""))
            except Exception:
                continue
            if ts < cutoff:
                break
            if aid in (rec.get("ids") or []):
                best = ts
                break
    else:
        for line in lines:
            ts = ts_of(line)
            if ts is None or ts < cutoff:
                continue
            rec = json.loads(line)
            if aid in (rec.get("ids") or []):
                if best is None or ts > best:
                    best = ts
    return best.isoformat(timespec="seconds") if best else None


def parse_choices(raw: list[str] | None) -> list[dict]:
    out = []
    for s in raw or []:
        parts = s.split("|", 3)
        if len(parts) < 2 or not parts[0].strip() or not parts[1].strip():
            die(f"选项格式应为 label|内容|优点|缺点，收到: {s}")
        out.append({
            "label": parts[0].strip(),
            "text": parts[1].strip(),
            "pros": parts[2].strip() if len(parts) > 2 else "",
            "cons": parts[3].strip() if len(parts) > 3 else "",
        })
    labels = [c["label"] for c in out]
    if len(labels) != len(set(labels)):
        die(f"选项标签重复: {labels}")
    return out


# ---------------- 锚点索引（v1.1.0） ----------------

def anchor_index(root: Path) -> dict[str, dict]:
    """锚点元数据索引（id → type/status/title/parent/review/created_at）。

    以目录签名（每个 A-*.json 的 文件名+大小+mtime）做陈旧检测：
    文件被写/改后签名变化，自动重建；高频读不再全量扫描文件。
    """
    ad = anchors_dir(root)
    files = sorted(ad.glob("A-*.json"))
    # v2.1.0: 签名细化到每个文件（文件数+最大 mtime 会漏掉"改了旧文件"的情况）
    sig = [f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}" for f in files]
    p = meta(root, "index.json")
    with file_lock(root):
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if data.get("sig") == sig and data.get("v") == 3:
                    return data.get("items", {})
            except Exception:
                pass
        items: dict[str, dict] = {}
        for f in files:
            try:
                a = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            aid = a.get("id")
            if not aid:
                continue
            items[aid] = {
                "type": a.get("type", ""),
                "status": a.get("status", ""),
                "title": a.get("title", ""),
                "created_at": a.get("created_at", ""),
                "parent": a.get("parent"),
                "review": a.get("review") or {},
                "proof": a.get("proof") or {},
            }
        atomic_write(p, json.dumps({"sig": sig, "v": 3, "items": items},
                                   ensure_ascii=False))
        return items


def anchor_meta_list(root: Path, status: str | None = None,
                     atype: str | None = None) -> list[dict]:
    """按索引列锚点元数据（含 id）。"""
    idx = anchor_index(root)
    out = []
    for aid, m in sorted(idx.items()):
        if status and m.get("status") != status:
            continue
        if atype and m.get("type") != atype:
            continue
        out.append({"id": aid, **m})
    return out


# ---------------- 产出物 ----------------

def art_index_path(root: Path) -> Path:
    return meta(root, "artifacts.json")


def load_art(root: Path) -> dict:
    p = art_index_path(root)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_art(root: Path, idx: dict):
    atomic_write(art_index_path(root),
                 json.dumps(idx, ensure_ascii=False, indent=2))


def add_artifact(root: Path, src_path: str, desc: str = "",
                 anchor_id: str | None = None) -> str:
    src = Path(src_path)
    if not src.is_absolute():
        src = Path.cwd() / src
    if not src.is_file():
        die(f"文件不存在: {src_path}")
    if anchor_id:
        a = get_anchor(root, anchor_id)
        if not a:
            die(f"锚点不存在: {anchor_id}")
        # v0.7.0: requirement 是需求确认卡，不挂产出（先确认需求再开工）
        if a.get("type") == "requirement":
            die(f"{anchor_id} 是需求确认卡：产出物只能挂到单元卡"
                f"（decision/style/convention）。需求先 pass 确认，再开工。")
    ad = root / "artifacts"
    ad.mkdir(exist_ok=True)
    src_abs = src.resolve()
    with file_lock(root):
        dest = ad / src.name
        if dest.exists() and src_abs != dest.resolve():
            stem, suf = dest.stem, dest.suffix
            i = 1
            while dest.exists():
                dest = ad / f"{stem}_{i}{suf}"
                i += 1
        if src_abs != dest.resolve():
            # v2.1.0: 项目内的产出"收进来"（移动，源文件不再留在根目录被 check 报
            # 未登记）；项目外的文件保持复制语义（不碰调用方的源文件）。
            reserved = (root / CONFIG, root / META, root / "anchors", root / "logs")
            if (root in src_abs.parents and not src_abs.is_relative_to(ad)
                    and not any(src_abs == r or r in src_abs.parents
                                for r in reserved)):
                shutil.move(str(src_abs), str(dest))
                par = src_abs.parent
                while par != root and root in par.parents:
                    try:
                        par.rmdir()
                    except OSError:
                        break
                    par = par.parent
            else:
                shutil.copy2(src_abs, dest)
        rel = str(dest.relative_to(root))
        idx = load_art(root)
        idx[rel] = {"desc": desc, "added_at": now(), "anchor": anchor_id}
        save_art(root, idx)
    if anchor_id:
        a = get_anchor(root, anchor_id)
        if rel not in a["related_artifacts"]:
            a["related_artifacts"].append(rel)
            save_anchor(root, a)
    log(root, "artifact.add",
        {"path": rel, "desc": desc, "anchor": anchor_id})
    return rel


# ---------------- 轻评估 ----------------
# v0.3.0: 轻评估是过程指标，不是方向，不再生成锚点。
# 写入 .ipf/assessments.jsonl（过程层），锚点目录只放方向。

def assess(root: Path, trigger: str = "manual") -> dict:
    items = anchor_meta_list(root)
    anchors = items
    active = [m for m in items
              if m["status"] == "active" and m["type"] != "assessment"]
    pending = [m for m in items if m["status"] == "pending"]
    rejected = [m for m in items if m["status"] == "rejected"]
    superseded = [m for m in items if m["status"] == "superseded"]
    idx = load_art(root)
    tc: dict[str, int] = {}
    for a in active:
        tc[a["type"]] = tc.get(a["type"], 0) + 1
    scope = "可控" if len(active) <= 8 else ("中等" if len(active) <= 20 else "较大")
    complexity = "低"
    if len(active) > 5 and len(idx) > 5:
        complexity = "中"
    if len(active) > 15:
        complexity = "高"
    report = "\n".join([
        f"触发: {trigger}",
        f"锚点: 总{len(anchors)} active={len(active)} "
        f"pending={len(pending)} rejected={len(rejected)} "
        f"superseded={len(superseded)}",
        f"类型分布: {tc}",
        f"产出物: {len(idx)}",
        f"范围: {scope}",
        f"复杂度: {complexity}",
    ])
    entry = {
        "ts": now(), "trigger": trigger, "scope": scope,
        "complexity": complexity, "active": len(active),
        "pending": len(pending), "rejected": len(rejected),
        "superseded": len(superseded), "type_dist": tc,
        "artifacts": len(idx),
    }
    with open(meta(root, "assessments.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    log(root, "assess", entry)
    print("-" * 60)
    print("轻评估（记录于 .ipf/assessments.jsonl，不生成锚点）:")
    print(report)
    print("-" * 60)
    return entry


# ---------------- 命令 ----------------

def cmd_init(args):
    # v0.3.0 修复: init <name> 默认创建 ./<name>/ 项目目录，
    # 与文档用法 `ipf init mygame && cd mygame` 一致；--path 可指定任意目录。
    root = Path(args.path or args.name).resolve()
    if (root / CONFIG).exists():
        die(f"项目已存在: {root}")
    root.mkdir(parents=True, exist_ok=True)
    for d in ("anchors", "artifacts", "logs"):
        (root / d).mkdir(exist_ok=True)
    cfg = {"name": args.name, "mode": args.mode,
           "version": VERSION, "created_at": now(), "agents": {}}
    save_cfg(root, cfg)
    log(root, "init", {"name": args.name, "mode": args.mode})
    print(f"[ipf] 项目已创建: {root}")
    print(f"[ipf] 模式: {args.mode}")
    print("[ipf] 目录: anchors/ artifacts/ logs/")
    if args.mode == "review":
        print("[ipf] 评审创作模式已开。每轮：产出最小单元 → "
              "`ipf anchor add --goal ...` 挂起 → 停下 → 人类 `ipf review`。")
        print("[ipf] 改已通过的方向: `ipf anchor revise <id> --content ...`。")
        print("[ipf] 第一步：先评估（范围/现状/路线），"
              "评估卡经人类确认后再开工。")
        print("[ipf] 非 DSH 环境：`ipf rules install --all` 注入协议；"
              "`ipf hook install claude`（Claude Code）或 `ipf hook install git` 加硬闸。")
    else:
        print("[ipf] 普通模式。需要时 `ipf mode review` 切换。")
    return 0


def cmd_mode(args):
    root = root_of()
    cfg = load_cfg(root)
    if args.mode is None:
        print(f"[ipf] 当前模式: {cfg['mode']}")
        return 0
    if args.mode not in ("normal", "review"):
        die("模式只能是 normal 或 review")
    old = cfg["mode"]
    cfg["mode"] = args.mode
    save_cfg(root, cfg)
    log(root, "mode", {"from": old, "to": args.mode})
    print(f"[ipf] 模式: {old} → {args.mode}")
    if args.mode == "review":
        print("[ipf] 提醒：一轮一个最小单元，挂起后停下等人类评审。")
    return 0


def run_proof(root: Path, command: str) -> tuple[int | None, str]:
    """在项目根目录跑 --proof 自证命令；超时返回 (None, "")。"""
    try:
        r = subprocess.run(command, shell=True, capture_output=True, text=True,
                           cwd=str(root), timeout=120)
    except subprocess.TimeoutExpired:
        return None, ""
    tail = (r.stdout + r.stderr).strip().splitlines()[-8:]
    return r.returncode, "\n".join(tail)[:800]


def cmd_anchor_add(args):
    root = root_of()
    cfg = load_cfg(root)
    if args.type not in TYPES:
        die(f"type 必须是 {TYPES}")
    pending = anchor_meta_list(root, status="pending")
    # v0.5.0: 提交硬闸——红灯时不许开新单元（防"生成一堆不可用"）
    if pending and cfg["mode"] == "review":
        die(f"🛑 红灯：仍有 {len(pending)} 个 pending 未评审"
            f"（{', '.join(a['id'] for a in pending)}）。"
            f"先 `ipf review` 清空评审队列，再开始下一单元。")
    # v0.4.0: review 模式强制绑定验证目标（最小验证单元的抓手）
    if cfg["mode"] == "review" and not (args.goal or "").strip():
        die("review 模式必须 --goal <这一步要验证什么>："
            "一个人类一眼可判的单一问题")
    status = "pending" if cfg["mode"] == "review" else "active"
    refs = [r.strip() for r in args.refs.split(",") if r.strip()] if args.refs else None
    # v0.3.0: 坏引用不再静默入库（先校验，不烧 ID）
    for rid in refs or []:
        if not get_anchor(root, rid):
            die(f"引用的锚点不存在: {rid}（`ipf anchor list` 核对 ID）")
        # v0.4.0: 读痕提醒——声明基于某锚点但近期没调取过它的原文。
        # 读痕未建立时不警告（冷启动一片红只会造成警告疲劳）。
        if cfg["mode"] == "review" and meta(root, "reads.jsonl").exists() \
                and not last_fetch(root, rid):
            print(f"[ipf] ⚠️ {rid} 近24h无调取记录："
                  f"提交前请先 `ipf context --ids {rid}` 读原文。")
    if args.parent and not get_anchor(root, args.parent):
        die(f"父锚点不存在: {args.parent}")
    choices = parse_choices(args.choices)
    # v0.5.0: requirement 是人的事实源，强制人类原话；AI 提案走 decision。
    if cfg["mode"] == "review" and args.type == "requirement" \
            and not (args.quote or "").strip():
        die("requirement 是人的事实源：必须 --quote <人类原话>。"
            "AI 的提案请用 --type decision。")
    if cfg["mode"] == "review" and args.type == "convention" \
            and not (args.quote or "").strip() and args.source != "human":
        print("[ipf] ⚠️ 未附人类原话（--quote）。content 是 AI 转述，"
              "评审时请核对是否夹带理解偏差。")
    # v0.7.0: requirement 是需求确认，不挂产出（先确认需求再开工）
    if args.artifact and args.type == "requirement" and cfg["mode"] == "review":
        die("requirement 卡是需求确认，不挂产出物：先让人类 pass 确认需求，"
            "再做单元（产出挂 decision/style 卡）。")
    # v1.1.1: 先校验产出物文件存在，避免建了卡、烧了 ID 才发现文件不存在
    if args.artifact:
        src = Path(args.artifact)
        if not src.is_absolute():
            src = Path.cwd() / src
        if not src.is_file():
            die(f"产出物文件不存在: {args.artifact}")
    # v2.0.0: --proof 客观自证——exit 0 才允许挂起（客观内容自行处理机械化）
    # v2.1.0: 固定在项目根目录跑，保证"可复跑"（ipf verify 复核也是同一口径）
    proof = None
    if args.proof:
        code, out = run_proof(root, args.proof)
        if code is None:
            die("proof 超时（120s）")
        proof = {"command": args.proof, "exit_code": code,
                 "output_tail": out, "at": now()}
        if code != 0:
            die(f"proof 未通过（exit={code}）：客观自证失败不能提交。\n"
                f"{proof['output_tail']}")
    a = new_anchor(root, args.type, args.title, args.content, status,
                   source=args.source, parent=args.parent, refs=refs,
                   goal=args.goal, quote=args.quote, choices=choices,
                   proof=proof)
    if args.artifact:
        add_artifact(root, args.artifact, desc=args.desc or "",
                     anchor_id=a["id"])
    log(root, "anchor.add",
        {"id": a["id"], "type": args.type, "status": status})
    print(f"[ipf] 锚点已建: {a['id']} [{a['type']}] {a['title']} ({a['status']})")
    if status == "pending":
        print("[ipf] 待人类评审：`ipf review`。评审前请停下，不要继续产出下一单元。")
    return 0


def cmd_anchor_revise(args):
    """人类修订 active 锚点：旧→superseded，新锚点直接 active。

    语义（设计取舍）：
      - 人类撰写的修订 = 人类确认本身，不再过一遍评审，直接生效；
      - 旧锚点保留并标 superseded，历史全留；
      - AI 若想改 active 锚点，正确动作是"新建 pending 锚点提议变更
        （--refs 指向旧锚点）"，而不是直接改。
    """
    root = root_of()
    old = get_anchor(root, args.id)
    if not old:
        die(f"锚点不存在: {args.id}")
    if old["status"] != "active":
        hint = {
            "pending": "pending 请先 `ipf review` 评审",
            "rejected": "rejected 已被否决，请新建锚点重新提案",
            "superseded": "superseded 已被取代，请基于新锚点修订",
        }.get(old["status"], "")
        die(f"{old['id']} 状态是 {old['status']}，只能修订 active 锚点。{hint}")
    if not args.content:
        die("用法: ipf anchor revise <id> --content <新表述> [--note <原因>]")
    title = args.title or old["title"] + " [修订]"
    goal = args.goal or old.get("goal", "")
    # v2.1.0: 修订继承人类原话——requirement 修订后原话不能丢
    new = new_anchor(root, old["type"], title, args.content, status="active",
                     source=args.source, parent=old["id"], refs=[old["id"]],
                     goal=goal, quote=old.get("quote") or "")
    if args.note:
        new["revision_note"] = args.note
    save_anchor(root, new)
    old["status"] = "superseded"
    old["superseded_by"] = new["id"]
    save_anchor(root, old)
    log(root, "anchor.revise",
        {"id": old["id"], "new": new["id"], "note": args.note})
    print(f"[ipf] 修订: {old['id']} → superseded，新锚点 {new['id']} (active)")
    print(f"[ipf] 人类撰写、直接生效。下一轮请先 "
          f"`ipf context --ids {new['id']}` 读新原文；"
          f"若与其他锚点冲突，先停下上报，不要自行取舍。")
    return 0


def cmd_anchor_list(args):
    root = root_of()
    items = anchor_meta_list(root, status=args.status, atype=args.type)
    if not items:
        print("[ipf] 无匹配锚点。")
        return 0
    for a in items:
        print(f"{MARKS.get(a['status'], '[?]')} {a['id']} "
              f"[{a['type']}] {a['title']}")
    return 0


def cmd_anchor_show(args):
    root = root_of()
    a = get_anchor(root, args.id)
    if not a:
        die(f"锚点不存在: {args.id}")
    record_read(root, ids=[a["id"]])
    print(json.dumps(a, ensure_ascii=False, indent=2))
    return 0


def cmd_artifact_add(args):
    root = root_of()
    cfg = load_cfg(root)
    pending = anchor_meta_list(root, status="pending")
    # v0.5.0: 红灯时只许把产出挂到待评审的卡上，不许开新单元
    if cfg["mode"] == "review" and pending \
            and args.anchor not in [a["id"] for a in pending]:
        die(f"🛑 红灯：仍有 {len(pending)} 个 pending 未评审。"
            f"只允许 `--anchor` 指向待评审的卡"
            f"（{', '.join(a['id'] for a in pending)}）把产出挂上去等验收；"
            f"禁止开新单元。")
    rel = add_artifact(root, args.path, desc=args.desc, anchor_id=args.anchor)
    print(f"[ipf] 产出物已登记: {rel}")
    return 0


def cmd_artifact_list(args):
    root = root_of()
    idx = load_art(root)
    if not idx:
        print("[ipf] 无产出物。")
        return 0
    for rel, m in idx.items():
        print(f"- {rel}  {m.get('desc', '')}  "
              f"[anchor={m.get('anchor') or '-'}]")
    return 0


def print_anchor_full(a: dict):
    print(f"### {a['id']} [{a['type']}] {a['title']}  ({a['status']})")
    if a.get("goal"):
        print(f"验证目标: {a['goal']}")
    if a.get("quote"):
        print(f"人类原话: {a['quote']}")
    if a.get("proof"):
        print(f"自证: {a['proof'].get('command')} "
              f"(exit={a['proof'].get('exit_code')})")
    print(a["content"])
    if a.get("choices"):
        print("选项:")
        for c in a["choices"]:
            print(f"  [{c['label']}] {c['text']}"
                  f"  优点: {c.get('pros') or '-'} / 缺点: {c.get('cons') or '-'}")
    if a.get("references"):
        print(f"引用: {', '.join(a['references'])}")
    print()


def cmd_context(args):
    root = root_of()
    # v1.1.0: 高频读走索引（元数据），全文读只在需要时做
    pending = anchor_meta_list(root, status="pending")
    active = [m for m in anchor_meta_list(root, status="active")
              if m["type"] != "assessment"]
    rejected = anchor_meta_list(root, status="rejected")

    if args.full:
        full_active = [a for a in all_anchors(root, status="active")
                       if a["type"] != "assessment"]
        if full_active:
            record_read(root, ids=[a["id"] for a in full_active],
                        source=args.source)
        print("## 全部 active 锚点原文（不推荐，仅小项目；大项目请用 --type/--ids）")
        for a in full_active:
            print_anchor_full(a)
    elif args.ids:
        # v2.1.0: 先校验再记读痕——不存在的 ID 不算"调取过"，也不该进读痕
        ids = [i.strip() for i in args.ids.split(",") if i.strip()]
        found = []
        for aid in ids:
            a = get_anchor(root, aid)
            if a:
                found.append(a["id"])
                print_anchor_full(a)
            else:
                print(f"[!] 锚点不存在: {aid}")
        if found:
            record_read(root, ids=found, source=args.source)
    elif args.type:
        items = [a for a in all_anchors(root, status="active")
                 if a["type"] == args.type]
        if items:
            record_read(root, ids=[a["id"] for a in items], source=args.source)
        print(f"## active 锚点 [{args.type}] 原文")
        for a in items:
            print_anchor_full(a)
    else:
        # v2.1.0: 默认索引页只给元数据，不算"读原文"，不再写空读痕
        # v0.5.0: 红绿灯——每步先看能不能动手
        if pending:
            print(f"🛑 红灯：{len(pending)} 个 pending 未评审。"
                  f"现在只做一件事：把工作挂到已提交的卡上等评审；"
                  f"禁止开始下一单元。")
        else:
            if not active:
                print("🟢 绿灯：项目还没有任何锚点。"
                      "第一步请先做评估（范围/现状/路线），"
                      "提交评估卡（decision）经人类确认后再开工。")
            else:
                print("🟢 绿灯：无 pending。可以做下一个最小验证单元"
                      "（一个 --goal、一个产出，做完挂起）。")
        stray = scan_stray_files(root)
        if stray:
            print(f"[ipf] ⚠️ 项目目录有 {len(stray)} 个未登记文件"
                  f"（`ipf check` 看明细；产出应挂卡登记）。")
        print()
        print("## 当前待评审（pending）")
        if pending:
            for a in pending:
                print(f"- {a['id']} [{a['type']}] {a['title']}")
        else:
            print("(无)")
        print()
        print("## active 锚点索引（事实源；原文用 anchor show / context --ids 调取）")
        if active:
            by_type: dict[str, list] = {}
            for a in active:
                by_type.setdefault(a["type"], []).append(a)
            for t, items in by_type.items():
                print(f"[{t}]")
                for a in items:
                    print(f"  - {a['id']}  {a['title']}")
        else:
            print("(无)")
        if rejected:
            print()
            print("## 已否决（rejected）——别重走这些方向")
            for a in rejected[-10:]:
                note = (a.get("review") or {}).get("note") or ""
                extra = f" —— {note[:40]}" if note else ""
                print(f"  - {a['id']} [{a['type']}] {a['title']}{extra}")
            if len(rejected) > 10:
                print(f"  ... 共 {len(rejected)} 条；全部: "
                      f"ipf anchor list --status rejected")
        print()
        print("[提示] 每步只调取相关锚点原文，不要全量塞上下文。")
        print("  按类型: ipf context --type style")
        print("  按ID:   ipf context --ids A-0001,A-0003")
        print("  检索:   ipf find <关键词>")
        print("  单条:   ipf anchor show A-0001")
        print("  改已通过的方向: ipf anchor revise <id> --content <新表述>")
    return 0


def cmd_find(args):
    root = root_of()
    kw = (args.keyword or "").strip()
    if not kw:
        die("用法: ipf find <关键词>")
    kwl = kw.lower()
    hits: list[tuple[dict, str]] = []
    for a in all_anchors(root):
        if args.type and a.get("type") != args.type:
            continue
        text = "\n".join([a.get("title", ""), a.get("content", ""),
                          a.get("goal", ""), a.get("quote") or ""])
        if kwl not in text.lower():
            continue
        snippet = ""
        for line in text.splitlines():
            if kwl in line.lower():
                snippet = line.strip()
                break
        if snippet and len(snippet) > 90:
            snippet = snippet[:90] + "…"
        hits.append((a, snippet))
    if not hits:
        print(f"[ipf] 没有匹配「{kw}」的锚点。")
        return 0
    for a, sn in hits:
        print(f"{MARKS.get(a['status'], '[?]')} {a['id']} "
              f"[{a['type']}] {a['title']}")
        if sn:
            print(f"    …{sn}")
    return 0


def cmd_brief(args):
    """AI 上工快照：紧凑低 token 的项目状态（v2.0.0）。

    主消费者是 AI：每轮开工、新会话接手、上下文压缩前恢复时读这份。
    --mermaid 输出给人/GitHub 看的思维导图；--save 存到 .ipf/ 作快照。
    """
    root = root_of()
    cfg = load_cfg(root)
    pending = anchor_meta_list(root, status="pending")
    active = [m for m in anchor_meta_list(root, status="active")
              if m["type"] != "assessment"]
    rejected = anchor_meta_list(root, status="rejected")

    if args.mermaid:
        by_type: dict[str, list] = {}
        for m in active:
            by_type.setdefault(m["type"], []).append(m)

        def mm(s: str) -> str:
            return (s.replace("(", "（").replace(")", "）")
                     .replace("[", "「").replace("]", "」")
                     .replace('"', "'").replace(":", "："))

        lines = ["```mermaid", "mindmap",
                 f"  root(({mm(cfg['name'])}))"]
        for t in TYPES:
            items = by_type.get(t)
            if not items:
                continue
            lines.append(f"    {mm(t)}")
            for m in items:
                pf = " ✓自证" if (m.get("proof") or {}).get("exit_code") == 0 else ""
                lines.append(f"      {m['id']} {mm(m['title'][:24])}{pf}")
        lines.append("```")
        text = "\n".join(lines) + "\n"
    else:
        if pending:
            head = f"🛑 红灯：{len(pending)} 个待评审"
            nxt = "只许把产出挂到待评审卡；停下等人类评审。"
        elif not active:
            head = "🟢 绿灯：空项目"
            nxt = "第一步先评估（范围/现状/路线），评估卡经人类确认后再开工。"
        else:
            head = "🟢 绿灯"
            nxt = "做一个最小单元（一个 --goal、一个产出），挂起后停下等评审。"
        lines = [head, f"[active {len(active)}]"]
        for m in active:
            pf = " ✓" if (m.get("proof") or {}).get("exit_code") == 0 else ""
            lines.append(f"  {m['id']} {m['type']} {m['title'][:32]}{pf}")
        lines.append(f"[pending {len(pending)}]")
        for m in pending:
            lines.append(f"  {m['id']} {m['type']} {m['title'][:32]}")
        lines.append(f"[rejected 最近{min(3, len(rejected))}]")
        for m in rejected[-3:]:
            lines.append(f"  {m['id']} {m['title'][:32]}")
        lines.append(f"下一步：{nxt}")
        text = "\n".join(lines) + "\n"

    print(text, end="")
    if args.save:
        fname = ".ipf/map.md" if args.mermaid else ".ipf/brief.md"
        atomic_write(root / fname, text)
        print(f"[ipf] 已存 {fname}")
    return 0


# ---------------- 一致性检查 ----------------
# v0.6.0: 绕开 CLI 直写文件，框架原本全瞎。这里把"瞎"变成"看得见"。

def scan_stray_files(root: Path) -> list[str]:
    """项目目录里不在框架管理内的文件/目录（疑似绕过 CLI 直写）。"""
    out = []
    # v2.1.0: 非 DSH 接入会在项目里放 Agent 配置/规则文件，这些不算"未登记产出"
    managed = ({CONFIG, ".DS_Store", ".git", ".gitignore", ".gitattributes",
                "AGENTS.md", "CLAUDE.md", ".claude", ".cursor", ".codex"}
               | {"anchors", "artifacts", "logs", META})
    for p in sorted(root.iterdir()):
        if p.name in managed:
            continue
        out.append(p.relative_to(root).as_posix() + ("/" if p.is_dir() else ""))
    idx = load_art(root)
    ad = root / "artifacts"
    if ad.exists():
        for p in sorted(ad.iterdir()):
            rel = p.relative_to(root).as_posix()
            if p.is_file() and rel not in idx:
                out.append(rel + "  ← artifacts/ 内未登记")
    ad2 = root / "anchors"
    for p in sorted(ad2.iterdir()):
        if p.is_file() and not re.match(r"^A-\d{4}\.json$", p.name):
            out.append(p.relative_to(root).as_posix() + "  ← anchors/ 内非锚点文件")
    return out


def check_integrity(root: Path) -> list[str]:
    problems = []
    anchors = all_anchors(root)
    ids: dict[str, dict] = {}
    for f in sorted(anchors_dir(root).glob("A-*.json")):
        try:
            a = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            problems.append(f"{f.name}: JSON 损坏")
            continue
        if a.get("id") != f.stem:
            problems.append(f"{f.name}: 文件名与内部 id 不一致（内部 {a.get('id')}）")
    for a in anchors:
        if a["id"] in ids:
            problems.append(f"{a['id']}: 重复 id")
        ids[a["id"]] = a
    for a in anchors:
        for rid in a.get("references") or []:
            if rid not in ids:
                problems.append(f"{a['id']}: 引用了不存在的 {rid}")
        par = a.get("parent")
        if par and par not in ids:
            problems.append(f"{a['id']}: parent 指向不存在的 {par}")
        sby = a.get("superseded_by")
        if sby and sby not in ids:
            problems.append(f"{a['id']}: superseded_by 指向不存在的 {sby}")
    return problems


def cmd_check(args):
    root = root_of()
    stray = scan_stray_files(root)
    problems = check_integrity(root)
    print(f"[ipf] 一致性检查  项目: {root}")
    if stray:
        print(f"  ⚠️ 未登记文件 {len(stray)} 个"
              f"（疑似绕过 CLI 直写；每个产出应挂卡登记）:")
        for s in stray:
            print(f"    - {s}")
    else:
        print("  ✓ 无未登记文件")
    if problems:
        print(f"  ⚠️ 引用链问题 {len(problems)} 个:")
        for s in problems:
            print(f"    - {s}")
    else:
        print("  ✓ 引用链完整")
    ok = not stray and not problems
    print("[ipf] " + ("通过" if ok else "发现问题"))
    return 0 if ok else 1


def cmd_stats(args):
    root = root_of()
    anchors = all_anchors(root)
    by_src: dict[str, dict] = defaultdict(
        lambda: {"total": 0, "pass": 0, "reject": 0, "amend": 0,
                 "active": 0, "pending": 0})
    for a in anchors:
        if a["type"] == "assessment":
            continue
        src = a.get("source", "unknown")
        if src in ("human", "system"):
            continue
        d = by_src[src]
        d["total"] += 1
        if a["status"] == "active":
            d["active"] += 1
        elif a["status"] == "pending":
            d["pending"] += 1
        r = (a.get("review") or {}).get("result")
        if r in ("pass", "reject", "amend"):
            d[r] += 1

    if not by_src:
        print("[ipf] 暂无数据。")
        return 0

    print(f"{'source':<12} {'total':>6} {'pass':>6} {'reject':>7} "
          f"{'amend':>6} {'pending':>8}")
    print("-" * 58)
    for src in sorted(by_src):
        d = by_src[src]
        print(f"{src:<12} {d['total']:>6} {d['pass']:>6} {d['reject']:>7} "
              f"{d['amend']:>6} {d['pending']:>8}")

    if args.by_type:
        print()
        print("按 type 交叉:")
        by_t: dict[str, dict[str, dict]] = defaultdict(
            lambda: defaultdict(lambda: {"total": 0, "pass": 0,
                                         "reject": 0, "amend": 0}))
        for a in anchors:
            if a["type"] == "assessment":
                continue
            src = a.get("source", "unknown")
            if src in ("human", "system"):
                continue
            t = a["type"]
            d = by_t[t][src]
            d["total"] += 1
            r = (a.get("review") or {}).get("result")
            if r in ("pass", "reject", "amend"):
                d[r] += 1
        for t in sorted(by_t):
            print(f"[{t}]")
            for src in sorted(by_t[t]):
                d = by_t[t][src]
                print(f"  {src}: total={d['total']} pass={d['pass']} "
                      f"reject={d['reject']} amend={d['amend']}")

    reviewed = sum(d["pass"] + d["reject"] + d["amend"]
                   for d in by_src.values())
    if reviewed < 10:
        print()
        print(f"[!] 已评审样本仅 {reviewed} 条，边界画像还不可信。")
    return 0


def cmd_archive(args):
    root = root_of()
    ld = root / "logs"
    if not ld.exists():
        print("[ipf] 无 logs。")
        return 0
    arch = ld / "archive"
    arch.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    files = sorted(ld.glob("*.jsonl"))
    moved = []
    cutoff = None
    if args.days:
        cutoff = (datetime.now() - timedelta(days=args.days)).strftime("%Y-%m-%d")
    for f in files:
        d = f.stem
        if d == today:
            continue
        if cutoff and d >= cutoff:
            continue
        shutil.move(str(f), str(arch / f.name))
        moved.append(f.name)
    print(f"[ipf] 归档 {len(moved)} 个日志文件到 logs/archive/")
    for m in moved:
        print(f"  - {m}")
    if args.compress and moved:
        tarname = ld / f"archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"
        with tarfile.open(tarname, "w:gz") as tar:
            for f in moved:
                tar.add(arch / f, arcname=f)
        print(f"[ipf] 已压缩: {tarname.name}")
    log(root, "archive", {"moved": len(moved), "compress": args.compress})
    return 0


def cmd_agent(args):
    root = root_of()
    cfg = load_cfg(root)
    agents = cfg.setdefault("agents", {})
    if args.sub is None:
        print("[ipf] 用法: ipf agent list | set <name> --desc <...> | rm <name>")
        return 0
    if args.sub == "list":
        if not agents:
            print("[ipf] 未声明任何 Agent。")
            return 0
        for name, desc in agents.items():
            print(f"- {name}: {desc}")
        return 0
    if args.sub == "set":
        if not args.name or not (args.desc or "").strip():
            die("用法: ipf agent set <name> --desc <职责描述>")
        agents[args.name] = args.desc
        save_cfg(root, cfg)
        log(root, "agent.set", {"name": args.name, "desc": args.desc})
        print(f"[ipf] Agent 已声明: {args.name} = {args.desc}")
        return 0
    if args.sub == "rm":
        if args.name in agents:
            del agents[args.name]
            save_cfg(root, cfg)
            log(root, "agent.rm", {"name": args.name})
            print(f"[ipf] 已移除: {args.name}")
        else:
            print(f"[ipf] 不存在: {args.name}")
        return 0
    return 0


def cmd_review(args):
    root = root_of()
    cfg = load_cfg(root)
    if cfg["mode"] != "review":
        print("[ipf] 当前不是评审模式，没有待评审项。")
        return 0
    pending = anchor_meta_list(root, status="pending")
    if not pending:
        print("[ipf] 没有待评审锚点。")
        return 0
    target = get_anchor(root, args.id) if args.id else get_anchor(root, pending[0]["id"])
    if not target:
        die(f"锚点不存在: {args.id}")
    if target["status"] != "pending":
        die(f"{target['id']} 状态是 {target['status']}，不是 pending")
    if len(pending) > 1:
        print(f"[ipf] ⚠️ 待评审队列共 {len(pending)} 个："
              f"一轮提交了多个单元（约定一轮一个最小单元）。")
    choices = target.get("choices") or []
    print("=" * 60)
    print(f"待评审: {target['id']}  [{target['type']}]")
    print(f"标题: {target['title']}")
    if target.get("goal"):
        print(f"验证目标: {target['goal']}")
    if target.get("quote"):
        print(f"人类原话（提交方记录）: {target['quote']}")
    print(f"内容:\n{target['content']}")
    if target.get("proof"):
        pr = target["proof"]
        print("-" * 60)
        print(f"客观自证: {pr.get('command')}")
        print(f"结果: exit={pr.get('exit_code')}")
        if pr.get("output_tail"):
            print(pr["output_tail"])
        print(f"可复核: ipf verify {target['id']}（在项目根目录重跑这条命令）")
    if target["type"] == "requirement":
        print("【需求确认】AI 的理解与你的原话一致吗？"
              "不一致请 amend 说清楚；确认一致才 pass。")
    if choices:
        print("待选问题（pass/amend 不可用）:")
        print(f"  选定: ipf pick {target['id']} <label>")
        for c in choices:
            print(f"  [{c['label']}] {c['text']}"
                  f"  优点: {c.get('pros') or '-'} / 缺点: {c.get('cons') or '-'}")
    # v0.3.0: 摆出引用锚点原文；v0.4.0: 附最近经 CLI 调取记录（读痕，弱信号）
    if target.get("references"):
        print("-" * 60)
        print("引用锚点原文（本单元声称基于这些事实源，请对照核查）:")
        for rid in target["references"]:
            r = get_anchor(root, rid)
            if not r:
                print(f"  [!] 引用不存在: {rid}")
                continue
            print(f"  ## {r['id']} [{r['type']}] {r['title']}  ({r['status']})")
            print("  " + (r.get("content") or "").replace("\n", "\n  "))
            lf = last_fetch(root, r["id"])
            if lf:
                print(f"  最近经 CLI 调取: {lf}")
            elif meta(root, "reads.jsonl").exists():
                print("  最近调取: 无记录（近24h）——它可能没读这张卡")
            else:
                print("  读痕未建立（尚无 .ipf/reads.jsonl）")
    if target.get("related_artifacts"):
        idx = load_art(root)
        print("产出物:")
        for rel in target["related_artifacts"]:
            print(f"  - {rel}  {idx.get(rel, {}).get('desc', '')}")
    print("=" * 60)
    nflags = sum(1 for v in (args.pass_ok, args.reject is not None,
                             args.amend is not None) if v)
    if nflags > 1:
        die("--pass / --reject / --amend 只能给一个")
    if args.pass_ok:
        result, note = "pass", ""
    elif args.reject is not None:
        result, note = "reject", args.reject
    elif args.amend is not None:
        result, note = "amend", args.amend
    else:
        hint = ("pass | reject <说明> | amend <说明>"
                if not choices
                else "reject <说明>（或退出后 ipf pick 选定）")
        if choices:
            print(f"评审: {hint}  (q=退出；回车也退出，不改状态)")
        else:
            print(f"评审: {hint}  (回车=pass, q=退出)")
        try:
            line = input("> ").strip()
        except EOFError:
            print()
            return 0
        if line == "" and choices:
            # v2.1.0: 选项卡按回车不再走 die 报错，干净退出并指路 ipf pick
            print(f"[ipf] 这是待选问题卡：请用 `ipf pick {target['id']} <label>`"
                  f" 选定。未做更改。")
            return 0
        if line == "":
            result, note = "pass", ""
        elif line == "q":
            print("[ipf] 已退出。")
            return 0
        else:
            m = re.match(r"^(pass|reject|amend)\s*(.*)$", line, re.I)
            if not m:
                die(f"格式: {hint}")
            result, note = m.group(1).lower(), m.group(2)
    if result in ("reject", "amend") and not note:
        die(f"{result} 需要修改说明")
    if choices and result in ("pass", "amend"):
        die(f"{target['id']} 是待选问题卡：pass/amend 不可用。"
            f"请 `ipf pick {target['id']} <label>` 选定，"
            f"或 reject <说明>（如\"补选项\"）")
    target["review"] = {"result": result, "note": note, "at": now()}
    if result == "pass":
        target["status"] = "active"
        save_anchor(root, target)
        print(f"[ipf] {target['id']} → active（通过）")
        log(root, "review", {"id": target["id"], "result": result})
        assess(root, trigger=f"review-pass:{target['id']}")
    elif result == "reject":
        target["status"] = "rejected"
        save_anchor(root, target)
        print(f"[ipf] {target['id']} → rejected（驳回）: {note}")
        log(root, "review",
            {"id": target["id"], "result": result, "note": note})
    else:  # amend
        target["status"] = "rejected"
        save_anchor(root, target)
        dups = [a for a in pending if a.get("parent") == target["id"]]
        if dups:
            print(f"[!] 已有引用此锚点的未评审修订: "
                  f"{', '.join(a['id'] for a in dups)}")
        rev = new_anchor(
            root, target["type"], target["title"] + " [修订]",
            f"原内容:\n{target['content']}\n\n人类修改要求:\n{note}",
            status="pending", source="human", parent=target["id"],
            goal=target.get("goal", ""), refs=[target["id"]],
            quote=target.get("quote") or "")
        print(f"[ipf] {target['id']} → rejected（需修改）")
        if target["type"] == "requirement":
            print(f"[ipf] 修订锚点: {rev['id']} (pending) = 修改后的需求。")
            print(f"[ipf] 请先 `ipf review {rev['id']}` 确认需求"
                  f"（pass = 需求生效）；确认前不产出。")
        else:
            print(f"[ipf] 修订锚点: {rev['id']} (pending) = 修改后的要求。")
            print(f"[ipf] 闭环：AI 读 {rev['id']} 重做本单元 → "
                  f"`ipf artifact add ... --anchor {rev['id']}` 挂产出 → "
                  f"你 `ipf review {rev['id']}` 验收。")
        log(root, "review", {"id": target["id"], "result": result,
                             "note": note, "revision": rev["id"]})
    return 0


def cmd_pick(args):
    """人类从选项卡中选定：问题卡→superseded，决议卡直接 active。

    设计取舍（v0.4.0，经对抗性设计审查修正）：pick 不并入 review 的
    三种评审结果，而是独立命令——"评审结果只有三类"的边界原样保留，
    review.result 枚举不被污染；决议卡与 revise 同样"人类撰写、直接生效"。
    superseded 复用为"被新锚点取代（修订或已解答）"，问题卡经 superseded_by
    指向决议卡，链条可查。
    """
    root = root_of()
    cfg = load_cfg(root)
    if cfg["mode"] != "review":
        die("pick 只在评审模式使用")
    target = get_anchor(root, args.id)
    if not target:
        die(f"锚点不存在: {args.id}")
    if target["status"] != "pending":
        die(f"{target['id']} 状态是 {target['status']}，"
            f"只能 pick pending 的选项卡")
    choices = target.get("choices") or []
    if not choices:
        die(f"{target['id']} 没有选项，请用 review 评审")
    labels = [c["label"] for c in choices]
    if args.label not in labels:
        die(f"label 必须是 {labels} 之一")
    chosen = next(c for c in choices if c["label"] == args.label)
    content = f"[{chosen['label']}] {chosen['text']}"
    if chosen.get("pros"):
        content += f"\n优点: {chosen['pros']}"
    if chosen.get("cons"):
        content += f"\n缺点: {chosen['cons']}"
    un = [c["label"] for c in choices if c["label"] != args.label]
    if un:
        content += f"\n未选项: {', '.join(un)}"
    target["status"] = "superseded"
    save_anchor(root, target)
    dec = new_anchor(root, target["type"],
                     target["title"] + f" [选定 {args.label}]", content,
                     status="active", source="human", parent=target["id"],
                     refs=[target["id"]], goal="")
    target["superseded_by"] = dec["id"]
    save_anchor(root, target)
    print(f"[ipf] 已选 [{args.label}] → {dec['id']} (active)；"
          f"{target['id']} → superseded")
    print(f"[ipf] 人类裁决直接生效。下一轮请先 "
          f"`ipf context --ids {dec['id']}` 读新原文。")
    log(root, "pick", {"id": target["id"], "label": args.label,
                       "decision": dec["id"]})
    assess(root, trigger=f"pick:{target['id']}")
    return 0


def cmd_status(args):
    root = root_of()
    cfg = load_cfg(root)
    anchors = anchor_meta_list(root)
    by: dict[str, int] = {}
    for a in anchors:
        by[a["status"]] = by.get(a["status"], 0) + 1
    idx = load_art(root)
    print(f"[ipf] 项目: {cfg['name']}  模式: {cfg['mode']}")
    print(f"锚点: {by.get('active', 0)} active, "
          f"{by.get('pending', 0)} pending, "
          f"{by.get('rejected', 0)} rejected, "
          f"{by.get('superseded', 0)} superseded")
    print(f"产出物: {len(idx)}")
    if cfg.get("agents"):
        print(f"已声明 Agent: {', '.join(cfg['agents'].keys())}")
    pending = [a for a in anchors if a["status"] == "pending"]
    if pending:
        print("\n待评审:")
        for a in pending:
            print(f"  - {a['id']} [{a['type']}] {a['title']}")
        print("\n[!] 有 pending 未清，按流程应先评审再继续产出。")
    return 0


def cmd_assess_manual(args):
    root = root_of()
    assess(root, trigger="manual")
    return 0


# ---------------- CLI ----------------

# ---------------- 通用硬闸与协议接入（v2.1.0：不只 DSH） ----------------
# CLI 本来就不依赖平台；这里把 DSH 插件里的两件事——“协议注入 + 红灯写闸”——
# 做成任何 Agent/工具都能调用的一等命令：
#   ipf gate <路径>              通用写闸（exit 0 允许 / 1 拒绝）
#   ipf protocol                 打印操作协议原文
#   ipf rules install            写进 AGENTS.md / CLAUDE.md / .cursor/rules/ipf.mdc
#   ipf hook claude              Claude Code 钩子入口（PreToolUse 拦截 + SessionStart 注入）
#   ipf hook install claude|git  安装对应钩子

PROTOCOL = "\n".join([
    'IPF 增量评审模式。操作纪律（硬性）：',
    '1. 每个单元开工前先跑 `ipf context`：🛑 红灯 = 有 pending 未评审，禁止开新单元；',
    '   只许 `ipf artifact add --anchor <id>` 把产出挂到待评审卡上。',
    '2. 一个单元 = 一个 `--goal`（人类一眼可判的单一问题）+ 一个产出；',
    '   做完 `ipf anchor add` 挂起，然后停下等人类评审，绝不批量继续。',
    '3. 拿不准 / 主观 / 风格取舍：用 `--choice` 提交选项卡，等人类 `ipf pick`。',
    '4. requirement 卡必须 `--quote` 人类原话；AI 的提案用 `--type decision`。',
    '5. 动手前用 `ipf context --ids ...` 读相关锚点原文（会记读痕），别靠记忆。',
    '6. 需求未确认不产出：requirement 卡（含修订卡）先让人类 review pass 确认理解一致，',
    '   确认前禁止开工做产出；需求有歧义先问人类原话，不要自己猜、不要自己列方案。',
    '7. 项目第一步先评估：评估范围/现状/路线，评估卡经人类确认后再动手。',
])
BLOCK_START = "<!-- ipf:protocol:start -->"
BLOCK_END = "<!-- ipf:protocol:end -->"


def find_root_for(path: Path) -> Path | None:
    """从 path 所在目录向上找 IPF 项目根；找不到返回 None（不报错）。"""
    p = path.resolve()
    start = p if p.is_dir() else p.parent
    for d in [start, *start.parents]:
        if (d / CONFIG).is_file():
            return d
    return None


def gate_decision(target: Path) -> str | None:
    """通用写闸：返回拒绝原因；None = 允许写入。"""
    root = find_root_for(target)
    if root is None:
        return None
    try:
        cfg = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    except Exception:
        return None
    if cfg.get("mode") != "review":
        return None
    try:
        target.resolve().relative_to(root)
    except ValueError:
        return None  # 目标不在项目目录内：不归本项目管
    pending = anchor_meta_list(root, status="pending")
    if not pending:
        return None
    ids = ", ".join(a["id"] for a in pending)
    return ("🛑 IPF 红灯：项目有未评审锚点 " + ids
            + "。先让人类 `ipf review` 清空评审队列；只读操作不受限；"
            + "产出请用 `ipf artifact add <文件> --anchor " + pending[0]["id"]
            + "` 挂到待评审卡上。")


def cmd_gate(args):
    target = Path(args.path)
    if not target.is_absolute():
        target = Path.cwd() / target
    reason = gate_decision(target)
    if reason:
        print(reason, file=sys.stderr)
        return 1
    if not args.quiet:
        print("[ipf] 允许写入（无待评审锚点，或目标不在评审项目内）。")
    return 0


def cmd_protocol(args):
    print(PROTOCOL)
    return 0


def _protocol_block() -> str:
    return f"{BLOCK_START}\n{PROTOCOL}\n{BLOCK_END}\n"


def _upsert_block(path: Path, header: str = "") -> str:
    """把协议块幂等写进文件：有标记就替换块内内容，无标记就追加。返回动作。"""
    block = _protocol_block()
    body = path.read_text(encoding="utf-8") if path.exists() else ""
    if BLOCK_START in body and BLOCK_END in body:
        pre = body[:body.index(BLOCK_START)]
        post = body[body.index(BLOCK_END) + len(BLOCK_END):].lstrip("\n")
        new = pre + block + post
        action = "updated"
    elif body.strip():
        new = body.rstrip("\n") + "\n\n" + block
        action = "appended"
    else:
        new = header + block
        action = "created"
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, new)
    return action


def cmd_rules(args):
    if getattr(args, "sub", None) is None:
        die("用法: ipf rules install [--claude] [--cursor] [--all]")
    root = root_of()
    targets = []
    if args.all or (not args.claude and not args.cursor):
        targets.append(("AGENTS.md", Path("AGENTS.md"), ""))
    if args.all or args.claude:
        targets.append(("CLAUDE.md", Path("CLAUDE.md"), ""))
    if args.all or args.cursor:
        mdc_head = ("---\ndescription: IPF 增量评审模式操作协议\n"
                    "alwaysApply: true\n---\n\n")
        targets.append((".cursor/rules/ipf.mdc", Path(".cursor/rules/ipf.mdc"),
                        mdc_head))
    for label, rel, header in targets:
        action = _upsert_block(root / rel, header)
        print(f"[ipf] {label}: {action}")
    print(f"[ipf] 协议已就位（块标记 {BLOCK_START}，可重复执行）。")
    print("[ipf] 再加一道硬闸：`ipf hook install claude`（Claude Code）"
          "或 `ipf hook install git`。")
    return 0


def _hook_command() -> str:
    return f'python3 "{Path(__file__).resolve()}" hook claude'


def _ensure_hook(entries: list, matcher: str) -> None:
    for e in entries:
        for h in (e.get("hooks") or []):
            if "hook claude" in str(h.get("command", "")):
                return
    entries.append({"matcher": matcher,
                    "hooks": [{"type": "command", "command": _hook_command()}]})


def cmd_hook_install(args):
    root = root_of()
    if args.target == "claude":
        d = root / ".claude"
        d.mkdir(exist_ok=True)
        p = d / "settings.json"
        settings = {}
        if p.exists():
            try:
                settings = json.loads(p.read_text(encoding="utf-8"))
            except Exception as e:
                die(f"{p} 不是合法 JSON：先修好再安装（{e}）")
        hooks = settings.setdefault("hooks", {})
        _ensure_hook(hooks.setdefault("PreToolUse", []),
                     "Write|Edit|MultiEdit|NotebookEdit")
        _ensure_hook(hooks.setdefault("SessionStart", []),
                     "startup|resume|clear|compact")
        atomic_write(p, json.dumps(settings, ensure_ascii=False, indent=2) + "\n")
        print(f"[ipf] 已写入 {p.relative_to(root)}（PreToolUse + SessionStart 钩子）")
        print("[ipf] 新开 Claude Code 会话生效：红灯时拦截项目内写文件；"
              "会话开始自动注入协议。")
        print("[ipf] 边界：Bash 命令不受拦；配套防线是 ipf check + 人类评审。")
    elif args.target == "git":
        gitdir = root / ".git"
        if not gitdir.is_dir():
            die(f"项目不是 git 仓库（未找到 {gitdir}）")
        hooks = gitdir / "hooks"
        hooks.mkdir(exist_ok=True)
        p = hooks / "pre-commit"
        if p.exists() and "IPF-PRE-COMMIT" not in p.read_text(
                encoding="utf-8", errors="ignore"):
            die(f"已有非 ipf 安装的 pre-commit 钩子：{p}。"
                f"请手工合并（或备份移除）后再安装。")
        script = ("#!/bin/sh\n# IPF-PRE-COMMIT（ipf hook install git 生成）\n"
                  f'exec python3 "{Path(__file__).resolve()}" hook git "{root}"\n')
        p.write_text(script, encoding="utf-8")
        p.chmod(0o755)
        print(f"[ipf] 已安装 git pre-commit 钩子：{p.relative_to(root)}")
        print("[ipf] 评审模式有 pending 时拦截提交；确需提交可 `git commit --no-verify`。")
    return 0


def _read_hook_input() -> dict:
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def cmd_hook(args):
    sub = getattr(args, "sub", None)
    if not sub:
        die("用法: ipf hook claude | ipf hook git [项目根] | ipf hook install claude|git")
    if sub == "git":
        if args.root:
            root = Path(args.root)
            if not (root / CONFIG).is_file():
                return 0
        else:
            root = find_root_for(Path.cwd())
            if root is None:
                return 0
        try:
            cfg = json.loads((root / CONFIG).read_text(encoding="utf-8"))
        except Exception:
            return 0
        if cfg.get("mode") != "review":
            return 0
        pending = anchor_meta_list(root, status="pending")
        if pending:
            ids = ", ".join(a["id"] for a in pending)
            print(f"[ipf] 🛑 红灯：仍有 {len(pending)} 个 pending 未评审（{ids}）。"
                  f"先 `ipf review` 再提交；确需提交可 `git commit --no-verify`。",
                  file=sys.stderr)
            return 1
        return 0
    # sub == "claude"：Claude Code 钩子入口，事件类型看 stdin JSON 的 hook_event_name
    data = _read_hook_input()
    event = data.get("hook_event_name") or ""
    cwd = Path(data.get("cwd") or Path.cwd())
    if event == "SessionStart":
        root = find_root_for(cwd)
        if root is not None:
            try:
                cfg = json.loads((root / CONFIG).read_text(encoding="utf-8"))
            except Exception:
                cfg = {}
            if cfg.get("mode") == "review":
                print(json.dumps({"hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": PROTOCOL}}, ensure_ascii=False))
        return 0
    # PreToolUse（缺 hook_event_name 时按 PreToolUse 处理）
    tool = data.get("tool_name") or ""
    if tool and tool not in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return 0
    ti = data.get("tool_input") or {}
    fp = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
    if not isinstance(fp, str) or not fp.strip():
        return 0
    target = Path(fp)
    if not target.is_absolute():
        target = cwd / target
    reason = gate_decision(target)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


def cmd_verify(args):
    """复核锚点的 --proof 客观自证：项目根目录重跑命令，对照提交时记录的 exit code。"""
    root = root_of()
    a = get_anchor(root, args.id)
    if not a:
        die(f"锚点不存在: {args.id}")
    pr = a.get("proof") or {}
    if not pr.get("command"):
        die(f"{a['id']} 没有 --proof 自证命令可复核")
    print(f"[ipf] 复核 {a['id']} 的客观自证（项目根目录重跑）: {pr['command']}")
    code, out = run_proof(root, pr["command"])
    if code is None:
        die("复核超时（120s）")
    if out:
        print(out)
    stored = pr.get("exit_code")
    if code == stored:
        print(f"[ipf] ✓ 复核一致: exit={code}（提交时记录 exit={stored}）")
        ok = code == 0
    else:
        print(f"[ipf] ✗ 复核不一致: 现在 exit={code}，提交时记录 exit={stored}")
        ok = False
    log(root, "proof.verify", {"id": a["id"], "exit_code": code,
                               "stored": stored, "ok": ok})
    return 0 if ok else 1


def build_parser():
    p = argparse.ArgumentParser(prog="ipf",
                                description="增量评审创作框架 CLI")
    p.add_argument("--version", action="version", version=f"ipf {VERSION}")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("init", help="新建项目")
    s.add_argument("name")
    s.add_argument("--mode", choices=("normal", "review"), default="normal")
    s.add_argument("--path", default=None)
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("mode", help="查看/切换模式")
    s.add_argument("mode", nargs="?", choices=("normal", "review"))
    s.set_defaults(func=cmd_mode)

    s = sub.add_parser("anchor", help="锚点")
    asub = s.add_subparsers(dest="sub")

    a1 = asub.add_parser("add", help="提交锚点（AI 每轮产出后）")
    a1.add_argument("--type", required=True, choices=TYPES)
    a1.add_argument("--title", required=True)
    a1.add_argument("--content", required=True)
    a1.add_argument("--goal", default="",
                    help="这一步要验证的问题（review 模式必填）")
    a1.add_argument("--quote", default="", help="人类原话，原文照录")
    a1.add_argument("--choice", dest="choices", action="append", default=None,
                    help="选项: label|内容|优点|缺点；可重复。拿不准时列出交人类选")
    a1.add_argument("--artifact", help="关联产出物文件")
    a1.add_argument("--proof", default=None,
                    help="客观自证命令：exit 0 才允许提交，结果存卡")
    a1.add_argument("--desc", default="")
    a1.add_argument("--parent", default=None)
    a1.add_argument("--refs", default=None, help="逗号分隔的锚点ID")
    a1.add_argument("--source", default="agent")
    a1.set_defaults(func=cmd_anchor_add)

    a2 = asub.add_parser("list", help="列出锚点")
    a2.add_argument("--status", choices=STATUSES)
    a2.add_argument("--type", dest="type", choices=TYPES)
    a2.set_defaults(func=cmd_anchor_list)

    a3 = asub.add_parser("show", help="查看锚点详情")
    a3.add_argument("id")
    a3.set_defaults(func=cmd_anchor_show)

    a4 = asub.add_parser("revise",
                         help="人类修订 active 锚点（旧→superseded，新直接生效）")
    a4.add_argument("id")
    a4.add_argument("--content", default="", help="新表述（人类撰写）")
    a4.add_argument("--note", default="", help="修订原因")
    a4.add_argument("--title", default="", help="可选新标题")
    a4.add_argument("--goal", default="", help="可选新验证目标")
    a4.add_argument("--source", default="human")
    a4.set_defaults(func=cmd_anchor_revise)

    s = sub.add_parser("context", help="按步调取相关锚点（不塞全量）")
    s.add_argument("--type", dest="type", choices=TYPES)
    s.add_argument("--ids", default=None, help="逗号分隔的锚点ID")
    s.add_argument("--full", action="store_true", help="全量输出（不推荐）")
    s.add_argument("--source", default="", help="调取来源 Agent（记入读痕）")
    s.set_defaults(func=cmd_context)

    s = sub.add_parser("review", help="人类评审 pending 锚点")
    s.add_argument("id", nargs="?")
    s.add_argument("--pass", dest="pass_ok", action="store_true")
    s.add_argument("--reject")
    s.add_argument("--amend")
    s.set_defaults(func=cmd_review)

    s = sub.add_parser("pick",
                       help="从选项卡选定（人类裁决：问题卡→superseded，决议卡直接 active）")
    s.add_argument("id")
    s.add_argument("label")
    s.set_defaults(func=cmd_pick)

    s = sub.add_parser("artifact", help="产出物")
    ssub = s.add_subparsers(dest="sub")
    b1 = ssub.add_parser("add", help="登记产出物")
    b1.add_argument("path")
    b1.add_argument("--desc", default="")
    b1.add_argument("--anchor", default=None)
    b1.set_defaults(func=cmd_artifact_add)
    b2 = ssub.add_parser("list")
    b2.set_defaults(func=cmd_artifact_list)

    s = sub.add_parser("stats", help="边界画像（按 source 统计）")
    s.add_argument("--by-type", action="store_true")
    s.set_defaults(func=cmd_stats)

    s = sub.add_parser("archive", help="归档 logs（可压缩层）")
    s.add_argument("--days", type=int, default=None, help="保留最近N天")
    s.add_argument("--compress", action="store_true", help="打包压缩")
    s.set_defaults(func=cmd_archive)

    s = sub.add_parser("agent", help="Agent 职责声明")
    asub2 = s.add_subparsers(dest="sub")
    ag1 = asub2.add_parser("list", help="列出声明的 Agent")
    ag1.set_defaults(func=cmd_agent)
    ag2 = asub2.add_parser("set", help="声明/更新 Agent 职责")
    ag2.add_argument("name", nargs="?")
    ag2.add_argument("--desc", default="")
    ag2.set_defaults(func=cmd_agent)
    ag3 = asub2.add_parser("rm", help="移除 Agent 声明")
    ag3.add_argument("name")
    ag3.set_defaults(func=cmd_agent)
    s.set_defaults(func=cmd_agent)

    s = sub.add_parser("status", help="查看项目状态")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("assess", help="手动触发轻评估")
    s.set_defaults(func=cmd_assess_manual)

    s = sub.add_parser("check", help="一致性检查（未登记文件 + 引用链）")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("find", help="按关键词检索锚点内容")
    s.add_argument("keyword")
    s.add_argument("--type", dest="type", choices=TYPES)
    s.set_defaults(func=cmd_find)

    s = sub.add_parser("brief", help="AI 上工快照（紧凑）；--mermaid 出人看的思维导图")
    s.add_argument("--mermaid", action="store_true",
                   help="输出 Mermaid 思维导图（给人/GitHub）")
    s.add_argument("--save", action="store_true",
                   help="存到 .ipf/（配合'压缩前先存'）")
    s.set_defaults(func=cmd_brief)

    s = sub.add_parser("gate", help="通用写闸：红灯且目标在评审项目内 → exit 1")
    s.add_argument("path", help="准备写入的文件路径")
    s.add_argument("--quiet", action="store_true", help="允许时不输出")
    s.set_defaults(func=cmd_gate)

    s = sub.add_parser("protocol", help="打印 IPF 操作协议原文（可贴进任意规则文件）")
    s.set_defaults(func=cmd_protocol)

    s = sub.add_parser("rules", help="把操作协议写进 Agent 规则文件（幂等）")
    rsub = s.add_subparsers(dest="sub")
    r1 = rsub.add_parser("install",
                         help="写入 AGENTS.md（默认）/ CLAUDE.md / .cursor/rules/ipf.mdc")
    r1.add_argument("--claude", action="store_true", help="同时写 CLAUDE.md")
    r1.add_argument("--cursor", action="store_true", help="同时写 .cursor/rules/ipf.mdc")
    r1.add_argument("--all", action="store_true", help="三个都写")
    r1.set_defaults(func=cmd_rules)
    s.set_defaults(func=cmd_rules)

    s = sub.add_parser("hook", help="外部 Agent 钩子（Claude Code / git）")
    hsub = s.add_subparsers(dest="sub")
    h1 = hsub.add_parser("claude", help="Claude Code 钩子入口（读 stdin JSON）")
    h1.set_defaults(func=cmd_hook)
    h2 = hsub.add_parser("git", help="git pre-commit 钩子入口")
    h2.add_argument("root", nargs="?", default=None,
                    help="IPF 项目根（默认从当前目录向上找）")
    h2.set_defaults(func=cmd_hook)
    h3 = hsub.add_parser("install", help="安装钩子：claude 或 git")
    h3.add_argument("target", choices=("claude", "git"))
    h3.set_defaults(func=cmd_hook_install)
    s.set_defaults(func=cmd_hook)

    s = sub.add_parser("verify", help="复核 --proof 客观自证（重跑命令对照 exit code）")
    s.add_argument("id")
    s.set_defaults(func=cmd_verify)

    return p


def main(argv=None):
    p = build_parser()
    args = p.parse_args(argv)
    if not getattr(args, "func", None):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
