import { useEffect, useState } from 'react'
import { api, Note } from '../api'

export default function Notes() {
  const [notes, setNotes] = useState<Note[]>([])
  const [conversation, setConversation] = useState('')
  const [title, setTitle] = useState('')
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    try {
      setNotes(await api.listNotes())
    } catch (e: any) {
      setError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const generate = async () => {
    if (!conversation.trim()) return
    setGenerating(true)
    setError('')
    try {
      await api.generateNote(conversation.trim(), title.trim() || undefined)
      setConversation('')
      setTitle('')
      await load()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const exportNote = (note: Note) => {
    const blob = new Blob([note.content], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${note.title}.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div>
      <h1 className="page-title">笔记</h1>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>从对话生成笔记</h3>
        <input
          className="input"
          placeholder="笔记标题（可选）"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          style={{ marginBottom: 8 }}
        />
        <textarea
          className="input"
          rows={5}
          placeholder="粘贴对话内容，AI 将整理成 Markdown 笔记"
          value={conversation}
          onChange={(e) => setConversation(e.target.value)}
        />
        <button
          className="btn btn-primary"
          style={{ marginTop: 8 }}
          onClick={generate}
          disabled={generating}
        >
          {generating ? '生成中…' : '生成笔记'}
        </button>
        {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>笔记列表</h3>
        {notes.length === 0 ? (
          <div className="empty">暂无笔记</div>
        ) : (
          notes.map((n) => (
            <div
              key={n.id}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                padding: '10px 0',
                borderBottom: '1px solid var(--border)',
              }}
            >
              <div>
                <div style={{ fontWeight: 600 }}>{n.title}</div>
                <div className="muted">{n.content.slice(0, 80)}…</div>
              </div>
              <button className="btn" onClick={() => exportNote(n)}>
                导出 Markdown
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
