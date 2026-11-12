import { useDeferredValue, useState } from 'react'
import { Link } from 'react-router'
import { useItems, type ItemCategory, type ItemStatus } from '../api/items'
import { inputClass } from '../components/styles'
import { Chip, ErrorText } from '../components/ui'
import { ItemCard } from '../features/stock/ItemCard'
import { ItemTable } from '../features/stock/ItemTable'
import { CATEGORY_LABELS, STATUS_LABELS, options } from '../lib/labels'

type View = 'grid' | 'table'
const VIEW_KEY = 'crm-rive.stock-view'

function readView(): View {
  try {
    return localStorage.getItem(VIEW_KEY) === 'table' ? 'table' : 'grid'
  } catch {
    return 'grid'
  }
}

export function StockPage() {
  const [status, setStatus] = useState<ItemStatus>()
  const [category, setCategory] = useState<ItemCategory>()
  const [search, setSearch] = useState('')
  const [view, setView] = useState<View>(readView)
  // La recherche part quand la frappe se calme, pas à chaque lettre.
  const q = useDeferredValue(search)
  const items = useItems({ status, category, q })

  function chooseView(next: View) {
    setView(next)
    try {
      localStorage.setItem(VIEW_KEY, next)
    } catch {
      // Le choix ne sera pas mémorisé.
    }
  }

  const count = items.data?.length ?? 0
  const filtered = Boolean(status || category || search.trim())

  return (
    <>
      <div className="flex items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">Stock</h1>
          <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
            {items.isPending ? 'Chargement…' : `${count} pièce${count > 1 ? 's' : ''}`}
          </p>
        </div>
        <div className="flex rounded-lg border border-stone-300 p-0.5 dark:border-stone-700">
          {(['grid', 'table'] as const).map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={view === option}
              onClick={() => chooseView(option)}
              className={`h-9 rounded-md px-3 text-sm font-semibold ${
                view === option
                  ? 'bg-stone-900 text-white dark:bg-stone-100 dark:text-stone-900'
                  : 'text-stone-600 dark:text-stone-400'
              }`}
            >
              {option === 'grid' ? 'Grille' : 'Tableau'}
            </button>
          ))}
        </div>
      </div>

      <input
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        placeholder="Rechercher une pièce, une marque, un vendeur…"
        aria-label="Rechercher"
        className={`${inputClass} mt-4`}
      />

      <div className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4 pb-1">
        <Chip active={!status} onClick={() => setStatus(undefined)}>
          Tous
        </Chip>
        {options(STATUS_LABELS).map(([value, label]) => (
          <Chip key={value} active={status === value} onClick={() => setStatus(value)}>
            {label}
          </Chip>
        ))}
      </div>
      <div className="-mx-4 mt-2 flex gap-2 overflow-x-auto px-4 pb-1">
        <Chip active={!category} onClick={() => setCategory(undefined)}>
          Toutes catégories
        </Chip>
        {options(CATEGORY_LABELS).map(([value, label]) => (
          <Chip key={value} active={category === value} onClick={() => setCategory(value)}>
            {label}
          </Chip>
        ))}
      </div>

      <div className="mt-5">
        <ErrorText error={items.error} />
        {items.data && count === 0 && (
          <div className="rounded-xl border border-dashed border-stone-300 px-4 py-12 text-center dark:border-stone-700">
            <p className="font-semibold">
              {filtered ? 'Aucune pièce ne correspond.' : 'Ton stock est vide.'}
            </p>
            {!filtered && (
              <Link
                to="/stock/ajouter"
                className="mt-4 inline-flex h-12 items-center rounded-lg bg-stone-900 px-5 font-semibold text-white dark:bg-stone-100 dark:text-stone-900"
              >
                Ajouter une pièce
              </Link>
            )}
          </div>
        )}
        {items.data && count > 0 && view === 'grid' && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {items.data.map((item) => (
              <ItemCard key={item.id} item={item} />
            ))}
          </div>
        )}
        {items.data && count > 0 && view === 'table' && <ItemTable items={items.data} />}
      </div>
    </>
  )
}
