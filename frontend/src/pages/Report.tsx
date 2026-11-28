import { useEffect, useState } from 'react'
import { api, Report, ReportTrendPoint, Snapshot } from '../api'

function formatTime(iso: string | null) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export default function ReportPage() {
  const [report, setReport] = useState<Report | null>(null)
  const [generatedAt, setGeneratedAt] = useState<string | null>(null)
  const [booting, setBooting] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    const snap: Snapshot<Report> = await api.getReport()
    setReport(snap.data)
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
      const snap = await api.generateReport()
      setReport(snap.data)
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
          <h1 className="page-title">学习报告</h1>
          <p className="page-subtitle">基于答题记录与间隔重复数据的阶段性诊断</p>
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
            {generating ? '正在生成…' : '生成最新报告'}
          </button>
        </div>
      </div>

      {error && <p style={{ color: 'var(--error)' }}>{error}</p>}

      {booting ? (
        <Skeleton />
      ) : !report ? (
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <h3>还没有生成过学习报告</h3>
          <p>完成几次答题后，点击下方按钮生成第一份包含 AI 结论的学习诊断报告</p>
          <button className="btn btn-primary btn-generate" onClick={generate} disabled={generating}>
            {generating && <span className="spinner" />}
            {generating ? '正在生成…' : '立即生成报告'}
          </button>
        </div>
      ) : (
        <ReportView report={report} />
      )}
    </div>
  )
}

function Skeleton() {
  return (
    <div>
      <div className="stat-grid">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="stat-card" style={{ height: 92 }} />
        ))}
      </div>
      <div className="card" style={{ height: 140 }} />
      <div className="card" style={{ height: 260 }} />
    </div>
  )
}

function ReportView({ report }: { report: Report }) {
  const s = report.stats

  return (
    <div>
      <div className="stat-grid">
        <StatCard label="题目总数" value={s.total_questions} />
        <StatCard label="累计答题" value={s.total_answers} />
        <StatCard label="总正确率" value={`${Math.round(s.correct_rate * 100)}%`} />
        <StatCard label="掌握 / 学习 / 薄弱" value={`${s.mastered} / ${s.learning} / ${s.weak}`} />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>AI 结论</h3>
        <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.75 }}>{report.summary}</div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>正确率趋势（近 7 天）</h3>
        {report.trend.length === 0 ? (
          <div className="empty">暂无答题记录，去「复习」页完成一次答题吧。</div>
        ) : (
          <TrendChart data={report.trend} />
        )}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>主题掌握度</h3>
        {report.mastery.length === 0 ? (
          <div className="empty">暂无主题数据</div>
        ) : (
          report.mastery.map((m) => (
            <div
              key={m.topic_id}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '10px 0',
                borderBottom: '1px solid var(--border)',
              }}
            >
              <div style={{ width: 120, fontWeight: 600 }}>{m.topic}</div>
              <div style={{ flex: 1, height: 8, background: 'var(--bg)', borderRadius: 4 }}>
                <div
                  style={{
                    width: `${Math.round(m.correct_rate * 100)}%`,
                    height: 8,
                    background: 'var(--gradient)',
                    borderRadius: 4,
                    transition: 'width .6s cubic-bezier(.34,1.3,.5,1)',
                  }}
                />
              </div>
              <div className="muted" style={{ width: 110, textAlign: 'right' }}>
                {m.answers} 答 · {Math.round(m.correct_rate * 100)}%
              </div>
            </div>
          ))
        )}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>薄弱点</h3>
        {report.weak_points.length === 0 ? (
          <div className="empty">暂无薄弱点，继续保持。</div>
        ) : (
          report.weak_points.map((w) => (
            <div
              key={w.question_id}
              style={{
                padding: '12px 0',
                borderBottom: '1px solid var(--border)',
              }}
            >
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span className="tag">{w.topic || '未分类'}</span>
                <span style={{ fontWeight: 600 }}>{w.stem}</span>
              </div>
              <div className="muted" style={{ marginTop: 4 }}>
                答错 {w.wrong_count} 次 · 正确率 {Math.round(w.correct_rate * 100)}%
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="stat-card">
      <div className="muted">{label}</div>
      <div className="stat-value">{value}</div>
    </div>
  )
}

function TrendChart({ data }: { data: ReportTrendPoint[] }) {
  const W = 600
  const H = 220
  const PAD = 40
  const innerW = W - PAD * 2
  const innerH = H - PAD * 2

  const points = data
    .map((d, i) => {
      const rate = d.total > 0 ? d.correct / d.total : 0
      const x = PAD + (i / Math.max(1, data.length - 1)) * innerW
      const y = H - PAD - rate * innerH
      return { ...d, rate, x, y }
    })
    .filter((p) => p.total > 0)

  const path = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x},${p.y}`).join(' ')

  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'auto' }}>
      {[0, 0.5, 1].map((r) => {
        const y = H - PAD - r * innerH
        return (
          <g key={r}>
            <line x1={PAD} y1={y} x2={W - PAD} y2={y} stroke="var(--border)" strokeDasharray="4 4" />
            <text x={PAD - 8} y={y + 4} textAnchor="end" fontSize="10" fill="var(--text-secondary)">
              {Math.round(r * 100)}%
            </text>
          </g>
        )
      })}
      {points.length > 1 && (
        <path d={path} fill="none" stroke="var(--primary)" strokeWidth="2" />
      )}
      {points.map((p) => (
        <g key={p.date}>
          <circle cx={p.x} cy={p.y} r="4" fill="var(--primary)" />
          <text x={p.x} y={p.y - 10} textAnchor="middle" fontSize="10" fill="var(--primary)">
            {Math.round(p.rate * 100)}%
          </text>
          <text x={p.x} y={H - 14} textAnchor="middle" fontSize="10" fill="var(--text-secondary)">
            {p.date.slice(5)}
          </text>
        </g>
      ))}
    </svg>
  )
}
