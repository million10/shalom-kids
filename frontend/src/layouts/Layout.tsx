import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { clearAdminKey } from '../services/api'

const links = [
  { to: '/', label: '📊 Dashboard', end: true },
  { to: '/subjects', label: '📚 Subjects' },
  { to: '/lessons', label: '📖 Lessons' },
  { to: '/questions', label: '❓ Questions' },
  { to: '/stories', label: '📕 Stories' },
  { to: '/learners', label: '👶 Learners' },
]

export default function Layout() {
  const navigate = useNavigate()
  const logout = () => {
    clearAdminKey()
    navigate('/login')
  }
  return (
    <div className="flex min-h-screen">
      <aside className="w-60 bg-brand-700 text-white flex flex-col">
        <div className="p-5 text-xl font-bold">🌟 Leora Kids</div>
        <nav className="flex-1 px-3 space-y-1">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.end}
              className={({ isActive }) =>
                `block px-3 py-2 rounded-lg text-sm ${
                  isActive ? 'bg-white/20 font-semibold' : 'hover:bg-white/10'
                }`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
        <button
          onClick={logout}
          className="m-3 px-3 py-2 bg-white/10 rounded-lg text-sm hover:bg-white/20"
        >
          🚪 Sign out
        </button>
      </aside>
      <main className="flex-1 p-8 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
