/**
 * IPF 硬闸（Host + Client 插件）v0.2.0
 *
 * 模式开关：人类在输入框的 "IPF" 按钮切换（类似思考强度）。
 * OFF（默认）= 完全不干预；ON = 注入操作协议 + 红灯拦截项目内文件写入。
 */
import { isAbsolute, resolve, sep, join } from 'node:path'
import { readFileSync, readdirSync, existsSync } from 'node:fs'

export const inject = { tools: true, commands: true, systemPrompt: true }

const WRITE_TOOLS = new Set(['write', 'edit', 'apply_patch'])

const PROTOCOL = [
  '本会话已开启 IPF 评审创作模式。操作纪律（硬性）：',
  '1. 每个单元开工前先跑 `ipf context`：🛑 红灯 = 有 pending 未评审，禁止开新单元；',
  '   只许 `ipf artifact add --anchor <id>` 把产出挂到待评审卡上。',
  '2. 一个单元 = 一个 `--goal`（人类一眼可判的单一问题）+ 一个产出；',
  '   做完 `ipf anchor add` 挂起，然后停下等人类评审，绝不批量继续。',
  '3. 拿不准 / 主观 / 风格取舍：用 `--choice` 提交选项卡，等人类 `ipf pick`。',
  '4. requirement 卡必须 `--quote` 人类原话；AI 的提案用 `--type decision`。',
  '5. 动手前用 `ipf context --ids ...` 读相关锚点原文（会记读痕），别靠记忆。',
  '6. 需求未确认不产出：requirement 卡（含修订卡）先让人类 review pass 确认理解一致，',
  '   确认前禁止开工做产出；需求有歧义先问人类原话，不要自己猜、不要自己列方案。',
].join('\n')

export function apply(ctx, config = {}) {
  const projects = (config.projects ?? [])
    .filter(p => typeof p === 'string' && p.trim().length > 0)
    .map(p => resolve(p.trim()))
  const workspace = typeof config.sessionWorkspace === 'string'
    && config.sessionWorkspace.trim().length > 0
    ? resolve(config.sessionWorkspace)
    : null

  if (projects.length === 0) return
  const disposers = []

  // 每个会话独立的模式状态（默认关）。
  const modeBySession = new WeakMap()
  const modeOn = (session) => Boolean(session) && modeBySession.get(session) === true

  if (ctx.commands) {
    disposers.push(ctx.commands.register({
      name: 'ipf-mode',
      description: 'IPF 增量评审模式开关（on / off）',
      input: { hint: 'on | off' },
      handler: ({ agent, rawInput }) => {
        const arg = rawInput.trim().toLowerCase()
        const session = agent.session
        const current = modeOn(session)
        let on = current
        if (arg === 'on') on = true
        else if (arg === 'off') on = false
        else if (arg !== '') return { kind: 'error', text: '用法: ipf-mode on | off' }
        if (session) modeBySession.set(session, on)
        return { kind: 'success', text: `IPF 模式: ${on ? '开' : '关'}` }
      },
    }))
  }

  if (ctx.tools) {
    const guard = exec => {
      if (!exec.agent || !modeOn(exec.agent.session)) return
      if (!WRITE_TOOLS.has(exec.name)) return
      const fp = exec.arguments?.file_path
      if (typeof fp !== 'string' || fp.trim().length === 0) return
      let abs = fp
      if (!isAbsolute(abs)) {
        if (!workspace) return
        abs = resolve(workspace, abs)
      }
      abs = resolve(abs)
      const proj = projects.find(p => abs === p || abs.startsWith(p + sep))
      if (!proj) return
      const pending = pendingAnchors(proj)
      if (pending === null || pending.length === 0) return
      return '🛑 IPF 红灯：项目有未评审锚点 ' + pending.join(', ')
        + '。先让人类 `ipf review` 清空评审队列；只读操作不受限；'
        + '产出请用 bash 执行 `ipf artifact add ... --anchor ' + pending[0]
        + '` 挂到待评审卡上。'
    }
    disposers.push(ctx.tools.guard(guard))
  }

  if (ctx.systemPrompt) {
    disposers.push(ctx.systemPrompt.section({
      name: 'ipf-protocol',
      order: 500,
      text: ({ scope }) => {
        // scope 为 Agent 对象时才能取到会话；取不到则不注入（= OFF 行为）。
        const session = scope && typeof scope === 'object' ? scope.session : undefined
        return modeOn(session) ? PROTOCOL : ''
      },
    }))
  }

  return () => disposers.forEach(d => d())
}

/** 项目里 pending 锚点 id 列表；null = 不是 IPF review 项目或读取失败。 */
function pendingAnchors(projDir) {
  try {
    if (!existsSync(join(projDir, 'ipf.config.json'))) return null
    const cfg = JSON.parse(readFileSync(join(projDir, 'ipf.config.json'), 'utf8'))
    if (cfg.mode !== 'review') return null
    const out = []
    const anchors = join(projDir, 'anchors')
    for (const name of readdirSync(anchors)) {
      if (!/^A-\d{4}\.json$/.test(name)) continue
      const a = JSON.parse(readFileSync(join(anchors, name), 'utf8'))
      if (a.status === 'pending') out.push(a.id)
    }
    return out
  } catch {
    return null
  }
}
