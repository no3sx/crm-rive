import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router'

const icon = { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2 }

const DESTINATIONS: { to: string; label: string; active: (path: string) => boolean; glyph: ReactNode }[] = [
  {
    to: '/',
    label: 'Accueil',
    active: (path) => path === '/' || path === '/prestations',
    glyph: <path d="M4 11 12 4l8 7v9h-5v-6H9v6H4z" strokeLinejoin="round" />,
  },
  {
    to: '/stock',
    label: 'Stock',
    active: (path) => (path.startsWith('/stock') && path !== '/stock/ajouter') || path.startsWith('/lots'),
    glyph: (
      <>
        <rect x="4" y="4" width="7" height="7" rx="1" />
        <rect x="13" y="4" width="7" height="7" rx="1" />
        <rect x="4" y="13" width="7" height="7" rx="1" />
        <rect x="13" y="13" width="7" height="7" rx="1" />
      </>
    ),
  },
  {
    to: '/ventes',
    label: 'Ventes',
    active: (path) => path.startsWith('/ventes'),
    glyph: <path d="M4 19h16M7 16V9m5 7V5m5 11v-4" strokeLinecap="round" />,
  },
  {
    to: '/registre',
    label: 'Registre',
    active: (path) => path.startsWith('/registre'),
    glyph: <path d="M6 3h9l3 3v15H6zM9 9h6M9 13h6M9 17h4" strokeLinejoin="round" />,
  },
  {
    to: '/stock/ajouter',
    label: 'Ajouter',
    active: (path) =>
      path === '/stock/ajouter' || path.startsWith('/simulateur') || path.startsWith('/prix'),
    glyph: <path d="M12 5v14M5 12h14" strokeLinecap="round" />,
  },
]

/** Navigation principale : barre en bas sur téléphone, liens dans l'en-tête sur grand écran. */
export function NavBar({ placement }: { placement: 'header' | 'bottom' }) {
  const { pathname } = useLocation()

  if (placement === 'header') {
    return (
      <nav className="hidden items-center gap-1 sm:flex">
        {DESTINATIONS.map(({ to, label, active }) => (
          <Link
            key={to}
            to={to}
            aria-current={active(pathname) ? 'page' : undefined}
            className={`flex h-10 items-center rounded-lg px-3 text-sm font-semibold ${
              active(pathname)
                ? 'bg-stone-900 text-white dark:bg-stone-100 dark:text-stone-900'
                : 'text-stone-600 hover:bg-stone-200 dark:text-stone-300 dark:hover:bg-stone-800'
            }`}
          >
            {label}
          </Link>
        ))}
      </nav>
    )
  }

  return (
    <nav className="fixed inset-x-0 bottom-0 z-10 border-t border-stone-200 bg-stone-50/95 pb-[env(safe-area-inset-bottom)] backdrop-blur sm:hidden dark:border-stone-800 dark:bg-stone-950/95">
      <div className="mx-auto flex max-w-md">
        {DESTINATIONS.map(({ to, label, active, glyph }) => (
          <Link
            key={to}
            to={to}
            aria-current={active(pathname) ? 'page' : undefined}
            className={`flex h-16 flex-1 flex-col items-center justify-center gap-1 text-xs font-bold ${
              active(pathname) ? 'text-stone-950 dark:text-white' : 'text-stone-500'
            }`}
          >
            <svg {...icon} className="size-6" aria-hidden="true">
              {glyph}
            </svg>
            {label}
          </Link>
        ))}
      </div>
    </nav>
  )
}
