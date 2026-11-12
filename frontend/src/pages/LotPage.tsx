import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router'
import type { Item } from '../api/items'
import { useLot, useUpdateLotPrices, type Lot } from '../api/lots'
import { cardClass } from '../components/styles'
import { Button, ErrorText, SectionTitle } from '../components/ui'
import { requiredAmount } from '../features/stock/formState'
import { MoneyInput } from '../features/stock/ItemForm'
import { formatDate } from '../lib/dates'
import { centsToInput, formatCents } from '../lib/money'

/** Répartition du prix du lot entre ses pièces, modifiable à la main. */
function LotPrices({ lot }: { lot: Lot }) {
  const update = useUpdateLotPrices(lot.id)
  const [prices, setPrices] = useState<Record<number, string>>(() =>
    Object.fromEntries(lot.items.map((item) => [item.id, centsToInput(item.purchase_price)])),
  )
  const [error, setError] = useState<unknown>(null)
  const [saved, setSaved] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSaved(false)
    try {
      await update.mutateAsync(
        lot.items.map((item) => ({
          item_id: item.id,
          purchase_price: requiredAmount(prices[item.id] ?? '', item.title),
        })),
      )
      setSaved(true)
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <ul className={`${cardClass} divide-y divide-stone-200 dark:divide-stone-800`}>
        {lot.items.map((item: Item) => (
          <li key={item.id} className="flex items-center gap-3 px-3 py-2.5">
            <Link to={`/stock/${item.id}`} className="min-w-0 flex-1">
              <p className="truncate font-semibold underline">{item.title}</p>
              <p className="text-sm text-stone-600 dark:text-stone-400">
                N° {item.register_number}
                {item.cancelled_at && ' · annulée'}
              </p>
            </Link>
            <div className="w-32 shrink-0">
              <MoneyInput
                value={prices[item.id] ?? ''}
                onChange={(value) => {
                  setSaved(false)
                  setPrices({ ...prices, [item.id]: value })
                }}
                disabled={item.cancelled_at !== null}
                required
              />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-sm text-stone-600 dark:text-stone-400">
        La somme des prix doit être égale au prix du lot, au centime près.
      </p>
      <ErrorText error={error} />
      {saved && (
        <p role="status" className="text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          Répartition enregistrée.
        </p>
      )}
      <Button type="submit" disabled={update.isPending} className="w-full">
        {update.isPending ? 'Enregistrement…' : 'Enregistrer la répartition'}
      </Button>
    </form>
  )
}

export function LotPage() {
  const id = Number(useParams().id)
  const lot = useLot(id)

  if (lot.isPending) return <p className="text-stone-500">Chargement…</p>
  if (lot.isError) return <ErrorText error={lot.error} />

  const data = lot.data
  const facts = [
    `Acheté le ${formatDate(data.purchase_date)}`,
    data.seller_name,
    data.seller_phone,
    data.purchase_address,
  ].filter(Boolean)

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <Link to="/stock" className="text-sm font-semibold text-stone-600 dark:text-stone-400">
          ← Stock
        </Link>
        <h1 className="mt-2 text-3xl leading-tight font-extrabold tracking-tight">
          {data.label ?? `Lot n° ${data.id}`}
        </h1>
        <p className="mt-1 text-2xl font-extrabold tabular-nums">{formatCents(data.total_price)}</p>
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">{facts.join(' · ')}</p>
      </div>
      <section className="space-y-3">
        <SectionTitle>Répartition du prix</SectionTitle>
        {/* La clé force la reprise des prix enregistrés après chaque sauvegarde. */}
        <LotPrices key={data.items.map((item) => item.purchase_price).join('-')} lot={data} />
      </section>
    </div>
  )
}
