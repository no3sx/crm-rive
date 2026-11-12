import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Link, Outlet, useLocation } from 'react-router'
import { clearToken } from '../lib/token'
import { Logo } from './Logo'
import { NavBar } from './NavBar'
import { ThemeToggle } from './ThemeToggle'

/** Coquille des écrans connectés : en-tête fixe, contenu centré, navigation. */
export function Layout() {
  const queryClient = useQueryClient()
  const { pathname } = useLocation()

  // Chaque écran s'ouvre en haut de page, pas à la hauteur où l'on a quitté le précédent.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  function logout() {
    clearToken()
    queryClient.clear()
  }

  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-10 border-b border-stone-200 bg-stone-50/90 pt-[env(safe-area-inset-top)] backdrop-blur dark:border-stone-800 dark:bg-stone-950/90">
        <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
          <div className="flex items-center gap-4">
            <Link to="/" aria-label="Accueil">
              <Logo className="size-9 rounded-lg dark:ring-1 dark:ring-white/10" />
            </Link>
            <NavBar placement="header" />
          </div>
          <div className="flex items-center gap-1">
            <Link
              to="/reglages"
              aria-label="Réglages"
              className="flex size-11 items-center justify-center rounded-lg text-stone-600 hover:bg-stone-200 dark:text-stone-300 dark:hover:bg-stone-800"
            >
              <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M4 7h10m4 0h2M4 17h2m4 0h10" strokeLinecap="round" />
                <circle cx="16" cy="7" r="2" />
                <circle cx="8" cy="17" r="2" />
              </svg>
            </Link>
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
      {/* Sur téléphone, la marge basse laisse la place à la barre de navigation. */}
      <main className="mx-auto max-w-5xl px-4 pt-6 pb-[calc(5.5rem+env(safe-area-inset-bottom))] sm:pb-8">
        <Outlet />
      </main>
      <NavBar placement="bottom" />
    </div>
  )
}
