import { useEffect, useState } from 'react'
import { api } from '../services/api'

const cards = [
  { key: 'learners', label: 'Learners', icon: '👶' },
  { key: 'parents', label: 'Parents', icon: '👨‍👩‍👧' },
  { key: 'subjects', label: 'Subjects', icon: '📚' },
  { key: 'lessons', label: 'Lessons', icon: '📖' },
  { key: 'stories', label: 'Stories', icon: '📕' },
  { key: 'quiz_attempts', label: 'Quizzes taken', icon: '🧠' },
]

export default function Dashboard() {
  const [stats, setStats] = useState<Record<string, number> | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.stats().then(setStats).catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="text-red-500">{error}</p>
  if (!stats) return <p className="text-slate-500">Loading…</p>

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {cards.map((c) => (
          <div key={c.key} className="bg-white rounded-xl shadow p-5">
            <div className="text-2xl mb-2">{c.icon}</div>
            <div className="text-3xl font-bold">{stats[c.key] ?? 0}</div>
            <div className="text-sm text-slate-500">{c.label}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
