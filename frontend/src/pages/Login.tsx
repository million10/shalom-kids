import { FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { setAdminKey } from '../services/api'

export default function Login() {
  const [key, setKey] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setAdminKey(key)
    try {
      const origin = import.meta.env.VITE_API_URL || ''
      const res = await fetch(`${origin}/api/v1/admin/stats`, { headers: { 'X-Admin-Key': key } })
      if (res.ok) {
        navigate('/')
      } else {
        setError('Invalid admin key')
      }
    } catch {
      setError('Cannot reach the API — is the backend running?')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-brand-50 to-orange-100">
      <form onSubmit={submit} className="bg-white p-8 rounded-2xl shadow-lg w-80">
        <h1 className="text-2xl font-bold text-center mb-1">🌟 Leora Kids</h1>
        <p className="text-center text-sm text-slate-500 mb-6">Admin Dashboard</p>
        <input
          type="password"
          value={key}
          onChange={(e) => setKey(e.target.value)}
          placeholder="Admin key"
          className="w-full border rounded-lg px-3 py-2 mb-3"
          required
        />
        {error && <p className="text-red-500 text-sm mb-3">{error}</p>}
        <button className="w-full bg-brand-600 text-white py-2 rounded-lg font-semibold hover:bg-brand-700">
          Sign in
        </button>
      </form>
    </div>
  )
}
