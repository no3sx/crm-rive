/** Logo « RI / VE » : lettres pleines sur fond noir. Même dessin que public/favicon.svg. */
export function Logo({ className = 'size-9 rounded-lg' }: { className?: string }) {
  return (
    <svg viewBox="0 0 1080 1080" className={className} role="img" aria-label="Rive">
      <rect width="1080" height="1080" fill="#161616" />
      <path
        fill="#f2f0eb"
        fillRule="evenodd"
        d="M267 202H411A111 108 0 0 1 475.3 398L531 515H440.5L393.6 417H355V515H267ZM355 273V350H398.5A38.5 38.5 0 0 0 398.5 273ZM538 202H626V515H538ZM251 565H347L414.3 793.5L478 565H573L471 878H355ZM575 565H817V639H662V686H805V757H662V804H817V878H575Z"
      />
    </svg>
  )
}
