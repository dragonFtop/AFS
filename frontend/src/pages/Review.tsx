import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'
import { api, AnswerResult, Question, ReviewItem, Topic } from '../api'

const typeLabel: Record<string, string> = {
  single: '单选题',
  multiple: '多选题',
  judge: '判断题',
}

const stateLabel: Record<string, string> = {
  new: '新题',
  learning: '学习中',
  review: '复习',
  relearning: '重学',
}

export default function Review() {
  const [tab, setTab] = useState<'quiz' | 'review'>('review')

  return (
    <div>
      <h1 className="page-title">复习</h1>
      <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        <TabButton active={tab === 'review'} onClick={() => setTab('review')}>
          今日复习
        </TabButton>
        <TabButton active={tab === 'quiz'} onClick={() => setTab('quiz')}>
          出题
        </TabButton>
      </div>

      {tab === 'review' ? <ReviewQueue /> : <QuizGenerate />}
    </div>
  )
}

function TabButton({
  active,
  onClick,
  children,
}: {
  active: boolean
  onClick: () => void
  children: ReactNode
}) {
  return (
    <button
      className="btn"
      style={active ? { borderColor: 'var(--primary)', color: 'var(--primary)' } : {}}
      onClick={onClick}
    >
      {children}
    </button>
  )
}

/* ---------------- 今日复习 ---------------- */

function ReviewQueue() {
  const [queue, setQueue] = useState<ReviewItem[]>([])
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState<string[]>([])
  const [result, setResult] = useState<AnswerResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      setQueue(await api.getReviewQueue())
      setIndex(0)
      setSelected([])
      setResult(null)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const current = queue[index]

  const toggle = (opt: string) => {
    if (result) return
    if (current.question.type === 'multiple') {
      setSelected((prev) =>
        prev.includes(opt) ? prev.filter((o) => o !== opt) : [...prev, opt],
      )
    } else {
      setSelected([opt])
    }
  }

  const submit = async () => {
    if (!current || selected.length === 0 || result) return
    setError('')
    try {
      const r = await api.submitAnswer(current.question.id, selected)
      setResult(r)
    } catch (e: any) {
      setError(e.message)
    }
  }

  const next = () => {
    if (index + 1 < queue.length) {
      setIndex(index + 1)
      setSelected([])
      setResult(null)
    } else {
      setQueue([])
      setIndex(0)
    }
  }

  if (loading) return <div className="muted">加载中…</div>

  if (queue.length === 0) {
    return (
      <div className="card">
        <div className="empty">
          今日暂无待复习题目。
          <br />
          可前往「出题」页从知识库生成习题。
        </div>
      </div>
    )
  }

  const q = current.question

  return (
    <div>
      <div className="muted" style={{ marginBottom: 8 }}>
        进度 {index + 1} / {queue.length}
        {current.state.state !== 'new' && (
          <span className="tag" style={{ marginLeft: 8 }}>
            {stateLabel[current.state.state] ?? current.state.state}
          </span>
        )}
      </div>

      <div className="card">
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 10 }}>
          <span className="tag">{typeLabel[q.type]}</span>
          <span className="muted">来源 chunk #{q.chunk_id}</span>
        </div>
        <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 16 }}>{q.stem}</div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {q.options.map((opt, i) => {
            const chosen = selected.includes(opt)
            let style: CSSProperties = { textAlign: 'left' }
            if (result) {
              const isCorrect = result.correct_answer.includes(opt)
              if (isCorrect) style = { ...style, borderColor: 'var(--success)', color: 'var(--success)' }
              else if (chosen) style = { ...style, borderColor: 'var(--error)', color: 'var(--error)' }
            } else if (chosen) {
              style = { ...style, borderColor: 'var(--primary)', color: 'var(--primary)' }
            }
            return (
              <button key={i} className="btn" style={style} onClick={() => toggle(opt)}>
                {String.fromCharCode(65 + i)}. {opt}
              </button>
            )
          })}
        </div>

        {result && (
          <div
            className="notice"
            style={{
              marginTop: 16,
              background: result.correct ? 'var(--success-bg)' : 'var(--warning-bg)',
              borderColor: result.correct ? 'var(--success)' : 'var(--warning)',
              color: result.correct ? 'var(--success)' : '#B25E1B',
            }}
          >
            <div style={{ fontWeight: 600 }}>
              {result.correct ? '回答正确' : '回答错误'}
            </div>
            {!result.correct && (
              <div>正确答案：{result.correct_answer.join('、')}</div>
            )}
            {result.explanation && <div style={{ marginTop: 6 }}>{result.explanation}</div>}
          </div>
        )}

        <div style={{ marginTop: 16, display: 'flex', gap: 8 }}>
          {!result ? (
            <button className="btn btn-primary" onClick={submit} disabled={selected.length === 0}>
              提交答案
            </button>
          ) : (
            <button className="btn btn-primary" onClick={next}>
              {index + 1 < queue.length ? '下一题' : '完成复习'}
            </button>
          )}
        </div>
      </div>

      {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
    </div>
  )
}

/* ---------------- 出题 ---------------- */

function QuizGenerate() {
  const [topics, setTopics] = useState<Topic[]>([])
  const [topicId, setTopicId] = useState<number | null>(null)
  const [count, setCount] = useState(5)
  const [questions, setQuestions] = useState<Question[]>([])
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .listTopics()
      .then((t) => {
        setTopics(t)
        if (t.length) setTopicId(t[0].id)
      })
      .catch((e) => setError(e.message))
  }, [])

  const generate = async () => {
    if (topicId == null) {
      setError('请先创建并选择主题')
      return
    }
    setGenerating(true)
    setError('')
    try {
      const qs = await api.generateQuiz({ topic_id: topicId, count })
      setQuestions(qs)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>从知识库生成习题</h3>
        <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label className="muted">选择主题</label>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 6 }}>
              {topics.length === 0 ? (
                <span className="muted">暂无主题，请先在知识库创建</span>
              ) : (
                topics.map((t) => (
                  <button
                    key={t.id}
                    className="btn"
                    style={
                      topicId === t.id
                        ? { borderColor: 'var(--primary)', color: 'var(--primary)' }
                        : {}
                    }
                    onClick={() => setTopicId(t.id)}
                  >
                    {t.name}
                  </button>
                ))
              )}
            </div>
          </div>
          <div>
            <label className="muted">题目数量</label>
            <input
              type="number"
              className="input"
              style={{ width: 90, marginTop: 6 }}
              min={1}
              max={20}
              value={count}
              onChange={(e) => setCount(Math.max(1, Number(e.target.value)))}
            />
          </div>
          <button className="btn btn-primary" onClick={generate} disabled={generating}>
            {generating ? '生成中…' : '生成习题'}
          </button>
        </div>
        {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
      </div>

      {questions.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>已生成习题（{questions.length}）</h3>
          {questions.map((q, i) => (
            <div
              key={q.id}
              style={{
                padding: '10px 0',
                borderBottom: i < questions.length - 1 ? '1px solid var(--border)' : 'none',
              }}
            >
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span className="tag">{typeLabel[q.type]}</span>
                <span style={{ fontWeight: 600 }}>{q.stem}</span>
              </div>
              <div className="muted" style={{ marginTop: 4 }}>
                答案：{q.answer.join('、')}
              </div>
            </div>
          ))}
          <button className="btn" style={{ marginTop: 12 }} onClick={() => setQuestions([])}>
            收起
          </button>
        </div>
      )}
    </div>
  )
}
