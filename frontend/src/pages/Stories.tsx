import { FormEvent, useEffect, useState } from 'react'
import { api, StoryRow } from '../services/api'

const empty = {
  title_en: '', title_am: '', content_en: '', content_am: '',
  age_group: '', difficulty: 'easy', moral_en: '', moral_am: '', is_published: true,
}

export default function Stories() {
  const [rows, setRows] = useState<StoryRow[]>([])
  const [form, setForm] = useState(empty)
  const [error, setError] = useState('')

  const load = () => api.stories().then(setRows).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      await api.createStory({ ...form, age_group: form.age_group || null })
      setForm(empty)
      load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (id: string) => {
    if (!confirm('Delete this story?')) return
    await api.deleteStory(id)
    load()
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Stories</h1>
      {error && <p className="text-red-500 mb-4">{error}</p>}

      <form onSubmit={submit} className="bg-white rounded-xl shadow p-5 mb-6 grid grid-cols-2 gap-3">
        <input placeholder="Title (English)" value={form.title_en} required
          onChange={(e) => setForm({ ...form, title_en: e.target.value })} className="border rounded px-3 py-2" />
        <input placeholder="Title (Amharic)" value={form.title_am}
          onChange={(e) => setForm({ ...form, title_am: e.target.value })} className="border rounded px-3 py-2" />
        <select value={form.age_group} onChange={(e) => setForm({ ...form, age_group: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="">All ages</option>
          <option value="4-6">Ages 4-6</option>
          <option value="7-9">Ages 7-9</option>
          <option value="10-12">Ages 10-12</option>
          <option value="13-16">Ages 13-16</option>
        </select>
        <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
        </select>
        <textarea placeholder="Story content (English)" value={form.content_en} required rows={4}
          onChange={(e) => setForm({ ...form, content_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <textarea placeholder="Story content (Amharic)" value={form.content_am} rows={4}
          onChange={(e) => setForm({ ...form, content_am: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <input placeholder="Moral / lesson (English)" value={form.moral_en}
          onChange={(e) => setForm({ ...form, moral_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <button className="col-span-2 bg-brand-600 text-white py-2 rounded-lg font-semibold hover:bg-brand-700">
          + Add Story
        </button>
      </form>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100">
            <tr>
              <th className="text-left p-3">Title</th><th className="text-left p-3">Difficulty</th>
              <th className="text-left p-3">Published</th><th className="p-3"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => (
              <tr key={s.id} className="border-t">
                <td className="p-3">{s.title_en}</td>
                <td className="p-3">{s.difficulty}</td>
                <td className="p-3">{s.is_published ? '✅' : '⬜'}</td>
                <td className="p-3"><button onClick={() => remove(s.id)} className="text-red-500 hover:underline">Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
