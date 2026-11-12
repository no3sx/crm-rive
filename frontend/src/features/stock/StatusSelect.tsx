import type { ItemStatus } from '../../api/items'
import { useUpdateItem } from '../../api/items'
import { STATUS_LABELS, options } from '../../lib/labels'

const STATUS_COLORS: Record<ItemStatus, string> = {
  achete: 'bg-stone-200 text-stone-800 dark:bg-stone-800 dark:text-stone-200',
  en_preparation: 'bg-amber-200 text-amber-950 dark:bg-amber-900 dark:text-amber-100',
  chez_prestataire: 'bg-sky-200 text-sky-950 dark:bg-sky-900 dark:text-sky-100',
  en_vente: 'bg-emerald-200 text-emerald-950 dark:bg-emerald-900 dark:text-emerald-100',
  reserve: 'bg-violet-200 text-violet-950 dark:bg-violet-900 dark:text-violet-100',
  vendu: 'bg-stone-900 text-white dark:bg-stone-100 dark:text-stone-900',
}

const pillClass = 'h-8 rounded-full px-3 text-xs font-bold tracking-wide uppercase'

export function StatusBadge({ status }: { status: ItemStatus }) {
  return (
    <span className={`inline-flex items-center ${pillClass} ${STATUS_COLORS[status]}`}>
      {STATUS_LABELS[status]}
    </span>
  )
}

/** Changement de statut en un geste : la pastille est une liste déroulante. */
export function StatusSelect({ itemId, status }: { itemId: number; status: ItemStatus }) {
  const update = useUpdateItem(itemId)

  // « Vendu » passe par l'enregistrement d'une vente, pas par ce menu.
  if (status === 'vendu') return <StatusBadge status={status} />

  return (
    <select
      aria-label="Statut"
      value={status}
      disabled={update.isPending}
      onClick={(event) => event.stopPropagation()}
      onChange={(event) => update.mutate({ status: event.target.value as ItemStatus })}
      className={`cursor-pointer appearance-none text-center outline-none focus-visible:ring-2 focus-visible:ring-stone-500 disabled:opacity-60 ${pillClass} ${STATUS_COLORS[status]}`}
    >
      {options(STATUS_LABELS)
        .filter(([value]) => value !== 'vendu')
        .map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
    </select>
  )
}
