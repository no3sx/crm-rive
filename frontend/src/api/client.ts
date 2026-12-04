import { clearToken, getToken } from '../lib/token'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // Réponse sans JSON : message générique ci-dessous.
  }
  if (response.status >= 500) return `Le serveur ne répond pas (erreur ${response.status}).`
  return `La demande a échoué (erreur ${response.status}).`
}

/** Appelle l'API (préfixe /api, jeton ajouté automatiquement) et renvoie le JSON. */
export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(`/api${path}`, { ...init, headers })
  } catch {
    throw new ApiError(0, 'Connexion au serveur impossible. Vérifie le réseau.')
  }

  // Jeton refusé : on déconnecte, l'écran de connexion s'affiche tout seul.
  if (response.status === 401 && token) clearToken()

  if (!response.ok) throw new ApiError(response.status, await readErrorMessage(response))
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

/** Télécharge un fichier protégé par le jeton (un simple lien ne l'enverrait pas). */
export async function apiDownload(path: string, filename: string): Promise<void> {
  const headers = new Headers()
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let response: Response
  try {
    response = await fetch(`/api${path}`, { headers })
  } catch {
    throw new ApiError(0, 'Connexion au serveur impossible. Vérifie le réseau.')
  }
  if (!response.ok) throw new ApiError(response.status, await readErrorMessage(response))
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  // Libéré plus tard : certains navigateurs (et l'application Mac) lisent le fichier après le clic.
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}
