// Thème clair ou sombre : celui du téléphone par défaut, puis le choix de l'utilisateur.

export type Theme = 'light' | 'dark'

const KEY = 'crm-rive.theme'

function readStored(): Theme | null {
  try {
    const value = localStorage.getItem(KEY)
    return value === 'light' || value === 'dark' ? value : null
  } catch {
    return null
  }
}

export function resolveTheme(): Theme {
  const stored = readStored()
  if (stored) return stored
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function applyTheme(theme: Theme): void {
  document.documentElement.classList.toggle('dark', theme === 'dark')
}

export function saveTheme(theme: Theme): void {
  try {
    localStorage.setItem(KEY, theme)
  } catch {
    // Le choix ne sera pas mémorisé, mais reste appliqué.
  }
}
