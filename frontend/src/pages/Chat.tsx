import { useState } from 'react'
import { api, ChatResponse } from '../api'

interface Message {
  role: 'user' | 'assistant'
  content: string
  data?: ChatResponse
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const send = async () => {
    const text = input.trim()
    if (!text || loading) return
    setInput('')
    setError('')
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)
    try {
      const data = await api.chat(text)
      setMessages((prev) => [...prev, { role: 'assistant', content: data.answer, data }])
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <h1 className="page-title">问答</h1>

      <div style={{ flex: 1, overflowY: 'auto' }}>
        {messages.length === 0 && (
          <div className="empty">
            上传资料后，可基于知识库提问；无关问题会走通用回答并标注来源。
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            style={{
              display: 'flex',
              justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start',
              marginBottom: 12,
            }}
          >
            <div
              style={{
                maxWidth: '80%',
                background: m.role === 'user' ? 'var(--gradient)' : 'var(--card)',
                color: m.role === 'user' ? '#fff' : 'var(--text)',
                border: m.role === 'user' ? 'none' : '1px solid var(--border)',
                borderRadius: 8,
                padding: '10px 14px',
                whiteSpace: 'pre-wrap',
              }}
            >
              {m.role === 'assistant' && m.data?.is_generic && (
                <div className="notice">此回答为通用知识，不来自已有知识库，请自行甄别。</div>
              )}
              {m.content}
              {m.role === 'assistant' && m.data && m.data.sources.length > 0 && (
                <div style={{ marginTop: 10, borderTop: '1px solid var(--border)', paddingTop: 8 }}>
                  <div className="muted" style={{ marginBottom: 6 }}>
                    引用来源（{m.data.sources.length}）
                  </div>
                  {m.data.sources.map((s, j) => (
                    <details key={j} style={{ marginBottom: 4 }}>
                      <summary style={{ cursor: 'pointer', fontSize: 13 }}>
                        [{j + 1}] {s.filename} · chunk #{s.chunk_id}
                      </summary>
                      <p className="muted" style={{ margin: '6px 0 0', fontSize: 12 }}>
                        {s.text.slice(0, 200)}…
                      </p>
                    </details>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && <div className="muted">思考中…</div>}
        {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
      </div>

      <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
        <input
          className="input"
          placeholder="输入问题…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()}
        />
        <button className="btn btn-primary" onClick={send} disabled={loading}>
          发送
        </button>
      </div>
    </div>
  )
}
