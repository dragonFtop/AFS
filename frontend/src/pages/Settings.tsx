import { useEffect, useState } from 'react'
import { api, SystemSettings, UserSettings } from '../api'

const sectionLabels: Record<string, string> = {
  review: '复习提醒',
  quiz: '今日习题',
  report: '学习报告',
  plan: '学习规划',
  hotspot: '热点创意',
}

const defaultUser: UserSettings = {
  daily_brief_time: '09:00',
  email: '',
  sections: { review: true, quiz: true, report: true, plan: true, hotspot: true },
}

const defaultSystem: SystemSettings = {
  llm_base_url: '',
  llm_api_key: '',
  llm_model: '',
  embedding_model: '',
  hf_endpoint: '',
  smtp_host: '',
  smtp_port: '465',
  smtp_user: '',
  smtp_password: '',
  smtp_from: '',
  smtp_ssl: 'true',
}

export default function Settings() {
  const [user, setUser] = useState<UserSettings>(defaultUser)
  const [system, setSystem] = useState<SystemSettings>(defaultSystem)
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState('')

  useEffect(() => {
    api
      .getSettings()
      .then((s) => {
        setUser({ ...defaultUser, ...s.user })
        setSystem({ ...defaultSystem, ...s.system })
      })
      .catch((e) => setMsg(e.message))
  }, [])

  const save = async () => {
    setSaving(true)
    setMsg('')
    try {
      await api.updateSettings(user, system)
      setMsg('已保存')
    } catch (e: any) {
      setMsg(e.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <h1 className="page-title">设置</h1>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>用户设置</h3>
        <div style={{ marginBottom: 12 }}>
          <label className="muted">每日简报时间</label>
          <input
            type="time"
            className="input"
            value={user.daily_brief_time}
            onChange={(e) => setUser({ ...user, daily_brief_time: e.target.value })}
          />
        </div>
        <div style={{ marginBottom: 12 }}>
          <label className="muted">接收邮箱</label>
          <input
            type="email"
            className="input"
            placeholder="you@example.com"
            value={user.email}
            onChange={(e) => setUser({ ...user, email: e.target.value })}
          />
        </div>
        <div>
          <label className="muted">简报板块</label>
          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginTop: 8 }}>
            {Object.keys(sectionLabels).map((k) => (
              <label key={k} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <input
                  type="checkbox"
                  checked={!!user.sections[k]}
                  onChange={(e) =>
                    setUser({ ...user, sections: { ...user.sections, [k]: e.target.checked } })
                  }
                />
                {sectionLabels[k]}
              </label>
            ))}
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>系统设置</h3>
        <div className="notice">修改系统设置会写入 .env，需重启后端后生效。</div>
        <Field label="LLM Base URL" value={system.llm_base_url} onChange={(v) => setSystem({ ...system, llm_base_url: v })} />
        <Field label="LLM API Key" type="password" value={system.llm_api_key} onChange={(v) => setSystem({ ...system, llm_api_key: v })} />
        <Field label="LLM 模型" value={system.llm_model} onChange={(v) => setSystem({ ...system, llm_model: v })} />
        <Field label="向量模型" value={system.embedding_model} onChange={(v) => setSystem({ ...system, embedding_model: v })} />
        <Field label="HuggingFace 镜像" value={system.hf_endpoint} onChange={(v) => setSystem({ ...system, hf_endpoint: v })} />

        <div style={{ margin: '16px 0 12px', fontWeight: 600 }}>邮件（SMTP）</div>
        <Field label="SMTP 服务器" placeholder="smtp.qq.com" value={system.smtp_host} onChange={(v) => setSystem({ ...system, smtp_host: v })} />
        <Field label="SMTP 端口" value={system.smtp_port} onChange={(v) => setSystem({ ...system, smtp_port: v })} />
        <Field label="SMTP 账号" value={system.smtp_user} onChange={(v) => setSystem({ ...system, smtp_user: v })} />
        <Field label="SMTP 授权码" type="password" value={system.smtp_password} onChange={(v) => setSystem({ ...system, smtp_password: v })} />
        <Field label="发件人地址" placeholder="与 SMTP 账号相同" value={system.smtp_from} onChange={(v) => setSystem({ ...system, smtp_from: v })} />
        <div style={{ marginBottom: 12 }}>
          <label className="muted">加密方式</label>
          <select
            className="input"
            value={system.smtp_ssl}
            onChange={(e) => setSystem({ ...system, smtp_ssl: e.target.value })}
          >
            <option value="true">SSL（465）</option>
            <option value="false">STARTTLS（587）</option>
          </select>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <button className="btn btn-primary" onClick={save} disabled={saving}>
          {saving ? '保存中…' : '保存'}
        </button>
        {msg && <span className="muted">{msg}</span>}
      </div>
    </div>
  )
}

function Field({
  label,
  value,
  onChange,
  type = 'text',
  placeholder,
}: {
  label: string
  value: string
  onChange: (v: string) => void
  type?: string
  placeholder?: string
}) {
  return (
    <div style={{ marginBottom: 12 }}>
      <label className="muted">{label}</label>
      <input
        type={type}
        className="input"
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  )
}
