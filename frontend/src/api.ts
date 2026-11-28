export interface Topic {
  id: number
  name: string
  tags: string[]
}

export interface Material {
  id: number
  topic_id: number
  filename: string
  type: string
  status: string
}

export interface Source {
  chunk_id: number
  material_id: number
  filename: string
  text: string
}

export interface ChatResponse {
  answer: string
  need_retrieval: boolean
  is_generic: boolean
  sources: Source[]
}

export interface Note {
  id: number
  title: string
  content: string
}

export interface UserSettings {
  daily_brief_time: string
  email: string
  sections: Record<string, boolean>
}

export interface SystemSettings {
  llm_base_url: string
  llm_api_key: string
  llm_model: string
  embedding_model: string
  hf_endpoint: string
  smtp_host: string
  smtp_port: string
  smtp_user: string
  smtp_password: string
  smtp_from: string
  smtp_ssl: string
}

export interface Settings {
  user: UserSettings
  system: SystemSettings
}

export type QuestionType = 'single' | 'multiple' | 'judge'

export interface Question {
  id: number
  type: QuestionType
  stem: string
  options: string[]
  answer: string[]
  explanation: string
  material_id: number
  chunk_id: number
  topic_id: number
  created_at: string
}

export type ReviewStateName = 'new' | 'learning' | 'review' | 'relearning'

export interface ReviewState {
  question_id: number
  state: ReviewStateName
  repetitions: number
  interval: number
  ease_factor: number
  due_at: string
  correct_count: number
  wrong_count: number
}

export interface ReviewItem {
  question: Question
  state: ReviewState
}

export interface AnswerResult {
  correct: boolean
  correct_answer: string[]
  explanation: string
  state: ReviewState
}

export interface ReportTrendPoint {
  date: string
  total: number
  correct: number
}

export interface TopicMastery {
  topic_id: number
  topic: string
  questions: number
  answers: number
  correct_rate: number
}

export interface WeakPoint {
  question_id: number
  stem: string
  topic: string
  correct_rate: number
  wrong_count: number
}

export interface Report {
  summary: string
  stats: {
    total_questions: number
    total_answers: number
    correct_rate: number
    mastered: number
    learning: number
    weak: number
  }
  trend: ReportTrendPoint[]
  mastery: TopicMastery[]
  weak_points: WeakPoint[]
}

export interface Coverage {
  topic_id: number
  topic: string
  chunks: number
  questions: number
  coverage: number
}

export interface PlanTask {
  task: string
  steps: string[]
}

export interface PlanItem {
  date: string
  title: string
  items: Array<string | PlanTask>
}

export interface Plan {
  summary: string
  coverage: Coverage[]
  calendar: PlanItem[]
}

export interface Snapshot<T> {
  data: T | null
  generated_at: string | null
}

export interface Briefing {
  date: string
  sections: { key: string; title: string; content: string }[]
}

export type SourceKind = 'keyword' | 'rss'

export interface TrackedSource {
  id: number
  kind: SourceKind
  value: string
  last_fetched_at: string | null
  created_at: string
}

export interface HotspotItem {
  id: number
  source_id: number
  title: string
  link: string
  summary: string
  idea: string
  fetched_at: string
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options)
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `请求失败 ${res.status}`)
  }
  return res.json()
}

export const api = {
  listTopics: () => request<Topic[]>('/api/topics'),
  createTopic: (name: string) =>
    request<Topic>('/api/topics', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }),
  listMaterials: () => request<Material[]>('/api/materials'),
  uploadMaterial: (topicId: number, file: File) => {
    const fd = new FormData()
    fd.append('topic_id', String(topicId))
    fd.append('file', file)
    return request<Material>('/api/materials', { method: 'POST', body: fd })
  },
  chat: (message: string) =>
    request<ChatResponse>('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    }),
  listNotes: () => request<Note[]>('/api/notes'),
  generateNote: (conversation: string, title?: string) =>
    request<Note>('/api/notes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation, title }),
    }),
  getSettings: () => request<Settings>('/api/settings'),
  updateSettings: (user: object, system: object) =>
    request<Settings>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user, system }),
    }),
  generateQuiz: (params: { topic_id?: number; material_id?: number; count: number }) =>
    request<Question[]>('/api/quiz/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    }),
  listQuestions: () => request<Question[]>('/api/quiz/questions'),
  getReviewQueue: () => request<ReviewItem[]>('/api/quiz/review'),
  submitAnswer: (questionId: number, answer: string[]) =>
    request<AnswerResult>('/api/quiz/answer', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question_id: questionId, answer }),
    }),
  getReport: () => request<Snapshot<Report>>('/api/report'),
  generateReport: () =>
    request<Snapshot<Report>>('/api/report/generate', { method: 'POST' }),
  getPlan: () => request<Snapshot<Plan>>('/api/plan'),
  generatePlan: () =>
    request<Snapshot<Plan>>('/api/plan/generate', { method: 'POST' }),
  getBriefing: () => request<Briefing>('/api/briefing/preview'),
  listSources: () => request<TrackedSource[]>('/api/sources'),
  addSource: (kind: SourceKind, value: string) =>
    request<TrackedSource>('/api/sources', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind, value }),
    }),
  deleteSource: (id: number) =>
    request<{ ok: boolean }>(`/api/sources/${id}`, { method: 'DELETE' }),
  listHotspotItems: () => request<HotspotItem[]>('/api/sources/items'),
  fetchHotspots: () =>
    request<{ fetched: number }>('/api/sources/fetch', { method: 'POST' }),
}
