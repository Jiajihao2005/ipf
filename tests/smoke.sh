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

# ---------- v2.1.0 ----------

say "v2.1.0: 项目内产出登记后移入 artifacts/，check 不再误报"
cd "$TMP" || exit 1
$PY "$IPF" init p21 --mode review >/dev/null 2>&1 || fatal "init p21"
cd p21 || exit 1
echo "<p>v1</p>" > unit1.html
$PY "$IPF" anchor add --type decision --title "单元1" --goal "是否跟手" \
  --content "c" --artifact unit1.html --source claude >/dev/null 2>&1 \
  || fatal "add with artifact"
[ -f unit1.html ] && fatal "项目内源文件应移入 artifacts/（不留在根目录）"
[ -f artifacts/unit1.html ] || fatal "产出应在 artifacts/ 内"
$PY "$IPF" check >/dev/null 2>&1 || fatal "登记后 check 应通过（根目录不应再报未登记）"
$PY "$IPF" review A-0001 --pass >/dev/null 2>&1 || fatal "review unit1"
mkdir -p drafts
echo "<p>v2</p>" > drafts/unit2.html
$PY "$IPF" artifact add drafts/unit2.html --desc "单元2" >/dev/null 2>&1 \
  || fatal "artifact add subdir"
[ -f artifacts/unit2.html ] || fatal "子目录产出应在 artifacts/"
[ -d drafts ] && fatal "移动后空子目录应被清理"
$PY "$IPF" check >/dev/null 2>&1 || fatal "子目录产出登记后 check 应通过"
echo "<p>ext</p>" > "$TMP/outside.html"
$PY "$IPF" artifact add "$TMP/outside.html" --desc "外部" >/dev/null 2>&1 \
  || fatal "artifact add external"
[ -f "$TMP/outside.html" ] || fatal "项目外源文件应保留（复制语义）"
[ -f artifacts/outside.html ] || fatal "外部文件应复制进 artifacts/"
$PY "$IPF" check >/dev/null 2>&1 || fatal "外部产出登记后 check 应通过"

say "v2.1.0: ipf verify 复核 --proof 自证"
out=$($PY "$IPF" anchor add --type decision --title "自证单元" --goal "g" \
  --content "c" --proof "python3 -c 'print(42)'" --source claude 2>&1) \
  || fatal "add proof"
pid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
out=$($PY "$IPF" verify "$pid" 2>&1) || fatal "verify 应复核通过（exit 0）"
echo "$out" | grep -q "复核一致" || fatal "verify 应显示复核一致"
python3 - "$pid" <<'EOF'
import json, pathlib, sys
p = pathlib.Path('anchors') / f'{sys.argv[1]}.json'
a = json.loads(p.read_text(encoding='utf-8'))
a['proof']['command'] = 'exit 7'
p.write_text(json.dumps(a, ensure_ascii=False), encoding='utf-8')
EOF
$PY "$IPF" verify "$pid" >/dev/null 2>&1 && fatal "自证命令被改后 verify 应失败"
$PY "$IPF" review "$pid" --reject "核对不通过" >/dev/null 2>&1 || fatal "清队列"

say "v2.1.0: anchor revise 继承人类原话 quote"
out=$($PY "$IPF" anchor add --type requirement --title "需求:移动" --goal "g" \
  --content "角色能左右移动" --quote "角色要能跑能跳，要跟手" --source claude 2>&1) \
  || fatal "add req"
rid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
$PY "$IPF" review "$rid" --pass >/dev/null 2>&1 || fatal "pass req"
out=$($PY "$IPF" anchor revise "$rid" --content "角色能左右移动，速度 200px/s" 2>&1) \
  || fatal "revise req"
nid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | tail -1)
$PY "$IPF" anchor show "$nid" | grep -q "角色要能跑能跳，要跟手" \
  || fatal "修订后的锚点应继承 quote"

say "v2.1.0: 读痕只记真正调取的锚点原文"
cd "$TMP" || exit 1
$PY "$IPF" init p21b --mode review >/dev/null 2>&1 || fatal "init p21b"
cd p21b || exit 1
$PY "$IPF" context >/dev/null 2>&1 || fatal "context index"
[ -f .ipf/reads.jsonl ] && fatal "默认索引页不应写读痕"
$PY "$IPF" context --ids A-9999 >/dev/null 2>&1 || fatal "context missing id"
[ -f .ipf/reads.jsonl ] && fatal "不存在的锚点 ID 不应记入读痕"
$PY "$IPF" anchor add --type decision --title "t" --goal "g" --content "c" >/dev/null 2>&1 \
  || fatal "add p21b"
$PY "$IPF" review A-0001 --pass >/dev/null 2>&1 || fatal "pass p21b"
$PY "$IPF" context --ids A-0001,A-9999 >/dev/null 2>&1 || fatal "context mixed ids"
grep -q '"A-0001"' .ipf/reads.jsonl || fatal "存在的锚点应记入读痕"
grep -q 'A-9999' .ipf/reads.jsonl && fatal "不存在的 ID 不应记入读痕"

say "v2.1.0: 选项卡 review 按回车干净退出，不误判 pass"
out=$($PY "$IPF" anchor add --type decision --title "配色" --goal "选哪个" \
  --content "候选" --choice "A|低饱和|耐看|寡淡" \
  --choice "B|高饱和|醒目|腻" 2>&1) || fatal "add choice"
cid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
printf '\n' | $PY "$IPF" review "$cid" >/dev/null 2>&1 \
  || fatal "选项卡回车应干净退出（exit 0）"
$PY "$IPF" anchor show "$cid" | grep -q '"pending"' \
  || fatal "回车后选项卡应仍是 pending"
$PY "$IPF" pick "$cid" A >/dev/null 2>&1 || fatal "pick 清队列"

say "v2.1.0: 并发写 ID 不撞号"
cd "$TMP" || exit 1
$PY "$IPF" init p21c --mode normal >/dev/null 2>&1 || fatal "init p21c"
cd p21c || exit 1
for i in $(seq 1 16); do
  $PY "$IPF" anchor add --type decision --title "并发$i" --content "c" \
    >/dev/null 2>&1 &
done
wait
n=$(ls anchors/A-*.json 2>/dev/null | wc -l | tr -d ' ')
[ "$n" = "16" ] || fatal "并发 16 个提交应得 16 个 anchor（实际 $n）"
dup=$(python3 - <<'EOF'
import json, pathlib
ids = [json.loads(p.read_text(encoding='utf-8'))['id']
       for p in pathlib.Path('anchors').glob('A-*.json')]
print(len(ids) - len(set(ids)))
EOF
)
[ "$dup" = "0" ] || fatal "并发下出现重复 ID"

say "v2.1.0: 通用写闸 ipf gate（非 DSH 环境）"
cd "$TMP" || exit 1
$PY "$IPF" init p21d --mode review >/dev/null 2>&1 || fatal "init p21d"
cd p21d || exit 1
$PY "$IPF" anchor add --type decision --title "红灯单元" --goal "g" \
  --content "c" >/dev/null 2>&1 || fatal "add p21d"
$PY "$IPF" gate page.html >/dev/null 2>&1 \
  && fatal "红灯时项目内写入 gate 应拒绝（exit 1）"
$PY "$IPF" gate "$TMP/elsewhere.html" >/dev/null 2>&1 \
  || fatal "项目外目标 gate 应允许（exit 0）"
out=$($PY "$IPF" gate page.html 2>&1)
echo "$out" | grep -q "IPF 红灯" || fatal "gate 拒绝应给出原因"
$PY "$IPF" review A-0001 --pass >/dev/null 2>&1 || fatal "pass p21d"
$PY "$IPF" gate page.html >/dev/null 2>&1 || fatal "绿灯时 gate 应允许（exit 0）"
$PY "$IPF" mode normal >/dev/null 2>&1 || fatal "mode normal"
$PY "$IPF" anchor add --type decision --title "普通模式" --content "c" \
  >/dev/null 2>&1 || fatal "normal add"
$PY "$IPF" gate page.html >/dev/null 2>&1 || fatal "普通模式 gate 应允许"
$PY "$IPF" mode review >/dev/null 2>&1 || fatal "mode review"

say "v2.1.0: ipf protocol / rules install（块级幂等）"
out=$($PY "$IPF" protocol 2>&1) || fatal "protocol"
echo "$out" | grep -q "操作纪律" || fatal "protocol 应含操作纪律"
$PY "$IPF" rules install >/dev/null 2>&1 || fatal "rules install"
grep -q "ipf:protocol:start" AGENTS.md || fatal "AGENTS.md 应含协议块"
$PY "$IPF" rules install >/dev/null 2>&1 || fatal "rules install 第二次"
n=$(grep -c "ipf:protocol:start" AGENTS.md)
[ "$n" = "1" ] || fatal "重复安装不应产生多个协议块（实际 $n）"
$PY "$IPF" rules install --all >/dev/null 2>&1 || fatal "rules install --all"
[ -f CLAUDE.md ] || fatal "应生成 CLAUDE.md"
[ -f .cursor/rules/ipf.mdc ] || fatal "应生成 .cursor/rules/ipf.mdc"
grep -q "alwaysApply: true" .cursor/rules/ipf.mdc || fatal "mdc 应有 frontmatter"
$PY "$IPF" check >/dev/null 2>&1 || fatal "规则文件不应被 check 报未登记"

say "v2.1.0: Claude Code 钩子（PreToolUse 拦截 / SessionStart 注入）"
$PY "$IPF" hook install claude >/dev/null 2>&1 || fatal "hook install claude"
python3 - <<'EOF'
import json, pathlib
s = json.loads(pathlib.Path('.claude/settings.json').read_text(encoding='utf-8'))
pre = s['hooks']['PreToolUse'][0]
assert 'Write' in pre['matcher'], pre
assert 'hook claude' in pre['hooks'][0]['command'], pre
assert 'SessionStart' in s['hooks'], s
EOF
[ $? -eq 0 ] || fatal "settings.json 应含 PreToolUse/SessionStart 钩子"
$PY "$IPF" hook install claude >/dev/null 2>&1 || fatal "hook install 第二次"
n=$(python3 -c "import json;print(len(json.load(open('.claude/settings.json'))['hooks']['PreToolUse']))")
[ "$n" = "1" ] || fatal "重复安装不应重复加钩子（实际 $n）"
out=$($PY "$IPF" anchor add --type decision --title "钩子红灯" --goal "g" \
  --content "c" 2>&1) || fatal "add hook red"
hid=$(echo "$out" | grep -oE 'A-[0-9]{4}' | head -1)
out=$(printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"page.html"},"cwd":"'"$PWD"'"}' | $PY "$IPF" hook claude 2>&1)
echo "$out" | grep -q '"permissionDecision": "deny"' \
  || fatal "红灯时 PreToolUse 应输出 deny"
echo "$out" | grep -q "IPF 红灯" || fatal "deny 原因应指明红灯"
out=$(printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Read","tool_input":{"file_path":"page.html"},"cwd":"'"$PWD"'"}' | $PY "$IPF" hook claude 2>&1)
[ -z "$out" ] || fatal "只读工具不应被拦"
out=$(printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"'"$TMP/outside2.html"'"},"cwd":"'"$PWD"'"}' | $PY "$IPF" hook claude 2>&1)
[ -z "$out" ] || fatal "项目外写入不应被拦"
out=$(printf '%s' '{"hook_event_name":"SessionStart","cwd":"'"$PWD"'"}' | $PY "$IPF" hook claude 2>&1)
echo "$out" | grep -q "additionalContext" || fatal "SessionStart 应注入协议"
$PY "$IPF" review "$hid" --pass >/dev/null 2>&1 || fatal "pass hook red"
out=$(printf '%s' '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"page.html"},"cwd":"'"$PWD"'"}' | $PY "$IPF" hook claude 2>&1)
[ -z "$out" ] || fatal "绿灯时 PreToolUse 应放行"

say "v2.1.0: git pre-commit 钩子在红灯时拦截提交"
cd "$TMP" || exit 1
$PY "$IPF" init p21e --mode review >/dev/null 2>&1 || fatal "init p21e"
cd p21e || exit 1
git init -q . 2>/dev/null || fatal "git init"
git config user.email ipf@test.local
git config user.name ipf-test
echo "hi" > notes.md
$PY "$IPF" hook install git >/dev/null 2>&1 || fatal "hook install git"
[ -x .git/hooks/pre-commit ] || fatal "pre-commit 钩子应可执行"
git add notes.md ipf.config.json 2>/dev/null
git commit -q -m "green" >/dev/null 2>&1 || fatal "绿灯时提交应通过"
$PY "$IPF" anchor add --type decision --title "红灯" --goal "g" --content "c" \
  >/dev/null 2>&1 || fatal "add red p21e"
git add anchors >/dev/null 2>&1
git commit -q -m "red" >/dev/null 2>&1 && fatal "红灯时 git 提交应被 pre-commit 拦下"
git commit -q --no-verify -m "red bypass" >/dev/null 2>&1 \
  || fatal "--no-verify 应可跳过"

echo
echo "SMOKE OK"
