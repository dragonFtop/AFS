import { useEffect, useState } from 'react'
import { api, HotspotItem, SourceKind, TrackedSource } from '../api'

const kindLabel: Record<SourceKind, string> = {
  keyword: '关键词',
  rss: 'RSS 源',
}

export default function Sources() {
  const [sources, setSources] = useState<TrackedSource[]>([])
  const [items, setItems] = useState<HotspotItem[]>([])
  const [kind, setKind] = useState<SourceKind>('keyword')
  const [value, setValue] = useState('')
  const [fetching, setFetching] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const [s, it] = await Promise.all([api.listSources(), api.listHotspotItems()])
      setSources(s)
      setItems(it)
    } catch (e: any) {
      setError(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const add = async () => {
    if (!value.trim()) return
    setError('')
    try {
      await api.addSource(kind, value.trim())
      setValue('')
      await load()
    } catch (e: any) {
      setError(e.message)
    }
  }

  const remove = async (id: number) => {
    setError('')
    try {
      await api.deleteSource(id)
      await load()
    } catch (e: any) {
      setError(e.message)
    }
  }

  const fetchAll = async () => {
    setFetching(true)
    setError('')
    try {
      const r = await api.fetchHotspots()
      setError(`本次抓取新增 ${r.fetched} 条`)
      await load()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setFetching(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">前沿追踪</h1>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>追踪源</h3>
        <div style={{ display: 'flex', gap: 8 }}>
          <select
            className="input"
            style={{ width: 130 }}
            value={kind}
            onChange={(e) => setKind(e.target.value as SourceKind)}
          >
            <option value="keyword">关键词</option>
            <option value="rss">RSS 源</option>
          </select>
          <input
            className="input"
            placeholder={kind === 'keyword' ? '例如：大模型、React' : '例如：https://.../feed.xml'}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && add()}
          />
          <button className="btn btn-primary" onClick={add}>
            添加
          </button>
        </div>

        <div style={{ marginTop: 12, display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
          {sources.length === 0 ? (
            <span className="muted">暂无追踪源，添加关键词或 RSS 后即可抓取最新动态。</span>
          ) : (
            sources.map((s) => (
              <span
                key={s.id}
                className="tag"
                style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px' }}
              >
                {kindLabel[s.kind]} · {s.value}
                <button
                  onClick={() => remove(s.id)}
                  style={{ border: 'none', background: 'none', cursor: 'pointer', color: 'inherit', padding: 0 }}
                  title="删除"
                >
                  ×
                </button>
              </span>
            ))
          )}
        </div>

        <button className="btn" style={{ marginTop: 12 }} onClick={fetchAll} disabled={fetching || sources.length === 0}>
          {fetching ? '抓取中…' : '立即抓取'}
        </button>
        {error && <p style={{ color: error.startsWith('本次') ? 'var(--text-secondary)' : 'var(--error)', marginTop: 8 }}>{error}</p>}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>热点与创意（{items.length}）</h3>
        {items.length === 0 ? (
          <div className="empty">暂无热点，添加源后点击「立即抓取」。</div>
        ) : (
          items.map((it) => (
            <div key={it.id} style={{ padding: '12px 0', borderBottom: '1px solid var(--border)' }}>
              <a
                href={it.link}
                target="_blank"
                rel="noreferrer"
                style={{ fontWeight: 600, color: 'var(--primary)', textDecoration: 'none' }}
              >
                {it.title}
              </a>
              <div style={{ marginTop: 6 }}>{it.summary}</div>
              {it.idea && (
                <div className="notice" style={{ marginTop: 8, marginBottom: 0 }}>
                  创意：{it.idea}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
