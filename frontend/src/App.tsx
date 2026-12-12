import { NavLink, Outlet, createBrowserRouter, RouterProvider } from 'react-router-dom'
import { LibraryProvider } from './library'
import { AnalysesPage } from './pages/AnalysesPage'
import { EditorPage } from './pages/EditorPage'
import { LibraryPage } from './pages/LibraryPage'

function Layout() {
  return (
    <LibraryProvider>
      <nav className="topbar">
        <NavLink to="/" className="brand" end>
          <img src="/favicon.svg" alt="" width={22} height={22} />
          Architecture Decision Analyzer
        </NavLink>
        <div className="nav-links">
          <NavLink to="/" end>Analyses</NavLink>
          <NavLink to="/library">Library</NavLink>
        </div>
      </nav>
      <Outlet />
    </LibraryProvider>
  )
}

function NotFound() {
  return <div className="page"><h1>Page not found</h1></div>
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <AnalysesPage /> },
      { path: '/analyses/new', element: <EditorPage key="new" /> },
      { path: '/analyses/:id', element: <EditorPage /> },
      { path: '/library', element: <LibraryPage /> },
      { path: '*', element: <NotFound /> },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
