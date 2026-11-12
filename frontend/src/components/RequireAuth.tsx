import { Navigate, Outlet } from 'react-router'
import { useToken } from '../lib/useToken'

/** Protège les écrans : sans jeton, retour à la page de connexion. */
export function RequireAuth() {
  const token = useToken()
  if (!token) return <Navigate to="/connexion" replace />
  return <Outlet />
}
