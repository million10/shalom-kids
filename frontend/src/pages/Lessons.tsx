import { FormEvent, useEffect, useState } from 'react'
import { api, LessonRow, PublicSubject } from '../services/api'

const empty = {
  subject_id: '', title_en: '', title_am: '', content_en: '', content_am: '',
  difficulty: 'easy', sort_order: 0, is_published: true,
}

export default function Lessons() {
  const [rows, setRows] = useState<LessonRow[]>([])
  const [subjects, setSubjects] = useState<PublicSubject[]>([])
  const [form, setForm] = useState(empty)
  const [error, setError] = useState('')

  const load = () => api.lessons().then(setRows).catch((e) => setError(e.message))
  useEffect(() => {
    load()
    api.publicSubjects().then(setSubjects).catch(() => {})
  }, [])

  const subjectName = (id: string) => subjects.find((s) => s.id === id)?.name_en || id.slice(0, 8)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      await api.createLesson({ ...form, subject_id: form.subject_id, sort_order: Number(form.sort_order) })
      setForm(empty)
      load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (id: string) => {
    if (!confirm('Delete this lesson?')) return
    await api.deleteLesson(id)
    load()
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Lessons</h1>
      {error && <p className="text-red-500 mb-4">{error}</p>}

      <form onSubmit={submit} className="bg-white rounded-xl shadow p-5 mb-6 grid grid-cols-2 gap-3">
        <select value={form.subject_id} required onChange={(e) => setForm({ ...form, subject_id: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="">Select subject…</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.icon} {s.name_en}</option>)}
        </select>
        <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
        </select>
        <input placeholder="Title (English)" value={form.title_en} required
          onChange={(e) => setForm({ ...form, title_en: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Title (Amharic)" value={form.title_am}
          onChange={(e) => setForm({ ...form, title_am: e.target.value })} className="border rounded px-3 py-2" />
        <textarea placeholder="Content (English)" value={form.content_en} required rows={3}
          onChange={(e) => setForm({ ...form, content_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <textarea placeholder="Content (Amharic)" value={form.content_am} rows={3}
          onChange={(e) => setForm({ ...form, content_am: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <button className="col-span-2 bg-brand-600 text-white py-2 rounded-lg font-semibold hover:bg-brand-700">
          + Add Lesson
        </button>
      </form>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100">
            <tr>
              <th className="text-left p-3">Subject</th><th className="text-left p-3">Title</th>
              <th className="text-left p-3">Difficulty</th><th className="text-left p-3">Published</th>
              <th className="p-3"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((l) => (
              <tr key={l.id} className="border-t">
                <td className="p-3">{subjectName(l.subject_id)}</td>
                <td className="p-3">{l.title_en}</td>
                <td className="p-3">{l.difficulty}</td>
                <td className="p-3">{l.is_published ? '✅' : '⬜'}</td>
                <td className="p-3"><button onClick={() => remove(l.id)} className="text-red-500 hover:underline">Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
