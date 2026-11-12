import { Link } from 'react-router'
import { photoSrc, type Item } from '../../api/items'
import { cardClass } from '../../components/styles'
import { formatCents } from '../../lib/money'
import { StatusSelect } from './StatusSelect'

export function PhotoPlaceholder() {
  return (
    <div className="flex size-full items-center justify-center bg-stone-200 text-stone-400 dark:bg-stone-800 dark:text-stone-600">
      <svg viewBox="0 0 24 24" className="size-8" fill="none" stroke="currentColor" strokeWidth="1.5">
        <rect x="3" y="5" width="18" height="14" rx="2" />
        <circle cx="9" cy="10" r="1.5" />
        <path d="m4 17 5-4 4 3 3-2 4 3" strokeLinejoin="round" />
      </svg>
    </div>
  )
}

/** Carte de la vue grille : photo, titre, coût de revient, statut. */
export function ItemCard({ item }: { item: Item }) {
  return (
    <article className={`${cardClass} overflow-hidden`}>
      <Link to={`/stock/${item.id}`} className="block">
        <div className="aspect-square">
          {item.cover_photo_url ? (
            <img
              src={photoSrc(item.cover_photo_url)}
              alt=""
              loading="lazy"
              className="size-full object-cover"
            />
          ) : (
            <PhotoPlaceholder />
          )}
        </div>
        <div className="px-3 pt-3">
          <h3 className="line-clamp-2 leading-snug font-bold">{item.title}</h3>
          <p className="mt-1 text-sm text-stone-600 tabular-nums dark:text-stone-400">
            {formatCents(item.cost_price)} · {item.days_in_stock} j
          </p>
        </div>
      </Link>
      <div className="p-3">
        <StatusSelect itemId={item.id} status={item.status} />
      </div>
    </article>
  )
}
