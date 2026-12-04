import { Navigate, Route, Routes } from 'react-router-dom'
import { getAdminKey } from './services/api'
import Layout from './layouts/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Subjects from './pages/Subjects'
import Lessons from './pages/Lessons'
import Questions from './pages/Questions'
import Stories from './pages/Stories'
import Learners from './pages/Learners'

function RequireAuth({ children }: { children: JSX.Element }) {
  if (!getAdminKey()) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="subjects" element={<Subjects />} />
        <Route path="lessons" element={<Lessons />} />
        <Route path="questions" element={<Questions />} />
        <Route path="stories" element={<Stories />} />
        <Route path="learners" element={<Learners />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
