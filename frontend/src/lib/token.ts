// Jeton de connexion : gardé en mémoire et dans le stockage du navigateur.

const KEY = 'crm-rive.token'
const listeners = new Set<() => void>()

function readStored(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

let token: string | null = readStored()

function notify(): void {
  for (const listener of listeners) listener()
}

export function getToken(): string | null {
  return token
}

export function setToken(value: string): void {
  token = value
  try {
    localStorage.setItem(KEY, value)
  } catch {
    // Navigation privée : le jeton reste valable jusqu'à la fermeture de l'onglet.
  }
  notify()
}

export function clearToken(): void {
  token = null
  try {
    localStorage.removeItem(KEY)
  } catch {
    // Rien à nettoyer.
  }
  notify()
}

export function subscribeToken(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}
