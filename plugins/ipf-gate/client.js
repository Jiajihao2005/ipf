window.__ModuleLoader__.load({
  id: '@local/ipf-gate',
  factory(require) {
    const React = require('react')
    const h = React.createElement
    const { useEffect, useState } = React

    function Toggle({ sessionId, remote }) {
      const [on, setOn] = useState(null)
      const run = async (line) => {
        try {
          const r = await remote.commands.execute(sessionId, line, [])
          const t = r && r.text ? r.text : ''
          setOn(t.includes('开'))
        } catch {
          // 查询失败保持现状
        }
      }
      useEffect(() => {
        void run('ipf-mode')
      }, [sessionId])
      return h('button', {
        type: 'button',
        title: 'IPF 增量评审模式（开 = 大项目一步一步来，模型必须按人类要求走）',
        onClick: () => void run(on ? 'ipf-mode off' : 'ipf-mode on'),
        style: {
          display: 'inline-flex',
          alignItems: 'center',
          gap: '4px',
          border: '1px solid var(--dsw-alias-border, #3a3f4a)',
          borderRadius: '999px',
          background: on ? 'rgba(63,111,216,0.16)' : 'transparent',
          color: 'var(--dsw-alias-text, #e8e8ea)',
          fontSize: '11px',
          lineHeight: '18px',
          padding: '0 8px',
          cursor: 'pointer',
        },
      },
        h('span', {
          style: {
            width: 6, height: 6, borderRadius: '50%',
            background: on ? '#30a46c' : '#6b7280',
          },
        }),
        'IPF' + (on === null ? '' : (on ? '开' : '关')),
      )
    }

    return {
      inject: ['slots', 'remote'],
      apply(ctx) {
        ctx.slots.inject('conversation.composer.dock', function* () {
          yield ctx.slots.register({
            name: 'conversation.composer.dock',
            id: 'ipf-mode',
            order: 5,
            inject: (sessionId) => ({ sessionId, remote: ctx.remote }),
          }, Toggle)
        })
      },
    }
  },
})
