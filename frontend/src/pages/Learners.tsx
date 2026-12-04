import { useEffect, useState } from 'react'
import { api, LearnerRow } from '../services/api'

export default function Learners() {
  const [rows, setRows] = useState<LearnerRow[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api.learners().then(setRows).catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="text-red-500">{error}</p>

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Learners</h1>
      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100">
            <tr>
              <th className="text-left p-3">Name</th><th className="text-left p-3">Age group</th>
              <th className="text-left p-3">Stars</th><th className="text-left p-3">Level</th>
              <th className="text-left p-3">Quizzes</th><th className="text-left p-3">Lessons</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((l) => (
              <tr key={l.id} className="border-t">
                <td className="p-3 font-medium">{l.display_name}</td>
                <td className="p-3">{l.age_group}</td>
                <td className="p-3">⭐ {l.stars}</td>
                <td className="p-3">Lv {l.level}</td>
                <td className="p-3">{l.quizzes_taken}</td>
                <td className="p-3">{l.lessons_completed}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={6} className="p-6 text-center text-slate-400">No learners yet</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
