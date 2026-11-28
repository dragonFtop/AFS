import { Navigate, Route, Routes } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Chat from './pages/Chat'
import Knowledge from './pages/Knowledge'
import Review from './pages/Review'
import Report from './pages/Report'
import Plan from './pages/Plan'
import Sources from './pages/Sources'
import Notes from './pages/Notes'
import Settings from './pages/Settings'

export default function App() {
  return (
    <div className="layout">
      <Sidebar />
      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to="/chat" replace />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/review" element={<Review />} />
          <Route path="/report" element={<Report />} />
          <Route path="/plan" element={<Plan />} />
          <Route path="/sources" element={<Sources />} />
          <Route path="/notes" element={<Notes />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  )
}
