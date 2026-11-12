import { useId } from 'react'

/** Monogramme : « R » champagne sur tuile noire. Même dessin que public/favicon.svg. */
export function LogoMark({ className = 'size-8' }: { className?: string }) {
  const id = useId()
  const tile = `${id}-tile`
  const gold = `${id}-gold`

  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={tile} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#2c2724" />
          <stop offset="1" stopColor="#0c0a09" />
        </linearGradient>
        <linearGradient id={gold} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#f3e6c8" />
          <stop offset="1" stopColor="#c6a164" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="15" fill={`url(#${tile})`} />
      <rect
        x="1"
        y="1"
        width="62"
        height="62"
        rx="14"
        fill="none"
        stroke="#e2c891"
        strokeOpacity=".28"
      />
      <path
        d="M22 46V18h10a8 8 0 0 1 0 16H22m8.5 0c6 0 6.5 12 13.5 12"
        fill="none"
        stroke={`url(#${gold})`}
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

/** Mot « RIVE » en lettres filaires ; prend la couleur du texte courant. */
export function LogoWordmark({ className = 'h-4' }: { className?: string }) {
  return (
    <svg
      viewBox="-1 -1 72 22"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      role="img"
      aria-label="Rive"
    >
      <path d="M0 20V0h7a5.75 5.75 0 0 1 0 11.5H0m6 0c4.3 0 4.7 8.5 9.5 8.5" />
      <path d="M26 0v20" />
      <path d="M36 0l7.5 20L51 0" />
      <path d="M70 0H61v20h9M61 10h7.5" />
    </svg>
  )
}

/** Logo complet : en ligne pour l'en-tête, empilé pour la page de connexion. */
export function Logo({ stacked = false }: { stacked?: boolean }) {
  if (stacked) {
    return (
      <div className="flex flex-col items-center gap-5">
        <LogoMark className="size-18 drop-shadow-lg" />
        <LogoWordmark className="h-6" />
      </div>
    )
  }
  return (
    <div className="flex items-center gap-3">
      <LogoMark className="size-8" />
      <LogoWordmark className="h-4" />
    </div>
  )
}
