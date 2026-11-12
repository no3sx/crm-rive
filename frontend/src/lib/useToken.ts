import { useSyncExternalStore } from 'react'
import { getToken, subscribeToken } from './token'

/** Jeton courant ; le composant se met à jour à la connexion et à la déconnexion. */
export function useToken(): string | null {
  return useSyncExternalStore(subscribeToken, getToken)
}
