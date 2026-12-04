import { FormEvent, useEffect, useState } from 'react'
import { api, PublicSubject, QuestionRow } from '../services/api'

interface Opt { text_en: string; is_correct: boolean }
interface QForm {
  subject_id: string; question_en: string; question_am: string;
  explanation_en: string; difficulty: string; type: string;
  options: Opt[];
}

const empty: QForm = {
  subject_id: '', question_en: '', question_am: '', explanation_en: '',
  difficulty: 'easy', type: 'mcq', options: [
    { text_en: '', is_correct: true },
    { text_en: '', is_correct: false },
    { text_en: '', is_correct: false },
    { text_en: '', is_correct: false },
  ],
}

export default function Questions() {
  const [rows, setRows] = useState<QuestionRow[]>([])
  const [subjects, setSubjects] = useState<PublicSubject[]>([])
  const [form, setForm] = useState<QForm>(empty)
  const [error, setError] = useState('')

  const load = () => api.questions().then(setRows).catch((e) => setError(e.message))
  useEffect(() => {
    load()
    api.publicSubjects().then(setSubjects).catch(() => {})
  }, [])

  const subjectName = (id: string) => subjects.find((s) => s.id === id)?.name_en || id.slice(0, 8)

  const setOpt = (i: number, patch: Partial<Opt>) => {
    const options = form.options.map((o, idx) => (idx === i ? { ...o, ...patch } : o))
    setForm({ ...form, options })
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    try {
      await api.createQuestion({
        subject_id: form.subject_id,
        type: form.type,
        question_en: form.question_en,
        question_am: form.question_am,
        explanation_en: form.explanation_en,
        difficulty: form.difficulty,
        options:
          form.type === 'true_false'
            ? [
                { text_en: 'True', is_correct: form.options[0]?.is_correct ?? true, sort_order: 0 },
                { text_en: 'False', is_correct: !(form.options[0]?.is_correct ?? true), sort_order: 1 },
              ]
            : form.options
                .filter((o) => o.text_en.trim())
                .map((o, i) => ({ text_en: o.text_en, is_correct: o.is_correct, sort_order: i })),
      })
      setForm(empty)
      load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const remove = async (id: string) => {
    if (!confirm('Delete this question?')) return
    await api.deleteQuestion(id)
    load()
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Questions</h1>
      {error && <p className="text-red-500 mb-4">{error}</p>}

      <form onSubmit={submit} className="bg-white rounded-xl shadow p-5 mb-6 grid grid-cols-2 gap-3">
        <select value={form.subject_id} required onChange={(e) => setForm({ ...form, subject_id: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="">Select subject…</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.icon} {s.name_en}</option>)}
        </select>
        <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}
          className="border rounded px-3 py-2">
          <option value="mcq">Multiple choice</option>
          <option value="true_false">True / False</option>
          <option value="fill_blank">Fill in the blank</option>
        </select>
        <input placeholder="Question (English)" value={form.question_en} required
          onChange={(e) => setForm({ ...form, question_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <input placeholder="Question (Amharic)" value={form.question_am}
          onChange={(e) => setForm({ ...form, question_am: e.target.value })} className="border rounded px-3 py-2 col-span-2" />
        <input placeholder="Explanation" value={form.explanation_en}
          onChange={(e) => setForm({ ...form, explanation_en: e.target.value })} className="border rounded px-3 py-2 col-span-2" />

        {form.type === 'true_false' ? (
          <div className="col-span-2 space-y-2">
            <p className="text-sm font-semibold text-slate-600">Correct answer</p>
            {['True', 'False'].map((label, i) => (
              <label key={label} className="flex items-center gap-2">
                <input
                  type="radio"
                  name="tf_correct"
                  checked={(form.options[0]?.is_correct ?? true) === (i === 0)}
                  onChange={() =>
                    setForm({ ...form, options: [{ text_en: '', is_correct: i === 0 }] })
                  }
                />
                {label}
              </label>
            ))}
          </div>
        ) : form.type === 'fill_blank' ? (
          <div className="col-span-2">
            <label className="text-sm font-semibold text-slate-600">Correct answer</label>
            <input
              placeholder="The exact text a child must type"
              value={form.options[0]?.text_en || ''}
              onChange={(e) =>
                setForm({
                  ...form,
                  options: [{ text_en: e.target.value, is_correct: true }],
                })
              }
              className="border rounded px-3 py-2 w-full mt-1"
              required
            />
          </div>
        ) : (
          <div className="col-span-2 space-y-2">
            <p className="text-sm font-semibold text-slate-600">Answer options (tick the correct one)</p>
            {form.options.map((o, i) => (
              <div key={i} className="flex items-center gap-2">
                <input type="radio" name="correct" checked={o.is_correct}
                  onChange={() => setForm({ ...form, options: form.options.map((x, j) => ({ ...x, is_correct: j === i })) })} />
                <input placeholder={`Option ${i + 1}`} value={o.text_en}
                  onChange={(e) => setOpt(i, { text_en: e.target.value })} className="border rounded px-3 py-1 flex-1" />
              </div>
            ))}
          </div>
        )}

        <button className="col-span-2 bg-brand-600 text-white py-2 rounded-lg font-semibold hover:bg-brand-700">
          + Add Question
        </button>
      </form>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100">
            <tr>
              <th className="text-left p-3">Subject</th><th className="text-left p-3">Question</th>
              <th className="text-left p-3">Type</th><th className="text-left p-3">Difficulty</th>
              <th className="p-3"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((q) => (
              <tr key={q.id} className="border-t">
                <td className="p-3">{subjectName(q.subject_id)}</td>
                <td className="p-3 max-w-md truncate">{q.question_en}</td>
                <td className="p-3">{q.type}</td>
                <td className="p-3">{q.difficulty}</td>
                <td className="p-3"><button onClick={() => remove(q.id)} className="text-red-500 hover:underline">Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
