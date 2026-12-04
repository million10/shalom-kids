import { FormEvent, useEffect, useState } from 'react'
import { api, SubjectRow } from '../services/api'

const empty = { slug: '', name_en: '', name_am: '', icon: '📚', description_en: '', description_am: '' }

export default function Subjects() {
  const [rows, setRows] = useState<SubjectRow[]>([])
  const [form, setForm] = useState(empty)
  const [error, setError] = useState('')

  const load = () => api.subjects().then(setRows).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      await api.createSubject(form)
      setForm(empty)
      load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (id: string) => {
    if (!confirm('Delete this subject and all its content?')) return
    await api.deleteSubject(id)
    load()
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Subjects</h1>
      {error && <p className="text-red-500 mb-4">{error}</p>}

      <form onSubmit={submit} className="bg-white rounded-xl shadow p-5 mb-6 grid grid-cols-2 gap-3">
        <input placeholder="Slug (e.g. math)" value={form.slug} required
          onChange={(e) => setForm({ ...form, slug: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Icon" value={form.icon}
          onChange={(e) => setForm({ ...form, icon: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Name (English)" value={form.name_en} required
          onChange={(e) => setForm({ ...form, name_en: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Name (Amharic)" value={form.name_am}
          onChange={(e) => setForm({ ...form, name_am: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Description (English)" value={form.description_en}
          onChange={(e) => setForm({ ...form, description_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <button className="col-span-2 bg-brand-600 text-white py-2 rounded-lg font-semibold hover:bg-brand-700">
          + Add Subject
        </button>
      </form>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100">
            <tr>
              <th className="text-left p-3">Icon</th><th className="text-left p-3">Slug</th>
              <th className="text-left p-3">English</th><th className="text-left p-3">Amharic</th>
              <th className="text-left p-3">Active</th><th className="p-3"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => (
              <tr key={s.id} className="border-t">
                <td className="p-3">{s.icon}</td>
                <td className="p-3 font-mono">{s.slug}</td>
                <td className="p-3">{s.name_en}</td>
                <td className="p-3">{s.name_am}</td>
                <td className="p-3">{s.is_active ? '✅' : '⬜'}</td>
                <td className="p-3"><button onClick={() => remove(s.id)} className="text-red-500 hover:underline">Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
