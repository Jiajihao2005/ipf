#!/usr/bin/env bash
# IPF 冒烟测试 v0.5.0 —— 核心流程 + v0.3.0~v0.5.0 功能
# 用法: PYTHON=python3 bash tests/smoke.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
IPF="$HERE/../ipf.py"
PY="${PYTHON:-python3}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

fatal() { echo "[FAIL] $1"; exit 1; }
say()   { echo "== $1"; }

cd "$TMP" || exit 1

say "init review 项目"
$PY "$IPF" init demo --mode review >/dev/null 2>&1 || fatal "init"
cd demo || exit 1

say "v0.4.0: review 模式无 --goal 必须报错"
$PY "$IPF" anchor add --type requirement --title "x" --content "x" \
  >/dev/null 2>&1 && fatal "无 goal 应报错"

say "v0.5.0: requirement 无 --quote 必须报错（人的事实源只收人话）"
$PY "$IPF" anchor add --type requirement --title "x" --content "x" \
  --goal "g" >/dev/null 2>&1 && fatal "requirement 无 quote 应报错"

say "v0.6.0: ipf check —— 未登记文件现形"
$PY "$IPF" check >/dev/null 2>&1 || fatal "干净项目 check 应通过"
echo "stray" > stray.txt
$PY "$IPF" check >/dev/null 2>&1 && fatal "有未登记文件 check 应发现问题"
out=$($PY "$IPF" context 2>&1)
echo "$out" | grep -q "未登记文件" || fatal "context 应提示未登记文件"
rm stray.txt
$PY "$IPF" check >/dev/null 2>&1 || fatal "清理后 check 应通过"

say "A-0001 需求卡（带原话）评审通过"
$PY "$IPF" anchor add --type requirement --title "需求:角色移动" \
  --content "角色必须能左右移动" --goal "移动是否跟手" \
  --quote "角色要能跑能跳，要跟手" --source claude \
  >/dev/null 2>&1 || fatal "add A-0001"
out=$($PY "$IPF" review A-0001 --pass 2>&1) || fatal "review pass"
echo "$out" | grep -q "轻评估" || fatal "通过后应触发轻评估"
echo "$out" | grep -q "需求确认" || fatal "requirement 卡评审应显示需求确认提示"

say "v1.1.0: 锚点索引存在且陈旧自动重建"
[ -f .ipf/index.json ] || fatal "index.json 应已生成"
grep -q '"A-0001"' .ipf/index.json || fatal "索引应含 A-0001"
python3 - <<'EOF'
import json, pathlib
p = pathlib.Path('anchors/A-0001.json')
a = json.loads(p.read_text(encoding='utf-8'))
a['title'] = '需求:角色移动(手改)'
p.write_text(json.dumps(a, ensure_ascii=False))
EOF
$PY "$IPF" anchor list | grep -q "手改" || fatal "索引应随文件修改自动重建"
python3 - <<'EOF'
import json, pathlib
p = pathlib.Path('anchors/A-0001.json')
a = json.loads(p.read_text(encoding='utf-8'))
a['title'] = '需求:角色移动'
p.write_text(json.dumps(a, ensure_ascii=False))
EOF

say "v0.6.0: 引用链检查发现坏锚点文件"
printf '%s' '{"id": "A-0998", "type": "decision", "status": "active", "title": "t", "content": "c", "goal": "", "quote": null, "choices": [], "source": "x", "created_at": "2026-01-01T00:00:00+08:00", "review": null, "parent": null, "references": ["A-9999"], "related_artifacts": []}' > anchors/A-0999.json
out=$($PY "$IPF" check 2>&1)
echo "$out" | grep -q "文件名与内部 id 不一致" || fatal "check 应发现 id 不一致"
echo "$out" | grep -q "不存在的 A-9999" || fatal "check 应发现坏引用"
rm anchors/A-0999.json
$PY "$IPF" check >/dev/null 2>&1 || fatal "移除坏文件后 check 应通过"

say "v0.7.0: requirement 卡不挂产出"
echo "x" > f0.txt
out=$($PY "$IPF" anchor add --type requirement --title "r2" --content "c" \
  --goal "g" --quote "人话" --artifact f0.txt 2>&1) \
  && fatal "requirement --artifact 应报错"
echo "$out" | grep -q "需求确认" || fatal "应提示需求确认"
$PY "$IPF" artifact add f0.txt --anchor A-0001 >/dev/null 2>&1 \
  && fatal "产出不应挂到 requirement 卡"
rm f0.txt

say "读痕: 先调取再引用 → 不应有'无调取记录'警告"
$PY "$IPF" context --ids A-0001 --source claude >/dev/null 2>&1 \
  || fatal "context --ids"
out=$($PY "$IPF" anchor add --type style --title "风格:配色" \
  --content "低饱和大地色" --goal "配色是否舒服" \
  --refs A-0001 --source claude 2>&1) || fatal "add A-0002"
echo "$out" | grep -q "无调取记录" && fatal "已调取过不应警告"

say "v1.1.0: ipf find 关键词检索"
out=$($PY "$IPF" find "配色")
echo "$out" | grep -q "A-0002" || fatal "find 应命中 A-0002"
$PY "$IPF" find "不存在的词XYZ" | grep -q "没有匹配" \
  || fatal "find 无命中应提示"

say "v0.5.0: 红灯硬闸——有 pending 时不许开新单元"
$PY "$IPF" anchor add --type decision --title "y" --content "y" \
  --goal "g" >/dev/null 2>&1 && fatal "红灯时 anchor add 应拒绝"
echo "x" > f1.txt
$PY "$IPF" artifact add f1.txt >/dev/null 2>&1 \
  && fatal "红灯时游离 artifact add 应拒绝"
out=$($PY "$IPF" context 2>&1) || fatal "context"
echo "$out" | grep -q "红灯" || fatal "context 应显示红灯"

say "评审通过 A-0002 → 清空队列"
$PY "$IPF" review A-0002 --pass >/dev/null 2>&1 || fatal "review A-0002"

say "读痕: 引用未调取过的锚点 → 应有警告"
out=$($PY "$IPF" anchor add --type decision --title "决策:速度" \
  --content "速度 200px/s" --goal "是否跟手" \
  --refs A-0002 --source claude 2>&1) || fatal "add A-0003"
echo "$out" | grep -q "无调取记录" || fatal "未调取应警告"

say "review 引用锚点旁显示调取记录"
out=$($PY "$IPF" review A-0003 --reject "速度太慢" 2>&1) || fatal "reject"
echo "$out" | grep -q "最近调取" || fatal "review 应显示调取记录"
echo "$out" | grep -q "它可能没读这张卡" \
  || fatal "未调取的引用应显示'没读'提示"

say "坏 refs / 坏 parent 必须被拒且不烧 ID"
$PY "$IPF" anchor add --type style --title "x" --content "x" \
  --goal "g" --refs A-0999 >/dev/null 2>&1 && fatal "坏 refs 应报错"
$PY "$IPF" anchor add --type style --title "x" --content "x" \
  --goal "g" --parent A-0999 >/dev/null 2>&1 && fatal "坏 parent 应报错"
out=$($PY "$IPF" anchor add --type decision --title "决策:手感" \
  --content "手感待定" --goal "选哪个" \
  --choice "A|低饱和|耐看|寡淡" --choice "B|高饱和|醒目|腻" \
  --source deepseek 2>&1) || fatal "add 选项卡"
echo "$out" | grep -q "A-0004" || fatal "ID 应为 A-0004（未被浪费）"

say "v0.4.0: ipf pick 选定 → 问题卡 superseded + 决议卡 active"
out=$($PY "$IPF" pick A-0004 B 2>&1) || fatal "pick"
echo "$out" | grep -q "已选 \[B\]" || fatal "应显示已选 B"
echo "$out" | grep -q "superseded" || fatal "问题卡应 superseded"
dec=$(echo "$out" | grep "已选" | grep -oE 'A-[0-9]{4}' | head -1)
$PY "$IPF" anchor show "$dec" | grep -q '"active"' \
  || fatal "决议卡应为 active"

say "选项卡: 无效 pick / pass / amend 均报错"
$PY "$IPF" anchor add --type decision --title "x" --content "x" \
  --goal "g" --choice "A|a|p|c" --source deepseek >/dev/null 2>&1 \
  || fatal "add A-0006"
$PY "$IPF" pick A-0006 Z >/dev/null 2>&1 && fatal "无效 label 应报错"
$PY "$IPF" review A-0006 --pass >/dev/null 2>&1 \
  && fatal "选项卡 pass 应报错"
$PY "$IPF" review A-0006 --amend "x" >/dev/null 2>&1 \
  && fatal "选项卡 amend 应报错"
$PY "$IPF" pick A-0006 A >/dev/null 2>&1 || fatal "pick A 清队列"

say "无选项卡 pick / review flag 互斥"
$PY "$IPF" anchor add --type decision --title "y" --content "y" \
  --goal "g" --source deepseek >/dev/null 2>&1 || fatal "add A-0008"
$PY "$IPF" pick A-0008 A >/dev/null 2>&1 && fatal "无选项卡 pick 应报错"
$PY "$IPF" review A-0008 --pass --reject "x" >/dev/null 2>&1 \
  && fatal "flag 互斥应报错"
$PY "$IPF" review A-0008 --reject "不要" >/dev/null 2>&1 \
  || fatal "reject 清队列"

say "选项格式校验: 标签重复报错"
$PY "$IPF" anchor add --type decision --title "z" --content "z" \
  --goal "g" --choice "A|a" --choice "A|b" --source deepseek \
  >/dev/null 2>&1 && fatal "重复标签应报错"

say "convention 缺 quote 打警告"
out=$($PY "$IPF" anchor add --type convention --title "约定:命名" \
  --content "小写横线" --goal "命名是否清晰" --source deepseek 2>&1) \
  || fatal "add convention"
echo "$out" | grep -q "未附人类原话" || fatal "缺 quote 应警告"

say "amend 闭环: 修订锚点 = 修改后的要求"
out=$($PY "$IPF" review A-0009 --amend "统一 snake_case" 2>&1) \
  || fatal "amend"
echo "$out" | grep -q "修订锚点" || fatal "amend 应建修订锚点"
echo "$out" | grep -q "闭环" || fatal "amend 应给出闭环指引"
rev=$(echo "$out" | grep "修订锚点" | grep -oE 'A-[0-9]{4}' | head -1)
[ -n "$rev" ] || fatal "未解析到修订锚点 ID"
$PY "$IPF" anchor show "$rev" | grep -q "A-0009" \
  || fatal "修订锚点应引用原锚点"
$PY "$IPF" anchor revise "$rev" --content "x" >/dev/null 2>&1 \
  && fatal "pending 锚点不应可 revise"

say "红灯时: 产出挂到待评审卡上 = 允许"
echo "hello" > f.txt
$PY "$IPF" artifact add f.txt --anchor "$rev" >/dev/null 2>&1 \
  || fatal "挂产出到 pending 卡应允许"
$PY "$IPF" artifact list | grep -q "f.txt" || fatal "f.txt 应已登记"
echo "no" > g.txt
$PY "$IPF" artifact add g.txt --anchor A-0001 >/dev/null 2>&1 \
  && fatal "红灯时挂到 active 卡应拒绝"
$PY "$IPF" artifact list | grep -q "g.txt" && fatal "g.txt 不应登记"

say "验收修订锚点 → active，产出入卡"
$PY "$IPF" review "$rev" --pass >/dev/null 2>&1 || fatal "review 修订锚点"
$PY "$IPF" anchor show "$rev" | grep -q "f.txt" \
  || fatal "修订锚点应含 f.txt"

say "revise 流程：active → superseded"
out=$($PY "$IPF" anchor revise A-0002 --content "高饱和霓虹配色" \
  --note "老板改主意" 2>&1) || fatal "revise"
echo "$out" | grep -q "superseded" || fatal "旧锚点应 superseded"
$PY "$IPF" anchor revise A-0003 --content "x" >/dev/null 2>&1 \
  && fatal "rejected 锚点不应可 revise"

say "context 默认输出：绿灯、已否决段、无 assessment 污染"
out=$($PY "$IPF" context 2>&1) || fatal "context"
echo "$out" | grep -q "绿灯" || fatal "context 应显示绿灯"
echo "$out" | grep -q "已否决" || fatal "context 应含已否决段"
echo "$out" | grep -q "\[assessment\]" && fatal "索引不应含 assessment"

say "stats：排除 human/system"
out=$($PY "$IPF" stats 2>&1) || fatal "stats"
echo "$out" | grep -q "human" && fatal "stats 不应含 human"
echo "$out" | grep -q "claude" || fatal "stats 应含 claude"

say "anchor list --status superseded"
$PY "$IPF" anchor list --status superseded | grep -q "A-0002" \
  || fatal "superseded 列表应含 A-0002"
$PY "$IPF" anchor list --status superseded | grep -q "A-0004" \
  || fatal "superseded 列表应含 A-0004（pick 的问题卡）"

say "v0.7.0: requirement 修订走需求确认，不走重做闭环"
out=$($PY "$IPF" anchor add --type requirement --title "r3" --content "c" \
  --goal "g" --quote "人话" --source claude 2>&1) || fatal "add r3"
rid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
out2=$($PY "$IPF" review "$rid" --amend "改成扫雷" 2>&1) || fatal "amend r3"
echo "$out2" | grep -q "确认需求" || fatal "requirement 修订应提示确认需求"
echo "$out2" | grep -q "闭环" && fatal "requirement 修订不应走重做闭环"

say "v2.0.0: proof 客观自证"
rid2=$(echo "$out2" | grep "修订锚点" | grep -oE 'A-[0-9]{4}' | head -1)
$PY "$IPF" review "$rid2" --reject "清队列" >/dev/null 2>&1
out=$($PY "$IPF" anchor add --type decision --title "自证单元" \
  --goal "g" --content "c" --proof "python3 -c 'print(42)'" \
  --source claude 2>&1) || fatal "proof 通过应允许提交"
pid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
$PY "$IPF" anchor show "$pid" | grep -q '"exit_code": 0' \
  || fatal "proof 应记录 exit 0"
out2=$($PY "$IPF" review "$pid" --reject "验收" 2>&1) || fatal "reject 自证卡"
echo "$out2" | grep -q "客观自证" || fatal "评审应展示自证块"
$PY "$IPF" anchor add --type decision --title "坏自证" --goal "g" \
  --content "c" --proof "exit 3" --source claude >/dev/null 2>&1 \
  && fatal "proof 失败应拒绝提交"

say "v2.0.0: ipf brief 上工快照"
out=$($PY "$IPF" brief 2>&1) || fatal "brief"
echo "$out" | grep -q "下一步" || fatal "brief 应含下一步提示"
echo "$out" | grep -q "\[active" || fatal "brief 应含 active 计数"
out2=$($PY "$IPF" brief --mermaid 2>&1) || fatal "brief --mermaid"
echo "$out2" | grep -q "mindmap" || fatal "mermaid 应含 mindmap"
$PY "$IPF" brief --save >/dev/null 2>&1 || fatal "brief --save"
[ -f .ipf/brief.md ] || fatal "应生成 .ipf/brief.md"

echo
echo "SMOKE OK"
