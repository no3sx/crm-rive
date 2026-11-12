import { useQueryClient } from '@tanstack/react-query'
import { Outlet } from 'react-router'
import { clearToken } from '../lib/token'
import { Logo } from './Logo'
import { ThemeToggle } from './ThemeToggle'

/** Coquille des écrans connectés : en-tête fixe, contenu centré. */
export function Layout() {
  const queryClient = useQueryClient()

  function logout() {
    clearToken()
    queryClient.clear()
  }

  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-10 border-b border-stone-200 bg-stone-50/90 pt-[env(safe-area-inset-top)] backdrop-blur dark:border-stone-800 dark:bg-stone-950/90">
        <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
          <Logo className="size-9 rounded-lg dark:ring-1 dark:ring-white/10" />
          <div className="flex items-center gap-1">
            <ThemeToggle />
            <button
              type="button"
              onClick={logout}
              className="h-11 rounded-lg px-3 text-sm font-medium text-stone-600 hover:bg-stone-200 dark:text-stone-300 dark:hover:bg-stone-800"
            >
              Se déconnecter
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6 pb-[max(1.5rem,env(safe-area-inset-bottom))]">
        <Outlet />
      </main>
    </div>
  )
}
