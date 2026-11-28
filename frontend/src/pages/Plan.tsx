import { useEffect, useState } from 'react'
import { api, Plan, PlanTask, Snapshot } from '../api'

function formatTime(iso: string | null) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function isTask(it: string | PlanTask): it is PlanTask {
  return typeof it !== 'string'
}

export default function PlanPage() {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [generatedAt, setGeneratedAt] = useState<string | null>(null)
  const [booting, setBooting] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    const snap: Snapshot<Plan> = await api.getPlan()
    setPlan(snap.data)
    setGeneratedAt(snap.generated_at)
  }

  useEffect(() => {
    load()
      .catch((e) => setError(e.message))
      .finally(() => setBooting(false))
  }, [])

  const generate = async () => {
    if (generating) return
    setGenerating(true)
    setError('')
    try {
      const snap = await api.generatePlan()
      setPlan(snap.data)
      setGeneratedAt(snap.generated_at)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">学习规划</h1>
          <p className="page-subtitle">基于知识库覆盖度与薄弱点生成的 7 天行动日历</p>
        </div>
        <div className="header-actions">
          {generatedAt && (
            <span className="time-badge">
              <span className="dot" />
              上次生成 {formatTime(generatedAt)}
            </span>
          )}
          <button className="btn btn-primary btn-generate" onClick={generate} disabled={generating}>
            {generating && <span className="spinner" />}
            {generating ? '正在生成…' : '生成最新规划'}
          </button>
        </div>
      </div>

      {error && <p style={{ color: 'var(--error)' }}>{error}</p>}

      {booting ? (
        <div>
          <div className="card" style={{ height: 120 }} />
          <div className="card" style={{ height: 200 }} />
          <div className="card" style={{ height: 300 }} />
        </div>
      ) : !plan ? (
        <div className="empty-state">
          <div className="empty-icon">🗓️</div>
          <h3>还没有生成过学习规划</h3>
          <p>先在「知识库」上传资料，然后点击下方按钮生成带分步执行说明的 7 天学习日历</p>
          <button className="btn btn-primary btn-generate" onClick={generate} disabled={generating}>
            {generating && <span className="spinner" />}
            {generating ? '正在生成…' : '立即生成规划'}
          </button>
        </div>
      ) : (
        <PlanView plan={plan} />
      )}
    </div>
  )
}

function PlanView({ plan }: { plan: Plan }) {
  return (
    <div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>规划思路</h3>
        <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.75 }}>{plan.summary}</div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>知识库覆盖度</h3>
        {plan.coverage.length === 0 ? (
          <div className="empty">暂无主题，先到「知识库」上传资料。</div>
        ) : (
          plan.coverage.map((c) => (
            <div
              key={c.topic_id}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '10px 0',
                borderBottom: '1px solid var(--border)',
              }}
            >
              <div style={{ width: 120, fontWeight: 600 }}>{c.topic}</div>
              <div style={{ flex: 1, height: 8, background: 'var(--bg)', borderRadius: 4 }}>
                <div
                  style={{
                    width: `${Math.round(c.coverage * 100)}%`,
                    height: 8,
                    background: 'var(--gradient)',
                    borderRadius: 4,
                    transition: 'width .6s cubic-bezier(.34,1.3,.5,1)',
                  }}
                />
              </div>
              <div className="muted" style={{ width: 150, textAlign: 'right' }}>
                {Math.round(c.coverage * 100)}% · {c.questions} 题 / {c.chunks} 块
              </div>
            </div>
          ))
        )}
      </div>

      <h3 style={{ margin: '22px 4px 14px', fontSize: 16 }}>7 天学习日历</h3>
      {plan.calendar.length === 0 ? (
        <div className="card">
          <div className="empty">暂无计划</div>
        </div>
      ) : (
        plan.calendar.map((d, idx) => <DayCard key={d.date} day={d} index={idx} />)
      )}
    </div>
  )
}

function DayCard({ day, index }: { day: Plan['calendar'][number]; index: number }) {
  const date = new Date(day.date)
  const month = `${date.getMonth() + 1}月`
  const dom = String(date.getDate())
  const taskCount = day.items.length

  return (
    <div className="day-card" style={{ animationDelay: `${index * 0.06}s` }}>
      <div className="day-head">
        <div className="day-date">
          <span className="d">{dom}</span>
          <span className="m">{month}</span>
        </div>
        <div>
          <h4 className="day-title">{day.title}</h4>
          <div className="day-task-count">{taskCount} 个任务 · 按步骤依次完成</div>
        </div>
      </div>

      {day.items.map((it, i) =>
        isTask(it) ? (
          <div className="task-card" key={i}>
            <div className="task-name">{it.task}</div>
            {it.steps.length > 0 && (
              <ol className="step-list">
                {it.steps.map((step, j) => (
                  <li className="step-item" key={j}>
                    <span className="step-num">{j + 1}</span>
                    <span>{step}</span>
                  </li>
                ))}
              </ol>
            )}
          </div>
        ) : (
          <div className="task-card" key={i}>
            <div className="task-name">{it}</div>
          </div>
        ),
      )}
    </div>
  )
}
