import { useEffect, useRef, useState } from 'react'
import { api, Material, Topic } from '../api'

export default function Knowledge() {
  const [topics, setTopics] = useState<Topic[]>([])
  const [materials, setMaterials] = useState<Material[]>([])
  const [name, setName] = useState('')
  const [selectedTopic, setSelectedTopic] = useState<number | null>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const load = async () => {
    try {
      const [t, m] = await Promise.all([api.listTopics(), api.listMaterials()])
      setTopics(t)
      setMaterials(m)
      if (!selectedTopic && t.length) setSelectedTopic(t[0].id)
    } catch (e: any) {
      setError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const createTopic = async () => {
    if (!name.trim()) return
    await api.createTopic(name.trim())
    setName('')
    await load()
  }

  const upload = async (file: File) => {
    if (selectedTopic == null) {
      setError('请先创建并选择主题')
      return
    }
    setUploading(true)
    setError('')
    try {
      await api.uploadMaterial(selectedTopic, file)
      await load()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">知识库</h1>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>创建主题</h3>
        <div style={{ display: 'flex', gap: 8 }}>
          <input
            className="input"
            placeholder="例如：算法、React、面试题"
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && createTopic()}
          />
          <button className="btn btn-primary" onClick={createTopic}>
            创建
          </button>
        </div>
        <div style={{ marginTop: 12, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {topics.map((t) => (
            <button
              key={t.id}
              className="btn"
              style={selectedTopic === t.id ? { borderColor: 'var(--primary)', color: 'var(--primary)' } : {}}
              onClick={() => setSelectedTopic(t.id)}
            >
              {t.name}
            </button>
          ))}
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>上传资料</h3>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button className="btn btn-primary" onClick={() => fileRef.current?.click()} disabled={uploading}>
            {uploading ? '解析中…' : '选择文件上传'}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            style={{ display: 'none' }}
            onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
          />
          <span className="muted">支持 PDF / DOCX / TXT / Markdown</span>
        </div>
        {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>资料列表</h3>
        {materials.length === 0 ? (
          <div className="empty">暂无资料，请先上传</div>
        ) : (
          <ul style={{ margin: 0, paddingLeft: 20 }}>
            {materials.map((m) => (
              <li key={m.id}>
                <span>{m.filename}</span>{' '}
                <span className="tag">{m.type}</span>{' '}
                <span className="muted">{m.status}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
